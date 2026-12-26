#!/usr/bin/env python3
"""
Survivorship check: the baseline with and without delisted stocks.
Spec: docs/specs/point-in-time-fundamentals.md, step A4.

Every other study reads today's large stocks, so it misses nearly every company that shrank, failed
or was taken over since. This one compares three runs on the same data:

  A  today's universe, as in the other studies: current market cap >= 1.5B, without the excluded
     sectors. It holds a few delisted stocks whose company row still has a market cap
  B  listed stocks, chosen by their traded value on the signal date instead
  C  the same with delisted stocks added

C minus B is the survivorship effect, B minus A the effect of the different filters. A delisted
stock has neither a market cap nor a sector here, hence the traded value and no sector filter in B
and C. C is B plus the trades in delisted stocks, which also get a row of their own.

Traded value is the median of adj_close * volume over the 50 days before the signal date. EODHD
adjusts volume for splits but not the raw close, so raw close * volume would be wrong before every
split. The adjusted close is also adjusted for dividends, which understates the early traded value
of a stock that has paid many since, more so for listed stocks. With a price adjusted for splits
only, the local trial over 2019-2025 had 3 to 8% more trades and the same gap between B and C.

Entries, filters, ranking gate, hold and exit are the baseline's, from turtlex.research. A stock
that stopped trading is sold at its last close, which flatters a collapse: SIVB ends at $106.04,
but the same shares later traded at $0.006 as SIVBQ. The stress test counts such trades as a total loss.

Memory: the stocks are read in alphabetical parts of PART_SIZE. No step of the signal path crosses
symbols, so this gives the same trades as one read.
"""

import argparse
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl

from turtlex.cli.common import add_logging_args
from turtlex.common.cli import iso_date_type
from turtlex.common.report import config_table
from turtlex.config.logging import setup_logging
from turtlex.config.settings import Settings
from turtlex.repository.query.daily_bars import DailyBarsQueryRepository
from turtlex.repository.query.ticker import TickerQueryRepository
from turtlex.research import cohorts
from turtlex.research import qullamaggie as qm
from turtlex.research.portfolio_sim import SimMarket, SimParams, gate_signals, resolve_signals, run_sim

Period = tuple[date, date]

# The windows and the last bar date of qullamaggie-backtest-v4.py, so that run A repeats its numbers.
PERIODS: tuple[Period, ...] = (
    (date(2010, 1, 1), date(2015, 12, 31)),
    (date(2016, 1, 1), date(2020, 12, 31)),
    (date(2021, 1, 1), date(2025, 12, 31)),
)
DATA_END = date(2026, 6, 30)

TRADED_VALUE_DAYS = 50
# (first signal date, limit) of runs B and C. It rises with inflation; today's $15M selects about as
# many of today's stocks as a market cap of 1.5B.
TRADED_VALUE_LIMITS = ((PERIODS[0][0], 10_000_000), (PERIODS[1][0], 12_000_000), (PERIODS[2][0], 15_000_000))
LIMITS_TEXT = ", ".join(f"${limit / 1e6:.0f}M from {first.year}" for first, limit in TRADED_VALUE_LIMITS)
FIXED_LIMITS = (10_000_000, 15_000_000, 20_000_000)  # the same limit in every period, for comparison

BASELINE = cohorts.STANDARD_ARMS[-1]  # s12
ARMS = tuple(reversed(cohorts.STANDARD_ARMS))  # the baseline first

PART_SIZE = 500
INIT_EQUITY = 30_000.0
POS_FRACTION = 0.03
# A price that changes by this factor within a day is a real collapse or an error in the data, such as
# the leftover bars of BPY after its takeover. No rule can tell them apart, so the report lists them.
JUMP = 5.0
JUMP_LOOKBACK_DAYS = 365

LABELS = {"A": "A today's universe", "B": "B listed", "C": "C with delisted"}
LABEL_WIDTH = 30
SIGNAL_COLUMNS = ["symbol", "date", "raw_close", "adr_pct", "pct_vs_sma50", "ranking"]
DEFINITIONS = f"""The runs differ only in which stocks they may buy. Signals, ranking gate, entry, hold and exit are the same.

- **A, today's universe:** stocks whose market cap is at least $1.5B **today**, outside Communication
  Services and Real Estate. The baseline studies use it. It looks ahead: a 2012 signal counts
  only if the company is large now, so most companies that shrank or failed since are missing. Delisted
  stocks are in it only if the database still has a market cap for them.
- **B, listed:** stocks that are **still listed today** and reached a minimum traded value a day **at the
  time of the signal**: {LIMITS_TEXT}, following inflation. They can be in
  any sector and have any market cap today. The size no longer looks ahead, but companies that were
  delisted since are still missing.
- **C, with delisted:** the stocks of B **plus those delisted since**, by the same traded value limits. Neither
  the size nor the survival of a company is known in advance, so this is the most realistic run.

B minus A shows the effect of choosing by size at the time instead of today (and of including all
sectors), C minus B the effect of the missing delisted stocks.

The rows below the line of a table are parts of a run, not further runs:

- **B, not in today's universe:** the trades of B in stocks that A leaves out.
- **C, delisted only:** the trades that C has and B doesn't.

"""

RESULT_PATH = Path(__file__).parent.parent / "docs" / "research" / "result-qullamaggie-delisted.md"


@dataclass(frozen=True)
class Stocks:
    """The stocks the study reads.

    Attributes:
        names: Ticker code -> company name, of every stock
        listed: Codes of the stocks that are still listed
        today: Codes of today's universe, run A; a few of them are delisted
    """

    names: dict[str, str]
    listed: frozenset[str]
    today: frozenset[str]


@dataclass
class Collected:
    """What is kept of each part.

    Attributes:
        trades: Completed trades, with `arm` and `size`, the size filter they passed (see `size_filters`)
        signals: The baseline's signals for the portfolio simulation, with `size`
        bars: Adjusted bars of the stocks in `signals`
    """

    trades: list[pl.DataFrame] = field(default_factory=list)
    signals: list[pl.DataFrame] = field(default_factory=list)
    bars: list[pl.DataFrame] = field(default_factory=list)


def add_traded_value(df: pl.DataFrame) -> pl.DataFrame:
    """Add `traded_value`, the median daily traded value over the days before each bar.

    Args:
        df: Adjusted bar frame, sorted by symbol and date

    Returns:
        The frame with `traded_value` in dollars; null until TRADED_VALUE_DAYS earlier bars exist.
    """
    before = (pl.col("adj_close") * pl.col("volume")).shift(1)
    return df.with_columns(before.rolling_median(TRADED_VALUE_DAYS, min_samples=TRADED_VALUE_DAYS).over("symbol").alias("traded_value"))


def add_history_flags(trades: pl.DataFrame, bars: pl.DataFrame) -> pl.DataFrame:
    """Mark the trades that ended early and those with an extreme price change around them.

    Args:
        trades: Trades from `cohorts.forward_returns`
        bars: Bars of the same stocks, with symbol, date and adj_close, sorted by symbol and date

    Returns:
        The trades with `stopped` (sold because the stock stopped trading) and `jump` (the price changed
        by a factor of JUMP in a day during the hold or the JUMP_LOOKBACK_DAYS before it).
    """
    change = pl.col("adj_close") / pl.col("adj_close").shift(1).over("symbol")
    jumps = bars.filter((change >= JUMP) | (change <= 1 / JUMP)).select("symbol", pl.col("date").alias("_jump"))
    period = ["symbol", "entry_date", "exit_date"]
    flagged = (
        trades.select(period)
        .join(jumps, on="symbol")
        .filter(pl.col("_jump").is_between(pl.col("entry_date") - pl.duration(days=JUMP_LOOKBACK_DAYS), "exit_date"))
        .select(*period, pl.lit(True).alias("jump"))
        .unique()
    )
    return trades.join(flagged, on=period, how="left", maintain_order="left").with_columns(
        (pl.col("exit_date") < pl.col("entry_date") + pl.duration(days=qm.HOLD_CAL)).alias("stopped"),
        pl.col("jump").fill_null(False),
    )


def size_filters(today: frozenset[str]) -> dict[str, pl.Expr]:
    """The size filters by name: today's universe, the traded value limits and the fixed ones.

    Args:
        today: Codes of today's universe

    Returns:
        Filter name -> condition over a frame with `symbol`, `date` and `traded_value`.
    """
    # The latest limit whose first date has come; the first one also covers the cooldown warmup
    limit = pl.lit(TRADED_VALUE_LIMITS[0][1])
    for first, value in TRADED_VALUE_LIMITS[1:]:
        limit = pl.when(pl.col("date") >= first).then(value).otherwise(limit)
    return {
        "today": pl.col("symbol").is_in(list(today)),
        "limits": pl.col("traded_value") >= limit,
        **{str(value): pl.col("traded_value") >= value for value in FIXED_LIMITS},
    }


def run_part(collected: Collected, df: pl.DataFrame, bull_dates: set[date], days: list[date], today: frozenset[str]) -> None:
    """Raise one part's signals for every algorithm and size filter, and keep their trades.

    Args:
        collected: Gets the part's trades, signals and bars
        df: Indicator frame of the part, with `traded_value`
        bull_dates: Dates passing the SPY regime gate
        days: Trading days from the first signal date to the end of the data
        today: Codes of today's universe
    """
    in_window = pl.col("date") <= PERIODS[-1][1]
    signals = pl.concat(
        cohorts.ranked_signals(df, bull_dates, arm.sma_thresh, days[0], extra=[in_window, size_filter]).with_columns(
            pl.lit(arm.label).alias("arm"), pl.lit(size).alias("size")
        )
        for arm in ARMS
        for size, size_filter in size_filters(today).items()
    )
    trades = cohorts.forward_returns(qm.resolve_entries(signals, df), df, days[-1])
    collected.trades.append(add_history_flags(trades, df).select("symbol", "date", "entry_date", "ret", "stopped", "jump", "arm", "size"))
    simulated = signals.filter(pl.col("arm") == BASELINE.label, pl.col("size").is_in(["today", "limits"]))
    collected.signals.append(simulated.select(*SIGNAL_COLUMNS, "size"))
    collected.bars.append(
        df.filter(pl.col("symbol").is_in(simulated["symbol"].unique().implode())).select("symbol", "date", "adj_open", "adj_close")
    )


def collect(repo: DailyBarsQueryRepository, stocks: Stocks, bull_dates: set[date], days: list[date]) -> Collected:
    """Read the stocks part by part and run every algorithm and size filter on them.

    Args:
        repo: Repository for bar reads
        stocks: The stocks to read
        bull_dates: Dates passing the SPY regime gate
        days: Trading days from the first signal date to the end of the data

    Returns:
        The trades, signals and bars of all parts.
    """
    collected = Collected()
    symbols = sorted(stocks.names)
    for i in range(0, len(symbols), PART_SIZE):
        part = symbols[i : i + PART_SIZE]
        raw = repo.get_symbols_bars_pl(part, days[0] - timedelta(days=qm.WARMUP_DAYS), days[-1])
        df = add_traded_value(qm.prepare_bars(raw.rename({"close": "raw_close"})))
        del raw
        # Most stocks never pass a size filter; without them the indicators need far less memory
        large = (pl.col("traded_value").max().over("symbol") >= min(FIXED_LIMITS)).fill_null(False)
        df = qm.add_indicators(df.filter(large | pl.col("symbol").is_in(list(stocks.today))))
        run_part(collected, df, bull_dates, days, stocks.today)
        print(f"  {part[0]} – {part[-1]}: {df.height:,} bars of {df['symbol'].n_unique()} stocks", flush=True)
    return collected


def run_filters(listed: frozenset[str], size: str = "limits") -> dict[str, pl.Expr]:
    """The rows of each run in a frame with `symbol` and `size`.

    Args:
        listed: Codes of the listed stocks
        size: The size filter of runs B and C, a name from `size_filters`

    Returns:
        Run name -> condition.
    """
    large = pl.col("size") == size
    return {"A": pl.col("size") == "today", "B": large & pl.col("symbol").is_in(list(listed)), "C": large}


def stressed(trades: pl.DataFrame, total_loss: pl.Expr) -> np.ndarray:
    """The returns, with some of the trades counted as a total loss.

    Args:
        trades: Trade frame
        total_loss: Condition selecting the trades that lose everything

    Returns:
        One return per trade, as a fraction.
    """
    return cohorts.returns(trades.with_columns(pl.when(total_loss).then(-1.0).otherwise("ret").alias("ret")))


def period_label(period: Period) -> str:
    """The period as the tables print it, `2010-01-01 – 2015-12-31`.

    Args:
        period: First and last signal date
    """
    return f"{period[0]} – {period[1]}"


def comparison_tables(trades: pl.DataFrame, stocks: Stocks, periods: list[Period]) -> list[str]:
    """One table per algorithm and period: the three runs, then what B and C add to today's universe.

    Args:
        trades: All trades
        stocks: The stocks the study read
        periods: The periods to tabulate

    Returns:
        The table lines.
    """
    runs = run_filters(stocks.listed)
    in_today = pl.col("symbol").is_in(list(stocks.today))
    lines: list[str] = []
    for arm in ARMS:
        for period in periods:
            t = trades.filter(pl.col("arm") == arm.label, pl.col("date").is_between(*period))
            groups = [(LABELS[run], cohorts.returns(t, condition)) for run, condition in runs.items()]
            missing = [
                ("B, not in today's universe", cohorts.returns(t, runs["B"] & ~in_today)),
                ("C, delisted only", cohorts.returns(t, runs["C"] & ~runs["B"])),
            ]
            lines += cohorts.render_table(f"{arm.label}, {period_label(period)}", groups, missing, LABEL_WIDTH, "Run")
    return lines


def limit_tables(trades: pl.DataFrame, listed: frozenset[str], periods: list[Period]) -> list[str]:
    """The baseline at every fixed traded value limit, with and without delisted stocks.

    Args:
        trades: All trades
        listed: Codes of the listed stocks
        periods: The periods to tabulate

    Returns:
        The table lines.
    """
    lines: list[str] = []
    for period in periods:
        t = trades.filter(pl.col("arm") == BASELINE.label, pl.col("date").is_between(*period))
        groups = [
            (f"{LABELS[run]}, >= ${value / 1e6:.0f}M", cohorts.returns(t, run_filters(listed, str(value))[run]))
            for value in FIXED_LIMITS
            for run in ("B", "C")
        ]
        lines += cohorts.render_table(
            f"Fixed traded value limits: {BASELINE.label}, {period_label(period)}", groups, [], LABEL_WIDTH, "Run"
        )
    return lines


def stress_tables(trades: pl.DataFrame, periods: list[Period]) -> list[str]:
    """Run C with the trades of stopped stocks valued lower than their last close, and without the listed price changes.

    Args:
        trades: The baseline's trades of run C
        periods: The periods to tabulate

    Returns:
        The table lines.
    """
    lines: list[str] = []
    for period in periods:
        t = trades.filter(pl.col("date").is_between(*period))
        stopped = t.filter("stopped")
        groups = [
            ("C, last close", cohorts.returns(t)),
            ("C, collapses worth 0", stressed(t, pl.col("stopped") & (pl.col("ret") < -0.5))),
            ("C, all stopped losers worth 0", stressed(t, pl.col("stopped") & (pl.col("ret") < 0))),
            (f"C, without {JUMP:.0f}-fold changes", cohorts.returns(t, ~pl.col("jump"))),
        ]
        footer = [("stopped stocks only", cohorts.returns(stopped))]
        lines += cohorts.render_table(f"Stress test: {BASELINE.label}, {period_label(period)}", groups, footer, LABEL_WIDTH, "Run")
    return lines


def portfolio_table(days: list[date], collected: Collected, listed: frozenset[str], periods: list[Period]) -> list[str]:
    """The baseline as a portfolio, each period on its own.

    Args:
        days: Trading days covering every period
        collected: The signals and bars; `bars` is emptied to free its memory
        listed: Codes of the listed stocks
        periods: The periods to simulate

    Returns:
        The table lines.
    """
    signals, bars = pl.concat(collected.signals), pl.concat(collected.bars)
    collected.bars.clear()
    header = f"{'Period':<25} {'Run':<{LABEL_WIDTH}} {'Final$':>9} {'CAGR%':>7} {'MaxDD%':>7} {'Sortino':>8} {'taken':>6} {'skip':>6}"
    lines = [f"### Portfolio: {BASELINE.label}, {POS_FRACTION:.0%} per trade from ${INIT_EQUITY:,.0f}", "", header, "─" * len(header)]
    for period in periods:
        calendar = [day for day in days if period[0] <= day <= period[1]]
        market = SimMarket.from_bars(bars.filter(pl.col("date").is_between(*period)), calendar)
        for run, condition in run_filters(listed).items():
            chosen = signals.filter(condition, pl.col("date").is_between(*period)).sort("date", "symbol")
            by_day, _, _ = gate_signals(resolve_signals(market, chosen), qm.MIN_RANKING)
            r = run_sim(market, by_day, SimParams(POS_FRACTION, INIT_EQUITY))
            lines.append(
                f"{period_label(period):<25} {LABELS[run]:<{LABEL_WIDTH}} {r['final']:>9,.0f} {r['cagr'] * 100:>+7.2f} "
                f"{r['max_dd'] * 100:>7.2f} {r['sortino']:>8.3f} {r['taken']:>6} {r['skipped']:>6}"
            )
    return [*lines, ""]


def trade_list(heading: str, trades: pl.DataFrame, names: dict[str, str]) -> list[str]:
    """Single trades to check by hand.

    Args:
        heading: Text of the `###` heading
        trades: The trades to list
        names: Ticker code -> company name

    Returns:
        The lines.
    """
    rows = [
        f"{t['symbol']:<14} {t['entry_date']} {t['ret'] * 100:>+9.1f}%  {names[t['symbol']][:50]}".rstrip()
        for t in trades.sort("entry_date", "symbol").iter_rows(named=True)
    ]
    return [f"### {heading}", "", *(rows or ["none"]), ""]


def config_rows(stocks: Stocks, start: date) -> list[tuple[str, str]]:
    """The result document's configuration table rows.

    Args:
        stocks: The stocks the study read
        start: First signal date
    """
    limits = ", ".join(f"${v / 1e6:.0f}M" for v in FIXED_LIMITS)
    return cohorts.config_rows(
        {
            "Period": f"{start} – {PERIODS[-1][1]}, bars to {DATA_END}",
            "Universe": f"A: market_cap >= 1.5B, excl. Comm/RE ({len(stocks.today):,} stocks, "
            f"{len(stocks.today - stocks.listed)} of them delisted since); B and C: **traded value, no sector filter**",
            "Traded value": f"{TRADED_VALUE_DAYS}-day median of adj_close x volume before the signal date "
            f"at least **{LIMITS_TEXT}**; also fixed at {limits}",
            "Stocks with bars": f"{len(stocks.listed):,} listed, **{len(stocks.names) - len(stocks.listed):,} delisted**",
        }
    )


def parse_args() -> argparse.Namespace:
    """Parse the first signal date and the output path."""
    parser = argparse.ArgumentParser(description="The Qullamaggie baseline with and without delisted stocks")
    parser.add_argument(
        "--start-date", type=iso_date_type, default=PERIODS[0][0], help="first signal date (YYYY-MM-DD), for a database with less history"
    )
    parser.add_argument("--output", type=Path, default=RESULT_PATH, help="markdown result path")
    add_logging_args(parser)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    setup_logging(args.verbose)
    start: date = args.start_date
    if not PERIODS[0][0] <= start < PERIODS[-1][1]:
        raise ValueError(f"--start-date {start} must be from {PERIODS[0][0]} on and before {PERIODS[-1][1]}")
    periods = [(max(start, first), last) for first, last in PERIODS if last > start]

    settings = Settings.from_toml()
    repo, tickers = DailyBarsQueryRepository(settings.engine), TickerQueryRepository(settings.engine)
    rows = tickers.get_stocks_with_bars()
    names = {code: name for code, name, _listed in rows}
    today = frozenset(tickers.get_qullamaggie_qualified_symbols()) & names.keys()
    stocks = Stocks(names, frozenset(code for code, _name, listed in rows if listed), today)
    if len(stocks.listed) == len(names):
        raise ValueError("no delisted stock has bars; run download-eodhd-data --data history --status inactive first")
    config = config_table(config_rows(stocks, start))
    print(config, flush=True)

    days = qm.load_trading_days(repo, start, DATA_END)
    if days[0] > start + timedelta(days=qm.ENTRY_SEARCH_DAYS):
        raise ValueError(f"the bars start on {days[0]}; pass a later --start-date or ACTIVE_PROFILE=hetzner-db")
    collected = collect(repo, stocks, qm.load_spy_regime(repo, start, DATA_END), days)
    trades = pl.concat(collected.trades)
    baseline = trades.filter(run_filters(stocks.listed)["C"], pl.col("arm") == BASELINE.label)
    lines = [
        *comparison_tables(trades, stocks, periods),
        *limit_tables(trades, stocks.listed, periods),
        *stress_tables(baseline, periods),
        *portfolio_table(days, collected, stocks.listed, periods),
        *trade_list(
            "Collapses: s12 trades of run C that stopped below half their entry price",
            baseline.filter(pl.col("stopped") & (pl.col("ret") < -0.5)),
            names,
        ),
        *trade_list(
            f"Price changed {JUMP:.0f}-fold in a day, during the hold or the year before: s12 trades of run C",
            baseline.filter("jump"),
            names,
        ),
    ]
    print("\n".join(lines))
    cohorts.write_result(args.output, "Qullamaggie Baseline With Delisted Stocks", config, lines, results_intro=DEFINITIONS)


if __name__ == "__main__":
    main()
