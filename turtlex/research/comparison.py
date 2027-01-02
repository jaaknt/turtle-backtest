"""Compare versions of a rule with the current rules, for the studies on the traded universe.

Each version is a frame of trades over all of `traded_universe.PERIODS`. A version counts as better only
if it is better in every period, and its difference to the current rules comes with a range that shows
how much of it may be luck.
"""

import numpy as np
import polars as pl

from turtlex.research import baseline, cohorts
from turtlex.research import qullamaggie as qm
from turtlex.research import traded_universe as tu

V2 = cohorts.STANDARD_ARMS[-1]  # bk50d_s12_v2.0, the baseline until 2026-12-29, with its ranking gate

DRAWS = 4000
SEED = 20261226
CURRENT = "current rules"

# The studies' configuration rows for the limits in which the versions differ
PRICE_LIMIT = f"v2.0 only: > ${qm.MIN_PRICE:.0f} and < ${qm.MAX_PRICE:.0f}"
SHARE_LIMIT = f"v2.0 only: >= {qm.MIN_AVG_VOL // 1000}K"
ROC_LIMIT = f"roc_12m<{qm.BASELINE_ROC_CAP:.0%} ({baseline.VERSION}) or <{qm.ROC_CAP:.0%} (v2.0)"
TRADED_VALUE_TEXT = f"{baseline.LIMITS_TEXT} ({baseline.VERSION}), or {tu.LIMITS_TEXT} (v2.0)"

LEGEND = """For each period: number of trades, mean trade, the mean
trade minus SPY over the same days, and Sortino.

- **Better:** in how many of the three periods the version beats the current rules by mean trade / by Sortino.
- **Diff:** the mean trade minus that of the current rules, averaged over the three periods, in points.
- **Range:** the 90% range of that difference. If it includes 0, the difference may be luck.
"""


def version_rules(v2_market_cap: str) -> str:
    """A markdown table of the rules in which the baseline differs from `V2`.

    Args:
        v2_market_cap: What the study does with V2's limits on market cap and sector

    Returns:
        The table, ending with a line break, so that a study can add rows.
    """
    return f"""| | {baseline.LABEL} | {V2.label} |
|---|---|---|
| Above the 50-day average | at least {qm.SMA_THRESH:.0%} | at least {V2.sma_thresh:.0%} |
| Ranking | no limit | at least {qm.MIN_RANKING} |
| Cash flow of the last 12 months | above 0 | not checked |
| Share count over a year | up less than 5% | not checked |
| Market cap and sector | no limit | {v2_market_cap} |
| Traded value a day at the time | at least {baseline.LIMITS_TEXT} | at least {tu.LIMITS_TEXT} |
| Shares traded a day | no limit | at least {qm.MIN_AVG_VOL:,}, adjusted for later splits |
| 12-month return | below {qm.BASELINE_ROC_CAP:.0%} | below {qm.ROC_CAP:.0%} |
| Price | no limit | above ${qm.MIN_PRICE:.0f} and below ${qm.MAX_PRICE:.0f} |
| Close above the highest close of | {qm.BASELINE_BREAKOUT_DAYS} days | 50 days |
"""


def monthly(trades: pl.DataFrame, period: tu.Period) -> tuple[np.ndarray, np.ndarray]:
    """Sum of the returns and number of trades in each month of a period.

    Args:
        trades: One version's trades
        period: First and last signal date
    """
    month = (pl.col("date").dt.year() - period[0].year) * 12 + pl.col("date").dt.month() - 1
    t = trades.filter(pl.col("date").is_between(*period)).select(month.alias("m"), "ret")
    n = (period[1].year - period[0].year + 1) * 12
    index = t["m"].to_numpy()
    return np.bincount(index, t["ret"].to_numpy(), n), np.bincount(index, minlength=n)


def difference_range(base: pl.DataFrame, trades: pl.DataFrame) -> tuple[float, float, float]:
    """The mean trade's difference to the current rules, averaged over the periods, with its 90% range.

    The same months are drawn for both, so what the market did in a month cancels out.

    Args:
        base: Trades of the current rules
        trades: Trades of the version

    Returns:
        (difference, lower end, upper end), in percentage points; the ends are nan if the trades are so few that a draw can have none.
    """
    rng = np.random.default_rng(SEED)
    point, draws = 0.0, np.zeros(DRAWS)
    for period in tu.PERIODS:
        (base_sum, base_n), (own_sum, own_n) = monthly(base, period), monthly(trades, period)
        weights = rng.multinomial(len(base_n), np.full(len(base_n), 1 / len(base_n)), DRAWS)
        point += own_sum.sum() / own_n.sum() - base_sum.sum() / base_n.sum()
        with np.errstate(invalid="ignore"):  # a draw without a trade
            draws += weights @ own_sum / (weights @ own_n) - weights @ base_sum / (weights @ base_n)
    scale = 100 / len(tu.PERIODS)
    low, high = np.quantile(draws, [0.05, 0.95])
    return point * scale, float(low) * scale, float(high) * scale


def tables(base: pl.DataFrame, results: list[tuple[str, str, pl.DataFrame]]) -> list[str]:
    """One table per heading: the current rules, then every other version.

    Args:
        base: Trades of the current rules
        results: Heading, label and trades of every version; the trades need date, ret and spy_ret

    Returns:
        The table lines.
    """

    def cells(trades: pl.DataFrame) -> tuple[str, list[tuple[float, float]]]:
        text, scores = "", []
        for period in tu.PERIODS:
            t = trades.filter(pl.col("date").is_between(*period))
            m = cohorts.metrics(cohorts.returns(t))
            if m is None:
                raise ValueError(f"fewer than {cohorts.MIN_TRADES} trades in {tu.period_label(period)}")
            excess = m.mean_pct - cohorts.returns(t.with_columns(pl.col("spy_ret").alias("ret"))).mean() * 100
            text += f" │ {m.n:>5} {m.mean_pct:>+7.2f} {excess:>+7.2f} {'n/a' if np.isnan(m.sortino) else f'{m.sortino:.3f}':>6}"
            scores.append((m.mean_pct, m.sortino))
        return text, scores

    base_text, base_scores = cells(base)
    names = "".join(f" │ {f'{first.year}-{last.year}':^28}" for first, last in tu.PERIODS)
    header = (
        f"{'Version':<18}"
        + f" │ {'N':>5} {'Mean%':>7} {'-SPY':>7} {'Sort.':>6}" * len(tu.PERIODS)
        + f" │ {'Better':>6} {'Diff':>6} {'Range':>15}"
    )
    lines: list[str] = []
    for heading in dict.fromkeys(heading for heading, _, _ in results):
        lines += [f"### {heading}", "", f"{'':<18}{names} │", header, "─" * len(header), f"{CURRENT:<18}{base_text} │"]
        for own_heading, label, trades in results:
            if own_heading != heading:
                continue
            text, scores = cells(trades)
            better = [sum(own[i] > now[i] for own, now in zip(scores, base_scores, strict=True)) for i in (0, 1)]
            diff, low, high = difference_range(base, trades)
            spread = f"{'too few trades':>15}" if np.isnan(low) else f"{low:>+6.1f} to {high:>+5.1f}"
            lines.append(f"{label:<18}{text} │ {better[0]:>4}/{better[1]} {diff:>+6.1f} {spread}")
        lines.append("")
    return lines
