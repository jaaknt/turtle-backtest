#!/usr/bin/env python3
"""
Which entry filters of bk50d_s12_v2.0 help to beat SPY once delisted stocks are included?

scripts/qullamaggie-rules-delisted.py compared 46 settings with the current rules by mean trade. This study asks
a different question of every filter: does the lead over SPY shrink when it is removed? It also covers the
50-day breakout and the 30-day cooldown, which no study with delisted stocks had varied, and repeats everything
without the ranking limit, which at 12% works as a hidden distance rule and can hide what a filter does.

Fixed before the first run:

- A trade's lead is its return minus SPY's over the same days. A version's lead is the mean of its trades in
  each period, averaged over the three periods, so that 2020 with its many signals doesn't decide alone.
- Removing a filter lowers the lead and the whole 90% range of the difference is below 0: the filter HELPS.
  The lead falls, but the range includes 0: UNCLEAR, and it stays. The lead doesn't fall: DROP.
- All filters to drop are removed together from each starting point. The result has to meet the six conditions of
  docs/research/test-rules.md, with idle cash in SPY. Its similar settings are the same version with one of the
  dropped filters put back.
- 2001-2009 isn't touched. The versions here add to the more than 50 already tried on 2010-2025.

The volume rule of v2.0 is counted in shares really traded, as a live scan would have seen them: the stored volume is adjusted for
later splits, so it knows which stocks later merged their shares.
"""

import importlib.util
import sys
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from pathlib import Path
from types import ModuleType

import numpy as np
import polars as pl

from turtlex.common.report import config_table
from turtlex.config.logging import setup_logging
from turtlex.research import cohorts, comparison
from turtlex.research import qullamaggie as qm
from turtlex.research import traded_universe as tu

RESULT_PATH = Path(__file__).parent.parent / "docs" / "research" / "result-qullamaggie-filter-check.md"
WORKERS = 3
NO_DISTANCE = -1.0  # no price is 100% below its average


@dataclass(frozen=True)
class Rules:
    """One set of entry rules.

    Attributes:
        label: Name in the tables
        above: Minimum distance above the 50-day average
        gated: Whether the ranking has to reach qm.MIN_RANKING
        cooldown: Calendar days without a new signal of the same stock
        drop: Names from `qm.entry_filters` that are left out
        extra: Conditions that are added
    """

    label: str
    above: float
    gated: bool
    cooldown: int = qm.COOLDOWN_DAYS
    drop: frozenset[str] = frozenset()
    extra: tuple[pl.Expr, ...] = field(default=(), compare=False)

    def without(self, name: str) -> Rules:
        """The same rules with one filter removed.

        Args:
            name: Key of `FILTERS`
        """
        if name == "sma_dist":
            return replace(self, above=NO_DISTANCE)
        if name == "ranking":
            return replace(self, gated=False)
        if name == "cooldown":
            return replace(self, cooldown=0)
        return replace(self, drop=self.drop | {name})


# Name -> description. All but the last two are names of `qm.entry_filters`.
FILTERS = {
    "breakout": "50-day high",
    "sma_dist": "distance over SMA50",
    "rsi": "RSI below 70",
    "adr_min": "ADR at least 3%",
    "adr_change": "ADR(10)/ADR(50) < 90%",
    "roc": "12-month return < 100%",
    "vol_surge": "volume < 2x average",
    "avg_vol": "100K shares a day",
    "price": "price $5 to $250",
    "regime": "SPY over 200-day avg",
    "cooldown": "30-day cooldown",
    "ranking": "ranking at least 44",
}
NOW = Rules("Rules now: 12%, ranking at least 44", 0.12, gated=True)
SIMPLE = Rules("20%, no ranking limit", 0.20, gated=False)
BASES = (NOW, SIMPLE)
UNRANKED = Rules("12%, no ranking limit", 0.12, gated=False)

HIGH = "_high_{}"
UNTESTED = {
    "20-day high": {"drop": frozenset({"breakout"}), "extra": (pl.col("adj_close") > pl.col(HIGH.format(20)),)},
    "100-day high": {"drop": frozenset({"breakout"}), "extra": (pl.col("adj_close") > pl.col(HIGH.format(100)),)},
    "252-day high": {"drop": frozenset({"breakout"}), "extra": (pl.col("adj_close") > pl.col(HIGH.format(252)),)},
    "cooldown 10 days": {"cooldown": 10},
    "cooldown 90 days": {"cooldown": 90},
    "cooldown 366 days": {"cooldown": 366},
}

# Filter -> (column, bucket edges, unit factor, description of what the rule lets through)
BUCKETS: dict[str, tuple[str, tuple[float, ...], float, str]] = {
    "breakout": ("_over_high", (-0.10, -0.05, 0, 0.01, 0.02, 0.05), 100, "close above the 50-day high, in %; now: above 0"),
    "sma_dist": ("pct_vs_sma50", (0, 0.05, 0.10, 0.12, 0.16, 0.20, 0.25, 0.30), 100, "distance over SMA50, in %; now: 12 and more"),
    "rsi": ("rsi14", (40, 50, 60, 70, 80), 1, "RSI(14); now: below 70"),
    "adr_min": ("adr_pct", (0.02, 0.025, 0.03, 0.035, 0.04, 0.05, 0.07), 100, "ADR(20), in %; now: 3 and more"),
    "adr_change": ("adr_pct_change", (0.7, 0.8, 0.9, 1.0, 1.2), 100, "ADR(10)/ADR(50), in %; now: below 90"),
    "roc": ("roc_252d", (-0.25, 0, 0.25, 0.5, 1.0, 1.5), 100, "12-month return, in %; now: below 100"),
    "vol_surge": ("_surge", (0.75, 1, 1.5, 2, 3, 5), 1, "volume / 50-day average; now: below 2"),
    "avg_vol": ("_real_vol_20", (250_000, 500_000, 1_000_000, 2_000_000, 5_000_000), 1e-6, "million shares a day; now: 0.1 and more"),
    "price": ("raw_close", (5, 10, 20, 50, 100, 250), 1, "price in $; now: 5 to 250"),
    "regime": ("_spy_over", (-0.10, -0.05, 0, 0.05, 0.10), 100, "SPY over its 200-day average, in %; now: above 0"),
    "ranking": ("ranking", (30, 37, 44, 51, 58, 70), 1, "ranking; now: 44 and more"),
}

CONFIG_ROWS = cohorts.traded_config_rows(
    [
        ("Algorithm", "bk50d_s12_v2.0, and the same at 20% without the ranking limit"),
        ("Period", ""),
        ("Entry", "next trading day's split/dividend-adjusted open"),
        ("Hold", qm.HOLD_TEXT),
        ("Lead", "**a trade's return minus SPY's over the same days, dividends included; no costs per trade**"),
        ("Portfolio", "120 runs, 3% per trade, **idle cash in SPY, costs of 0.25% per buy and sale**, as in result-beat-spy.md"),
        ("Volume rule", "**in shares really traded at the time**, not adjusted for later splits"),
        ("Universe", ""),
        ("Range", f"90% range from {comparison.DRAWS:,} draws of whole months"),
    ]
)

INTRO = """All figures are leads over SPY: a trade's return minus SPY's over the same days, in points. *Average* gives each
of the three periods the same weight, *no 2020* leaves out the signals of that year.

- **Diff:** the average lead minus that of the first row, with its 90% range. Below 0 means the removed filter was useful.
- **Verdict:** *helps* if the whole range is below 0, *unclear* if only the difference is, *drop* if the lead doesn't fall.
- **Portf.:** the yearly lead over SPY of a whole portfolio with idle cash in SPY, after costs.

"""


def simulator() -> ModuleType:
    """The portfolio simulator of scripts/beat-spy.py, whose file name can't be imported directly."""
    spec = importlib.util.spec_from_file_location("beat_spy", Path(__file__).with_name("beat-spy.py"))
    if spec is None or spec.loader is None:
        raise ImportError("scripts/beat-spy.py is missing")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # its dataclasses look their module up while it loads
    spec.loader.exec_module(module)
    return module


def prepare(part: pl.DataFrame, market: pl.DataFrame) -> pl.DataFrame:
    """Add every column a filter, version or bucket reads.

    Args:
        part: Bars of one part of the universe
        market: SPY's date and `_spy_over`, its distance over the 200-day average
    """
    close = pl.col("adj_close")
    real_volume = pl.col("volume") * close / pl.col("raw_close")
    return (
        qm.add_indicators(part)
        .with_columns(
            (pl.col("volume") / pl.col("avg_vol_50")).alias("_surge"),
            (close / pl.col("max_c_50d") - 1).alias("_over_high"),
            real_volume.shift(1).rolling_mean(20, min_samples=20).over("symbol").alias("_real_vol_20"),
            *(close.shift(1).rolling_max(n, min_samples=n).over("symbol").alias(HIGH.format(n)) for n in (20, 100, 252)),
        )
        .join(market, on="date", how="left")
        .sort("symbol", "date")
    )


def trades_of(df: pl.DataFrame, stocks: tu.TradedUniverse, rules: Rules, *, ranked: bool = False) -> pl.DataFrame:
    """Raise the trades of one set of rules on one part.

    Args:
        df: Frame from `prepare`
        stocks: The cached universe
        rules: The rules
        ranked: Add the ranking although the rules don't need it

    Returns:
        One row per completed or running trade, with symbol, date, entry_date, ret (null while running) and the bucket columns.
    """
    extra = [pl.col("date") <= tu.PERIODS[-1][1], tu.traded_enough(), *rules.extra]
    if "avg_vol" not in rules.drop:
        extra.append(pl.col("_real_vol_20") >= qm.MIN_AVG_VOL)
    signals = qm.get_signals(
        df,
        stocks.bull_dates,
        tu.PERIODS[0][0],
        rules.above,
        drop=rules.drop | {"avg_vol"},
        extra=extra,
        cooldown=rules.cooldown,
    )
    columns = ["symbol", "date", *(column for column, *_ in BUCKETS.values() if column != "ranking")]
    if rules.gated or ranked:
        signals = qm.add_ranking(signals)
        columns.append("ranking")
    if rules.gated:
        signals = signals.filter(pl.col("ranking") >= qm.MIN_RANKING)
    entered = qm.resolve_entries(signals, df).select(*columns, "entry_date", "entry_price")
    done = cohorts.forward_returns(entered, df, stocks.days[-1]).select("symbol", "date", "ret")
    return entered.join(done, on=["symbol", "date"], how="left")


def raise_all(stocks: tu.TradedUniverse, versions: Sequence[Rules], ranked: Sequence[bool]) -> list[pl.DataFrame]:
    """Raise the trades of many sets of rules on the whole universe.

    Args:
        stocks: The cached universe
        versions: The rules
        ranked: For each of them, whether to add the ranking in any case

    Returns:
        One frame per version, with `lead` (a fraction; null while a trade is running) and `row`, the stock's row in the
        simulator's prices.
    """
    average = pl.col("raw_close").shift(1).rolling_mean(200, min_samples=200)
    market = stocks.market.select("date", (pl.col("raw_close") / average - 1).alias("_spy_over"))

    def one(part: pl.DataFrame) -> tuple[pl.Series, list[pl.DataFrame]]:
        df = prepare(part, market)
        return part["symbol"].unique().sort(), [trades_of(df, stocks, v, ranked=r) for v, r in zip(versions, ranked, strict=True)]

    names, found = [], []
    parts = stocks.parts()
    with ThreadPoolExecutor(WORKERS) as pool:
        # A few parts at a time: all of them don't fit into memory
        while batch := [part for _, part in zip(range(WORKERS), parts, strict=False)]:
            for symbols, frames in pool.map(one, batch):
                names.append(symbols)
                found.append(frames)
    rows = pl.DataFrame({"symbol": pl.concat(names)}).with_row_index("row")
    result = []
    for number in range(len(versions)):
        trades = tu.add_market_return(pl.concat([frames[number] for frames in found]), stocks.market)
        result.append(trades.join(rows, on="symbol", how="left").with_columns((pl.col("ret") - pl.col("spy_ret")).alias("lead")))
    return result


def completed(trades: pl.DataFrame) -> pl.DataFrame:
    """The finished trades as `comparison` reads them, with the lead over SPY in place of the return.

    Args:
        trades: Frame from `raise_all`
    """
    return trades.filter(pl.col("lead").is_not_null()).with_columns(pl.col("lead").alias("ret"))


def average_lead(trades: pl.DataFrame) -> float:
    """Mean lead of each period, averaged over those that have trades, in points.

    Args:
        trades: Frame from `completed`
    """
    means = [cohorts.returns(trades.filter(pl.col("date").is_between(*p))) for p in tu.PERIODS]
    return float(np.mean([m.mean() for m in means if len(m)])) * 100


def verdict(diff: float, high: float) -> str:
    """What the lead's change after removing a filter says about it.

    Args:
        diff: Average lead without the filter minus that with it
        high: Upper end of the difference's 90% range
    """
    if diff >= 0:
        return "drop"
    return "helps" if high < 0 else "unclear"


def lead_cells(trades: pl.DataFrame) -> str:
    """Number of trades and mean lead per period, then the averages with and without 2020.

    Args:
        trades: Frame from `completed`
    """
    text = ""
    for period in tu.PERIODS:
        lead = cohorts.returns(trades.filter(pl.col("date").is_between(*period))) * 100
        text += f" │ {len(lead):>5} " + (f"{lead.mean():>+6.1f}" if len(lead) >= cohorts.MIN_TRADES else f"{'·':>6}")
    if trades.is_empty():
        return text + f" │ {'·':>7} {'·':>7}"
    return text + f" │ {average_lead(trades):>+7.1f} {average_lead(trades.filter(pl.col('date').dt.year() != 2020)):>+7.1f}"


LEAD_HEADER = "".join(f" │ {f'{p[0].year}-{p[1].year}':>12}" for p in tu.PERIODS) + f" │ {'Average':>7} {'no 2020':>7}"


class Portfolio:
    """Runs sets of trades through the simulator of scripts/beat-spy.py, idle cash in SPY."""

    def __init__(self, stocks: tu.TradedUniverse) -> None:
        """Read the prices of every stock.

        Args:
            stocks: The cached universe
        """
        self.sim = simulator()
        self.market, _ = self.sim.load(stocks)
        self.version = self.sim.Breakout(spy_cash=True)
        self.calendar = pl.DataFrame({"date": self.market.days}).with_row_index("day")

    def study(self, trades: pl.DataFrame, *, chance: bool = False) -> object:
        """A study of the simulator that knows one set of trades.

        Args:
            trades: Frame from `raise_all`
            chance: Draw the random stand-ins too, which takes some seconds
        """
        found = self.sim.to_trades(trades.select("row", "date", "entry_date"), self.calendar)
        study = self.sim.Study(self.market, {})
        study.trades = {self.version.above: found}
        if chance:
            seed = comparison.SEED
            study.drawn = {k: self.sim.stand_ins(self.market, found, np.random.default_rng([seed, k])) for k in range(self.sim.ORDERS)}
        return study


def main() -> None:
    setup_logging()
    config = config_table(CONFIG_ROWS)
    print(config, flush=True)
    lines: list[str] = []

    def add(*new: str) -> None:
        lines.extend(new)
        print("\n".join(new), flush=True)

    stocks = tu.load_cache()
    plan: list[tuple[str, Rules, bool]] = []
    for base in BASES:
        plan.append((base.label, base, False))
        plan += [(name, base.without(name), False) for name in FILTERS if name != "ranking" or base.gated]
        plan += [(name, replace(base, **change), False) for name, change in UNTESTED.items()]  # type: ignore[arg-type]
    plan += [(name, UNRANKED if name == "ranking" else UNRANKED.without(name), name == "ranking") for name in BUCKETS]
    found = raise_all(stocks, [rules for _, rules, _ in plan], [ranked for *_, ranked in plan])
    portfolio = Portfolio(stocks)
    sim = portfolio.sim

    def yearly(trades: pl.DataFrame) -> float:
        return float(np.median(portfolio.study(trades).run(portfolio.version, sim.WHOLE).lead))  # type: ignore[attr-defined]

    at = 0
    cleaned: list[tuple[Rules, list[str]]] = []
    for base in BASES:
        first = found[at]
        at += 1
        reference = completed(first)
        header = f"{'':<24}{LEAD_HEADER} │ {'Diff':>6} {'Range':>15} {'Verdict':>8} {'Portf.':>7}"
        add(f"### Each filter removed: {base.label}", "", header, "─" * len(header))
        add(f"{'all filters':<24}{lead_cells(reference)} │ {'':>6} {'':>15} {'':>8} {yearly(first):>+7.1f}")
        out = []
        names = [n for n in FILTERS if n != "ranking" or base.gated]
        for name in (*names, *UNTESTED):
            own = completed(found[at])
            diff, low, high = comparison.difference_range(reference, own)
            word = verdict(diff, high) if name in FILTERS else ""
            if word == "drop":
                out.append(name)
            label = f"no {FILTERS[name]}" if name in FILTERS else name
            if name == next(iter(UNTESTED)):
                add("─" * len(header))
            add(f"{label:<24}{lead_cells(own)} │ {diff:>+6.1f} {low:>+6.1f} to {high:>+5.1f} {word:>8} {yearly(found[at]):>+7.1f}")
            at += 1
        cleaned.append((base, out))
        add("")

    for column, edges, factor, text in BUCKETS.values():
        trades = completed(found[at])
        at += 1
        header = f"{'Bucket':<24}{LEAD_HEADER}"
        add(f"### {text}", "", header, "─" * len(header))
        for low, high in zip((-np.inf, *edges), (*edges, np.inf), strict=True):
            inside = trades.filter((pl.col(column) >= low) & (pl.col(column) < high))
            label = f"below {high * factor:g}" if low == -np.inf else f"{low * factor:g} and more" if high == np.inf else ""
            add(f"{label or f'{low * factor:g} to {high * factor:g}':<24}{lead_cells(inside)}")
        add("")

    second: list[Rules] = []
    for base, out in cleaned:
        final = base
        for name in out:
            final = final.without(name)
        second.append(final)
        for back in out:
            near = base
            for name in out:
                if name != back:
                    near = near.without(name)
            second.append(near)
    again = raise_all(stocks, second, [False] * len(second))
    at = 0
    titles = ("1 lead ≥2", "2 periods", "3 no best yr", "4 runs ≥75%", "5 similar", "6 vs random")
    header = f"{'':<9}" + "".join(f" {n:>15}" for n in titles) + f" {'Passes':>7}"
    for base, out in cleaned:
        mine = again[at : at + 1 + len(out)]
        at += 1 + len(out)
        add(f"### Without the filters to drop: {base.label}", "", "Dropped: " + (", ".join(FILTERS[n] for n in out) or "none"), "")
        lead_header = f"{'Trades':<24}{LEAD_HEADER}"
        add(lead_header, "─" * len(lead_header), f"{'cleaned up':<24}{lead_cells(completed(mine[0]))}", "")
        study = portfolio.study(mine[0], chance=True)
        whole = study.run(portfolio.version, sim.WHOLE)  # type: ignore[attr-defined]
        periods = [study.run(portfolio.version, p) for p in tu.PERIODS]  # type: ignore[attr-defined]
        chance = study.run_random(portfolio.version, sim.WHOLE, whole)  # type: ignore[attr-defined]
        near_runs = [portfolio.study(t).run(portfolio.version, sim.WHOLE) for t in mine[1:]] or [whole]  # type: ignore[attr-defined]
        met = sim.conditions(whole, periods, near_runs, chance)
        cells = "".join(f" {text + (' yes' if ok else ' no '):>15}" for text, ok in met)
        add(header, "─" * len(header), f"{'portfolio':<9}{cells} {'YES' if all(ok for _, ok in met) else 'no':>7}", "")
        add(sim.SUMMARY_HEADER, "─" * len(sim.SUMMARY_HEADER))
        add(sim.summary_row("cleaned up", whole), sim.summary_row("  random stocks", chance), "")
    cohorts.write_result(RESULT_PATH, "Which Entry Filters Help to Beat SPY?", config, lines, results_intro=INTRO)


if __name__ == "__main__":
    main()
