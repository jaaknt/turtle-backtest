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

The stocks, their traded value and the limits come from turtlex.research.traded_universe, which reads
a local copy of the bars. --build-cache makes that copy first, from the full history on the VPS:

    ACTIVE_PROFILE=hetzner-db \\
      systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 \\
      uv run scripts/qullamaggie-delisted.py --build-cache

Entries, filters, ranking gate, hold and exit are the baseline's, from turtlex.research. A stock
that stopped trading is sold at its last close, which flatters a collapse: SIVB ends at $106.04,
but the same shares later traded at $0.006 as SIVBQ. The stress test counts such trades as a total loss.
"""

import argparse
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

from turtlex.cli.common import add_logging_args
from turtlex.common.report import config_table
from turtlex.config.logging import setup_logging
from turtlex.config.settings import Settings
from turtlex.repository.query.daily_bars import DailyBarsQueryRepository
from turtlex.repository.query.ticker import TickerQueryRepository
from turtlex.research import cohorts
from turtlex.research import qullamaggie as qm
from turtlex.research import traded_universe as tu
from turtlex.research.portfolio_sim import SimMarket, SimParams, gate_signals, resolve_signals, run_sim

Period = tuple[date, date]

# The windows of qullamaggie-backtest-v4.py, so that run A repeats its numbers.
PERIODS: tuple[Period, ...] = (
    (tu.DATA_START, date(2015, 12, 31)),
    (date(2016, 1, 1), date(2020, 12, 31)),
    (date(2021, 1, 1), date(2025, 12, 31)),
)

FIXED_LIMITS = (10_000_000, 15_000_000, 20_000_000)  # the same limit in every period, for comparison

BASELINE = cohorts.STANDARD_ARMS[-1]  # s12
ARMS = tuple(reversed(cohorts.STANDARD_ARMS))  # the baseline first

INIT_EQUITY = 30_000.0
POS_FRACTION = 0.03
# A price that changes by this factor within a day is a real collapse or an error in the data. No rule
# can tell them apart, so the report lists them; the errors found so far are in tu.CORRECTIONS.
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
  time of the signal**: {tu.LIMITS_TEXT}, following inflation. They can be in
  any sector and have any market cap today. The size no longer looks ahead, but companies that were
  delisted since are still missing.
- **C, with delisted:** the stocks of B **plus those delisted since**, by the same traded value limits. Neither
  the size nor the survival of a company is known in advance, so this is the most realistic run.

B minus A shows the effect of choosing by size at the time instead of today (and of including all
sectors), C minus B the effect of the missing delisted stocks.

The rows below the line of a table are parts of a run, not further runs:

- **B, not in today's universe:** the trades of B in stocks that A leaves out.
- **C, delisted only:** the trades that C has and B doesn't.

These prices were checked by hand, found false and corrected in every run:

{"".join(f"- `{symbol}`: {text}{chr(10)}" for symbol, text in tu.CORRECTIONS.items())}
"""

RESULT_PATH = Path(__file__).parent.parent / "docs" / "research" / "result-qullamaggie-delisted.md"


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
    return {
        "today": pl.col("symbol").is_in(list(today)),
        "limits": tu.traded_enough(),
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
    columns = ["symbol", "date", "entry_date", "exit_date", "ret", "stopped", "jump", "arm", "size"]
    collected.trades.append(add_history_flags(trades, df).select(columns))
    simulated = signals.filter(pl.col("arm") == BASELINE.label, pl.col("size").is_in(["today", "limits"]))
    collected.signals.append(simulated.select(*SIGNAL_COLUMNS, "size"))
    collected.bars.append(
        df.filter(pl.col("symbol").is_in(simulated["symbol"].unique().implode())).select("symbol", "date", "adj_open", "adj_close")
    )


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


def comparison_tables(trades: pl.DataFrame, stocks: tu.TradedUniverse) -> list[str]:
    """One table per algorithm and period: the three runs, then what B and C add to today's universe.

    Args:
        trades: All trades
        stocks: The stocks the study read

    Returns:
        The table lines.
    """
    runs = run_filters(stocks.listed)
    in_today = pl.col("symbol").is_in(list(stocks.today))
    lines: list[str] = []
    for arm in ARMS:
        for period in PERIODS:
            t = trades.filter(pl.col("arm") == arm.label, pl.col("date").is_between(*period))
            groups = [(LABELS[run], cohorts.returns(t, condition)) for run, condition in runs.items()]
            missing = [
                ("B, not in today's universe", cohorts.returns(t, runs["B"] & ~in_today)),
                ("C, delisted only", cohorts.returns(t, runs["C"] & ~runs["B"])),
            ]
            lines += cohorts.render_table(f"{arm.label}, {period_label(period)}", groups, missing, LABEL_WIDTH, "Run")
    return lines


def market_table(trades: pl.DataFrame, listed: frozenset[str]) -> list[str]:
    """The baseline's mean trade against holding SPY over the same days.

    Args:
        trades: All trades, with `spy_ret`
        listed: Codes of the listed stocks

    Returns:
        The table lines.
    """
    header = f"{'Period':<25} {'Run':<{LABEL_WIDTH}} {'N':>5} {'Mean%':>7} {'SPY%':>7} {'Diff':>7} {'Beat SPY%':>10}"
    lines = [f"### Against SPY over the same days, with dividends: {BASELINE.label}", "", header, "─" * len(header)]
    for period in PERIODS:
        t = trades.filter(pl.col("arm") == BASELINE.label, pl.col("date").is_between(*period))
        for run, condition in run_filters(listed).items():
            chosen = t.filter(condition)
            ret, spy = chosen["ret"].to_numpy() * 100, chosen["spy_ret"].to_numpy() * 100
            lines.append(
                f"{period_label(period):<25} {LABELS[run]:<{LABEL_WIDTH}} {chosen.height:>5} {ret.mean():>+7.2f} {spy.mean():>+7.2f} "
                f"{(ret - spy).mean():>+7.2f} {(ret > spy).mean() * 100:>10.1f}"
            )
    return [*lines, ""]


def limit_tables(trades: pl.DataFrame, listed: frozenset[str]) -> list[str]:
    """The baseline at every fixed traded value limit, with and without delisted stocks.

    Args:
        trades: All trades
        listed: Codes of the listed stocks

    Returns:
        The table lines.
    """
    lines: list[str] = []
    for period in PERIODS:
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


def stress_tables(trades: pl.DataFrame) -> list[str]:
    """Run C with the trades of stopped stocks valued lower than their last close, and without the listed price changes.

    Args:
        trades: The baseline's trades of run C

    Returns:
        The table lines.
    """
    lines: list[str] = []
    for period in PERIODS:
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


def portfolio_table(days: list[date], collected: Collected, listed: frozenset[str]) -> list[str]:
    """The baseline as a portfolio, each period on its own.

    Args:
        days: Trading days covering every period
        collected: The signals and bars; `bars` is emptied to free its memory
        listed: Codes of the listed stocks

    Returns:
        The table lines.
    """
    signals, bars = pl.concat(collected.signals), pl.concat(collected.bars)
    collected.bars.clear()
    header = f"{'Period':<25} {'Run':<{LABEL_WIDTH}} {'Final$':>9} {'CAGR%':>7} {'MaxDD%':>7} {'Sortino':>8} {'taken':>6} {'skip':>6}"
    lines = [f"### Portfolio: {BASELINE.label}, {POS_FRACTION:.0%} per trade from ${INIT_EQUITY:,.0f}", "", header, "─" * len(header)]
    for period in PERIODS:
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


def config_rows(stocks: tu.TradedUniverse) -> list[tuple[str, str]]:
    """The result document's configuration table rows.

    Args:
        stocks: The stocks the study read
    """
    limits = ", ".join(f"${v / 1e6:.0f}M" for v in FIXED_LIMITS)
    return cohorts.config_rows(
        {
            "Period": f"{PERIODS[0][0]} – {PERIODS[-1][1]}, bars to {tu.DATA_END}",
            "Universe": f"A: market_cap >= 1.5B, excl. Comm/RE ({len(stocks.today):,} stocks, "
            f"{len(stocks.today - stocks.listed)} of them delisted since); B and C: **traded value, no sector filter**",
            "Traded value": f"{tu.TRADED_VALUE_DAYS}-day median of adj_close x volume before the signal date "
            f"at least **{tu.LIMITS_TEXT}**; also fixed at {limits}",
            "Stocks with bars": f"{len(stocks.listed):,} listed, **{len(stocks.names) - len(stocks.listed):,} delisted**",
        }
    )


def parse_args() -> argparse.Namespace:
    """Parse the output path and whether to build the cache."""
    parser = argparse.ArgumentParser(description="The Qullamaggie baseline with and without delisted stocks")
    parser.add_argument("--build-cache", action="store_true", help="store the bars from the database locally, then exit")
    parser.add_argument("--output", type=Path, default=RESULT_PATH, help="markdown result path")
    add_logging_args(parser)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    setup_logging(args.verbose)
    if args.build_cache:
        engine = Settings.from_toml().engine
        tu.build_cache(DailyBarsQueryRepository(engine), TickerQueryRepository(engine))
        return

    stocks = tu.load_cache()
    config = config_table(config_rows(stocks))
    print(config, flush=True)
    bull_dates, days = stocks.bull_dates, stocks.days
    collected = Collected()
    for part in stocks.parts():
        run_part(collected, qm.add_indicators(part), bull_dates, days, stocks.today)
    trades = tu.add_market_return(pl.concat(collected.trades), stocks.market)
    baseline = trades.filter(run_filters(stocks.listed)["C"], pl.col("arm") == BASELINE.label)
    lines = [
        *comparison_tables(trades, stocks),
        *market_table(trades, stocks.listed),
        *limit_tables(trades, stocks.listed),
        *stress_tables(baseline),
        *portfolio_table(days, collected, stocks.listed),
        *trade_list(
            "Collapses: s12 trades of run C that stopped below half their entry price",
            baseline.filter(pl.col("stopped") & (pl.col("ret") < -0.5)),
            stocks.names,
        ),
        *trade_list(
            f"Price changed {JUMP:.0f}-fold in a day, during the hold or the year before: s12 trades of run C",
            baseline.filter("jump"),
            stocks.names,
        ),
    ]
    print("\n".join(lines))
    cohorts.write_result(args.output, "Qullamaggie Baseline With Delisted Stocks", config, lines, results_intro=DEFINITIONS)


if __name__ == "__main__":
    main()
