#!/usr/bin/env python3
"""
Entry rules on the universe with delisted stocks: every rule of bk50d_s12_v2.0 against other versions of it.

The entry rules were chosen on today's large stocks, which leaves out most companies that failed or
were taken over. This study changes one rule at a time on the stocks that traded enough on the signal
date, delisted ones included. Unlike a cohort table, every version raises its signals from scratch: a
rule comes before the 30-day cooldown, so changing it also changes which later signals count.

A rule may change only if another version is better in all three periods (`Better`, by mean trade and
by Sortino). With this many versions some pass by luck: about one in eight if nothing mattered. The
`Range` column guards against that. It is the 90% range of the mean trade's difference, averaged over
the periods, from resampling whole months, since trades of the same month rise and fall together.

The volume rule counts shares after later splits, which looks ahead: a stock that falls and then
merges its shares ends up with a small volume in the past. A second volume table therefore counts the
shares really traded at the time. It was added after the first run, to check the first table.

The stocks come from the local copy of turtlex.research.traded_universe.
"""

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import polars as pl

from turtlex.common.report import config_table
from turtlex.config.logging import setup_logging
from turtlex.research import cohorts, comparison
from turtlex.research import qullamaggie as qm
from turtlex.research import traded_universe as tu

BASELINE = cohorts.STANDARD_ARMS[-1]  # s12

RESULT_PATH = Path(__file__).parent.parent / "docs" / "research" / "result-qullamaggie-rules-delisted.md"


@dataclass(frozen=True)
class Version:
    """One version of one entry rule.

    Attributes:
        rule: The rule it changes, the heading of its table
        label: What it does instead
        drop: Names from `qm.entry_filters` it removes
        extra: Conditions it adds, usually the dropped filter with another limit
        sma_thresh: Minimum fraction above the 50-day SMA
        market_days: Days of SPY's average in the regime gate; the baseline's 200 when None
    """

    rule: str
    label: str
    drop: tuple[str, ...] = ()
    extra: tuple[pl.Expr, ...] = field(default=(), compare=False)
    sma_thresh: float = BASELINE.sma_thresh
    market_days: int | None = None


def limits(rule: str, name: str, column: str, values: dict[str, float], *, minimum: bool) -> list[Version]:
    """Versions of a rule that is one limit on one column, first the one without it.

    Args:
        rule: Heading of the table
        name: The rule's name in `qm.entry_filters`
        column: The column it limits
        values: Label -> limit
        minimum: Whether the column must reach the limit rather than stay below it
    """
    col = pl.col(column)
    other = [Version(rule, label, (name,), (col >= v if minimum else col < v,)) for label, v in values.items()]
    return [Version(rule, "no limit", (name,), (col.is_not_null(),)), *other]


CURRENT = Version("", comparison.CURRENT)
PRICE = pl.col("raw_close")
VERSIONS = (
    *(
        Version("Distance above the 50-day average (now: more than 12%)", f"> {t}%", sma_thresh=t / 100)
        for t in (0, 5, 10, 14, 16, 20, 25, 30)
    ),
    *limits("RSI(14) (now: below 70)", "rsi", "rsi14", {"< 60": 60, "< 65": 65, "< 75": 75, "< 80": 80}, minimum=False),
    *limits(
        "ADR%(20) (now: at least 3%)",
        "adr_min",
        "adr_pct",
        {">= 2.5%": 0.025, ">= 3.5%": 0.035, ">= 4%": 0.04, ">= 5%": 0.05},
        minimum=True,
    ),
    *limits(
        "ADR(10) / ADR(50) (now: below 90%)", "adr_change", "adr_pct_change", {"< 70%": 0.7, "< 80%": 0.8, "< 100%": 1.0}, minimum=False
    ),
    *limits("12-month return (now: below 100%)", "roc", "roc_252d", {"< 50%": 0.5, "< 75%": 0.75, "< 150%": 1.5}, minimum=False),
    *limits("Volume / 50-day average (now: below 2)", "vol_surge", "_surge", {"< 1": 1.0, "< 1.5": 1.5, "< 3": 3.0}, minimum=False),
    Version("Price (now: $5 to $250)", "no limit", ("price",)),
    Version("Price (now: $5 to $250)", "> $5", ("price",), (PRICE > qm.MIN_PRICE,)),
    Version("Price (now: $5 to $250)", "$10 to $250", (), (PRICE > 10,)),
    Version("Price (now: $5 to $250)", "$20 to $250", (), (PRICE > 20,)),
    *limits("20-day average volume (now: at least 100K)", "avg_vol", "avg_vol_20", {">= 500K": 500_000, ">= 1M": 1_000_000}, minimum=True),
    *(
        Version("20-day average volume in shares really traded at the time", label, ("avg_vol",), (pl.col("_real_vol_20") >= v,))
        for label, v in ((">= 100K", 100_000), (">= 500K", 500_000), (">= 1M", 1_000_000))
    ),
    Version("SPY above its average (now: 200 days)", "no limit", ("regime",)),
    *(Version("SPY above its average (now: 200 days)", f"{n} days", market_days=n) for n in (50, 100, 150, 250, 300)),
)

CONFIG_ROWS = cohorts.traded_config_rows(
    cohorts.config_rows(
        {
            "Cohorts": f"{BASELINE.label} ({qm.HOLD_CAL}d), one rule changed at a time",
            "Fixed filters": "all other rules of the baseline: distance>12%, RSI<70, ADR>=3.0%, ADR_change<90%, "
            "roc_12m<100%, vol_surge<2.0x",
            "Period": "",
            "Versions": f"**{len(VERSIONS)}**, fixed before the first run except the check of the volume rule in shares really traded",
            "Range": f"90% range from {comparison.DRAWS:,} draws of whole months",
        }
    )
)

INTRO = f"""Every row is a full run with one rule changed. {comparison.LEGEND}
The volume rule counts shares after later splits, so it knows which stocks later merged their shares, mostly
losers. Judge a volume limit by the table with the shares really traded at the time.

"""


def market_dates(stocks: tu.TradedUniverse, days: int) -> set[date]:
    """Dates on which SPY closed above its average of the `days` days before.

    Args:
        stocks: The cached universe
        days: Length of the average in trading days
    """
    average = pl.col("raw_close").shift(1).rolling_mean(days, min_samples=days)
    return set(stocks.market.filter(pl.col("raw_close") > average)["date"])


def run_versions(stocks: tu.TradedUniverse, versions: tuple[Version, ...]) -> list[pl.DataFrame]:
    """Raise every version's trades over all periods.

    Args:
        stocks: The cached universe
        versions: The versions to run

    Returns:
        One frame per version with date, ret and spy_ret.
    """
    bull = {None: stocks.bull_dates} | {v.market_days: market_dates(stocks, v.market_days) for v in versions if v.market_days}
    found: list[list[pl.DataFrame]] = [[] for _ in versions]
    for part in stocks.parts():
        real_volume = pl.col("volume") * pl.col("adj_close") / pl.col("raw_close")  # undoes later splits
        df = qm.add_indicators(part).with_columns(
            (pl.col("volume") / pl.col("avg_vol_50")).alias("_surge"),
            real_volume.shift(1).rolling_mean(20, min_samples=20).over("symbol").alias("_real_vol_20"),
        )
        for version, trades in zip(versions, found, strict=True):
            t = cohorts.traded_part_trades(
                df, bull[version.market_days], version.sma_thresh, stocks.days[-1], drop=version.drop, extra=version.extra
            )
            trades.append(t.select("date", "entry_date", "ret"))
    return [tu.add_market_return(pl.concat(trades), stocks.market) for trades in found]


def main() -> None:
    setup_logging()
    config = config_table(CONFIG_ROWS)
    print(config, flush=True)
    base, *others = run_versions(tu.load_cache(), (CURRENT, *VERSIONS))
    lines = comparison.tables(base, [(version.rule, version.label, trades) for version, trades in zip(VERSIONS, others, strict=True)])
    print("\n".join(lines))
    cohorts.write_result(RESULT_PATH, "Qullamaggie Entry Rules With Delisted Stocks", config, lines, results_intro=INTRO)


if __name__ == "__main__":
    main()
