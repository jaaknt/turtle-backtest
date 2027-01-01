"""Shared pipeline of the studies on `turtlex.research.traded_universe`.

It raises signals for an algorithm arm, optionally without some production entry filters, holds every
entry a fixed 366 calendar days (`qm.HOLD_TEXT`), and tabulates the returns.

Signals come from `turtlex.research.qullamaggie`, which is parity-tested against
`QullamaggieStrategy`, and every metric from `turtlex.backtest.metrics`.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

from turtlex.backtest.metrics import TradeMetrics, compute_trade_metrics
from turtlex.common.report import run_timestamp
from turtlex.research import qullamaggie as qm
from turtlex.research import traded_universe as tu

EVAL_START = date(2015, 1, 1)
EVAL_END = date(2026, 6, 26)
# Below this many losing trades a cohort's Sortino is reported as n/a.
MIN_LOSERS = 5
# Below this many trades a cohort row prints dashes instead of metrics.
MIN_TRADES = 5


@dataclass(frozen=True)
class Arm:
    """One algorithm variant a study tabulates, e.g. `bk50d_s12_v2.0`.

    Attributes:
        label: Table heading
        sma_thresh: Minimum fraction above the 50-day SMA for the breakout to count
    """

    label: str
    sma_thresh: float


STANDARD_ARMS = (
    Arm("bk50d_s20_v2.0", 0.20),
    Arm("bk50d_s16_v2.0", 0.16),
    Arm("bk50d_s12_v2.0", 0.12),
)


def config_rows(rows: dict[str, str | None]) -> list[tuple[str, str]]:
    """Build a study's configuration table rows from the standard set.

    Every cohort study reports the same parameters in the same order, so result documents
    diff cleanly against each other. A study supplies what is its own — at least
    `Cohort variable` — and overrides any standard row; None omits one.
    A parameter the standard set lacks goes right after the one listed before it in `rows`
    (first, when it leads).

    Args:
        rows: Parameter -> value, merged over the standard rows

    Returns:
        (parameter, value) pairs in the standard order.
    """
    standard: dict[str, str | None] = {
        "Period": f"{EVAL_START} – {EVAL_END}",
        "Hold": qm.HOLD_TEXT,
        "Cohorts": ", ".join(arm.label for arm in STANDARD_ARMS) + f" ({qm.HOLD_CAL}d)",
        "Cohort variable": None,
        "Entry": "next trading day's split/dividend-adjusted open",
        "Filter under study": None,
        "Fixed filters": "RSI<70, ADR>=3.0%, ADR_change<90%, roc_12m<100%, vol_surge<2.0x (no tight_range)",
        "Ranking gate": f"QullamaggieRanking >= {qm.MIN_RANKING}",
        "Market regime": "SPY close > 200d SMA",
        "Price range": f"> ${qm.MIN_PRICE:.0f} and < ${qm.MAX_PRICE:.0f}",
        "Min avg vol (20d)": f">= {qm.MIN_AVG_VOL // 1000}K",
        "Cooldown": f"{qm.COOLDOWN_DAYS} calendar days",
        "Universe": "US common stocks, market_cap >= 1.5B, excl. Comm/RE",
        "Sortino": f"mean / RMS(min(r,0)) over all N x sqrt(365/hold), min {MIN_LOSERS} losers (turtlex/backtest/metrics.py)",
    }
    order = list(standard)
    previous: str | None = None
    for name in rows:
        if name not in standard:
            order.insert(0 if previous is None else order.index(previous) + 1, name)
        previous = name
    merged = standard | rows
    return [(name, value) for name in order if (value := merged[name]) is not None]


def forward_returns(signals: pl.DataFrame, df: pl.DataFrame, data_end: date | None = None) -> pl.DataFrame:
    """Attach each entered signal's return over a fixed calendar-day hold.

    The exit is the first bar on or after `entry_date + qm.HOLD_CAL`, or the last bar of a symbol
    that stopped trading before that (`qm.STOPPED_DAYS`), for example after a takeover. A signal
    whose hold runs past the end of the data is dropped, also when its symbol already
    stopped: counting it would favour stopped symbols over those still trading, whose trades can't
    complete yet.

    Args:
        signals: Signals carrying `entry_date` and `entry_price`, from `qm.resolve_entries`
        df: Bar frame with symbol, date and adj_close running past the last exit
        data_end: Last trading day of the loaded period, for a caller whose `df` holds only some of
            the stocks and might have no bar on that day; the newest bar in `df` when None

    Returns:
        The signals whose hold is over, in their input order, with `exit_date` and `ret` (a
        fraction) added.
    """
    target = signals.with_row_index("_row").with_columns((pl.col("entry_date") + pl.duration(days=qm.HOLD_CAL)).alias("_exit_target"))
    # Project before filtering, so the filter copies three columns rather than the whole indicator frame.
    closes = df.select("symbol", pl.col("date").alias("exit_date"), pl.col("adj_close").cast(pl.Float64).alias("_exit_price")).filter(
        pl.col("symbol").is_in(target["symbol"].unique().implode())
    )
    last = closes.group_by("symbol").agg(pl.col("exit_date").max().alias("_last_date"))
    end = pl.lit(data_end or df["date"].max(), dtype=pl.Date)
    stopped = (pl.col("_last_date") < end - pl.duration(days=qm.STOPPED_DAYS)) & (pl.col("_exit_target") <= end)
    target = (
        target.join(last, on="symbol")
        .filter((pl.col("_last_date") >= pl.col("_exit_target")) | stopped)
        .with_columns(pl.min_horizontal("_exit_target", "_last_date").alias("_exit_target"))
    )
    exited = target.sort("_exit_target").join_asof(
        closes.sort("exit_date"), left_on="_exit_target", right_on="exit_date", by="symbol", strategy="forward", check_sortedness=False
    )
    return (
        exited.with_columns(((pl.col("_exit_price") - pl.col("entry_price")) / pl.col("entry_price")).alias("ret"))
        .sort("_row")
        .drop("_row", "_exit_target", "_last_date", "_exit_price")
    )


def ranked_signals(
    df: pl.DataFrame,
    bull_dates: set[date],
    sma_thresh: float,
    start: date,
    *,
    extra: Sequence[pl.Expr],
    drop: Sequence[str] = (),
    gated: bool = True,
) -> pl.DataFrame:
    """Raise one arm's signals with their ranking.

    The ranking gate follows the cooldown: a trigger the gate rejects still starts its symbol's
    cooldown, as in `QullamaggieStrategy`.

    Args:
        df: Indicator frame from `qm.add_indicators`
        bull_dates: Dates passing the SPY regime gate
        sma_thresh: Minimum fraction above the 50-day SMA
        start: First signal date
        extra: Conditions that join the candidate filter, ahead of the cooldown
        drop: Names from `qm.entry_filters` to remove
        gated: Keep only signals ranked at or above `qm.MIN_RANKING`

    Returns:
        The signals sorted by (date, symbol), with the indicator columns and `ranking`.
    """
    signals = qm.add_ranking(qm.get_signals(df, bull_dates, start, sma_thresh, drop=drop, extra=extra))
    return signals.filter(pl.col("ranking") >= qm.MIN_RANKING) if gated else signals


def cohort_trades(
    df: pl.DataFrame,
    bars: pl.DataFrame,
    bull_dates: set[date],
    sma_thresh: float,
    *,
    drop: Sequence[str] = (),
    require: Sequence[str] = (),
    gated: bool = True,
    start: date = EVAL_START,
    end: date = EVAL_END,
    extra: Sequence[pl.Expr] = (),
    data_end: date | None = None,
) -> pl.DataFrame:
    """Raise one arm's signals, enter them next bar and attach their fixed-hold returns.

    The window end, the `require` guards and `extra` join the candidate filter, ahead of the cooldown,
    as production's would.

    Args:
        df: Indicator frame from `qm.add_indicators`, running past `end` by the hold
        bars: Frame of symbol, date, adj_open for entry resolution
        bull_dates: Dates passing the SPY regime gate
        sma_thresh: Minimum fraction above the 50-day SMA
        drop: Names from `qm.entry_filters` to remove
        require: Columns that must be non-null on a candidate bar
        gated: Keep only signals ranked at or above `qm.MIN_RANKING`
        start: First signal date
        end: Last signal date
        extra: Further conditions on a candidate bar, such as the universe's size filter
        data_end: Last trading day of the loaded period, see `forward_returns`

    Returns:
        One row per completed trade, sorted by (date, symbol), with the indicator columns,
        `ranking`, `entry_date`, `entry_price`, `exit_date` and `ret`.
    """
    conditions = [pl.col("date") <= end, *(pl.col(c).is_not_null() for c in require), *extra]
    signals = ranked_signals(df, bull_dates, sma_thresh, start, extra=conditions, drop=drop, gated=gated)
    return forward_returns(qm.resolve_entries(signals, bars), df, data_end)


def returns(trades: pl.DataFrame, condition: pl.Expr | None = None) -> np.ndarray:
    """Return the `ret` values of the matching trades.

    Args:
        trades: Trade frame from `cohort_trades`
        condition: Filter over the trade frame; None keeps every trade
    """
    selected = trades if condition is None else trades.filter(condition)
    return selected["ret"].to_numpy()


def metrics(rets: np.ndarray) -> TradeMetrics | None:
    """The trade metrics of a set of returns, or None below MIN_TRADES of them.

    Args:
        rets: Returns as fractions, one per trade held `qm.HOLD_CAL` days
    """
    if len(rets) < MIN_TRADES:
        return None
    return compute_trade_metrics(rets * 100, qm.HOLD_CAL, min_losers=MIN_LOSERS)


def render_table(
    heading: str,
    groups: Sequence[tuple[str, np.ndarray]],
    footer: Sequence[tuple[str, np.ndarray]],
    label_width: int = 16,
    label_header: str = "Cohort",
) -> list[str]:
    """Render one cohort table as plain-text lines.

    Args:
        heading: Text of the `###` heading
        groups: (label, returns) per cohort row; a row too small for metrics prints dashes
        footer: (label, returns) per summary row below a closing rule; a row too small is
            omitted. Empty for a table with no summary, which then has no closing rule either
        label_width: Width of the label column
        label_header: Header of the label column

    Returns:
        The heading, header, rows and a trailing blank line.
    """
    header = f"{label_header:<{label_width}}  {'N':>5}  {'Med%':>7}  {'Mean%':>7}  {'Win%':>6}  {'Sortino':>8}  {'PF':>6}  {'CVaR95%':>8}"
    rule = "─" * len(header)

    def row(label: str, m: TradeMetrics) -> str:
        sortino = "     n/a" if np.isnan(m.sortino) else f"{m.sortino:>8.3f}"
        return (
            f"{label:<{label_width}}  {m.n:>5}  {m.median_pct:>+7.2f}  {m.mean_pct:>+7.2f}  {m.win_pct:>6.1f}  "
            f"{sortino}  {m.profit_factor:>6.2f}  {m.cvar95_pct:>+8.2f}"
        )

    lines = [f"### {heading}", "", header, rule]
    for label, rets in groups:
        m = metrics(rets)
        dashes = f"{label:<{label_width}}  {len(rets):>5}  {'—':>7}  {'—':>7}  {'—':>6}  {'—':>8}  {'—':>6}  {'—':>8}"
        lines.append(row(label, m) if m else dashes)
    if footer:
        lines.append(rule)
    for label, rets in footer:
        m = metrics(rets)
        if m:
            lines.append(row(label, m))
    lines.append("")
    return lines


def write_result(path: Path, title: str, config: str, lines: Sequence[str], results_intro: str = "") -> None:
    """Write a cohort study's result document.

    Args:
        path: Destination markdown file
        title: H1 text, without the leading `# `
        config: Rendered configuration table, from `config_table`
        lines: Result lines, placed in one `text` code block
        results_intro: Markdown placed between the results heading and the tables
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "\n".join(lines)
    path.write_text(
        f"# {title}\n\nRun date: {run_timestamp()}\n\n## Configuration\n\n{config}\n## Results\n\n{results_intro}```text\n{body}\n```\n"
    )
    print(f"\nResults saved to {path}", flush=True)


def traded_config_rows(rows: Sequence[tuple[str, str]], limits: str = tu.LIMITS_TEXT) -> list[tuple[str, str]]:
    """Replace the period and universe of a study's configuration rows by those of the traded universe.

    Args:
        rows: The study's own rows, from `config_rows`
        limits: The traded value limits as text, for a study of a version with other ones

    Returns:
        The rows in the same order.
    """
    own = {
        "Period": f"{tu.PERIODS[0][0]} – {tu.PERIODS[-1][1]}, one table per period",
        "Universe": f"**US common stocks, listed and delisted, with a {tu.TRADED_VALUE_DAYS}-day median traded value before "
        f"the signal date of at least {limits}; no sector filter**",
    }
    return [(name, own.get(name, value)) for name, value in rows]


def traded_part_trades(
    df: pl.DataFrame,
    bull_dates: set[date],
    sma_thresh: float,
    data_end: date,
    *,
    drop: Sequence[str] = (),
    require: Sequence[str] = (),
    gated: bool = True,
    extra: Sequence[pl.Expr] = (),
) -> pl.DataFrame:
    """Raise one arm's trades on one part of the traded universe, over all periods.

    Args:
        df: Indicator frame of the part, with `traded_value`
        bull_dates: Dates passing the SPY regime gate
        sma_thresh: Minimum fraction above the 50-day SMA
        data_end: Last trading day of the cache
        drop: Names from `qm.entry_filters` to remove
        require: Columns that must be non-null on a candidate bar
        gated: Keep only signals ranked at or above `qm.MIN_RANKING`
        extra: Further conditions on a candidate bar

    Returns:
        The trades, as from `cohort_trades`.
    """
    start, end = tu.PERIODS[0][0], tu.PERIODS[-1][1]
    conditions = [tu.traded_enough(), *extra]
    return cohort_trades(
        df, df, bull_dates, sma_thresh, drop=drop, require=require, gated=gated, start=start, end=end, extra=conditions, data_end=data_end
    )
