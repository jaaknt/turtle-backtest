import asyncio
import logging
import math
from datetime import date, datetime, timedelta
from itertools import takewhile
from statistics import median
from typing import Any, NamedTuple

import httpx
import polars as pl
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from turtlex.client.eodhd import EodhdApiClient
from turtlex.config.settings import Settings
from turtlex.model import HistoryDownload
from turtlex.repository.ingest import CompanyRepository, DailyBarsRepository, ExchangeRepository, TickerRepository
from turtlex.repository.ingest.daily_bars import StoredBar
from turtlex.repository.tables import TickerStatus
from turtlex.schema import Company, DailyBar

logger = logging.getLogger(__name__)

DATE_FROM = "2000-01-01"
DATE_TO = datetime.now().strftime("%Y-%m-%d")
API_BATCH_SIZE = 10
DB_BATCH_SIZE = 1000
BATCH_DELAY_SECONDS = 2.0
# Stored vs downloaded adjusted_close. EODHD rounds to 4 decimals, so a cheap stock needs the
# absolute floor; anything beyond both means a split or dividend rescaled the ticker's history.
ADJUSTED_CLOSE_REL_TOL = 1e-4
ADJUSTED_CLOSE_ABS_TOL = 2e-4
# The absolute part is a cent: EODHD sometimes rounds a cheap stock's history to whole cents
CLOSE_REL_TOL = 1e-3
CLOSE_ABS_TOL = 0.01
# Fewer differing closes than this can be late corrections of a newly listed stock
MIN_DIFFERENT_CLOSES = 5
# A spin-off or stock dividend can restate raw closes by one factor (2.9 for XPO). EODHD's own
# errors are far larger: 16 for TECH, 64 for DSGR
MAX_CLOSE_FACTOR = 3.0
# After a gap, download this far back past the last stored bar to have bars to compare
GAP_OVERLAP_DAYS = 30
# Delisted stocks that never traded this many dollars a day, as a 50-day median, are not stored.
# Far below the $15M a day that stands in for a $1.5B market cap, so studies can test lower limits
MIN_DELISTED_TRADED_VALUE = 5_000_000
TRADED_VALUE_DAYS = 50
QUOTA_STATUS_CODES = {httpx.codes.PAYMENT_REQUIRED, httpx.codes.TOO_MANY_REQUESTS}


class Rescaling(NamedTuple):
    """How a split, dividend or spin-off changed a ticker's history since it was stored."""

    last_date: date
    """Newest stored bar on the old scale."""
    adjusted_factor: float
    """Multiplier for adjusted_close."""
    close_factor: float
    """Multiplier for open, high, low and close."""
    volume_factor: float
    """Multiplier for volume."""


def _same_close(new: float, old: float) -> bool:
    return math.isclose(new, old, rel_tol=CLOSE_REL_TOL, abs_tol=CLOSE_ABS_TOL)


def find_rescaling(bars: list[DailyBar], stored: dict[date, StoredBar]) -> Rescaling | None:
    """
    Find the factors by which EODHD rescaled a ticker's history since it was stored.

    A corporate action changes every earlier bar by the same factors, so the oldest shared bars
    give them for the whole history. Closes that differ irregularly are another company's or
    listing's prices, which EODHD can serve under the ticker after a merger or relisting.

    Args:
        bars: Downloaded bars of one ticker
        stored: Stored bars of the same ticker by date

    Returns:
        The rescaling, or None if the stored history is on the downloaded scale or nothing is shared

    Raises:
        ValueError: If the downloaded bars must not be mixed with the stored ones
    """
    shared = [
        (bar, stored[bar.date])
        for bar in sorted(bars, key=lambda b: b.date)
        if bar.date in stored and min(bar.close, bar.adjusted_close, stored[bar.date].close, stored[bar.date].adjusted_close) > 0
    ]
    if not shared:
        return None
    close_factor = median(bar.close / old.close for bar, old in shared[:MIN_DIFFERENT_CLOSES])
    if all(_same_close(bar.close, old.close) for bar, old in shared[:MIN_DIFFERENT_CLOSES]):
        close_factor = 1.0
    # Bars after the event kept their close, so either scale is regular
    regular = [(b, o) for b, o in shared if _same_close(b.close, o.close * close_factor) or _same_close(b.close, o.close)]
    irregular = len(shared) - len(regular)
    if irregular >= MIN_DIFFERENT_CLOSES and irregular * 2 > len(shared):
        raise ValueError(
            f"{irregular} of {len(shared)} closes differ from the stored ones; the ticker may now be another company or listing"
        )
    if len(shared) >= MIN_DIFFERENT_CLOSES and not 1 / MAX_CLOSE_FACTOR <= close_factor <= MAX_CLOSE_FACTOR:
        raise ValueError(f"raw closes changed by a factor of {close_factor:.4g}, which no split or dividend does")
    if not regular:
        return None

    oldest, oldest_stored = regular[0]
    factor = oldest.adjusted_close / oldest_stored.adjusted_close
    if math.isclose(oldest.adjusted_close, oldest_stored.adjusted_close, rel_tol=ADJUSTED_CLOSE_REL_TOL, abs_tol=ADJUSTED_CLOSE_ABS_TOL):
        factor = 1.0
    if _same_close(oldest.close, oldest_stored.close):
        close_factor = 1.0
    if factor == close_factor == 1.0:
        return None
    abs_tol = ADJUSTED_CLOSE_ABS_TOL * max(1.0, factor)
    old_scale = list(
        takewhile(
            lambda pair: (
                math.isclose(pair[0].adjusted_close, pair[1].adjusted_close * factor, rel_tol=1e-3, abs_tol=abs_tol)
                and _same_close(pair[0].close, pair[1].close * close_factor)
            ),
            regular,
        )
    )
    # EODHD adjusts volume for splits but not for dividends or spin-offs: rescale it only when
    # the observed change is closer to the split's (1 / factor) than to none
    volume_factor = median([bar.volume / old.volume for bar, old in old_scale if bar.volume > 0 and old.volume > 0] or [1.0])
    if abs(volume_factor * factor - 1) >= abs(volume_factor - 1):
        volume_factor = 1.0
    last_date = old_scale[-1][0].date if old_scale else oldest.date
    return Rescaling(last_date, factor, close_factor, volume_factor)


def _raise_if_quota_used_up(results: list[Any]) -> None:
    """Stop a download whose remaining requests would all fail too, each after the client's long waits."""
    for result in results:
        if isinstance(result, httpx.HTTPStatusError) and result.response.status_code in QUOTA_STATUS_CODES:
            raise RuntimeError("EODHD's request quota is used up; run the same command again after it resets") from result


def peak_traded_value(bars: list[DailyBar]) -> float:
    """
    Return the highest 50-day median of a ticker's daily traded value.

    EODHD adjusts volume for splits but not close, so only the adjusted close matches it. That one is
    also adjusted for dividends, which understates the older bars of a high-dividend stock somewhat.

    Args:
        bars: Bars of one ticker, oldest first

    Returns:
        Dollars a day, or 0.0 for a ticker with fewer than 50 bars
    """
    traded = pl.Series([bar.adjusted_close * bar.volume for bar in bars], dtype=pl.Float64)
    peak = traded.rolling_median(TRADED_VALUE_DAYS).max()
    return peak if isinstance(peak, float) else 0.0


class EodhdService:
    """
    Service for downloading and storing EODHD data into the PostgreSQL database.
    """

    def __init__(self, config: Settings):
        self.config = config
        self.api_client = EodhdApiClient(config.app)
        self.engine = create_async_engine(config.database.sqlalchemy_url)
        self.AsyncSessionLocal = async_sessionmaker(
            bind=self.engine,
            autoflush=False,
            expire_on_commit=False,
        )

    async def download_exchanges(self) -> None:
        """Downloads exchange data from EODHD and stores it in the database."""
        logger.info("Starting EODHD exchange data download...")
        try:
            exchanges = await self.api_client.get_exchanges()
            logger.info(f"Fetched {len(exchanges)} exchanges from EODHD.")
            async with self.AsyncSessionLocal() as session:
                repo = ExchangeRepository(session)
                await repo.upsert(exchanges)
            logger.info(f"Successfully stored/updated {len(exchanges)} exchanges in the database.")
        except Exception as e:
            logger.error(f"Error downloading or storing exchanges: {e}", exc_info=True)
            raise

    async def download_us_tickers(self, batch_size: int = 1000, status: TickerStatus = "active") -> None:
        """
        Downloads ticker data for the 'US' exchange from EODHD and stores it in the database.

        Args:
            batch_size: Number of rows to insert per batch (default: 1000)
            status: "inactive" for the delisted tickers instead of the listed ones
        """
        logger.info("Starting EODHD US ticker data download...")
        try:
            tickers = await self.api_client.get_tickers_for_exchange("US", delisted=status == "inactive")
            logger.info(f"Fetched {len(tickers)} {status} tickers from EODHD for US exchange.")
            async with self.AsyncSessionLocal() as session:
                repo = TickerRepository(session)
                total = await repo.upsert(tickers, batch_size=batch_size, status=status)
            logger.info(f"Successfully stored/updated {total} US tickers in the database.")
        except Exception as e:
            logger.error(f"Error downloading or storing US tickers: {e}", exc_info=True)
            raise

    async def download_historical_data(
        self,
        summary: HistoryDownload,
        ticker_limit: int | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> None:
        """
        Downloads historical EOD data for filtered US stocks and stores it in the database.

        When a split or dividend changed a ticker's scale since the last run, its stored history
        is rescaled to match. A ticker whose downloaded closes don't match the stored ones is
        logged as failed and left untouched, because it may now be another company or listing.

        Args:
            summary: Filled in while downloading, so that it also tells what a failed run changed
            ticker_limit: Optional limit on number of tickers to process.
            start_date: Optional start date (YYYY-MM-DD). Defaults to DATE_FROM.
            end_date: Optional end date (YYYY-MM-DD). Defaults to today.
        """
        from_date = start_date or DATE_FROM
        to_date = end_date or DATE_TO

        logger.info("Starting EODHD historical data download for US stocks...")
        logger.info(f"Date range: {from_date} to {to_date}")
        total_records_inserted = 0
        total_stocks_processed = 0

        try:
            async with self.AsyncSessionLocal() as session:
                ticker_repo = TickerRepository(session)
                us_stocks = await ticker_repo.fetch_us_downloadable_tickers()
                if ticker_limit is not None:
                    us_stocks = us_stocks[:ticker_limit]
                    logger.info(f"Limiting to first {ticker_limit} tickers for testing.")

                logger.info(f"Found {len(us_stocks)} US stocks matching criteria for historical data download.")
                summary.tickers = len(us_stocks)
                num_batches = (len(us_stocks) + API_BATCH_SIZE - 1) // API_BATCH_SIZE
                bars_repo = DailyBarsRepository(session)

                for i in range(0, len(us_stocks), API_BATCH_SIZE):
                    batch = us_stocks[i : i + API_BATCH_SIZE]
                    batch_num = i // API_BATCH_SIZE + 1

                    tasks = [
                        self.api_client.get_eod_historical_data(
                            ticker=f"{row.code}",
                            from_date=from_date,
                            to_date=to_date,
                        )
                        for row in batch
                    ]
                    batch_results = await asyncio.gather(*tasks, return_exceptions=True)

                    await self._reconcile_with_stored(bars_repo, batch_results, from_date, to_date, summary)

                    batch_price_records: list[DailyBar] = []
                    for idx, result in enumerate(batch_results):
                        eodhd_ticker = f"{batch[idx].code}"
                        if isinstance(result, Exception):
                            logger.error(f"No historical data stored for {eodhd_ticker}: {type(result).__name__}: {result}")
                            summary.not_stored.append(eodhd_ticker)
                        elif isinstance(result, list):
                            if not result:
                                summary.empty.append(eodhd_ticker)
                            batch_price_records.extend(result)
                            total_stocks_processed += 1

                    if batch_price_records:
                        for j in range(0, len(batch_price_records), DB_BATCH_SIZE):
                            db_batch = batch_price_records[j : j + DB_BATCH_SIZE]
                            total_records_inserted += await bars_repo.upsert_batch(db_batch)

                    logger.info(
                        f"Batch {batch_num}/{num_batches}: Processed {len(batch)} stocks, "
                        f"collected {len(batch_price_records)} records. "
                        f"Total: {total_stocks_processed} stocks, {total_records_inserted} records inserted."
                    )
                    _raise_if_quota_used_up(batch_results)

                    if i + API_BATCH_SIZE < len(us_stocks):
                        await asyncio.sleep(BATCH_DELAY_SECONDS)

            logger.info(
                f"Historical data download completed. "
                f"Successfully processed: {total_stocks_processed} stocks, "
                f"Failed: {len(summary.not_stored)} stocks, "
                f"No bars returned: {len(summary.empty)} stocks, "
                f"History rescaled: {len(summary.rescaled)} stocks, "
                f"Total records inserted/updated: {total_records_inserted}"
            )
        except Exception as e:
            logger.error(f"Error downloading or storing historical data: {e}", exc_info=True)
            raise

    async def download_delisted_history(
        self, summary: HistoryDownload, start_date: str, end_date: str, ticker_limit: int | None = None
    ) -> None:
        """
        Downloads the price history of delisted US stocks that have no stored bars yet.

        Each history is stored in one transaction, so an interrupted run can simply be started
        again. Stocks that never traded MIN_DELISTED_TRADED_VALUE a day are not stored.

        Args:
            summary: Filled in while downloading
            start_date: First bar date to download (YYYY-MM-DD)
            end_date: Last bar date to download (YYYY-MM-DD)
            ticker_limit: Optional limit on number of tickers to process

        Raises:
            RuntimeError: If EODHD's request quota is used up
        """
        before = date.fromisoformat(end_date) + timedelta(days=1)
        async with self.AsyncSessionLocal() as session:
            tickers = (await TickerRepository(session).fetch_delisted_without_bars())[:ticker_limit]
            bars_repo = DailyBarsRepository(session)
            summary.tickers = len(tickers)
            logger.info(f"Downloading {len(tickers)} delisted US stocks from {start_date} to {end_date}")

            for i in range(0, len(tickers), API_BATCH_SIZE):
                batch = tickers[i : i + API_BATCH_SIZE]
                results = await asyncio.gather(
                    *(self.api_client.get_eod_historical_data(ticker, start_date, end_date) for ticker in batch), return_exceptions=True
                )
                for ticker, result in zip(batch, results, strict=True):
                    error = result if isinstance(result, BaseException) else None
                    if isinstance(result, list) and not result:
                        summary.empty.append(ticker)
                    elif isinstance(result, list) and peak_traded_value(result) < MIN_DELISTED_TRADED_VALUE:
                        summary.too_small += 1
                    elif isinstance(result, list):
                        try:
                            await bars_repo.replace_history(ticker, before, result)
                        except (DataError, IntegrityError) as e:
                            # Bad bars, such as a date sent twice, would stop every later run here too
                            await session.rollback()
                            error = e.orig or e  # e itself prints the whole INSERT
                    if error:
                        logger.error(f"No historical data stored for {ticker}: {type(error).__name__}: {error}")
                        summary.not_stored.append(ticker)
                done = i + len(batch)
                stored = done - summary.too_small - len(summary.empty) - len(summary.not_stored)
                logger.info(
                    f"{done}/{len(tickers)} delisted stocks: {stored} stored, {summary.too_small} too small, "
                    f"{len(summary.empty)} without bars, {len(summary.not_stored)} failed"
                )
                _raise_if_quota_used_up(results)
                if i + API_BATCH_SIZE < len(tickers):
                    await asyncio.sleep(BATCH_DELAY_SECONDS)

    async def _reconcile_with_stored(
        self,
        bars_repo: DailyBarsRepository,
        batch_results: list[list[DailyBar] | BaseException],
        from_date: str,
        to_date: str,
        summary: HistoryDownload,
    ) -> None:
        """
        Make stored history and downloaded bars consistent before the bars are stored.

        Tickers that can't be reconciled get an exception in place of their bars, so nothing is
        stored for them and the next run sees the same mismatch.

        Args:
            bars_repo: Repository holding the previously stored bars
            batch_results: Downloaded bars, or the exception raised, for each ticker of the batch;
                updated in place
            from_date: Start of the downloaded range (YYYY-MM-DD)
            to_date: End of the downloaded range (YYYY-MM-DD)
            summary: Receives the factors of each rescaled ticker
        """
        downloaded = {bars[0].ticker: idx for idx, bars in enumerate(batch_results) if isinstance(bars, list) and bars}
        if not downloaded:
            return
        start = date.fromisoformat(from_date)
        stored = await bars_repo.fetch_stored_bars(list(downloaded), start, date.fromisoformat(to_date))

        # Older bars only: a gap longer than the range. Download from before the gap to compare.
        missing = [ticker for ticker in downloaded if ticker not in stored]
        for ticker, last_date in (await bars_repo.fetch_last_dates(missing, start) if missing else {}).items():
            overlap_start = last_date - timedelta(days=GAP_OVERLAP_DAYS)
            logger.info(f"{ticker}: no bars stored since {last_date}, downloading from {overlap_start}")
            stored |= await bars_repo.fetch_stored_bars([ticker], overlap_start, last_date)
            try:
                bars = await self.api_client.get_eod_historical_data(ticker=ticker, from_date=overlap_start.isoformat(), to_date=to_date)
                if not any(bar.date in stored.get(ticker, {}) for bar in bars):
                    raise ValueError(f"no downloaded bar matches the ones stored up to {last_date}")
                batch_results[downloaded[ticker]] = bars
            except (httpx.HTTPError, TypeError, ValueError) as e:
                batch_results[downloaded[ticker]] = e

        for ticker, idx in downloaded.items():
            result = batch_results[idx]
            if isinstance(result, BaseException) or ticker not in stored:
                continue
            try:
                rescaling = find_rescaling(result, stored[ticker])
            except ValueError as e:
                batch_results[idx] = e
                continue
            if rescaling:
                logger.info(f"{ticker}: stored history rescaled: {rescaling}")
                await bars_repo.rescale_history(ticker, *rescaling)
                summary.rescaled[ticker] = rescaling.adjusted_factor
                if rescaling.close_factor != 1.0:
                    summary.rescaled_close[ticker] = rescaling.close_factor

    async def download_company_data(self, ticker_limit: int | None = None) -> None:
        """
        Downloads company data for US stocks and stores it in the database.

        Args:
            ticker_limit: Optional limit on number of tickers to process.
        """
        logger.info("Starting EODHD company data download for US stocks...")
        total_records_inserted = 0
        total_tickers_processed = 0
        total_tickers_failed = 0

        try:
            async with self.AsyncSessionLocal() as session:
                ticker_repo = TickerRepository(session)
                us_stocks = await ticker_repo.fetch_tickers(country="USA", limit=ticker_limit)
                if ticker_limit is not None:
                    logger.info(f"Limiting to first {ticker_limit} tickers for testing.")

                logger.info(f"Found {len(us_stocks)} US stocks matching criteria for company data download.")
                num_batches = (len(us_stocks) + API_BATCH_SIZE - 1) // API_BATCH_SIZE
                company_repo = CompanyRepository(session)

                for i in range(0, len(us_stocks), API_BATCH_SIZE):
                    batch = us_stocks[i : i + API_BATCH_SIZE]
                    batch_num = i // API_BATCH_SIZE + 1

                    tasks = [self.api_client.get_us_quote_delayed(ticker=f"{row.code}") for row in batch]
                    batch_results = await asyncio.gather(*tasks, return_exceptions=True)

                    companies_to_insert: list[Company] = []
                    for idx, result in enumerate(batch_results):
                        eodhd_ticker = f"{batch[idx].code}"
                        if isinstance(result, Exception):
                            logger.error(f"Error fetching company data for {eodhd_ticker}: {type(result).__name__}: {result}")
                            total_tickers_failed += 1
                        elif isinstance(result, Company):
                            has_data = any(
                                [
                                    result.type,
                                    result.name,
                                    result.sector,
                                    result.industry,
                                    result.average_volume,
                                    result.fifty_day_average_price,
                                    result.market_cap,
                                ]
                            )
                            if not has_data:
                                logger.warning(f"Skipping {eodhd_ticker} - API returned empty data (all fields are None)")
                                total_tickers_failed += 1
                                continue

                            companies_to_insert.append(result)
                            total_tickers_processed += 1

                    inserted = await company_repo.upsert_batch(companies_to_insert)
                    total_records_inserted += inserted

                    logger.info(
                        f"Batch {batch_num}/{num_batches}: Processed {len(batch)} tickers, "
                        f"inserted {inserted} records. "
                        f"Total: {total_tickers_processed} tickers, {total_records_inserted} records inserted."
                    )
                    _raise_if_quota_used_up(batch_results)

                    if i + API_BATCH_SIZE < len(us_stocks):
                        await asyncio.sleep(BATCH_DELAY_SECONDS)

            logger.info(
                f"Company data download completed. "
                f"Successfully processed: {total_tickers_processed} tickers, "
                f"Failed: {total_tickers_failed} tickers, "
                f"Total records inserted/updated: {total_records_inserted}"
            )
        except Exception as e:
            logger.error(f"Error downloading or storing company data: {e}", exc_info=True)
            raise

    async def close(self) -> None:
        """Close the underlying resources."""
        await self.engine.dispose()
        await self.api_client.close()
