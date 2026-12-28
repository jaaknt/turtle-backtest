"""Bulk Qullamaggie breakout signal layer shared by the scripts/qullamaggie-*.py studies.

This is the multi-symbol counterpart of :class:`turtlex.strategy.trading.qullamaggie.QullamaggieStrategy`.
The production strategy loads one ticker per query because the runner walks the universe
ticker by ticker; the studies here load every ticker in one query so a parameter sweep can
re-filter an in-memory frame instead of re-querying. Both must produce identical signals —
``tests/research/test_qullamaggie_parity.py`` asserts that.

Every indicator is computed on shift-1 (prior-day) values so a filter only ever uses
information available at the prior close; the breakout and SMA-distance checks compare the
current adjusted close against them. Prices are split/dividend-adjusted; the absolute
price band stays on the raw close, because adjusting it would leak knowledge of splits that
had not happened yet as of the signal date.
"""

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np
import polars as pl

from turtlex.repository.query.daily_bars import DailyBarsQueryRepository
from turtlex.repository.tables import EXCLUDED_SECTORS as EXCLUDED_SECTORS  # re-exported as qm.EXCLUDED_SECTORS
from turtlex.strategy.ranking.qullamaggie import QullamaggieRanking

# Filter thresholds — must stay in lockstep with QullamaggieStrategy's class attributes.
SMA_THRESH = 0.20
MIN_AVG_VOL = 100_000  # lowered from 500K on 2026-08-02; rationale on QullamaggieStrategy
MIN_PRICE = 5.0
MAX_PRICE = 250.0
COOLDOWN_DAYS = 30
VOL_SURGE_MAX = 2.0
ROC_CAP = 1.00
RSI_CAP = 70.0
ADR_MIN = 0.03
ADR_CHANGE_CAP = 0.90
MARKET_TICKER = "SPY.US"

# Windowing — mirrors QullamaggieStrategy's warmup_period / min_bars constructor defaults.
WARMUP_DAYS = 730
MIN_BARS = 300
MARKET_SMA_WARMUP_DAYS = 300

# Universe qualification — mirrors TickerQueryRepository.get_qullamaggie_qualified_symbols.
MIN_MARKET_CAP = 1_500_000_000

# Entry timing — a signal is entered on the next trading bar; if none appears within this
# many calendar days the signal is dropped. Mirrors SignalProcessor.calculate_entry_data.
ENTRY_SEARCH_DAYS = 7

# Holding period — the baseline bk50d_s20_v2.0 holds every trade this many calendar days and
# exits at the close of the first bar on or after entry + HOLD_CAL, or at the last close of a stock
# that stopped trading before that. Every study shares it. The per-trade metrics count such a trade as
# a full hold, its proceeds idle until then: annualizing by the shorter hold would assume that they
# went straight into an equally good trade.
HOLD_CAL = 366
HOLD_TEXT = f"{HOLD_CAL}d (calendar); a stock that stops trading is sold at its last close"

# A symbol has stopped trading when its last bar is more than this many calendar days older than the
# newest bar loaded, so that a few missing bars don't close a trade.
STOPPED_DAYS = 7

# QullamaggieRanking gate of the baseline until 2026-12-29, bk50d_s12_v2.0. Today's baseline has none;
# the studies that compare with the old rules still use it.
MIN_RANKING = 44

_RANKER = QullamaggieRanking()


def load_spy_regime(bars_history: DailyBarsQueryRepository, start_date: date, end_date: date) -> set[date]:
    """Load the set of dates on which SPY closed above its prior-day 200-day SMA.

    Args:
        bars_history: Repository for accessing historical bar data
        start_date: First date signals may be emitted for; SPY history is fetched
            far enough before this that its 200-day SMA is already warm
        end_date: Last date to load

    Returns:
        The dates satisfying the bull-market regime gate.
    """
    fetch_start = start_date - timedelta(days=WARMUP_DAYS + MARKET_SMA_WARMUP_DAYS)
    spy = bars_history.get_bars_pl(MARKET_TICKER, fetch_start, end_date)
    if spy.is_empty():
        return set()
    spy = spy.sort("date").with_columns(pl.col("close").shift(1).rolling_mean(200, min_samples=200).alias("sma200"))
    return set(spy.filter(pl.col("close") > pl.col("sma200"))["date"].to_list())


def load_trading_days(bars_history: DailyBarsQueryRepository, start_date: date, end_date: date) -> list[date]:
    """Load the trading calendar: the dates SPY has a bar on in the window.

    The universe's own bar dates are not a calendar: a few symbols carry bars on market holidays
    (Thanksgiving, July 4, Juneteenth), and each such date would enter an equity curve as a flat
    trading day, lengthening the years `compute_daily_cagr` counts.

    Args:
        bars_history: Repository for accessing historical bar data
        start_date: First date of the window
        end_date: Last date of the window

    Returns:
        SPY's bar dates in the window, in date order.

    Raises:
        ValueError: If SPY has no bars in the window.
    """
    spy = bars_history.get_bars_pl(MARKET_TICKER, start_date, end_date)
    if spy.is_empty():
        raise ValueError(f"no {MARKET_TICKER} bars in {start_date} – {end_date}; there is no trading calendar")
    return sorted(spy["date"].to_list())


@dataclass(frozen=True)
class Universe:
    """Which stocks `load_bars` reads.

    Attributes:
        min_market_cap: Inclusive market-cap floor; the universe's MIN_MARKET_CAP by default
        max_market_cap: Optional exclusive market-cap ceiling — with ``min_market_cap=0`` and
            ``max_market_cap=MIN_MARKET_CAP`` it selects the stocks the default universe
            drops on the current market-cap snapshot alone
        symbols: Optional ticker codes to restrict the read to
        excluded_sectors: Sectors to leave out; the production EXCLUDED_SECTORS by default,
            ``()`` to lift the exclusion. A company with no sector is always left out
        include_renamed: Also read the old tickers of renamed companies
    """

    min_market_cap: int = MIN_MARKET_CAP
    max_market_cap: int | None = None
    symbols: list[str] | None = None
    excluded_sectors: tuple[str, ...] = EXCLUDED_SECTORS
    include_renamed: bool = False


def load_bars(
    bars_history: DailyBarsQueryRepository,
    start_date: date,
    end_date: date,
    universe: Universe | None = None,
) -> pl.DataFrame:
    """Load adjusted daily bars for the whole qualified universe in one query.

    Args:
        bars_history: Repository for accessing historical bar data
        start_date: First date signals may be emitted for; bars are fetched from
            ``WARMUP_DAYS`` before this so indicators are warm
        end_date: Last date to load
        universe: Which stocks to read; the default qualified universe when None

    Returns:
        Frame of symbol, date, raw_close, adj_open, adj_close, adj_high, adj_low, volume. A
        window the data does not cover yields those columns with no rows, not a column-less
        frame — studies walk fixed windows and can legitimately land on an empty one, and a
        caller that then filters on `date` must get an empty result rather than a
        `ColumnNotFoundError`.
    """
    universe = universe or Universe()
    fetch_start = start_date - timedelta(days=WARMUP_DAYS)
    df = bars_history.get_qualified_universe_bars_pl(
        fetch_start,
        end_date,
        min_market_cap=universe.min_market_cap,
        max_market_cap=universe.max_market_cap,
        excluded_sectors=list(universe.excluded_sectors),
        symbols=universe.symbols,
        include_renamed=universe.include_renamed,
    )
    return prepare_bars(df.rename({"close": "raw_close"}))


def prepare_bars(df: pl.DataFrame) -> pl.DataFrame:
    """Drop unusable bars, adjust prices, and drop symbols with insufficient history.

    Bars with a non-positive close, adjusted close or zero volume go first — mirroring
    `QullamaggieStrategy.collect_data`, and for the same reason: keeping them skews the
    rolling volume averages. Dropping them before the `MIN_BARS` count also matches the
    strategy, which filters before its own row-count check.

    ``open``/``high``/``low`` are then scaled by ``adjusted_close / close`` so rolling
    indicators and trade returns are not corrupted by the price discontinuity a raw close
    shows on a split date. ``raw_close`` is kept unadjusted for the absolute price band,
    because adjusting it would leak knowledge of splits that had not happened yet.

    Split out from `load_bars` so tests can feed a synthetic frame through the same path.

    An empty input is not special-cased: every step below is a no-op on zero rows, so the
    result still carries the adj_* columns. Returning the frame untouched instead — as this did
    while `get_qualified_universe_bars_pl` answered with a column-less frame — hands the caller
    a different schema for the empty case than for every other, and the failure then surfaces
    several steps downstream as a missing column.

    Args:
        df: Frame with symbol, date, open, raw_close, adjusted_close, high, low, volume

    Returns:
        Frame with adj_open/adj_close/adj_high/adj_low added, unusable bars and
        short-history symbols removed.
    """
    df = df.filter((pl.col("raw_close") > 0) & (pl.col("adjusted_close") > 0) & (pl.col("volume") > 0))
    factor = pl.col("adjusted_close") / pl.col("raw_close")
    df = df.sort(["symbol", "date"]).with_columns(
        (pl.col("open") * factor).alias("adj_open"),
        pl.col("adjusted_close").alias("adj_close"),
        (pl.col("high") * factor).alias("adj_high"),
        (pl.col("low") * factor).alias("adj_low"),
    )
    return df.filter(pl.len().over("symbol") >= MIN_BARS)


def add_indicators(df: pl.DataFrame) -> pl.DataFrame:
    """Add the Qullamaggie filter indicators, grouped per symbol.

    Mirrors `QullamaggieStrategy.calculate_indicators_pl` exactly, with `.over("symbol")`
    added to every windowed expression.

    Args:
        df: Adjusted bar frame from `prepare_bars` / `load_bars`

    Returns:
        The frame with rsi14, sma50, avg_vol_10/20/50, max_c_50d, adr_pct,
        adr_pct_change, pct_vs_sma50 and roc_252d added. An empty input keeps that contract:
        every expression below is a no-op on zero rows, so the columns are added regardless.
    """
    df = df.sort(["symbol", "date"]).with_columns(
        pl.col("adj_close").shift(1).over("symbol").alias("_c1"),
        pl.col("volume").cast(pl.Float64).shift(1).over("symbol").alias("_v1"),
        ((pl.col("adj_high") - pl.col("adj_low")) / pl.col("adj_low")).shift(1).over("symbol").alias("_rp1"),
    )
    # RSI(14) on the prior-day close, simple rolling means (not Wilder smoothing)
    df = df.with_columns(pl.col("_c1").diff(1).over("symbol").alias("_diff"))
    df = df.with_columns(
        pl.when(pl.col("_diff") > 0).then(pl.col("_diff")).otherwise(0.0).alias("_gain"),
        pl.when(pl.col("_diff") < 0).then(-pl.col("_diff")).otherwise(0.0).alias("_loss"),
    )
    df = df.with_columns(
        pl.col("_gain").rolling_mean(14, min_samples=14).over("symbol").alias("_avg_gain"),
        pl.col("_loss").rolling_mean(14, min_samples=14).over("symbol").alias("_avg_loss"),
    )
    df = df.with_columns((100.0 - 100.0 / (1.0 + pl.col("_avg_gain") / pl.col("_avg_loss"))).alias("rsi14"))
    # Rolling averages and reference levels
    df = df.with_columns(
        pl.col("_c1").rolling_mean(50, min_samples=50).over("symbol").alias("sma50"),
        pl.col("_v1").rolling_mean(50, min_samples=50).over("symbol").alias("avg_vol_50"),
        pl.col("_v1").rolling_mean(20, min_samples=20).over("symbol").alias("avg_vol_20"),
        pl.col("_v1").rolling_mean(10, min_samples=10).over("symbol").alias("avg_vol_10"),
        pl.col("_c1").rolling_max(50, min_samples=50).over("symbol").alias("max_c_50d"),
        pl.col("_rp1").rolling_mean(20, min_samples=20).over("symbol").alias("adr_pct"),
        pl.col("_rp1").rolling_mean(10, min_samples=10).over("symbol").alias("_adr10"),
        pl.col("_rp1").rolling_mean(50, min_samples=50).over("symbol").alias("_adr50"),
        pl.col("_c1").shift(251).over("symbol").alias("_c_252d"),
    )
    df = df.with_columns(
        ((pl.col("adj_close") / pl.col("sma50")) - 1.0).alias("pct_vs_sma50"),
        (pl.col("_adr10") / pl.col("_adr50")).alias("adr_pct_change"),
        (pl.col("adj_close") / pl.col("_c_252d") - 1.0).alias("roc_252d"),
    )
    return df.drop(["_c1", "_v1", "_rp1", "_diff", "_gain", "_loss", "_avg_gain", "_avg_loss", "_adr10", "_adr50", "_c_252d"])


def entry_filters(bull_dates: set[date], sma_thresh: float) -> dict[str, pl.Expr]:
    """The breakout entry filters by name, so a study can drop the one it measures.

    Mirrors `QullamaggieStrategy`'s filter chain. The not-null guards on the indicators the
    chain reads are not in here: they apply whichever filters are dropped.

    Args:
        bull_dates: Dates passing the SPY regime gate, from `load_spy_regime`
        sma_thresh: Minimum fraction the adjusted close must sit above the 50-day SMA

    Returns:
        Filter name -> boolean expression over an `add_indicators` frame.
    """
    return {
        "rsi": pl.col("rsi14") < RSI_CAP,
        "price": (pl.col("raw_close") > MIN_PRICE) & (pl.col("raw_close") < MAX_PRICE),
        "avg_vol": pl.col("avg_vol_20") >= MIN_AVG_VOL,
        "adr_min": pl.col("adr_pct") >= ADR_MIN,
        "adr_change": pl.col("adr_pct_change") < ADR_CHANGE_CAP,
        "breakout": pl.col("adj_close") > pl.col("max_c_50d"),
        "sma_dist": pl.col("pct_vs_sma50") >= sma_thresh,
        "vol_surge": pl.col("volume").cast(pl.Float64) < VOL_SURGE_MAX * pl.col("avg_vol_50"),
        "roc": pl.col("roc_252d") < ROC_CAP,
        "regime": pl.col("date").is_in(sorted(bull_dates)),
    }


def get_signals(
    df: pl.DataFrame,
    bull_dates: set[date],
    start_date: date,
    sma_thresh: float = SMA_THRESH,
    drop: Collection[str] = (),
    extra: Sequence[pl.Expr] = (),
    cooldown: int = COOLDOWN_DAYS,
) -> pl.DataFrame:
    """Apply the breakout filters and the per-symbol cooldown.

    The cooldown chain runs over the **whole** frame including the warmup window, so a
    trigger just before `start_date` correctly suppresses an early in-range signal; only
    accepted triggers on or after `start_date` are returned.

    Args:
        df: Indicator frame from `add_indicators`
        bull_dates: Dates passing the SPY regime gate, from `load_spy_regime`
        start_date: Earliest date a signal may be emitted for
        sma_thresh: Minimum fraction the adjusted close must sit above the 50-day SMA
        drop: Names from `entry_filters` to leave out — for cohort studies that measure
            the filtered variable across its whole range. Empty for the production chain.
        extra: Further conditions every candidate must meet, applied ahead of the cooldown
            like the filters themselves (a window end, a not-null guard on a cohort column)
        cooldown: Calendar days after a trigger in which its symbol can't trigger again

    Returns:
        Frame of surviving signals sorted by (date, symbol), carrying the indicator
        columns for downstream reporting.

    Raises:
        ValueError: If `drop` names a filter that does not exist.
    """
    filters = entry_filters(bull_dates, sma_thresh)
    unknown = set(drop) - filters.keys()
    if unknown:
        raise ValueError(f"Unknown entry filter(s) {sorted(unknown)}; expected names from {sorted(filters)}")
    if df.is_empty():
        return df
    candidates = df.filter(
        pl.col("sma50").is_not_null()
        & pl.col("max_c_50d").is_not_null()
        & pl.col("rsi14").is_not_null()
        & pl.col("roc_252d").is_not_null()
        & pl.col("adr_pct_change").is_not_null(),
        *(expr for name, expr in filters.items() if name not in drop),
        *extra,
    ).sort(["symbol", "date"])
    if candidates.is_empty():
        return candidates
    return candidates.filter(_cooldown_mask(candidates, start_date, cooldown)).sort(["date", "symbol"])


def _cooldown_mask(candidates: pl.DataFrame, start_date: date, cooldown: int) -> pl.Series:
    """Mark the candidates that survive the per-symbol cooldown and fall on or after `start_date`.

    A candidate within `cooldown` days of its symbol's last accepted trigger is suppressed and
    does not restart the cooldown. Warmup-window triggers still start one, so they can suppress
    an early in-range candidate, but are not themselves kept.

    Args:
        candidates: Filtered candidates sorted by (symbol, date)
        start_date: Earliest date a signal may be emitted for
        cooldown: Calendar days, see `get_signals`

    Returns:
        Boolean mask aligned with `candidates`' rows.
    """
    keep: list[bool] = []
    last_trigger: dict[str, date] = {}
    for symbol, day in zip(candidates["symbol"].to_list(), candidates["date"].to_list(), strict=True):
        prev = last_trigger.get(symbol)
        if prev is not None and (day - prev).days <= cooldown:
            keep.append(False)
            continue
        last_trigger[symbol] = day
        keep.append(day >= start_date)
    return pl.Series(keep)


def resolve_entries(signals: pl.DataFrame, bars: pl.DataFrame) -> pl.DataFrame:
    """Attach the next-trading-bar entry date and adjusted open price to each signal.

    Mirrors `SignalProcessor.calculate_entry_data`: the entry is the first bar strictly
    after the signal date and within `ENTRY_SEARCH_DAYS` calendar days. Signals with no
    such bar — typically the last few days of available data — are dropped, exactly as the
    production path drops them.

    Args:
        signals: Signal frame from `get_signals`
        bars: Adjusted bar frame covering the entry search window

    Returns:
        The signals with `entry_date` and `entry_price` added, signals lacking a next bar removed.
    """
    if signals.is_empty():
        return signals.with_columns(
            pl.Series("entry_date", [], dtype=pl.Date),
            pl.Series("entry_price", [], dtype=pl.Float64),
        )
    # Every signal date is itself a bar date, so the "first bar after the signal" is simply
    # that symbol's next row — no range search needed.
    lookup = bars.sort(["symbol", "date"]).select(
        "symbol",
        "date",
        pl.col("date").shift(-1).over("symbol").alias("entry_date"),
        pl.col("adj_open").shift(-1).over("symbol").alias("entry_price"),
    )
    matched = signals.join(lookup, on=["symbol", "date"], how="left")
    return matched.filter(
        pl.col("entry_date").is_not_null()
        & (pl.col("entry_price") > 0)
        & (pl.col("entry_date") <= pl.col("date") + pl.duration(days=ENTRY_SEARCH_DAYS))
    ).sort(["date", "symbol"])


def newest_bar(sym_dates: Mapping[str, np.ndarray]) -> int:
    """The newest bar date of all symbols, where the loaded data ends.

    Args:
        sym_dates: Each symbol's bar dates as days since the epoch, ascending

    Returns:
        The date as days since the epoch, 0 without any bars.
    """
    return max((int(dates[-1]) for dates in sym_dates.values() if len(dates)), default=0)


def has_stopped(last_day: int, data_end: int) -> bool:
    """Whether a symbol stopped trading before the loaded data ends (`STOPPED_DAYS`).

    `cohorts.forward_returns` applies the same comparison to whole columns.

    Args:
        last_day: The symbol's last bar date as days since the epoch
        data_end: Newest bar date of all symbols, from `newest_bar`
    """
    return last_day < data_end - STOPPED_DAYS


def exit_index(dates: np.ndarray, entry_dint: int, data_end: int) -> int | None:
    """Index of the bar a fixed-hold trade exits on, for studies that walk per-symbol arrays.

    The rule of `cohorts.forward_returns`: the first bar on or after entry + `HOLD_CAL`, or the last
    bar of a symbol that stopped trading before that. A trade whose hold runs past the loaded data
    has no exit, also when its symbol already stopped.

    Args:
        dates: The symbol's bar dates as days since the epoch, ascending
        entry_dint: Entry date as days since the epoch
        data_end: Newest bar date of all symbols, from `newest_bar`

    Returns:
        The index into `dates`, or None if the hold isn't over by `data_end`.
    """
    target = entry_dint + HOLD_CAL
    idx = int(np.searchsorted(dates, target))
    if idx < len(dates):
        return idx
    return len(dates) - 1 if target <= data_end and has_stopped(int(dates[-1]), data_end) else None


def last_days_of_stopped(sym_dates: Mapping[str, np.ndarray]) -> dict[str, int]:
    """The last bar date of each symbol that stopped trading before the loaded data ends.

    A portfolio simulation sells a position there and has its cash back that day, instead of
    carrying the last close until the hold is over.

    Args:
        sym_dates: Each symbol's bar dates as days since the epoch, ascending

    Returns:
        Symbol -> last bar date as days since the epoch, for the stopped symbols only.
    """
    data_end = newest_bar(sym_dates)
    return {sym: int(dates[-1]) for sym, dates in sym_dates.items() if len(dates) and has_stopped(int(dates[-1]), data_end)}


def exit_day(stopped: Mapping[str, int], symbol: str, entry_dint: int, hold_cal: int) -> int:
    """The day a portfolio simulation sells a position: the end of its hold, or the symbol's last bar if it stopped before.

    Args:
        stopped: Last bar date of each stopped symbol, from `last_days_of_stopped`
        symbol: The position's symbol
        entry_dint: Entry date as days since the epoch
        hold_cal: The hold in calendar days

    Returns:
        The exit date as days since the epoch.
    """
    end = entry_dint + hold_cal
    return min(end, stopped.get(symbol, end))


def add_ranking(signals: pl.DataFrame) -> pl.DataFrame:
    """Score each signal with the production `QullamaggieRanking`.

    `raw_close` is mapped onto the `close` column the ranking reads: `QullamaggieStrategy`
    keeps `close` unadjusted and the price bands are dollar-denominated.

    Args:
        signals: Signal frame from `get_signals`, carrying raw_close, adr_pct and pct_vs_sma50

    Returns:
        The signals with an Int64 `ranking` column (0-100) added.
    """
    columns = signals.select("date", pl.col("raw_close").alias("close"), "adr_pct", "pct_vs_sma50")
    scores = [_RANKER.ranking(pl.DataFrame([row]), row["date"]) for row in columns.iter_rows(named=True)]
    return signals.with_columns(pl.Series("ranking", scores, dtype=pl.Int64))
