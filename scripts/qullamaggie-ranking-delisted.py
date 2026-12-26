#!/usr/bin/env python3
"""
Ranking on the universe with delisted stocks: does a higher score mean a better trade, and is 44 the right limit?

QullamaggieRanking gives points for the daily range (ADR), the distance above the 50-day average and a
low price. Its bands come from tables of today's large stocks, where a volatile stock that survived looks
better than volatile stocks were. This study scores every signal of bk50d_s12_v2.0 and bk50d_s20_v2.0 on the
stocks that traded enough on the signal date, delisted ones included, before the limit is applied.

A score can look good because it is high in good months (after a crash every stock is volatile) or because
it picks the better stocks of a month. Only the second is what a ranking is for, so the tables separate them.

The limit comes after the 30-day cooldown, so another limit only selects other rows of the same signals.
The limits and scores to compare were fixed before the first run. Two checks were added after it: the
same without the signals of 2020, which are most of their period, and the wider distance with and without
the limit against the current rules.

The stocks come from the local copy of turtlex.research.traded_universe.
"""

from pathlib import Path

import numpy as np
import polars as pl

from turtlex.common.report import config_table
from turtlex.config.logging import setup_logging
from turtlex.research import cohorts, comparison
from turtlex.research import qullamaggie as qm
from turtlex.research import traded_universe as tu

ARMS = (cohorts.STANDARD_ARMS[-1], cohorts.STANDARD_ARMS[0])  # s12, s20
LIMITS = (30, 35, 40, 50, 55, 60, 70, 80)
GROUPS = 5

# Heading -> column of each score, higher is better. A `no_*` score leaves out the points of one part
SCORES = {
    "ranking": "ranking",
    "daily range (ADR)": "adr_pct",
    "distance": "pct_vs_sma50",
    "low price": "low_price",
    "without ADR": "no_adr",
    "without distance": "no_distance",
    "without price": "no_price",
}

RESULT_PATH = Path(__file__).parent.parent / "docs" / "research" / "result-qullamaggie-ranking-delisted.md"

CONFIG_ROWS = cohorts.traded_config_rows(
    cohorts.config_rows(
        {
            "Cohorts": f"{', '.join(arm.label for arm in ARMS)} ({qm.HOLD_CAL}d)",
            "Cohort variable": "QullamaggieRanking score: ADR%(20) 0-40, distance above the 50-day average 0-35, price 0-25",
            "Period": "",
            "Ranking gate": f"**under study**, now >= {qm.MIN_RANKING}",
            "Range": f"90% range from {comparison.DRAWS:,} draws of whole months",
        }
    )
)

INTRO = f"""**Fifths by score** split each period's signals into five equal groups.

**Order within a month** compares only signals of the same month. *Gap* is the expected return difference, in points,
between the month's highest and lowest score. *Rank corr.* does the same with the order of the returns, so a few
huge winners can't decide it: 0 is no relation, 1 a perfect one. *Average* and *Range* are over the three periods;
a range that includes 0 may be luck.

**Limits** and **other scores** compare selections with the current one. An other score keeps as many trades
in each period as the current limit does, the ones it rates highest; equal scores are drawn at random.
*vs month* is the mean trade minus that of all signals of the same months: what the score adds by picking stocks.

{comparison.LEGEND}
"""


def add_scores(trades: pl.DataFrame) -> pl.DataFrame:
    """Add the other scores of `SCORES` to a trade frame.

    Args:
        trades: Trade frame from `cohorts.cohort_trades`
    """
    # The ranking gives 0 points for a missing value, so hiding a column leaves out its part
    hidden = {"no_adr": "adr_pct", "no_distance": "pct_vs_sma50", "no_price": "raw_close"}
    parts = [
        qm.add_ranking(trades.with_columns(pl.lit(None, dtype=pl.Float64).alias(column)))["ranking"].alias(name)
        for name, column in hidden.items()
    ]
    return trades.with_columns(*parts, (-pl.col("raw_close")).alias("low_price"))


def run_arms(stocks: tu.TradedUniverse) -> list[pl.DataFrame]:
    """Raise every arm's trades without the ranking limit, with all scores and SPY's return.

    Args:
        stocks: The cached universe
    """
    columns = ["symbol", "date", "entry_date", "ret", "ranking", "adr_pct", "pct_vs_sma50", "raw_close"]
    found: list[list[pl.DataFrame]] = [[] for _ in ARMS]
    for part in stocks.parts():
        df = qm.add_indicators(part)
        for arm, trades in zip(ARMS, found, strict=True):
            t = cohorts.traded_part_trades(df, stocks.bull_dates, arm.sma_thresh, stocks.days[-1], gated=False)
            trades.append(t.select(columns))
    return [add_scores(tu.add_market_return(pl.concat(trades), stocks.market)) for trades in found]


def fifths(trades: pl.DataFrame, period: tu.Period) -> list[tuple[str, np.ndarray]]:
    """Returns of five equal groups by score, lowest first.

    Args:
        trades: One arm's trades
        period: First and last signal date
    """
    t = in_period(trades, period).with_columns((pl.col("ranking").rank("average") / pl.len()).alias("_place"))
    groups = []
    for k in range(GROUPS):
        g = t.filter(pl.col("_place") > k / GROUPS, pl.col("_place") <= (k + 1) / GROUPS)
        scores = g["ranking"].sort()
        groups.append((f"score {scores[0]}-{scores[-1]}", cohorts.returns(g)))
    return groups


def in_period(trades: pl.DataFrame, period: tu.Period) -> pl.DataFrame:
    """The trades of one period.

    Args:
        trades: One arm's trades
        period: First and last signal date
    """
    return trades.filter(pl.col("date").is_between(*period))


def order_in_month(trades: pl.DataFrame, score: str, period: tu.Period) -> np.ndarray:
    """The sums that `gap_and_correlation` needs, for each month of a period.

    Args:
        trades: One arm's trades
        score: Column of the score
        period: First and last signal date

    Returns:
        One row per month with signals: the sums of place x return, place squared, place x return's place,
        and return's place squared. A place runs from -0.5 to 0.5 within the month.
    """
    month = pl.col("date").dt.truncate("1mo")

    def place(column: str) -> pl.Expr:
        rank = pl.col(column).rank("average").over(month)
        return (rank - rank.mean().over(month)) / pl.len().over(month)

    t = in_period(trades, period).select(month.alias("month"), "ret", place(score).alias("s"), place("ret").alias("r"))
    s, r = pl.col("s"), pl.col("r")
    sums = t.group_by("month", maintain_order=True).agg(
        (s * pl.col("ret")).sum().alias("sr"), (s * s).sum().alias("ss"), (s * r).sum().alias("sp"), (r * r).sum().alias("rr")
    )
    return sums.drop("month").to_numpy()


def gap_and_correlation(sums: np.ndarray) -> np.ndarray:
    """Return gap between the highest and lowest place, in points, and the rank correlation.

    Args:
        sums: The four sums of `order_in_month` in the last axis, added up over the months
    """
    gap = sums[..., 0] / sums[..., 1] * 100
    return np.stack([gap, sums[..., 2] / np.sqrt(sums[..., 1] * sums[..., 3])], axis=-1)


def order_table(trades: pl.DataFrame, heading: str) -> list[str]:
    """How well each score orders the signals of a month.

    Args:
        trades: One arm's trades
        heading: Text of the `###` heading
    """
    columns = [f"{first.year}-{last.year}" for first, last in tu.PERIODS]
    half = "".join(f" {c:>9}" for c in columns) + f" {'Average':>8} {'Range':>15}"
    header = f"{'Score':<18} │{half} │{half}"
    lines = [
        f"### {heading}",
        "",
        f"{'':<18} │ {'Gap, points':^{len(half) - 1}} │ {'Rank corr.':^{len(half) - 1}}",
        header,
        "─" * len(header),
    ]
    for label, column in SCORES.items():
        rng = np.random.default_rng(comparison.SEED)
        points, draws = [], np.zeros((comparison.DRAWS, 2))
        for period in tu.PERIODS:
            sums = order_in_month(trades, column, period)
            points.append(gap_and_correlation(sums.sum(axis=0)))
            draws += gap_and_correlation(rng.multinomial(len(sums), np.full(len(sums), 1 / len(sums)), comparison.DRAWS) @ sums)
        low, high = np.quantile(draws / len(tu.PERIODS), [0.05, 0.95], axis=0)
        row = f"{label:<18}"
        for i, digits in ((0, 1), (1, 3)):
            values = [p[i] for p in points]
            row += " │" + "".join(f" {v:>+9.{digits}f}" for v in values)
            row += f" {np.mean(values):>+8.{digits}f} {low[i]:>+6.{digits}f} to {high[i]:>+5.{digits}f}"
        lines.append(row)
    return [*lines, ""]


def same_number(trades: pl.DataFrame, score: str) -> pl.DataFrame:
    """The trades another score would keep, as many in each period as the current limit does.

    Args:
        trades: One arm's trades
        score: Column of the score
    """
    kept = []
    for number, period in enumerate(tu.PERIODS):
        t = in_period(trades, period).sort("date", "symbol")
        n = t.filter(pl.col("ranking") >= qm.MIN_RANKING).height
        shuffled = t.sample(fraction=1.0, shuffle=True, seed=comparison.SEED + number)
        kept.append(shuffled.sort(score, descending=True, maintain_order=True).head(n))
    return pl.concat(kept)


def versus_month(trades: pl.DataFrame, chosen: pl.DataFrame, period: tu.Period) -> float:
    """Mean trade of a selection minus that of all signals of the same months, in points.

    Args:
        trades: One arm's trades
        chosen: The selection
        period: First and last signal date
    """
    month = pl.col("date").dt.truncate("1mo").alias("month")
    everyone = in_period(trades, period).group_by(month).agg(pl.col("ret").mean().alias("month_ret"))
    t = in_period(chosen, period).with_columns(month).join(everyone, on="month")
    return float((t["ret"] - t["month_ret"]).to_numpy().mean()) * 100


def month_table(trades: pl.DataFrame, versions: list[tuple[str, pl.DataFrame]], heading: str) -> list[str]:
    """What each selection adds within the months it trades in.

    Args:
        trades: One arm's trades
        versions: (label, selection) per row
        heading: Text of the `###` heading
    """
    header = f"{'vs month':<18}" + "".join(f" {f'{first.year}-{last.year}':>10}" for first, last in tu.PERIODS)
    rows = [f"{label:<18}" + "".join(f" {versus_month(trades, chosen, p):>+10.1f}" for p in tu.PERIODS) for label, chosen in versions]
    return [f"### {heading}", "", header, "─" * len(header), *rows, ""]


def arm_tables(arm: cohorts.Arm, trades: pl.DataFrame) -> list[str]:
    """All tables of one arm.

    Args:
        arm: The algorithm variant
        trades: Its trades without the ranking limit
    """
    lines: list[str] = []
    for period in tu.PERIODS:
        everyone = [("all", cohorts.returns(in_period(trades, period)))]
        lines += cohorts.render_table(
            f"{arm.label}: fifths by score, {tu.period_label(period)}", fifths(trades, period), everyone, label_header="Group"
        )
    lines += order_table(trades, f"{arm.label}: order within a month")
    base = trades.filter(pl.col("ranking") >= qm.MIN_RANKING)
    gates = [("no limit", trades), *((f">= {n}", trades.filter(pl.col("ranking") >= n)) for n in LIMITS)]
    others = [(label, same_number(trades, column)) for label, column in SCORES.items() if column != "ranking"]
    limits, scores = f"{arm.label}: limits (now: at least {qm.MIN_RANKING})", f"{arm.label}: other scores, same number of trades"
    lines += comparison.tables(base, [(limits, *g) for g in gates] + [(scores, *o) for o in others])
    return lines + month_table(
        trades, [(comparison.CURRENT, base), *gates[1:], *others], f"{arm.label}: what the selection adds by picking stocks"
    )


def check_tables(narrow: pl.DataFrame, wide: pl.DataFrame) -> list[str]:
    """The two checks added after the first run.

    Args:
        narrow: Trades of the 12% distance without the ranking limit
        wide: Trades of the 20% distance without the ranking limit
    """
    passes, not_2020 = pl.col("ranking") >= qm.MIN_RANKING, pl.col("date").dt.year() != 2020
    limit = f"limit {qm.MIN_RANKING}"
    lines: list[str] = []
    for note, condition in (("", pl.lit(True)), (", without 2020", not_2020)):
        n, w = narrow.filter(condition), wide.filter(condition)
        heading = f"Distance and limit together (now: 12%, {limit}){note}"
        versions = [("12%, no limit", n), (f"20%, {limit}", w.filter(passes)), ("20%, no limit", w)]
        lines += comparison.tables(n.filter(passes), [(heading, *v) for v in versions])
    for arm, trades in zip(ARMS, (narrow, wide), strict=True):
        lines += order_table(trades.filter(not_2020), f"{arm.label}: order within a month, without 2020")
    return lines


def main() -> None:
    setup_logging()
    config = config_table(CONFIG_ROWS)
    print(config, flush=True)
    narrow, wide = run_arms(tu.load_cache())
    lines = arm_tables(ARMS[0], narrow) + arm_tables(ARMS[1], wide) + check_tables(narrow, wide)
    print("\n".join(lines))
    cohorts.write_result(RESULT_PATH, "Qullamaggie Ranking With Delisted Stocks", config, lines, results_intro=INTRO)


if __name__ == "__main__":
    main()
