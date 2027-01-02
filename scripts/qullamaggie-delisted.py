#!/usr/bin/env python3
"""
Survivorship check: the baseline bk50d_s20_v3.5 and the former baseline bk50d_s12_v2.0, with and without delisted stocks.
Spec: docs/specs/point-in-time-fundamentals.md, step A4.

The first studies read today's large stocks, so they missed nearly every company that shrank, failed
or was taken over since. This one compares up to three runs of each version on the same data:

  A  v2.0 only: today's universe, as in those studies: current market cap >= 1.5B, without the excluded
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

The company checks of the baseline read the reports of download-sec-reports. Until 2027-01-01 this compared the v2.0
versions at 20, 16 and 12%; that result is in the git history, at commit c047477.

Entries, filters, hold and exit are each version's own, from turtlex.research. A stock
that stopped trading is sold at its last close, which flatters a collapse: SIVB ends at $106.04,
but the same shares later traded at $0.006 as SIVBQ. The stress test counts such trades as a total loss.
"""

import argparse
import random
from dataclasses import dataclass, field, replace
from datetime import date
from itertools import product
from pathlib import Path

import numpy as np
import polars as pl

from turtlex.cli.common import add_logging_args, load_company_reports
from turtlex.common.report import config_table
from turtlex.config.logging import setup_logging
from turtlex.config.settings import Settings
from turtlex.repository.query.daily_bars import DailyBarsQueryRepository
from turtlex.repository.query.ticker import TickerQueryRepository
from turtlex.research import baseline, cohorts, comparison
from turtlex.research import price_corrections as fixes
from turtlex.research import qullamaggie as qm
from turtlex.research import traded_universe as tu
from turtlex.research.portfolio_sim import SimMarket, SimParams, equity_curve_metrics, gate_signals, resolve_signals, run_sim

FIXED_LIMITS = (10_000_000, 15_000_000, 20_000_000, 30_000_000)  # the same limit in every period, for comparison

V2 = comparison.V2
VERSIONS = (baseline.LABEL, V2.label)

INIT_EQUITY = 30_000.0
POS_FRACTION = 0.03
# One run depends much on its start and on which signals of a day it buys before the cash runs out
START_MONTHS = 12
RANDOM_ORDERS = 5
# A price that changes by this factor within a day is a real collapse or an error in the data. No rule
# can tell them apart, so the report lists them; the errors found so far are in
# turtlex.research.price_corrections.
JUMP = 5.0
JUMP_LOOKBACK_DAYS = 365

LABELS = {"A": "A today's universe", "B": "B listed", "C": "C with delisted"}
LABEL_WIDTH = 30
SIGNAL_COLUMNS = ["symbol", "date", "raw_close", "adr_pct", "pct_vs_sma50"]
DEFINITIONS = f"""Two versions are compared: **`{baseline.LABEL}`**, the baseline, and **`{V2.label}`**, the baseline until 2026-12-29.

{comparison.version_rules("run A: at least $1.5B today, without Communication Services and Real Estate; runs B and C: no limit")}
A company with an unknown figure gives no {baseline.VERSION} signal. That is more common among delisted stocks, and both checks,
the traded value limits, the 20-day high and the limit on the 12-month return were chosen, and the price limit dropped, after
seeing the results from 2016 on, so the lead of {baseline.VERSION} is no proof.

The runs of a version differ only in which stocks they may buy; its other rules are the same. {baseline.VERSION} has no run A, because
it has no market cap or sector filter.

- **A, today's universe (v2.0 only):** stocks whose market cap is at least $1.5B **today**, outside Communication
  Services and Real Estate. The first studies used it. It looks ahead: a 2012 signal counts
  only if the company is large now, so most companies that shrank or failed since are missing. Delisted
  stocks are in it only if the database still has a market cap for them.
- **B, listed:** stocks that are **still listed today** and reached a minimum traded value a day **at the
  time of the signal**: {comparison.TRADED_VALUE_TEXT}, following inflation. They can be in
  any sector and have any market cap today. The size no longer looks ahead, but companies that were
  delisted since are still missing.
- **C, with delisted:** the stocks of B **plus those delisted since**, by the same traded value limits. Neither
  the size nor the survival of a company is known in advance, so this is the most realistic run.
  Run C of {baseline.VERSION} is the baseline itself.

B minus A shows the effect of choosing by size at the time instead of today (and of including all
sectors), C minus B the effect of the missing delisted stocks.

The rows below the line of a table are parts of a run, not further runs:

- **B, not in today's universe (v2.0 only):** the trades of B in stocks that A leaves out.
- **C, delisted only:** the trades that C has and B doesn't.

These prices were checked by hand, found false and corrected in every run:

- **Foreign companies under the ticker of a former US one, dropped:** {", ".join(f"`{s}`" for s in sorted(fixes.dropped()))}
{"".join(f"- `{symbol}`: {text}{chr(10)}" for symbol, text in fixes.CORRECTIONS.items())}
A check of all stocks on 2026-12-28 found false prices or volumes in {fixes.CHECKED["symbol"].n_unique()} more. They are listed
in `turtlex/research/price_corrections.csv` and corrected too.

"""

RESULT_PATH = Path(__file__).parent.parent / "docs" / "research" / f"result-qullamaggie-delisted-{baseline.VERSION}.md"


@dataclass
class Collected:
    """What is kept of each part.

    Attributes:
        trades: Completed trades, with `version` and `size`, the size filter they passed (see `size_filters`)
        signals: The signals for the portfolio simulation, with `version` and `size`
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


def size_filters(version: str, today: frozenset[str]) -> dict[str, pl.Expr]:
    """The size filters by name: today's universe, the traded value limits and the fixed ones.

    Args:
        version: A label from VERSIONS
        today: Codes of today's universe

    Returns:
        Filter name -> condition over a frame with `symbol`, `date` and `traded_value`.
    """
    return {
        "today": pl.col("symbol").is_in(list(today)),
        "limits": baseline.traded_enough() if version == baseline.LABEL else tu.traded_enough(),
        **{str(value): pl.col("traded_value") >= value for value in FIXED_LIMITS},
    }


def get_signals(
    version: str, df: pl.DataFrame, bull_dates: set[date], start: date, size_filter: pl.Expr, company_checks: baseline.Checks
) -> pl.DataFrame:
    """Raise one version's signals on the stocks a size filter lets through.

    Args:
        version: A label from VERSIONS
        df: Indicator frame from `qm.add_indicators`, with `traded_value`
        bull_dates: Dates passing the SPY regime gate
        start: First signal date
        size_filter: Condition from `size_filters`
        company_checks: Returns the checks of a ticker as known on a date, None when unknown

    Returns:
        The signals up to the end of the last period, with SIGNAL_COLUMNS.
    """
    in_window = pl.col("date") <= tu.PERIODS[-1][1]
    if version == baseline.LABEL:
        found = baseline.get_signals(df, bull_dates, start, company_checks, size=size_filter).filter(in_window)
    else:
        found = cohorts.ranked_signals(df, bull_dates, V2.sma_thresh, start, extra=[in_window, size_filter])
    return found.select(SIGNAL_COLUMNS)


def run_part(
    collected: Collected, df: pl.DataFrame, bull_dates: set[date], days: list[date], today: frozenset[str], company_checks: baseline.Checks
) -> None:
    """Raise one part's signals for both versions and every size filter, and keep their trades.

    Args:
        collected: Gets the part's trades, signals and bars
        df: Indicator frame of the part, with `traded_value`
        bull_dates: Dates passing the SPY regime gate
        days: Trading days from the first signal date to the end of the data
        today: Codes of today's universe
        company_checks: Returns the checks of a ticker as known on a date, None when unknown
    """
    signals = pl.concat(
        get_signals(version, df, bull_dates, days[0], size_filter, company_checks).with_columns(
            pl.lit(version).alias("version"), pl.lit(size).alias("size")
        )
        for version in VERSIONS
        for size, size_filter in size_filters(version, today).items()
        if size != "today" or version != baseline.LABEL  # the baseline has no market cap or sector filter
    )
    trades = cohorts.forward_returns(qm.resolve_entries(signals, df), df, days[-1])
    columns = ["symbol", "date", "entry_date", "exit_date", "ret", "stopped", "jump", "version", "size"]
    collected.trades.append(add_history_flags(trades, df).select(columns))
    simulated = signals.filter(pl.col("size").is_in(["today", "limits"]))
    collected.signals.append(simulated)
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


def version_runs(listed: frozenset[str]) -> list[tuple[str, str, pl.Expr]]:
    """The runs of each version. The baseline has no run A, because it has no market cap or sector filter.

    Args:
        listed: Codes of the listed stocks

    Returns:
        (version, run name, condition over a frame with `version`, `symbol` and `size`) per run.
    """
    return [
        (version, run, condition & (pl.col("version") == version))
        for version, (run, condition) in product(VERSIONS, run_filters(listed).items())
        if run != "A" or version != baseline.LABEL
    ]


def stressed(trades: pl.DataFrame, total_loss: pl.Expr) -> np.ndarray:
    """The returns, with some of the trades counted as a total loss.

    Args:
        trades: Trade frame
        total_loss: Condition selecting the trades that lose everything

    Returns:
        One return per trade, as a fraction.
    """
    return cohorts.returns(trades.with_columns(pl.when(total_loss).then(-1.0).otherwise("ret").alias("ret")))


def comparison_tables(trades: pl.DataFrame, stocks: tu.TradedUniverse) -> list[str]:
    """One table per period and version: its runs, then what B adds to today's universe (v2.0 only) and C to B.

    Args:
        trades: All trades
        stocks: The stocks the study read

    Returns:
        The table lines.
    """
    runs = run_filters(stocks.listed)
    in_today = pl.col("symbol").is_in(list(stocks.today))
    lines: list[str] = []
    for period in tu.PERIODS:
        for version in VERSIONS:
            t = trades.filter(pl.col("version") == version, pl.col("date").is_between(*period))
            groups = [(LABELS[run], cohorts.returns(t, condition)) for v, run, condition in version_runs(stocks.listed) if v == version]
            missing = [("C, delisted only", cohorts.returns(t, runs["C"] & ~runs["B"]))]
            if version != baseline.LABEL:
                missing.insert(0, ("B, not in today's universe", cohorts.returns(t, runs["B"] & ~in_today)))
            lines += cohorts.render_table(f"{version}, {tu.period_label(period)}", groups, missing, LABEL_WIDTH, "Run")
    return lines


def market_table(trades: pl.DataFrame, listed: frozenset[str]) -> list[str]:
    """The mean trade of both versions against holding SPY over the same days.

    Args:
        trades: All trades, with `spy_ret`
        listed: Codes of the listed stocks

    Returns:
        The table lines.
    """
    header = f"{'Period':<25} {'Version':<15} {'Run':<20} {'N':>5} {'Mean%':>7} {'SPY%':>7} {'Diff':>7} {'Beat SPY%':>10}"
    lines = ["### Against SPY over the same days, with dividends", "", header, "─" * len(header)]
    for period in tu.PERIODS:
        t = trades.filter(pl.col("date").is_between(*period))
        for version, run, condition in version_runs(listed):
            chosen = t.filter(condition)
            ret, spy = chosen["ret"].to_numpy() * 100, chosen["spy_ret"].to_numpy() * 100
            lines.append(
                f"{tu.period_label(period):<25} {version:<15} {LABELS[run]:<20} {chosen.height:>5} {ret.mean():>+7.2f} {spy.mean():>+7.2f} "
                f"{(ret - spy).mean():>+7.2f} {(ret > spy).mean() * 100:>10.1f}"
            )
    return [*lines, ""]


def limit_tables(trades: pl.DataFrame, listed: frozenset[str]) -> list[str]:
    """Both versions at every fixed traded value limit, with and without delisted stocks.

    Args:
        trades: All trades
        listed: Codes of the listed stocks

    Returns:
        The table lines.
    """
    lines: list[str] = []
    for period, version in product(tu.PERIODS, VERSIONS):
        t = trades.filter(pl.col("version") == version, pl.col("date").is_between(*period))
        groups = [
            (f"{LABELS[run]}, >= ${value / 1e6:.0f}M", cohorts.returns(t, run_filters(listed, str(value))[run]))
            for value in FIXED_LIMITS
            for run in ("B", "C")
        ]
        lines += cohorts.render_table(f"Fixed traded value limits: {version}, {tu.period_label(period)}", groups, [], LABEL_WIDTH, "Run")
    return lines


def stress_tables(trades: pl.DataFrame) -> list[str]:
    """Run C with the trades of stopped stocks valued lower than their last close, and without the listed price changes.

    Args:
        trades: All trades of run C

    Returns:
        The table lines.
    """
    lines: list[str] = []
    for period, version in product(tu.PERIODS, VERSIONS):
        t = trades.filter(pl.col("version") == version, pl.col("date").is_between(*period))
        stopped = t.filter("stopped")
        groups = [
            ("C, last close", cohorts.returns(t)),
            ("C, collapses worth 0", stressed(t, pl.col("stopped") & (pl.col("ret") < -0.5))),
            ("C, all stopped losers worth 0", stressed(t, pl.col("stopped") & (pl.col("ret") < 0))),
            (f"C, without {JUMP:.0f}-fold changes", cohorts.returns(t, ~pl.col("jump"))),
        ]
        footer = [("stopped stocks only", cohorts.returns(stopped))]
        lines += cohorts.render_table(f"Stress test: {version}, {tu.period_label(period)}", groups, footer, LABEL_WIDTH, "Run")
    return lines


def month_starts(days: list[date]) -> list[int]:
    """Position of the first trading day of each of the first START_MONTHS months.

    Args:
        days: Trading days of a period, ascending
    """
    firsts = [i for i, day in enumerate(days) if i == 0 or day.month != days[i - 1].month]
    return firsts[:START_MONTHS]


def spread_runs(market: SimMarket, by_day: dict[int, list[dict]]) -> list[dict]:
    """Repeat a portfolio run from several start months, with the signals of each day bought in random order.

    Args:
        market: The period's prices and calendar
        by_day: Signals keyed by the day they are funded on, from `gate_signals`

    Returns:
        RANDOM_ORDERS results of `run_sim` for each start from `month_starts`.
    """
    results = []
    for first in month_starts(market.cal):
        later = replace(market, cal=market.cal[first:], cal_int=market.cal_int[first:], cal_set=frozenset(market.cal_int[first:]))
        for seed in range(RANDOM_ORDERS):
            rng = random.Random(seed)
            shuffled = {day: rng.sample(signals, len(signals)) for day, signals in by_day.items()}
            results.append(run_sim(later, shuffled, SimParams(POS_FRACTION, INIT_EQUITY, rank_funding=False)))
    return results


def spread_text(results: list[dict]) -> str:
    """The right part of a portfolio row: median and range of the yearly return, and the median deepest fall.

    Args:
        results: Results with `cagr` and `max_dd`, one per run
    """
    cagr = np.array([r["cagr"] for r in results]) * 100
    low, high = np.quantile(cagr, [0.05, 0.95])
    fall = np.median([r["max_dd"] for r in results]) * 100
    return f" │ {np.median(cagr):>+7.2f} {f'{low:+.1f} to {high:+.1f}':>16} {fall:>7.2f}"


def portfolio_table(stocks: tu.TradedUniverse, collected: Collected) -> list[str]:
    """Both versions as a portfolio, each period on its own, next to SPY.

    Args:
        stocks: The stocks the study read
        collected: The signals and bars; `bars` is emptied to free its memory

    Returns:
        The table lines.
    """
    signals, bars = pl.concat(collected.signals), pl.concat(collected.bars)
    collected.bars.clear()
    header = (
        f"{'Period':<25} {'Version':<15} {'Run':<20} {'Final$':>9} {'CAGR%':>7} {'MaxDD%':>7} {'Sortino':>8} {'taken':>6} {'skip':>6}"
        f" │ {'CAGR%':>7} {'5 to 95%':>16} {'MaxDD%':>7}"
    )
    lines = [
        f"### Portfolio: {POS_FRACTION:.0%} per trade from ${INIT_EQUITY:,.0f}",
        "",
        "Left: one run from the first day of the period that buys the best-ranked signals of a day first.",
        f"Right: median of {START_MONTHS * RANDOM_ORDERS} runs, {RANDOM_ORDERS} in random buying order "
        f"from each of the first {START_MONTHS} months.",
        "",
        header,
        "─" * len(header),
    ]
    for period in tu.PERIODS:
        spy = stocks.market.filter(pl.col("date").is_between(*period))
        label = tu.period_label(period)
        market = SimMarket.from_bars(bars.filter(pl.col("date").is_between(*period)), spy["date"].to_list())
        for version, run, condition in version_runs(stocks.listed):
            chosen = signals.filter(condition, pl.col("date").is_between(*period)).sort("date", "symbol")
            by_day, _, _ = gate_signals(resolve_signals(market, chosen), 0)  # the ranking gate of v2.0 is already applied
            r = run_sim(market, by_day, SimParams(POS_FRACTION, INIT_EQUITY))
            lines.append(
                f"{label:<25} {version:<15} {LABELS[run]:<20} {r['final']:>9,.0f} {r['cagr'] * 100:>+7.2f} "
                f"{r['max_dd'] * 100:>7.2f} {r['sortino']:>8.3f} {r['taken']:>6} {r['skipped']:>6}"
                f"{spread_text(spread_runs(market, by_day))}"
            )
        opens, closes = spy["adj_open"].to_numpy(), spy["adj_close"].to_numpy()
        starts = [equity_curve_metrics(INIT_EQUITY * closes[first:] / opens[first]) for first in month_starts(market.cal)]
        held = starts[0]
        lines.append(
            f"{label:<25} {'SPY':<36} {held['final']:>9,.0f} {held['cagr'] * 100:>+7.2f} "
            f"{held['max_dd'] * 100:>7.2f} {held['sortino']:>8.3f} {'':>6} {'':>6}{spread_text(starts)}"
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
    versions = ", ".join(VERSIONS)
    return cohorts.config_rows(
        {
            "Period": f"{tu.PERIODS[0][0]} – {tu.PERIODS[-1][1]}, bars to {tu.DATA_END}",
            "Cohorts": f"{versions} ({qm.HOLD_CAL}d)",
            "Fixed filters": "RSI<70, ADR>=3.0%, ADR_change<90%, vol_surge<2.0x (no tight_range); " + comparison.ROC_LIMIT,
            "Ranking gate": f"v2.0 only: QullamaggieRanking >= {qm.MIN_RANKING}",
            "Company checks": f"{baseline.VERSION} only: cash flow of 12 months > 0, shares up < 5% over a year, unknown fails",
            "Price range": comparison.PRICE_LIMIT,
            "Min avg vol (20d)": comparison.SHARE_LIMIT,
            "Universe": f"A (v2.0 only): market_cap >= 1.5B, excl. Comm/RE ({len(stocks.today):,} stocks, "
            f"{len(stocks.today - stocks.listed)} of them delisted since); B and C: **traded value, no sector filter**",
            "Traded value": f"{tu.TRADED_VALUE_DAYS}-day median of adj_close x volume before the signal date "
            f"at least **{comparison.TRADED_VALUE_TEXT}**; also fixed at {limits}",
            "Stocks with bars": f"{len(stocks.listed):,} listed, **{len(stocks.names) - len(stocks.listed):,} delisted**",
        }
    )


def parse_args() -> argparse.Namespace:
    """Parse the output path and whether to build the cache."""
    parser = argparse.ArgumentParser(description="Two versions of the Qullamaggie rules with and without delisted stocks")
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

    company_checks = load_company_reports(Settings.from_toml(), tu.PERIODS[-1][1]).checks
    stocks = tu.load_cache()
    config = config_table(config_rows(stocks))
    print(config, flush=True)
    bull_dates, days = stocks.bull_dates, stocks.days
    collected = Collected()
    for part in stocks.parts():
        run_part(collected, qm.add_indicators(part), bull_dates, days, stocks.today, company_checks)
    trades = tu.add_market_return(pl.concat(collected.trades), stocks.market)
    with_delisted = trades.filter(run_filters(stocks.listed)["C"])
    lines = [
        *market_table(trades, stocks.listed),
        *portfolio_table(stocks, collected),
        *comparison_tables(trades, stocks),
        *limit_tables(trades, stocks.listed),
        *stress_tables(with_delisted),
    ]
    for version in VERSIONS:
        own = with_delisted.filter(pl.col("version") == version)
        collapsed = own.filter(pl.col("stopped") & (pl.col("ret") < -0.5))
        lines += trade_list(f"Collapses: {version} trades of run C that stopped below half their entry price", collapsed, stocks.names)
        lines += trade_list(
            f"Price changed {JUMP:.0f}-fold in a day, during the hold or the year before: {version} trades of run C",
            own.filter("jump"),
            stocks.names,
        )
    print("\n".join(lines))
    title = f"{baseline.LABEL} and {V2.label} With Delisted Stocks"
    cohorts.write_result(args.output, title, config, lines, results_intro=DEFINITIONS)


if __name__ == "__main__":
    main()
