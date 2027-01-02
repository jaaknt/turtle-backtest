#!/usr/bin/env python3
"""
Entry rules on the universe with delisted stocks: every rule of the baseline bk50d_s20_v3.5 against other versions of it.

The entry rules were chosen on today's large stocks, which leaves out most companies that failed or
were taken over. This study changes one rule at a time on the stocks that traded enough on the signal
date, delisted ones included. Unlike a cohort table, every version raises its signals from scratch: a
rule comes before the 30-day cooldown, so changing it also changes which later signals count.

A rule may change only if another version is better in all three periods (`Better`, by mean trade and
by Sortino). With this many versions some pass by luck: about one in eight if nothing mattered. The
`Range` column guards against that. It is the 90% range of the mean trade's difference, averaged over
the periods, from resampling whole months, since trades of the same month rise and fall together.

Until 2027-01-01 this changed the rules of bk50d_s12_v2.0; that result is docs/research/result-qullamaggie-rules-delisted.md.
The tables of the company checks and the traded value are new, because v2.0 had neither rule.

The stocks come from the local copy of turtlex.research.traded_universe, the company checks from download-sec-reports.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import polars as pl

from turtlex.cli.common import load_company_reports
from turtlex.common.report import config_table
from turtlex.config.logging import setup_logging
from turtlex.config.settings import Settings
from turtlex.model import CompanyChecks
from turtlex.research import baseline, cohorts, comparison
from turtlex.research import qullamaggie as qm
from turtlex.research import traded_universe as tu

PASSED = CompanyChecks(date.min, 1.0, 0.0)  # what a version reports for a company it lets through

RESULT_PATH = Path(__file__).parent.parent / "docs" / "research" / f"result-qullamaggie-rules-delisted-{baseline.VERSION}.md"


@dataclass(frozen=True)
class Version:
    """One version of one entry rule.

    Attributes:
        rule: The rule it changes, the heading of its table
        label: What it does instead
        drop: Names from `qm.entry_filters` it removes
        extra: Conditions it adds, usually the dropped filter with another limit
        sma_thresh: Minimum fraction above the 50-day SMA
        traded_value: Factor on the baseline's traded value limits, at least 0.5 (`baseline.traded_enough`)
        largest: Instead of those limits, how many of the day's most traded stocks may be bought; None for the limits
        market_days: Days of SPY's average in the regime gate; the baseline's 200 when None
        company: Whether a company may be bought, given its checks (None when it has no report); both must pass when None
    """

    rule: str
    label: str
    drop: tuple[str, ...] = ()
    extra: tuple[pl.Expr, ...] = field(default=(), compare=False)
    sma_thresh: float = qm.SMA_THRESH
    traded_value: float = 1.0
    largest: int | None = None
    market_days: int | None = None
    company: Callable[[CompanyChecks | None], bool] | None = None

    @property
    def size(self) -> pl.Expr:
        """The size filter; `largest` needs the columns of `tu.largest_limits`."""
        if self.largest is None:
            return baseline.traded_enough(self.traded_value)
        return pl.col("traded_value") >= pl.col(f"largest_{self.largest}")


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
LONGER_HIGHS = (30, 50, 100, 252)  # a shorter one would need more rows than `run_versions` keeps
COMPANY_RULES: dict[str, Callable[[CompanyChecks | None], bool]] = {
    "no checks": lambda c: True,
    "cash flow only": lambda c: c is not None and c.cash_flow_ok is True,
    "shares only": lambda c: c is not None and c.no_dilution_ok is True,
    "unknown passes": lambda c: c is None or (c.cash_flow_ok is not False and c.no_dilution_ok is not False),
}
VERSIONS = (
    *(
        Version("Distance above the 50-day average (now: at least 20%)", f">= {t}%", sma_thresh=t / 100)
        for t in (0, 5, 10, 12, 14, 16, 25, 30)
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
    *limits(
        "12-month return (now: below 200%)",
        "roc",
        "roc_252d",
        {"< 50%": 0.5, "< 75%": 0.75, "< 100%": 1.0, "< 150%": 1.5, "< 250%": 2.5, "< 300%": 3.0},
        minimum=False,
    ),
    *limits("Volume / 50-day average (now: below 2)", "vol_surge", "_surge", {"< 1": 1.0, "< 1.5": 1.5, "< 3": 3.0}, minimum=False),
    *(
        Version(
            f"Close above the highest close (now: of {qm.BASELINE_BREAKOUT_DAYS} days)",
            f"{n} days",
            extra=(pl.col("adj_close") > pl.col(f"_high_{n}"),),
        )
        for n in LONGER_HIGHS
    ),
    Version("Price (now: no limit)", "> $5", extra=(PRICE > qm.MIN_PRICE,)),
    Version("Price (now: no limit)", "< $250", extra=(PRICE < qm.MAX_PRICE,)),
    *(Version("Price (now: no limit)", f"${n} to $250", extra=(PRICE > n, PRICE < qm.MAX_PRICE)) for n in (5, 10, 20)),
    *(Version("Traded value a day (now: $20M / $24M / $30M)", f">= {n:g} times", traded_value=n) for n in (0.5, 0.75, 1.5, 2)),
    *(Version("Most traded stocks of the day (now: $20M / $24M / $30M)", f"top {n}", largest=n) for n in (1000, 1300, 1500, 1800)),
    Version("SPY above its average (now: 200 days)", "no limit", ("regime",)),
    *(Version("SPY above its average (now: 200 days)", f"{n} days", market_days=n) for n in (50, 100, 150, 250, 300)),
    *(Version("Company checks (now: both must pass, unknown fails)", label, company=allowed) for label, allowed in COMPANY_RULES.items()),
)

CONFIG_ROWS = cohorts.traded_config_rows(
    cohorts.config_rows(
        {
            "Cohorts": f"{baseline.LABEL} ({qm.HOLD_CAL}d), one rule changed at a time",
            "Fixed filters": f"all other rules of the baseline: {qm.BASELINE_BREAKOUT_DAYS}-day high, distance>=20%, RSI<70, ADR>=3.0%, "
            f"ADR_change<90%, vol_surge<2.0x, roc_12m<{qm.BASELINE_ROC_CAP:.0%}",
            "Period": "",
            "Ranking gate": "not applied",
            "Price range": "no limit",
            "Min avg vol (20d)": "no limit",
            "Company checks": "cash flow of 12 months > 0, shares up < 5% over a year, unknown fails",
            "Versions": f"**{len(VERSIONS)}**, fixed before this run",
            "Range": f"90% range from {comparison.DRAWS:,} draws of whole months",
        }
    ),
    baseline.LIMITS_TEXT,
)

INTRO = f"""Every row is a full run with one rule changed. {comparison.LEGEND}
A Sortino needs at least 5 losing trades; below that it shows n/a and counts as not better. A version with so few trades in
a period that some draws have none gets no range.

The first period has few trades, so its figures depend much on luck, and both company checks, the traded value
limits, the 20-day high and the limit on the 12-month return were chosen, and the price limit dropped, after seeing the results
from 2016 on.

"Most traded stocks of the day" replaces the dollar limits by a fixed number of stocks, those with the highest median traded
value over the 50 days before. It was added later, after similar numbers had been tried. The local price copy lacks
stocks that never reached $10M a day, so in the early years the two largest versions hold up to 5% more stocks than their
name says.

"""


def market_dates(stocks: tu.TradedUniverse, days: int) -> set[date]:
    """Dates on which SPY closed above its average of the `days` days before.

    Args:
        stocks: The cached universe
        days: Length of the average in trading days
    """
    average = pl.col("raw_close").shift(1).rolling_mean(days, min_samples=days)
    return set(stocks.market.filter(pl.col("raw_close") > average)["date"])


def company_filter(version: Version, company_checks: baseline.Checks) -> baseline.Checks:
    """The company checks as a version applies them.

    Args:
        version: The version
        company_checks: Returns the checks of a ticker as known on a date, None when unknown

    Returns:
        The same checks, or for a version with its own rule PASSED for a company it lets through and None for any other.
    """
    allowed = version.company
    if allowed is None:
        return company_checks
    return lambda symbol, day: PASSED if allowed(company_checks(symbol, day)) else None


def run_versions(stocks: tu.TradedUniverse, versions: tuple[Version, ...], company_checks: baseline.Checks) -> list[pl.DataFrame]:
    """Raise every version's trades over all periods.

    Args:
        stocks: The cached universe
        versions: The versions to run
        company_checks: Returns the checks of a ticker as known on a date, None when unknown

    Returns:
        One frame per version with date, ret and spy_ret.
    """
    bull = {None: stocks.bull_dates} | {v.market_days: market_dates(stocks, v.market_days) for v in versions if v.market_days}
    largest = {v.largest for v in versions if v.largest}
    largest_limits = tu.largest_limits(stocks, largest)
    large = pl.any_horizontal(tu.traded_enough(), *(pl.col("traded_value") >= pl.col(f"largest_{n}") for n in largest))
    found: list[list[pl.DataFrame]] = [[] for _ in versions]
    for part in stocks.parts():
        last_close = pl.col("adj_close").shift(1)
        df = qm.add_indicators(part).with_columns(
            (pl.col("volume") / pl.col("avg_vol_50")).alias("_surge"),
            *(last_close.rolling_max(n, min_samples=n).over("symbol").alias(f"_high_{n}") for n in LONGER_HIGHS),
        )
        # No version buys below the 20-day high or a stock below both the universe's limits and the largest ones,
        # and what a breakout returned is the same in all of them
        breakouts = df.filter(baseline.BREAKOUT).join(largest_limits, on="date", how="left").filter(large)
        bought = cohorts.forward_returns(qm.resolve_entries(breakouts, df), df, stocks.days[-1]).select(
            "symbol", "date", "entry_date", "ret"
        )
        breakouts = breakouts.join(bought, on=["symbol", "date"], how="left")
        for version, trades in zip(versions, found, strict=True):
            signals = baseline.get_signals(
                breakouts,
                bull[version.market_days],
                tu.PERIODS[0][0],
                company_filter(version, company_checks),
                version.sma_thresh,
                version.drop,
                pl.all_horizontal(version.size, *version.extra),
            )
            completed = signals.filter(pl.col("date") <= tu.PERIODS[-1][1], pl.col("ret").is_not_null())
            trades.append(completed.select("date", "entry_date", "ret"))
    return [tu.add_market_return(pl.concat(trades), stocks.market) for trades in found]


def main() -> None:
    setup_logging()
    config = config_table(CONFIG_ROWS)
    print(config, flush=True)
    company_checks = load_company_reports(Settings.from_toml(), tu.PERIODS[-1][1]).checks
    base, *others = run_versions(tu.load_cache(), (CURRENT, *VERSIONS), company_checks)
    lines = comparison.tables(base, [(version.rule, version.label, trades) for version, trades in zip(VERSIONS, others, strict=True)])
    print("\n".join(lines))
    cohorts.write_result(RESULT_PATH, f"Entry Rules of {baseline.LABEL}, With Delisted Stocks", config, lines, results_intro=INTRO)


if __name__ == "__main__":
    main()
