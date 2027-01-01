"""The research universe that doesn't look ahead: stocks chosen by their traded value on the signal date.

The universe of the older studies holds the stocks that are large today, which leaves out most
companies that shrank, failed or were taken over since. This one holds every US common stock that
traded enough at the time, listed or delisted. `scripts/qullamaggie-delisted.py` compares the two.

The bars come from the full history on the VPS and take minutes to read, so `build_cache` stores them
once under `CACHE_DIR` and every study reads the same copy, on the same day's data. They don't fit
into memory together with their indicators: a study walks `TradedUniverse.parts`, which is lossless
because no step of the signal path crosses symbols.
"""

from collections.abc import Collection, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import polars as pl

from turtlex.repository.query.daily_bars import DailyBarsQueryRepository
from turtlex.repository.query.ticker import TickerQueryRepository
from turtlex.research import price_corrections as fixes
from turtlex.research import qullamaggie as qm

CACHE_DIR = Path(__file__).resolve().parents[2] / ".cache" / "traded-universe"

# First signal date and last bar date the cache covers; the bars start qm.WARMUP_DAYS earlier.
DATA_START = date(2010, 1, 1)
DATA_END = date(2026, 12, 31)

Period = tuple[date, date]

# First and last signal date of the periods every study reports separately
PERIODS: tuple[Period, ...] = (
    (DATA_START, date(2015, 12, 31)),
    (date(2016, 1, 1), date(2020, 12, 31)),
    (date(2021, 1, 1), date(2025, 12, 31)),
)

TRADED_VALUE_DAYS = 50
# (first signal date, dollars a day). It rises with inflation; today's $15M selects about as many of
# today's stocks as a market cap of 1.5B. The baseline asks for more: `baseline.TRADED_VALUE_TIMES`.
TRADED_VALUE_LIMITS = ((PERIODS[0][0], 10_000_000), (PERIODS[1][0], 12_000_000), (PERIODS[2][0], 15_000_000))


def limits_text(times: float = 1.0) -> str:
    """The traded value limits as text, `$10M from 2010, $12M from 2016, …`.

    Args:
        times: Factor on every limit
    """
    return ", ".join(f"${limit * times / 1e6:g}M from {first.year}" for first, limit in TRADED_VALUE_LIMITS)


LIMITS_TEXT = limits_text()

MARKET_WARMUP_DAYS = 900  # more SPY history before the bars, for the longest average the SPY filter study tries
PART_SIZE = 500
READERS = 3  # parts read at the same time; most of a read is waiting for the network
BAR_COLUMNS = ["symbol", "date", "raw_close", "adj_open", "adj_close", "adj_high", "adj_low", "volume", "traded_value"]


def period_label(period: Period) -> str:
    """The period as the tables print it, `2010-01-01 – 2015-12-31`.

    Args:
        period: First and last signal date
    """
    return f"{period[0]} – {period[1]}"


def add_traded_value(df: pl.DataFrame) -> pl.DataFrame:
    """Add `traded_value`, the median daily traded value over the days before each bar.

    EODHD adjusts volume for splits but not the raw close, so raw close * volume would be wrong before
    every split. The adjusted close is also adjusted for dividends, which understates the early traded
    value of a stock that has paid many since, more so for listed stocks. With a price adjusted for
    splits only, a trial over 2019-2025 had 3 to 8% more trades with about the same returns.

    Args:
        df: Adjusted bar frame, sorted by symbol and date

    Returns:
        The frame with `traded_value` in dollars; null until TRADED_VALUE_DAYS earlier bars exist.
    """
    before = (pl.col("adj_close") * pl.col("volume")).shift(1)
    return df.with_columns(before.rolling_median(TRADED_VALUE_DAYS, min_samples=TRADED_VALUE_DAYS).over("symbol").alias("traded_value"))


def read_part(repo: DailyBarsQueryRepository, symbols: list[str], first_bar: date, last_bar: date) -> pl.DataFrame:
    """Read some stocks' bars from the database, as the signal path needs them.

    Args:
        repo: Repository for bar reads
        symbols: Ticker codes, at most PART_SIZE to save memory
        first_bar: First bar date
        last_bar: Last bar date

    Returns:
        The adjusted bars from `qm.prepare_bars`, with `traded_value`.
    """
    raw = repo.get_symbols_bars_pl(symbols, first_bar, last_bar)
    return add_traded_value(qm.prepare_bars(raw.rename({"close": "raw_close"})))


def traded_enough(times: float = 1.0) -> pl.Expr:
    """The universe's size filter: the traded value reaches the limit of its date (`TRADED_VALUE_LIMITS`).

    Args:
        times: Factor on every limit, for a study of other limits; below 1 the cache lacks some of the stocks
    """
    # The first limit also covers the bars before it, where a signal can start a cooldown
    limit = pl.lit(TRADED_VALUE_LIMITS[0][1])
    for first, value in TRADED_VALUE_LIMITS[1:]:
        limit = pl.when(pl.col("date") >= first).then(value).otherwise(limit)
    return pl.col("traded_value") >= limit * times


def corrected(df: pl.DataFrame) -> pl.DataFrame:
    """Correct the false prices of `turtlex.research.price_corrections` in one part of the cache.

    Args:
        df: Bar frame with BAR_COLUMNS, sorted by symbol and date

    Returns:
        The frame, still sorted, with `traded_value` recomputed for the stocks that were corrected.
    """
    named = pl.col("symbol").is_in([*fixes.CORRECTIONS, *fixes.dropped(), *fixes.CHECKED["symbol"].unique()])
    wrong = df.filter(named)
    if wrong.is_empty():
        return df
    return pl.concat([df.filter(~named), add_traded_value(fixes.correct_prices(wrong)).select(df.columns)]).sort("symbol", "date")


@dataclass(frozen=True)
class TradedUniverse:
    """The cached stocks, bars and market data.

    Attributes:
        directory: Where the cache is
        names: Ticker code -> company name, of every stock that was read; without the foreign ones
        listed: Codes of the stocks that are still listed
        today: Codes of `TickerQueryRepository.get_qullamaggie_qualified_symbols`; a few of them are delisted
        market: SPY's bars with date, raw_close, adj_open, adj_close and `bull`, whether the regime gate
            passes. They start MARKET_WARMUP_DAYS before the stocks' bars
    """

    directory: Path
    names: dict[str, str]
    listed: frozenset[str]
    today: frozenset[str]
    market: pl.DataFrame

    @property
    def bull_dates(self) -> set[date]:
        """Dates passing the SPY regime gate, as from `qm.load_spy_regime`."""
        return set(self.market.filter("bull")["date"])

    @property
    def days(self) -> list[date]:
        """Trading days from DATA_START to DATA_END, as from `qm.load_trading_days`."""
        return self.market.filter(pl.col("date") >= DATA_START)["date"].to_list()

    def parts(self) -> Iterator[pl.DataFrame]:
        """The adjusted bars with `traded_value`, a few hundred stocks at a time.

        A stock that never reached the lowest limit is only in them if it is in `today`. The cache holds
        the bars as the database has them; `corrected` is applied here.
        """
        for path in sorted(self.directory.glob("part-*.parquet")):
            yield corrected(pl.read_parquet(path))


def read_market(repo: DailyBarsQueryRepository) -> pl.DataFrame:
    """Read SPY's bars, as `TradedUniverse.market` holds them.

    Args:
        repo: Repository for bar reads, on the database with the full history

    Raises:
        ValueError: If the bars don't go back far enough.
    """
    first_bar = DATA_START - timedelta(days=qm.WARMUP_DAYS + MARKET_WARMUP_DAYS)
    spy = repo.get_bars_pl(qm.MARKET_TICKER, first_bar, DATA_END).with_columns(symbol=pl.lit(qm.MARKET_TICKER))
    market = qm.prepare_bars(spy.rename({"close": "raw_close"}))
    if market.is_empty() or market["date"][0] > first_bar + timedelta(days=qm.ENTRY_SEARCH_DAYS):
        raise ValueError(f"the bars don't go back to {first_bar}; run this with ACTIVE_PROFILE=hetzner-db")
    bull = qm.load_spy_regime(repo, DATA_START, DATA_END)
    return market.select("date", "raw_close", "adj_open", "adj_close", pl.col("date").is_in(sorted(bull)).alias("bull"))


def build_cache(repo: DailyBarsQueryRepository, tickers: TickerQueryRepository, directory: Path = CACHE_DIR) -> None:
    """Read the universe from the database and store it.

    Args:
        repo: Repository for bar reads, on the database with the full history
        tickers: Repository for ticker reads
        directory: Where to store the cache; an existing one there is replaced

    Raises:
        ValueError: If the database has no delisted stocks or not the full history.
    """
    rows = tickers.get_stocks_with_bars()
    if all(listed for _code, _name, listed in rows):
        raise ValueError("no delisted stock has bars; run download-eodhd-data --data history --status inactive first")
    first_bar = DATA_START - timedelta(days=qm.WARMUP_DAYS)
    market = read_market(repo)
    today = frozenset(tickers.get_qullamaggie_qualified_symbols())

    directory.mkdir(parents=True, exist_ok=True)
    # stocks.parquet is written last, so that an interrupted build can't be read as a complete one
    (directory / "stocks.parquet").unlink(missing_ok=True)
    for old in directory.glob("part-*.parquet"):
        old.unlink()
    market.write_parquet(directory / "market.parquet")

    symbols = sorted(code for code, _name, _listed in rows)
    parts = [symbols[i : i + PART_SIZE] for i in range(0, len(symbols), PART_SIZE)]

    def store(number: int) -> str:
        df = read_part(repo, parts[number], first_bar, DATA_END).select(BAR_COLUMNS)
        large = (pl.col("traded_value").max().over("symbol") >= TRADED_VALUE_LIMITS[0][1]).fill_null(False)
        df = df.filter(large | pl.col("symbol").is_in(list(today)))
        df.write_parquet(directory / f"part-{number:02}.parquet")
        return f"  {parts[number][0]} – {parts[number][-1]}: {df.height:,} bars of {df['symbol'].n_unique()} stocks"

    with ThreadPoolExecutor(READERS) as pool:
        for line in pool.map(store, range(len(parts))):
            print(line, flush=True)
    stocks = pl.DataFrame(rows, schema={"symbol": pl.String, "name": pl.String, "listed": pl.Boolean}, orient="row")
    stocks.with_columns(pl.col("symbol").is_in(list(today)).alias("today")).write_parquet(directory / "stocks.parquet")


def load_cache(directory: Path = CACHE_DIR) -> TradedUniverse:
    """Open the stored universe.

    Args:
        directory: Where `build_cache` stored it

    Returns:
        The universe; its bars are only read by `TradedUniverse.parts`.

    Raises:
        FileNotFoundError: If there is no complete cache.
    """
    if not (directory / "stocks.parquet").exists():
        raise FileNotFoundError(
            f"no complete cache in {directory}; build it with scripts/qullamaggie-delisted.py --build-cache (ACTIVE_PROFILE=hetzner-db)"
        )
    stocks = pl.read_parquet(directory / "stocks.parquet").filter(~pl.col("symbol").is_in(list(fixes.dropped())))
    # The old shares of a bankrupt company are a delisted stock, in today's universe if the new ones are
    old = stocks.filter(pl.col("symbol").is_in(list(fixes.NEW_SHARES))).with_columns(
        pl.col("symbol").replace({symbol: fixes.old_shares(symbol) for symbol in fixes.NEW_SHARES}),
        pl.col("name") + " (old shares)",
        pl.lit(False).alias("listed"),
    )
    stocks = pl.concat([stocks, old])
    return TradedUniverse(
        directory,
        dict(stocks.select("symbol", "name").iter_rows()),
        frozenset(stocks.filter("listed")["symbol"]),
        frozenset(stocks.filter("today")["symbol"]),
        pl.read_parquet(directory / "market.parquet"),
    )


def largest_limits(stocks: TradedUniverse, counts: Collection[int]) -> pl.DataFrame:
    """The traded value a stock needs on each day to be among the most traded ones of that day.

    Like `traded_value` itself it only uses the days before. The cache lacks the stocks that never reached the lowest
    limit, so a count that reaches below it (see `TRADED_VALUE_LIMITS`) gives a limit that is slightly too low.

    Args:
        stocks: The cached universe
        counts: How many of the most traded stocks to keep

    Returns:
        One row per day with `date` and a column `largest_<count>` in dollars for every count.
    """
    values = pl.concat([part.select("date", "traded_value").drop_nulls() for part in stocks.parts()])
    return values.group_by("date").agg(pl.col("traded_value").top_k(n).min().alias(f"largest_{n}") for n in counts)


def add_market_return(trades: pl.DataFrame, market: pl.DataFrame) -> pl.DataFrame:
    """Add `spy_ret`, what SPY returned over each trade's full hold, dividends included.

    Bought at the open of the entry day and sold at the close of the first day on or after
    entry + `qm.HOLD_CAL`, also for a stock that stopped trading before: its proceeds count as idle.

    Args:
        trades: Trades with `entry_date`
        market: SPY's bars, from `TradedUniverse.market`

    Returns:
        The trades in their order, with `spy_ret` (a fraction) added.
    """
    bought = market.select(pl.col("date").alias("entry_date"), pl.col("adj_open").alias("_bought"))
    sold = market.select(pl.col("date").alias("_sold_on"), pl.col("adj_close").alias("_sold")).sort("_sold_on")
    return (
        trades.with_row_index("_row")
        .join(bought, on="entry_date", how="left")
        .with_columns((pl.col("entry_date") + pl.duration(days=qm.HOLD_CAL)).alias("_target"))
        .sort("_target")
        .join_asof(sold, left_on="_target", right_on="_sold_on", strategy="forward")
        .with_columns((pl.col("_sold") / pl.col("_bought") - 1.0).alias("spy_ret"))
        .sort("_row")
        .drop("_row", "_bought", "_target", "_sold_on", "_sold")
    )
