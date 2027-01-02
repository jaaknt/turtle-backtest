#!/usr/bin/env python3
"""
Results of the baseline (bk50d_s20_v3.5) by the value one entry rule limits, with that rule removed: one document per rule.

The same tables as the `-delisted` cohort documents in docs/research/archive-v2/, which have them for the v2.0
algorithms. bk50d_s20_v2.0 is repeated here without its ranking gate, because the baseline has none, and because false prices
of 713 stocks were corrected after those runs.

Every signal is raised without the rule, so a signal the rule would reject also starts the 30-day cooldown. The `(kept)`
row therefore holds fewer trades than the version itself, which is the `all rules` row: up to a quarter fewer for the distance.

The stocks come from the local copy of turtlex.research.traded_universe, the company checks from
download-sec-reports. A company whose figures are unknown is no baseline signal; each document says how many trades that leaves out.
"""

from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

import polars as pl

from turtlex.cli.common import load_company_reports
from turtlex.common.report import config_table
from turtlex.config.logging import setup_logging
from turtlex.config.settings import Settings
from turtlex.research import baseline, cohorts, comparison
from turtlex.research import price_corrections as fixes
from turtlex.research import qullamaggie as qm
from turtlex.research import traded_universe as tu

V2 = cohorts.STANDARD_ARMS[0]  # s20
NO_DROP = "none"  # every rule applied
RESULT_DIR = Path(__file__).parent.parent / "docs" / "research"


@dataclass(frozen=True)
class Rule:
    """One entry rule and the cohorts of the value it limits.

    Attributes:
        name: Its name in `qm.entry_filters`
        file: Part of the result document's name
        title: What the cohorts go by, for the document's title
        column: Indicator column with the value
        variable: Description of the value
        edges: Limits between the cohorts, ascending; the first and last cohort are open
        kept_label: The values the rule lets through, as text
        baseline_label: The same for the baseline, if it has another limit than v2.0
        edge_format: Format of an edge in the cohort labels
        note: Text to add to the notes above the tables
    """

    name: str
    file: str
    title: str
    column: str
    variable: str
    edges: tuple[float, ...]
    kept_label: str
    edge_format: str = "g"
    note: str = ""
    baseline_label: str = ""

    def kept(self, label: str) -> tuple[str, pl.Expr]:
        """The values a version lets through, as text and as condition.

        Args:
            label: The version's label
        """
        limit = qm.entry_filters(set(), qm.SMA_THRESH)[self.name]
        if label == baseline.LABEL:
            return self.baseline_label or self.kept_label, baseline.OWN_FILTERS.get(self.name, limit)
        return self.kept_label, limit

    def groups(self) -> list[tuple[str, pl.Expr]]:
        """Label and condition of each cohort; together they hold every value once."""
        value = pl.col(self.column)
        text = [format(edge, self.edge_format) for edge in self.edges]
        return [
            (f"< {text[0]}", value < self.edges[0]),
            *(
                (f"{text[i]} to {text[i + 1]}", value.is_between(self.edges[i], self.edges[i + 1], closed="left"))
                for i in range(len(self.edges) - 1)
            ),
            (f">= {text[-1]}", value >= self.edges[-1]),
        ]


RULES = (
    Rule(
        name="price",
        file="price",
        title="Entry Price",
        column="raw_close",
        variable="raw close on the signal date, in dollars",
        edges=(5, 10, 20, 50, 100, 250, 700, 2000),
        kept_label=f"${qm.MIN_PRICE:g}-${qm.MAX_PRICE:g}",
        note=f"{baseline.VERSION} itself has no limit on the price, so its `all rules` row equals `ALL`. Only v2.0 has the limit.\n\n",
    ),
    Rule(
        name="adr_min",
        file="adr",
        title="ADR%",
        column="adr_pct",
        variable="adr_pct = mean((high - low) / low) over the previous 20 days (shift-1)",
        edges=(0.01, 0.02, 0.025, 0.03, 0.035, 0.04, 0.045, 0.05, 0.07, 0.08),
        kept_label=f">={qm.ADR_MIN:.0%}",
        edge_format=".1%",
    ),
    Rule(
        name="adr_change",
        file="adr-compression",
        title="ADR Compression",
        column="adr_pct_change",
        variable="compression = ADR%(10) / ADR%(50), over the days before the signal date (shift-1)",
        edges=(0.5, 0.7, 0.8, 0.9, 1.0, 1.3),
        kept_label=f"<{qm.ADR_CHANGE_CAP:g}",
    ),
    Rule(
        name="rsi",
        file="rsi",
        title="RSI(14)",
        column="rsi14",
        variable="RSI(14) of the day before the signal (shift-1)",
        edges=(40, 50, 60, 70, 75, 80, 90),
        kept_label=f"<{qm.RSI_CAP:g}",
    ),
    Rule(
        name="roc",
        file="roc",
        title="12-Month Return",
        column="roc_252d",
        variable="roc_252d = close / close[-252] - 1, on the signal date",
        edges=(-0.2, 0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 2.0, 3.0),
        kept_label=f"<{qm.ROC_CAP:.0%}",
        edge_format=".0%",
        baseline_label=f"<{qm.BASELINE_ROC_CAP:.0%}",
    ),
    Rule(
        name="vol_surge",
        file="vol-surge",
        title="Volume Surge",
        column="vol_surge_ratio",
        variable="vol_surge_ratio = volume on the signal date / its average over the 50 days before",
        edges=(0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.6, 2.0, 3.0, 4.0, 6.0),
        kept_label=f"<{qm.VOL_SURGE_MAX:g}x",
    ),
    Rule(
        name="sma_dist",
        file="pct-above-sma50",
        title="Distance Above the 50-Day SMA",
        column="pct_vs_sma50",
        variable="pct_vs_sma50 = close / mean(close[-51:-1]) - 1, on the signal date",
        edges=(0.05, 0.10, 0.12, 0.15, 0.17, 0.20, 0.25, 0.30, 0.40),
        kept_label=f">={qm.SMA_THRESH:.0%}",
        edge_format=".0%",
    ),
)


def intro(stocks: tu.TradedUniverse, trades: pl.DataFrame, company_checks: baseline.Checks) -> str:
    """The notes above the tables, with how often the company figures are unknown.

    Args:
        stocks: The cached universe
        trades: The trades of v2.0 with every rule, from `raise_trades`
        company_checks: Returns the checks of a ticker as known on a date, None when unknown
    """
    checks = [company_checks(fixes.company_ticker(symbol), day) for symbol, day in trades.select("symbol", "date").iter_rows()]
    known = [c is not None and c.passed is not None for c in checks]  # a report can lack one of the two figures
    trades = trades.with_columns(pl.Series("known", known, dtype=pl.Boolean))

    def unknown(group: pl.DataFrame) -> str:
        return f"{group.filter(~pl.col('known')).height / group.height:.0%} of {group.height:,}"

    listed = pl.col("symbol").is_in(list(stocks.listed))
    first = pl.col("date") <= tu.PERIODS[0][1]
    missing = cohorts.returns(trades, ~listed & ~pl.col("known")).mean()
    present = cohorts.returns(trades, ~listed & pl.col("known")).mean()
    last_entry = tu.DATA_END - timedelta(days=qm.HOLD_CAL)
    return f"""Only completed trades count. The prices end on {tu.DATA_END}, so those bought after {last_entry} are missing.

The `(kept)` row isn't the version itself: without the rule, a signal it would reject also starts the 30-day cooldown and
can suppress a later one that passes. `all rules` is the version with the rule in place.

{baseline.VERSION} leaves out companies with an unknown figure. Of the v2.0 trades below, that is {unknown(trades.filter(listed))} in stocks
still listed, {unknown(trades.filter(~listed))} in stocks delisted since, and {unknown(trades.filter(first))} in the first period.
The delisted ones without both figures returned {missing:+.0%} on average, those with figures {present:+.0%}, so part of the lead of
{baseline.VERSION} over v2.0 can come from figures that are missing rather than bad.

"""


def config(rule: Rule) -> str:
    """The configuration table of one rule's document.

    Args:
        rule: The rule under study
    """
    fixed = {
        "rsi": f"RSI<{qm.RSI_CAP:g}",
        "adr_min": f"ADR>={qm.ADR_MIN:.1%}",
        "adr_change": f"ADR_change<{qm.ADR_CHANGE_CAP:.0%}",
        "roc": comparison.ROC_LIMIT,
        "vol_surge": f"vol_surge<{qm.VOL_SURGE_MAX}x",
    }
    studied = f"{rule.baseline_label} ({baseline.VERSION}) or {rule.kept_label} (v2.0)" if rule.baseline_label else rule.kept_label
    rows: dict[str, str | None] = {
        "Cohorts": f"{baseline.LABEL}, {V2.label} ({qm.HOLD_CAL}d)",
        "Cohort variable": rule.variable,
        "Filter under study": f"**{studied} — removed; returns as the `(kept)` row**",
        "Company checks": f"{baseline.VERSION} only: cash flow of 12 months > 0, shares up < 5% over a year, unknown fails",
        "Fixed filters": ", ".join(text for name, text in fixed.items() if name != rule.name) + " (no tight_range)",
        "Breakout": f"close above the highest close of {qm.BASELINE_BREAKOUT_DAYS} days ({baseline.VERSION}) or 50 days (v2.0)",
        "Ranking gate": "not applied",
        "Price range": comparison.PRICE_LIMIT,
        "Min avg vol (20d)": comparison.SHARE_LIMIT,
    }
    if rule.name == "price":
        rows["Price range"] = "**v2.0 only, removed — this is the cohort variable**"
    return config_table(cohorts.traded_config_rows(cohorts.config_rows(rows), comparison.TRADED_VALUE_TEXT))


def raise_trades(stocks: tu.TradedUniverse, company_checks: baseline.Checks) -> dict[tuple[str, str], pl.DataFrame]:
    """Raise the completed trades of both versions, once with every rule and once without each of `RULES`.

    Args:
        stocks: The cached universe
        company_checks: Returns the checks of a ticker as known on a date, None when unknown

    Returns:
        (name of the dropped rule or `NO_DROP`, version label) -> trades with symbol, date, entry_date, ret and
        the columns the rules and their filters read.
    """
    start, end = tu.PERIODS[0][0], tu.PERIODS[-1][1]
    data_end = stocks.days[-1]
    names = [NO_DROP, *(rule.name for rule in RULES)]
    # The volume filter reads volume and avg_vol_50 instead of its rule's column
    columns = ["symbol", "date", "entry_date", "ret", *(rule.column for rule in RULES), "volume", "avg_vol_50"]
    found: dict[tuple[str, str], list[pl.DataFrame]] = {(name, label): [] for name in names for label in (baseline.LABEL, V2.label)}
    for part in stocks.parts():
        df = qm.add_indicators(part).with_columns((pl.col("volume") / pl.col("avg_vol_50")).alias("vol_surge_ratio"))
        for name in names:
            drop = () if name == NO_DROP else (name,)
            if name in baseline.NOT_USED:
                v3 = found[NO_DROP, baseline.LABEL][-1]  # the baseline has no such rule
            else:
                signals = baseline.get_signals(df, stocks.bull_dates, start, company_checks, drop=drop).filter(pl.col("date") <= end)
                v3 = cohorts.forward_returns(qm.resolve_entries(signals, df), df, data_end)
            v2 = cohorts.traded_part_trades(df, stocks.bull_dates, V2.sma_thresh, data_end, drop=drop, gated=False)
            for label, trades in ((baseline.LABEL, v3), (V2.label, v2)):
                found[name, label].append(trades.select(columns))
    return {key: pl.concat(trades) for key, trades in found.items()}


def tables(rule: Rule, label: str, trades: pl.DataFrame, all_rules: pl.DataFrame) -> list[str]:
    """Render one version's tables for a rule, one per period.

    Args:
        rule: The rule under study
        label: The version's label
        trades: Its trades without the rule, from `raise_trades`
        all_rules: Its trades with every rule
    """
    kept_label, kept = rule.kept(label)
    lines: list[str] = []
    for period in tu.PERIODS:
        inside = trades.filter(pl.col("date").is_between(*period))
        groups = [(name, cohorts.returns(inside, condition)) for name, condition in rule.groups()]
        footer = [
            ("ALL", cohorts.returns(inside)),
            (f"{kept_label} (kept)", cohorts.returns(inside, kept)),
            ("all rules", cohorts.returns(all_rules, pl.col("date").is_between(*period))),
        ]
        lines += cohorts.render_table(f"{label}, {tu.period_label(period)}", groups, footer)
    return lines


def main() -> None:
    setup_logging()
    reports = load_company_reports(Settings.from_toml(), tu.PERIODS[-1][1])
    stocks = tu.load_cache()
    trades = raise_trades(stocks, reports.checks)
    notes = intro(stocks, trades[NO_DROP, V2.label], reports.checks)
    for rule in RULES:
        lines = [
            line for label in (baseline.LABEL, V2.label) for line in tables(rule, label, trades[rule.name, label], trades[NO_DROP, label])
        ]
        path = RESULT_DIR / f"qullamaggie-cohort-{rule.file}-{baseline.VERSION}.md"
        cohorts.write_result(
            path,
            f"{rule.title} of {baseline.LABEL}, With Delisted Stocks",
            config(rule),
            lines,
            results_intro=notes + rule.note,
        )


if __name__ == "__main__":
    main()
