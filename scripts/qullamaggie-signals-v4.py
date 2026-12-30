#!/usr/bin/env python3
"""
Current-period signal report for bk50d_s20_v2.0.

Every signal is listed: the baseline has had no ranking limit since 2026-12-29. The ranking is still
shown, and all cohort tables cover the same signals. Their low ranking buckets stay empty, since a
signal at least 20% above its 50-day average scores at least 34.
Sector is turtle.company.sector; the signal universe excludes Communication Services and Real
Estate, so neither ever appears there — the current-investments table reads the same column but
over whatever is actually held, so both sectors can show up in it.

Two columns are informational only, not filtered on: TR% (tight_range) and VOL_DRY
(`mean(volume[-11:-1]) / mean(volume[-51:-1])`, both shift-1). VOL_DRY was the `vol_dry_up < 0.90`
filter until it was retired on 2026-08-01 — see docs/research/archive-v4/result-qullamaggie-cohorts-vol-dry-up.md
— so values at or above 0.90 now appear where they previously could not.
Cash 12m, Shares 1y and Checks come from the newest SEC report filed before the signal, stored by
download-sec-reports: operating cash flow of 12 months (passes above 0) and the growth of the share count
(passes up to 5%). They filter nothing; their own cohort table collects the evidence for or against them.
Display window: 2026-06-01 - today.
Candidate window starts earlier so the 30-day cooldown state is correct at the start of the
display window.

Bars, indicators, the SPY regime, the filter chain, the cooldown and the ranking come from
turtlex.research.qullamaggie (parity-tested against QullamaggieStrategy); TR% and VOL_DRY are
added on top, since only this report shows them.

Entry $/Curr Price/Change % use the raw (unadjusted) close, the real tradeable price, matching
the qm.MIN_PRICE/MAX_PRICE convention; indicators run on adjusted prices, and so does the holdings'
Day change %, so a split or dividend on the latest bar is not read as a move.

Ranking is the 0-100 QullamaggieRanking score (turtlex/strategy/ranking/qullamaggie.py) on the
entry date's indicators. Three cohort tables are reported: Change % by %abv SMA50 bucket, by
Ranking bucket and by company checks passed -- all mark-to-latest-price, not annualized (see cohort_stats()).

Current investments come from turtle.lightyear_transaction (real Buy/Sell executions imported
by lightyear-import), netted per ticker and marked to the latest raw close. Their Signal date /
Ranking are the newest signal at HOLDING_SMA_T in the SIGNAL_LOOKBACK_CAL calendar days strictly before the
buy. That is the 12% of the baseline until 2026-12-29, so that positions bought off its signals still
find theirs; a "--" means that no signal precedes the buy inside the window. A held symbol the
universe no longer contains (its current market cap has fallen below qm.MIN_MARKET_CAP since the buy)
is loaded separately and run through the same chain, and listed under the table.

The whole report — signal table, exclusions, the cohort tables, current investments and the
benchmark comparison — is printed to stdout; no result doc is written.

References: docs/research/qullamaggie-backtest-v4.md, docs/research/archive-v4/result-qullamaggie-backtest-v4.md,
turtlex/strategy/ranking/qullamaggie.py
"""

import time
from bisect import bisect_left
from collections.abc import Mapping
from datetime import date, timedelta
from typing import NamedTuple

import numpy as np
import polars as pl

from turtlex.backtest.metrics import compute_trade_metrics
from turtlex.common.report import CHECKS_HEADER, format_checks, run_timestamp
from turtlex.config.logging import setup_logging
from turtlex.config.settings import Settings
from turtlex.model import CompanyChecks
from turtlex.repository.query.daily_bars import DailyBarsQueryRepository
from turtlex.repository.query.lightyear import LightyearQueryRepository
from turtlex.repository.query.ticker import TickerQueryRepository
from turtlex.research import qullamaggie as qm
from turtlex.service.company_report_service import CompanyReportService

DISPLAY_START = date(2026, 6, 1)
DISPLAY_END = date.today()
CANDIDATE_START = date(2025, 1, 1)  # bars load from qm.WARMUP_DAYS before this

SUSPICIOUS_DAY_MOVE = 0.50  # exclude signals with a >50% single-day raw-close move between entry and latest date

BASE_LABEL = "bk50d_s20_v2.0"
BASE_SMA_T = 0.20
HOLDING_SMA_T = 0.12  # holdings table: also finds the signals of the baseline until 2026-12-29
SIGNAL_LOOKBACK_CAL = 50  # holdings table: how far back before a buy its matching signal may sit

COHORTS = [
    (20.0, 25.0, "[20-25)"),
    (25.0, 30.0, "[25-30)"),
    (30.0, 40.0, "[30-40)"),
    (40.0, float("inf"), "[>=40)"),
]

RANKING_COHORTS = [
    (0.0, 10.0, "[0-10)"),
    (10.0, 20.0, "[10-20)"),
    (20.0, 30.0, "[20-30)"),
    (30.0, 40.0, "[30-40)"),
    (40.0, 50.0, "[40-50)"),
    (50.0, 60.0, "[50-60)"),
    (60.0, 70.0, "[60-70)"),
    (70.0, 80.0, "[70-80)"),
    (80.0, 90.0, "[80-90)"),
    (90.0, float("inf"), "[>=90)"),
]

CHECK_COHORTS = [(2.0, 3.0, "2/2"), (1.0, 2.0, "1/2"), (0.0, 1.0, "0/2"), (-1.0, 0.0, "unknown")]


def cohort_label(value: float, cohorts: list[tuple[float, float, str]]) -> str:
    for lo, hi, label in cohorts:
        if lo <= value < hi:
            return label
    return cohorts[-1][2]


def cohort_stats(returns: list[float], mdds: list[float]) -> dict | None:
    """Med%/Mean%/Win%/PF/Sortino/MaxDD% for one cohort's Change % values.

    Sortino here is **not annualized** -- passing holding_days=0 skips the
    sqrt(365/hold) factor, because these positions have no fixed holding period
    (each is still open, marked at whatever elapsed time has passed since entry).
    """
    m = compute_trade_metrics(returns, 0, trade_drawdowns_pct=[d * 100 for d in mdds])
    if m is None:
        return None
    return {
        "n": m.n,
        "med": m.median_pct,
        "mean": m.mean_pct,
        "win": m.win_pct,
        "pf": m.profit_factor,
        "sortino": m.sortino,
        "mdd": m.mean_trade_mdd_pct if m.mean_trade_mdd_pct is not None else float("nan"),
    }


def format_cohort_row(label: str, stats: dict | None) -> str:
    if stats is None:
        return f"{label:<10} {0:>4} {'--':>8} {'--':>8} {'--':>7} {'--':>6} {'--':>8} {'--':>7}"
    pf_str = f"{stats['pf']:>6.2f}" if np.isfinite(stats["pf"]) else f"{'inf':>6}"
    sortino_str = f"{stats['sortino']:>8.2f}" if not np.isnan(stats["sortino"]) else f"{'n/a':>8}"
    return (
        f"{label:<10} {stats['n']:>4} {stats['med']:>+7.1f}% {stats['mean']:>+7.1f}% "
        f"{stats['win']:>6.1f}% {pf_str} {sortino_str} {stats['mdd']:>6.1f}%"
    )


def build_cohort_table(
    cohorts: list[tuple[float, float, str]], returns_by_label: dict[str, list[float]], mdds_by_label: dict[str, list[float]]
) -> tuple[str, list[float]]:
    hdr = f"{'Cohort':<10} {'N':>4} {'Med%':>8} {'Mean%':>8} {'Win%':>7} {'PF':>6} {'Sortino':>8} {'MaxDD%':>7}"
    lines = [hdr, "-" * len(hdr)]
    means: list[float] = []
    for _, _, label in cohorts:
        stats = cohort_stats(returns_by_label[label], mdds_by_label[label])
        lines.append(format_cohort_row(label, stats))
        if stats:
            means.append(stats["mean"])
    return "\n".join(lines), means


def load_holdings(lightyear: LightyearQueryRepository) -> list[dict]:
    """Open Lightyear positions (see `LightyearQueryRepository.get_open_positions`), each with
    the calendar days it has been held.

    Args:
        lightyear: Repository for the Lightyear portfolio reads

    Returns:
        list[dict]: The open positions, each extended with `days`; None when the symbol has
            no usable bar to date it against.
    """
    return [
        {
            **p,
            # Calendar days held. The prompt writes this as `Entry date - Last date`, which is
            # negative; a holding period reads as a positive count, so the operands are swapped.
            "days": (p["last_date"] - p["entry_date"]).days if p["last_date"] is not None else None,
        }
        for p in lightyear.get_open_positions()
    ]


def holding_signal(signals: pl.DataFrame, symbol: str, entry_date: date) -> tuple[date, int] | None:
    """The signal a held position was most plausibly bought off, with its ranking.

    Only signals strictly before `entry_date` and no more than SIGNAL_LOOKBACK_CAL calendar
    days earlier count, so a stale trigger from months back cannot attach itself to an unrelated
    buy. The window is wider than the 30-day cooldown on purpose — a buy placed weeks after the
    breakout still finds its trigger — which also means two signals can fall inside it rather
    than the at most one a cooldown-width window allows. The newest wins, whatever its ranking.

    Args:
        signals: Ranked signals at HOLDING_SMA_T over the whole candidate window (symbol, date, ranking)
        symbol: Ticker code in "TICKER.US" format
        entry_date: First buy date for the position

    Returns:
        tuple[date, int] | None: (signal date, 0-100 score), or None when no signal precedes the
            buy within the lookback window. A symbol outside the universe `qm.load_bars` selects
            returns None unless `signals` covers it, as the ones `report_holdings` passes do
    """
    window = (
        signals.filter(
            (pl.col("symbol") == symbol)
            & (pl.col("date") < entry_date)
            & (pl.col("date") >= entry_date - timedelta(days=SIGNAL_LOOKBACK_CAL))
        )
        .sort("date", descending=True)
        .head(1)
    )
    if window.is_empty():
        return None
    row = window.row(0, named=True)
    return row["date"], row["ranking"]


def format_holding_row(r: dict) -> str:
    """Render one line of the holdings table.

    Args:
        r: One open position, as described in `format_holdings_table`

    Returns:
        str: The fixed-width table line, with "--" for every value that is missing
    """
    signal_date = f"{str(r['signal_date']):<12}" if r["signal_date"] is not None else f"{'--':<12}"
    days = f"{r['days']:>5}" if r["days"] is not None else f"{'--':>5}"
    ranking = f"{r['ranking']:>7}" if r.get("ranking") is not None else f"{'--':>7}"
    sector = f"{r['sector'] or '--':<23}"
    head = (
        f"{r['symbol']:<7}│ {sector}│ {signal_date}│ {str(r['entry_date']):<11}│ {days} │ {ranking} │ "
        f"{r['avg_price']:>10.2f} │ {r['shares']:>10.4f} │ "
    )
    if r["curr_price"] is None:
        return head + f"{'--':>10} │ {'--':>12} │ {'--':>9} │ {'--':>12}"
    curr = float(r["curr_price"])
    day_chg = f"{(float(r['day_ratio']) - 1.0) * 100.0:>+11.1f}%" if r["day_ratio"] is not None else f"{'--':>12}"
    chg = (curr / r["avg_price"] - 1.0) * 100.0
    pl = (curr - r["avg_price"]) * r["shares"]
    return head + f"{curr:>10.2f} │ {day_chg} │ {chg:>+8.1f}% │ {pl:>+12.2f}"


def format_holdings_table(rows: list[dict]) -> str:
    """Render open positions as a fixed-width table with a portfolio total line.

    Args:
        rows: Output of `load_holdings`, each row extended with `sector`, `signal_date` and
            `ranking`

    Returns:
        str: The rendered table, or a single line when no position is open
    """
    if not rows:
        return "No open positions in turtle.lightyear_transaction."
    hdr = (
        f"{'Symbol':<7}│ {'Sector':<23}│ {'Signal date':<12}│ {'Entry date':<11}│ {'Days':>5} │ {'Ranking':>7} │ "
        f"{'Avg Price':>10} │ {'Shares':>10} │ {'Curr Price':>10} │ {'Day change %':>12} │ {'Change %':>9} │ {'PL':>12}"
    )
    lines = [hdr, "─" * len(hdr)]
    total_cost = total_value = 0.0
    # Day change % for the TOTAL row: today's value over yesterday's, positions with a day ratio only
    day_value = day_prev_value = 0.0
    for r in rows:
        total_cost += r["avg_price"] * r["shares"]
        lines.append(format_holding_row(r))
        if r["curr_price"] is None:
            continue
        value = float(r["curr_price"]) * r["shares"]
        total_value += value
        if r["day_ratio"] is not None:
            day_value += value
            day_prev_value += float(r["curr_price"]) / float(r["day_ratio"]) * r["shares"]
    lines.append("─" * len(hdr))
    total_chg = (total_value / total_cost - 1.0) * 100.0 if total_cost else float("nan")
    total_day_chg = f"{(day_value / day_prev_value - 1.0) * 100.0:>+11.1f}%" if day_prev_value else f"{'--':>12}"
    lines.append(
        f"{'TOTAL':<7}│ {'':<23}│ {'':<12}│ {'':<11}│ {'':>5} │ {'':>7} │ "
        f"{total_cost:>10.2f} │ {'':>10} │ {total_value:>10.2f} │ {total_day_chg} │ {total_chg:>+8.1f}% │ "
        f"{total_value - total_cost:>+12.2f}"
    )
    return "\n".join(lines)


def load_benchmark_return(bars_history: DailyBarsQueryRepository, symbol: str) -> tuple[float, date, date]:
    """Raw-close buy-and-hold return for `symbol` from the first available date >= DISPLAY_START
    through the latest available date <= DISPLAY_END (no dividend reinvestment, matching how
    Entry $/Curr Price/Change % are computed for the signal tickers)."""
    bars = bars_history.get_bars_pl(symbol, DISPLAY_START, DISPLAY_END)
    if bars.is_empty():
        raise ValueError(f"no {symbol} bars between {DISPLAY_START} and {DISPLAY_END}; the benchmark return needs at least one")
    start_date, start_close = bars["date"][0], float(bars["close"][0])
    end_date, end_close = bars["date"][-1], float(bars["close"][-1])
    ret = (end_close / start_close - 1.0) * 100.0
    return ret, start_date, end_date


def add_report_columns(df: pl.DataFrame) -> pl.DataFrame:
    """Add the two informational columns only this report shows, on top of `qm.add_indicators`.

    Both read the same shift-1 inputs the entry filters do, so neither adds look-ahead.

    Args:
        df: Indicator frame from `qm.add_indicators`

    Returns:
        The frame with tight_range_ratio (10-day close range over its mean) and
        vol_dry_up_ratio (avg_vol_10 / avg_vol_50) added.
    """
    c1 = pl.col("adj_close").shift(1)
    tr_max = c1.rolling_max(10, min_samples=10).over("symbol")
    tr_min = c1.rolling_min(10, min_samples=10).over("symbol")
    tr_mean = c1.rolling_mean(10, min_samples=10).over("symbol")
    return df.with_columns(
        ((tr_max - tr_min) / tr_mean).alias("tight_range_ratio"),
        (pl.col("avg_vol_10") / pl.col("avg_vol_50")).alias("vol_dry_up_ratio"),
    )


class SignalOutcome(NamedTuple):
    """How one signal has done from its entry date to its symbol's latest bar, on raw closes."""

    last_date: date
    curr: float
    change_pct: float
    mdd: float
    max_day_chg: float


def load_price_history(df: pl.DataFrame) -> dict[str, tuple[list[date], list[float]]]:
    """Each symbol's bar dates and raw closes, oldest first.

    Args:
        df: Bar frame with symbol, date and raw_close columns

    Returns:
        dict[str, tuple[list[date], list[float]]]: symbol -> (dates, raw closes), index-aligned
    """
    history: dict[str, tuple[list[date], list[float]]] = {}
    for (sym,), grp in df.select("symbol", "date", "raw_close").group_by(["symbol"], maintain_order=False):
        g = grp.sort("date")
        history[sym] = (g["date"].to_list(), g["raw_close"].to_list())
    return history


def evaluate_signal(entry_date: date, entry: float, dates: list[date], closes: list[float]) -> SignalOutcome:
    """Mark one signal to its symbol's latest raw close.

    Args:
        entry_date: Signal date
        entry: Raw close on the signal date
        dates: The symbol's bar dates, oldest first
        closes: Raw closes aligned with `dates`

    Returns:
        SignalOutcome: Change %, max drawdown and largest single-day move since entry
    """
    window = np.array(closes[bisect_left(dates, entry_date) :])
    running_max = np.maximum.accumulate(window)
    return SignalOutcome(
        last_date=dates[-1],
        curr=closes[-1],
        change_pct=(closes[-1] / entry - 1.0) * 100 if entry else float("nan"),
        mdd=float((1.0 - window / running_max).max()),
        max_day_chg=float(np.abs(window[1:] / window[:-1] - 1.0).max()) if len(window) > 1 else 0.0,
    )


def format_signal_row(row: dict, outcome: SignalOutcome, sector: str | None, checks: CompanyChecks | None) -> str:
    """Render one line of the signal table.

    Args:
        row: Signal row with its indicators and ranking
        outcome: The signal's result so far
        sector: The ticker's sector, None when unknown
        checks: The company checks, None when it has no recent SEC report

    Returns:
        str: The fixed-width table line
    """
    return (
        f"{str(row['date']):<11}│ {row['symbol']:<7}│ {sector or '--':<23}│ {row['pct_vs_sma50'] * 100:>+9.1f}% │ "
        f"{row['adr_pct'] * 100:>5.1f}% │ {row['adr_pct_change']:>7.2f} │ "
        f"{row['vol_dry_up_ratio']:>7.2f} │ {row['rsi14']:>6.1f} │ {row['tight_range_ratio'] * 100:>5.1f}% │ "
        f"{row['roc_252d'] * 100:>+7.1f}% │ {format_checks(checks)} │ {str(outcome.last_date):>11} │ "
        f"{row['ranking']:>7} │ {row['raw_close']:>8.2f} │ {outcome.curr:>10.2f} │ {outcome.change_pct:>+8.1f}%"
    )


def format_excluded(excluded: list[tuple[dict, SignalOutcome]]) -> str:
    """Render the signals left out for a suspicious single-day move.

    Args:
        excluded: The excluded signal rows with their outcomes

    Returns:
        str: The rendered section, or a single line when nothing was excluded
    """
    if not excluded:
        return "No signals excluded as suspicious."
    lines = [
        f"=== Excluded as suspicious data — single-day |Δraw_close| > {SUSPICIOUS_DAY_MOVE * 100:.0f}% "
        f"between entry and latest available date (N={len(excluded)}) ===\n"
    ]
    for row, outcome in excluded:
        lines.append(
            f"  {row['date']} {row['symbol']:<7} max 1-day move {outcome.max_day_chg * 100:.1f}% "
            "— likely a data anomaly or delisting/halt-type event, not organic price action"
        )
    return "\n".join(lines)


def report_signals(
    kept: list[tuple[dict, SignalOutcome]],
    excluded: list[tuple[dict, SignalOutcome]],
    sectors: Mapping[str, str | None],
    reports: CompanyReportService,
) -> None:
    """Print the signal table, its summary line and the excluded signals.

    Args:
        kept: Every non-suspicious signal with its outcome
        excluded: Signals dropped for a suspicious single-day move
        sectors: Sector per ticker
        reports: Source of the company checks
    """
    hdr = (
        f"{'Date':<11}│ {'Symbol':<7}│ {'Sector':<23}│ {'%abv SMA50':>10} │ {'ADR%':>6} │ {'ADR_CHG':>7} │ "
        f"{'VOL_DRY':>7} │ {'RSI14':>6} │ {'TR%':>6} │ {'ROC252%':>8} │ {CHECKS_HEADER} │ {'Last date':>11} │ "
        f"{'Ranking':>7} │ {'Entry $':>8} │ {'Curr Price':>10} │ {'Change %':>9}"
    )
    sep = "─" * len(hdr)
    rows = [
        format_signal_row(row, outcome, sectors.get(row["symbol"]), reports.checks(row["symbol"], row["date"])) for row, outcome in kept
    ]
    summary = f"{BASE_LABEL} signals: {len(rows)}"
    if excluded:
        summary += f"  |  Excluded as suspicious: {len(excluded)}"

    print(f"\n=== {BASE_LABEL} — Signal Report ===")
    print(f"Run date: {run_timestamp()}  |  Period: {DISPLAY_START} – {DISPLAY_END}")
    print("\n" + "\n".join([hdr, sep, *rows, sep, summary]))
    print(f"Company checks: newest SEC report in the data was filed {reports.newest_report or '-- (run download-sec-reports)'}")
    print("\n" + format_excluded(excluded))


def report_cohorts(kept: list[tuple[dict, SignalOutcome]], reports: CompanyReportService) -> list[float]:
    """Print the %abv SMA50, Ranking and company checks cohort tables.

    All cover every non-suspicious signal.

    Args:
        kept: Every non-suspicious signal with its outcome
        reports: Source of the company checks

    Returns:
        list[float]: Mean Change % of each non-empty %abv SMA50 cohort
    """
    cohort_returns: dict[str, list[float]] = {label: [] for _, _, label in COHORTS}
    cohort_mdds: dict[str, list[float]] = {label: [] for _, _, label in COHORTS}
    ranking_returns: dict[str, list[float]] = {label: [] for _, _, label in RANKING_COHORTS}
    ranking_mdds: dict[str, list[float]] = {label: [] for _, _, label in RANKING_COHORTS}
    check_returns: dict[str, list[float]] = {label: [] for _, _, label in CHECK_COHORTS}
    check_mdds: dict[str, list[float]] = {label: [] for _, _, label in CHECK_COHORTS}
    for row, outcome in kept:
        sma_label = cohort_label(row["pct_vs_sma50"] * 100, COHORTS)
        cohort_returns[sma_label].append(outcome.change_pct)
        cohort_mdds[sma_label].append(outcome.mdd)
        ranking_label = cohort_label(float(row["ranking"]), RANKING_COHORTS)
        ranking_returns[ranking_label].append(outcome.change_pct)
        ranking_mdds[ranking_label].append(outcome.mdd)
        checks = reports.checks(row["symbol"], row["date"])
        check_label = cohort_label(float(checks.passed) if checks and checks.passed is not None else -1.0, CHECK_COHORTS)
        check_returns[check_label].append(outcome.change_pct)
        check_mdds[check_label].append(outcome.mdd)

    cohort_output, cohort_means = build_cohort_table(COHORTS, cohort_returns, cohort_mdds)
    print(f"\n=== {BASE_LABEL} — Change % by %abv SMA50 cohort (mark-to-latest-price) ===")
    print(cohort_output)

    ranking_output, _ranking_means = build_cohort_table(RANKING_COHORTS, ranking_returns, ranking_mdds)
    print(f"\n=== {BASE_LABEL} — Change % by Ranking cohort (mark-to-latest-price) ===")
    print(ranking_output)

    check_output, _check_means = build_cohort_table(CHECK_COHORTS, check_returns, check_mdds)
    print(f"\n=== {BASE_LABEL} — Change % by company checks passed (mark-to-latest-price) ===")
    print(check_output)
    return cohort_means


def report_holdings(
    lightyear: LightyearQueryRepository,
    bars_history: DailyBarsQueryRepository,
    universe_symbols: set[str],
    bull_dates: set[date],
    sectors: Mapping[str, str | None],
) -> None:
    """Print the open Lightyear positions with the signal each was most plausibly bought off.

    Args:
        lightyear: Repository for the Lightyear portfolio reads
        bars_history: Repository for the bars of the held stocks
        universe_symbols: Tickers in the signal universe today
        bull_dates: Dates on which the SPY regime allows entries
        sectors: Sector per ticker
    """
    holdings = load_holdings(lightyear)
    held = [h["symbol"] for h in holdings]
    # also the held stocks the universe dropped since: market cap now under the floor, or renamed
    held_universe = qm.Universe(min_market_cap=0, symbols=held, include_renamed=True)
    held_bars = qm.load_bars(bars_history, CANDIDATE_START, DISPLAY_END, held_universe)
    holding_sig = qm.add_ranking(qm.get_signals(qm.add_indicators(held_bars), bull_dates, CANDIDATE_START, HOLDING_SMA_T))
    outside = sorted(set(held_bars["symbol"].unique()) - universe_symbols)
    for h in holdings:
        h["sector"] = sectors.get(h["symbol"])
        match = holding_signal(holding_sig, h["symbol"], h["entry_date"])
        h["signal_date"], h["ranking"] = match if match is not None else (None, None)
    holdings_output = format_holdings_table(holdings)
    print("\n=== Current investments (turtle.lightyear_transaction, marked to latest raw close) ===")
    print(holdings_output)
    if outside:
        reason = f"Below the ${qm.MIN_MARKET_CAP / 1e9:.1f}B market-cap floor today or renamed"
        print(f"{reason}, scored outside the universe: {', '.join(outside)}")


def report_benchmarks(bars_history: DailyBarsQueryRepository, cohort_means: list[float]) -> None:
    """Print the mean of the cohort means against SPY and QQQ buy-and-hold.

    Args:
        bars_history: Repository for the benchmark bars
        cohort_means: Mean Change % of each non-empty %abv SMA50 cohort
    """
    mean_of_means = float(np.mean(cohort_means)) if cohort_means else float("nan")
    spy_ret, spy_start_d, spy_end_d = load_benchmark_return(bars_history, "SPY.US")
    qqq_ret, qqq_start_d, qqq_end_d = load_benchmark_return(bars_history, "QQQ.US")
    bench_lines = [
        f"mean(Mean%) across cohorts:  {mean_of_means:>+7.1f}%",
        f"SPY.US buy-and-hold:         {spy_ret:>+7.1f}%   ({spy_start_d} → {spy_end_d})",
        f"QQQ.US buy-and-hold:         {qqq_ret:>+7.1f}%   ({qqq_start_d} → {qqq_end_d})",
    ]
    bench_output = "\n".join(bench_lines)
    print(f"\n=== mean(Mean%) vs SPY/QQQ buy-and-hold, {DISPLAY_START} – {DISPLAY_END} ===")
    print(bench_output)


def main() -> None:
    setup_logging()
    run_start = time.perf_counter()
    settings = Settings.from_toml()

    bars_history = DailyBarsQueryRepository(engine=settings.engine)

    print("Loading SPY regime …", flush=True)
    bull_dates = qm.load_spy_regime(bars_history, CANDIDATE_START, DISPLAY_END)

    print("Loading bars …", flush=True)
    # Sector per ticker, for the Sector column of the signal and holdings tables. `qm.load_bars`
    # joins turtle.company and filters on sector, so its symbols are normally all present — but
    # this is a second read on a second connection, so a concurrent snapshot-company refresh can
    # drop one. A held ticker outside the bars universe may be missing too. Both render as "--".
    sectors = TickerQueryRepository(settings.engine).get_sectors()
    df = qm.load_bars(bars_history, CANDIDATE_START, DISPLAY_END)
    universe_symbols = set(df["symbol"].unique())

    print("Computing indicators …", flush=True)
    df = add_report_columns(qm.add_indicators(df))

    print(f"Generating signals for {BASE_LABEL} …", flush=True)
    # kept over the whole candidate window, not just the display one: a position bought early in
    # the display window was triggered by a signal that precedes it
    candidate_sig = qm.add_ranking(
        qm.get_signals(df, bull_dates, CANDIDATE_START, BASE_SMA_T)  # bars end at DISPLAY_END
    )
    base_sig = candidate_sig.filter((pl.col("date") >= DISPLAY_START) & (pl.col("date") <= DISPLAY_END)).sort(["date", "symbol"])
    print(f"  {len(base_sig)} signals in display window", flush=True)

    history = load_price_history(df.filter(pl.col("symbol").is_in(base_sig["symbol"].unique().to_list())))
    evaluated = [(row, evaluate_signal(row["date"], row["raw_close"], *history[row["symbol"]])) for row in base_sig.iter_rows(named=True)]
    kept = [(row, outcome) for row, outcome in evaluated if not outcome.max_day_chg > SUSPICIOUS_DAY_MOVE]
    excluded = [(row, outcome) for row, outcome in evaluated if outcome.max_day_chg > SUSPICIOUS_DAY_MOVE]
    reports = CompanyReportService()
    report_signals(kept, excluded, sectors, reports)
    cohort_means = report_cohorts(kept, reports)

    print("Loading current investments …", flush=True)
    report_holdings(LightyearQueryRepository(settings.engine), bars_history, universe_symbols, bull_dates, sectors)

    print("Loading benchmark returns …", flush=True)
    report_benchmarks(bars_history, cohort_means)

    print(f"\nSignal report completed in {time.perf_counter() - run_start:.1f}s", flush=True)


if __name__ == "__main__":
    main()
