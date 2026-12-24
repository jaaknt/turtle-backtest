import asyncio
import logging
import math
from datetime import date, datetime

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from turtlex.client.eodhd import EodhdApiClient
from turtlex.config.settings import Settings
from turtlex.repository.ingest import CompanyRepository, DailyBarsRepository, ExchangeRepository, TickerRepository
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


def is_readjusted(bars: list[DailyBar], stored: dict[tuple[str, date], float]) -> bool | None:
    """
    Tell whether EODHD has rescaled a ticker's adjusted prices since they were stored.

    A split or dividend changes adjusted_close on every earlier bar, so comparing the oldest bar
    present on both sides is enough.

    Args:
        bars: Freshly downloaded bars of one ticker
        stored: Stored adjusted closes keyed by (symbol, date)

    Returns:
        True if the oldest overlapping bar differs, False if it matches, None if nothing overlaps
    """
    for bar in sorted(bars, key=lambda b: b.date):
        old = stored.get((bar.ticker, bar.date))
        if old is not None:
            return not math.isclose(bar.adjusted_close, old, rel_tol=ADJUSTED_CLOSE_REL_TOL, abs_tol=ADJUSTED_CLOSE_ABS_TOL)
    return None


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

    async def download_us_tickers(self, batch_size: int = 1000) -> None:
        """
        Downloads ticker data for the 'US' exchange from EODHD and stores it in the database.

        Args:
            batch_size: Number of rows to insert per batch (default: 1000)
        """
        logger.info("Starting EODHD US ticker data download...")
        try:
            tickers = await self.api_client.get_tickers_for_exchange("US")
            logger.info(f"Fetched {len(tickers)} tickers from EODHD for US exchange.")
            async with self.AsyncSessionLocal() as session:
                repo = TickerRepository(session)
                total = await repo.upsert(tickers, batch_size=batch_size)
            logger.info(f"Successfully stored/updated {total} US tickers in the database.")
        except Exception as e:
            logger.error(f"Error downloading or storing US tickers: {e}", exc_info=True)
            raise

    async def download_historical_data(
        self, ticker_limit: int | None = None, start_date: str | None = None, end_date: str | None = None
    ) -> None:
        """
        Downloads historical EOD data for filtered US stocks and stores it in the database.

        A ticker whose adjusted prices were rescaled by a split or dividend since the last run
        gets its full history downloaded again, because the date range alone would leave every
        earlier bar on the old scale.

        Args:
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
        total_stocks_failed = 0
        total_stocks_reloaded = 0

        try:
            async with self.AsyncSessionLocal() as session:
                ticker_repo = TickerRepository(session)
                us_stocks = await ticker_repo.fetch_us_downloadable_tickers()
                if ticker_limit is not None:
                    us_stocks = us_stocks[:ticker_limit]
                    logger.info(f"Limiting to first {ticker_limit} tickers for testing.")

                logger.info(f"Found {len(us_stocks)} US stocks matching criteria for historical data download.")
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

                    # A range starting at DATE_FROM already covers the full history
                    if from_date > DATE_FROM:
                        total_stocks_reloaded += await self._reload_readjusted(bars_repo, batch_results, from_date, to_date)

                    batch_price_records: list[DailyBar] = []
                    for idx, result in enumerate(batch_results):
                        eodhd_ticker = f"{batch[idx].code}"
                        if isinstance(result, Exception):
                            logger.error(f"Error fetching historical data for {eodhd_ticker}: {type(result).__name__}: {result}")
                            total_stocks_failed += 1
                        elif isinstance(result, list):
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

                    if i + API_BATCH_SIZE < len(us_stocks):
                        await asyncio.sleep(BATCH_DELAY_SECONDS)

            logger.info(
                f"Historical data download completed. "
                f"Successfully processed: {total_stocks_processed} stocks, "
                f"Failed: {total_stocks_failed} stocks, "
                f"Reloaded in full: {total_stocks_reloaded} stocks, "
                f"Total records inserted/updated: {total_records_inserted}"
            )
        except Exception as e:
            logger.error(f"Error downloading or storing historical data: {e}", exc_info=True)
            raise

    async def _reload_readjusted(
        self, bars_repo: DailyBarsRepository, batch_results: list[list[DailyBar] | BaseException], from_date: str, to_date: str
    ) -> int:
        """
        Replace the results of rescaled tickers with their full history, in place.

        A failed reload leaves its exception in the results, so none of that ticker's bars are
        stored: storing the new range alone would hide the mismatch from the next run.

        Args:
            bars_repo: Repository holding the previously stored bars
            batch_results: Downloaded bars, or the exception raised, for each ticker of the batch
            from_date: Start of the downloaded range (YYYY-MM-DD)
            to_date: End of the downloaded range (YYYY-MM-DD)

        Returns:
            Number of tickers whose full history was downloaded
        """
        downloaded = {bars[0].ticker: (idx, bars) for idx, bars in enumerate(batch_results) if isinstance(bars, list) and bars}
        if not downloaded:
            return 0
        start = date.fromisoformat(from_date)
        stored = await bars_repo.fetch_adjusted_closes(list(downloaded), start, date.fromisoformat(to_date))
        readjusted = {ticker: is_readjusted(bars, stored) for ticker, (_, bars) in downloaded.items()}
        # Nothing to compare after a gap longer than the range, so a split inside it can't be ruled out
        unknown = [ticker for ticker, result in readjusted.items() if result is None]
        after_gap = await bars_repo.fetch_symbols_with_bars_before(unknown, start) if unknown else set()
        stale = [ticker for ticker, result in readjusted.items() if result or ticker in after_gap]
        if not stale:
            return 0
        logger.info(f"Adjusted prices changed or can't be compared, reloading full history: {', '.join(stale)}")
        reloads = await asyncio.gather(
            *(self.api_client.get_eod_historical_data(ticker=t, from_date=DATE_FROM, to_date=DATE_TO) for t in stale),
            return_exceptions=True,
        )
        reloaded = 0
        for ticker, reload in zip(stale, reloads, strict=True):
            idx, _ = downloaded[ticker]
            batch_results[idx] = reload or ValueError("full history reload returned no bars")
            reloaded += isinstance(batch_results[idx], list)
        return reloaded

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
