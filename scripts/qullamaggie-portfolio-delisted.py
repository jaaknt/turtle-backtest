#!/usr/bin/env python3
"""
Portfolio on the universe with delisted stocks: does real money beat SPY, and with which size, pace and exit?

The entry rule and ranking studies judge every signal alike. A portfolio can't buy them all: its cash is
soon spent, so which trades it gets is partly luck. One run per version would mostly measure that luck.
Here each version runs RUNS times, from the first trading day of each month of the period's first year and
with ORDERS random orders among signals that compete for the same cash, and the medians are compared.

Every exit rule depends only on the trade's own prices and on SPY, not on the portfolio, so each trade's
exit day is worked out once and all runs of a version go through one simulation. With a single run in the
usual order it repeats turtlex.research.portfolio_sim to the dollar (tests/scripts/test_portfolio_delisted.py).

It compares the baseline bk50d_s20_v3.4 with the former baseline bk50d_s12_v2.0. Until 2027-01-01 it compared the v2.0 rules at 12 and 20%;
that result is docs/research/result-qullamaggie-portfolio-delisted.md. The company checks of the baseline read the reports of
download-sec-reports.

The sizes, paces and exits were fixed before the first run, with v2.0. One exit passed it, so a last table was added with similar
settings: a real effect doesn't depend on one exact setting. The stocks come from the local copy of
turtlex.research.traded_universe.
"""

from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

from turtlex.backtest.metrics import compute_daily_cagr, compute_daily_sortino
from turtlex.cli.common import load_company_reports
from turtlex.common.report import config_table
from turtlex.config.logging import setup_logging
from turtlex.config.settings import Settings
from turtlex.research import baseline, cohorts, comparison
from turtlex.research import qullamaggie as qm
from turtlex.research import traded_universe as tu
from turtlex.research.portfolio_sim import to_dint

INIT_EQUITY = 30_000.0
STARTS = 12
ORDERS = 10
RUNS = STARTS * ORDERS
WHOLE: tu.Period = (tu.PERIODS[0][0], tu.PERIODS[-1][1])
CRASH_YEAR = 2020  # gave most signals of its period, so the whole-run table repeats its result without it

RESULT_PATH = Path(__file__).parent.parent / "docs" / "research" / f"result-qullamaggie-portfolio-delisted-{baseline.VERSION}.md"


@dataclass(frozen=True)
class Exit:
    """When a trade is sold. Unset rules are inactive; the hold always applies.

    Attributes:
        hold: Calendar days a trade is held at most
        stop: Sell at a close this fraction below the entry price
        trail: Sell at a close this fraction below the highest close since the entry
        trail_from: The trailing stop starts once the trade was up this fraction
        weak_market: Sell after this many closes in a row of SPY below its 200-day average
        weak_stock: Sell after this many closes in a row below the stock's own 200-day average
        slow_after: Sell if the trade isn't up `slow_gain` this many trading days after the entry, or later
        slow_gain: See `slow_after`
        late: Trading days between the close that meets a rule and the one the trade is sold at
    """

    hold: int = qm.HOLD_CAL
    stop: float | None = None
    trail: float | None = None
    trail_from: float = 0.0
    weak_market: int | None = None
    weak_stock: int | None = None
    slow_after: int | None = None
    slow_gain: float = 0.05
    late: int = 0


@dataclass(frozen=True)
class Version:
    """One way to run the portfolio.

    Attributes:
        entry: Label of the entry rules, one of `ENTRIES`
        by_score: Buy the day's signals with the highest score first, rather than in random order
        size: Fraction of the portfolio's value per trade
        monthly: New trades per calendar month at most
        exit: When a trade is sold
    """

    entry: str
    by_score: bool
    size: float = 0.03
    monthly: int | None = None
    exit: Exit = Exit()


ENTRIES = (comparison.V2.label, baseline.LABEL)
V2 = Version(comparison.V2.label, by_score=True)
V3 = Version(baseline.LABEL, by_score=False)  # it has no ranking
BASES = {f"{V2.entry} (best score first)": V2, f"{V3.entry} (random order)": V3}

ENTRY_VERSIONS = {
    "s12_v2.0 score": V2,
    "s12_v2.0 random": replace(V2, by_score=False),
    f"s20_{baseline.VERSION} score": replace(V3, by_score=True),
    f"s20_{baseline.VERSION} random": V3,
}
SIZES = (0.02, 0.04, 0.05, 0.07, 0.10)
MONTHLY = (2, 3, 5, 10)
EXITS = {
    "hold 183 days": Exit(hold=183),
    "hold 274 days": Exit(hold=274),
    "hold 548 days": Exit(hold=548),
    "stop -20%": Exit(stop=0.20),
    "stop -30%": Exit(stop=0.30),
    "trail 25%": Exit(trail=0.25),
    "trail 35%": Exit(trail=0.35),
    "+25%, trail 25%": Exit(trail=0.25, trail_from=0.25),
    "SPY weak 10d": Exit(weak_market=10),
    "own 200d avg 5d": Exit(weak_stock=5),
    "<+5% after 90d": Exit(slow_after=90),
}

CONFIG_ROWS = cohorts.traded_config_rows(
    [
        ("Algorithm", f"{V3.entry} and {V2.entry}, {qm.HOLD_CAL}d calendar hold unless the exit is under study"),
        ("Period", ""),
        ("Runs", f"**{RUNS} per version and period: {STARTS} start months in the first year, {ORDERS} random orders each**"),
        ("Start", f"${INIT_EQUITY:,.0f} in cash; idle cash earns nothing"),
        ("Size", f"{V3.size:.0%} of the portfolio's value per trade unless under study; a signal without enough cash is skipped"),
        ("Fills", "entry at the next open, exit at the close that triggers it; no costs"),
        ("SPY", "dividends included, over the same days as each run"),
        ("Universe", ""),
        ("Range", f"90% range from {comparison.DRAWS:,} draws of whole months"),
    ],
    comparison.TRADED_VALUE_TEXT,
)

INTRO = f"""Two versions are compared: **`{V3.entry}`**, the baseline, and **`{V2.entry}`**, the baseline until 2026-12-29. They
differ in these rules; all others are the same:

{comparison.version_rules("no limit here; its own were at least $1.5B today, without Communication Services and Real Estate")}\
| Which signals of a day are bought first | random order | best ranking first |

Both buy listed and delisted stocks. A company with an unknown figure gives no {baseline.VERSION} signal, which is more common
among delisted stocks, and both checks, the traded value limits and the 20-day high were chosen, and the limits on the
price and the 12-month return dropped, after seeing the results from 2016 on. So the lead of {baseline.VERSION} is no proof.

For each period, medians of the runs: *CAGR* is the yearly growth, *-SPY* that minus SPY's over the same days,
*MaxDD* the deepest fall.

- **Better:** in how many of the three periods the version beats the first row by CAGR / by Sortino.
- **Diff:** the difference in yearly growth to the first row, averaged over the three periods, in points.
- **Range:** the 90% range of that difference. If it includes 0, the difference may be luck.

"""


@dataclass(frozen=True)
class Prices:
    """What the simulation knows of the market, on SPY's trading days.

    Attributes:
        days: The trading days
        dints: `days` as days since the epoch
        spy: SPY's adjusted closes
        weak: On how many days in a row SPY closed below its 200-day average, as of each day
        closes: Last adjusted close of each stock on each day, one row per stock; nan before its first bar
        below: On how many of its own bars in a row a stock closed below its 200-day average, same shape
    """

    days: list[date]
    dints: np.ndarray
    spy: np.ndarray
    weak: np.ndarray
    closes: np.ndarray
    below: np.ndarray


@dataclass(frozen=True)
class Trades:
    """The signals of one entry rule that got an entry, by entry day.

    Attributes:
        stock: Row of the stock in `Prices.closes`
        entry: Index of the entry day in `Prices.days`
        price: Entry price
        score: Ranking score
        signal: Signal date as days since the epoch
        last: Last bar as days since the epoch of a stock that stopped trading, else a day beyond the data
    """

    stock: np.ndarray
    entry: np.ndarray
    price: np.ndarray
    score: np.ndarray
    signal: np.ndarray
    last: np.ndarray


@dataclass(frozen=True)
class Outcome:
    """All runs of one version over one period.

    Attributes:
        cagr: Yearly growth of each run, in percent
        excess: That minus SPY's over the same days
        max_dd: Deepest fall of each run, in percent
        sortino: Sortino of each run
        cash: Average share of the portfolio in cash, in percent
        taken: Trades bought in each run
        monthly: Mean log return of the runs in each month
        by_year: Return of each run in each calendar year, in percent, one row per run
    """

    cagr: np.ndarray
    excess: np.ndarray
    max_dd: np.ndarray
    sortino: np.ndarray
    cash: np.ndarray
    taken: np.ndarray
    monthly: np.ndarray
    by_year: np.ndarray


def streaks(flags: np.ndarray) -> np.ndarray:
    """How many True values in a row end at each position.

    Args:
        flags: Array of booleans
    """
    place = np.arange(1, len(flags) + 1)
    in_a_row: np.ndarray = place - np.maximum.accumulate(np.where(flags, 0, place))
    return in_a_row


def load(stocks: tu.TradedUniverse, company_checks: baseline.Checks) -> tuple[Prices, dict[str, Trades]]:
    """Raise the signals of both versions and keep the prices of their stocks.

    Args:
        stocks: The cached universe
        company_checks: Returns the checks of a ticker as known on a date, None when unknown

    Returns:
        The prices, and the trades of each of `ENTRIES`.
    """
    days, bull = stocks.days, stocks.bull_dates
    dints = np.array([to_dint(d) for d in days])
    closes: list[np.ndarray] = []
    below: list[np.ndarray] = []
    found: dict[str, list[pl.DataFrame]] = {label: [] for label in ENTRIES}
    in_window = pl.col("date") <= WHOLE[1]
    for part in stocks.parts():
        df = qm.add_indicators(part)
        raised = {
            V2.entry: cohorts.ranked_signals(df, bull, comparison.V2.sma_thresh, WHOLE[0], extra=[in_window, tu.traded_enough()]),
            V3.entry: qm.add_ranking(baseline.get_signals(df, bull, WHOLE[0], company_checks).filter(in_window)),
        }
        signals = {label: qm.resolve_entries(s, df) for label, s in raised.items()}
        names = pl.concat([s.select("symbol") for s in signals.values()])["symbol"].unique().sort()
        average = pl.col("adj_close").rolling_mean(200, min_samples=200).over("symbol")
        bars = df.select("symbol", "date", "adj_close", (pl.col("adj_close") < average).fill_null(False).alias("weak"))
        rows = []
        for (name,), g in bars.filter(pl.col("symbol").is_in(names.implode())).group_by(["symbol"], maintain_order=True):
            own = g["date"].cast(pl.Int32).to_numpy().astype(np.int64)
            at = np.searchsorted(own, dints, side="right") - 1
            rows.append(
                (name, len(closes), int(own[-1]) if qm.has_stopped(int(own[-1]), int(dints[-1])) else int(dints[-1]) + qm.HOLD_CAL * 9)
            )
            closes.append(np.where(at >= 0, g["adj_close"].to_numpy()[at], np.nan))
            below.append(np.where(at >= 0, streaks(g["weak"].to_numpy())[at], 0))
        lookup = pl.DataFrame(rows, schema={"symbol": pl.String, "stock": pl.Int64, "last": pl.Int64}, orient="row")
        for label, s in signals.items():
            found[label].append(
                s.join(lookup, on="symbol").select("symbol", "date", "entry_date", "entry_price", "ranking", "stock", "last")
            )

    spy = stocks.market.filter(pl.col("date") >= tu.DATA_START)
    prices = Prices(days, dints, spy["adj_close"].to_numpy(), streaks(~spy["bull"].to_numpy()), np.array(closes), np.array(below))
    return prices, {label: to_trades(pl.concat(frames), dints) for label, frames in found.items()}


def to_trades(signals: pl.DataFrame, dints: np.ndarray) -> Trades:
    """Turn a signal frame into arrays, in the order the portfolio meets them.

    Args:
        signals: Frame with symbol, date, entry_date, entry_price, ranking, stock and last
        dints: Trading days as days since the epoch; a signal entered on any other day is left out
    """
    s = signals.with_columns(pl.col("date", "entry_date").cast(pl.Int32).cast(pl.Int64)).sort("entry_date", "date", "symbol")
    s = s.filter(pl.col("entry_date").is_in(pl.Series(dints).implode()))
    return Trades(
        s["stock"].to_numpy(),
        np.searchsorted(dints, s["entry_date"].to_numpy()),
        s["entry_price"].cast(pl.Float64).to_numpy(),
        s["ranking"].to_numpy(),
        s["date"].to_numpy(),
        s["last"].to_numpy(),
    )


def exit_days(prices: Prices, trades: Trades, rule: Exit) -> np.ndarray:
    """Index of the day each trade is sold, one past the data if its hold isn't over by then.

    A rule is checked at every close after the entry day and the trade is sold at the close that meets it.

    Args:
        prices: The market
        trades: The trades
        rule: When to sell
    """
    n = len(prices.days)
    due: np.ndarray = np.searchsorted(prices.dints, np.minimum(prices.dints[trades.entry] + rule.hold, trades.last))
    if rule == Exit(hold=rule.hold):
        return due
    out = due.copy()
    for k, (stock, entry, price) in enumerate(zip(trades.stock, trades.entry, trades.price, strict=True)):
        days = slice(entry + 1, min(due[k], n))
        ratio = prices.closes[stock, days] / price
        sell = np.zeros(len(ratio), dtype=bool)
        if rule.stop is not None:
            sell |= ratio <= 1 - rule.stop
        if rule.trail is not None:
            peak = np.maximum(np.maximum.accumulate(ratio), 1.0)
            sell |= (peak >= 1 + rule.trail_from) & (ratio <= peak * (1 - rule.trail))
        if rule.weak_market is not None:
            sell |= prices.weak[days] >= rule.weak_market
        if rule.weak_stock is not None:
            sell |= prices.below[stock, days] >= rule.weak_stock
        if rule.slow_after is not None:
            sell |= (np.arange(1, len(ratio) + 1) >= rule.slow_after) & (ratio < 1 + rule.slow_gain)
        if sell.any():
            out[k] = min(due[k], entry + 1 + int(sell.argmax()) + rule.late)
    return out


def simulate(
    prices: Prices, trades: Trades, version: Version, period: tu.Period, starts: np.ndarray, order: np.ndarray
) -> tuple[np.ndarray, ...]:
    """Run a version once per start, all runs side by side.

    Each day sells what is due at the close, then buys the day's signals at `size` of the value after those
    sales while the cash lasts, then marks the portfolio at the close, as `portfolio_sim.run_sim` does.

    Args:
        prices: The market
        trades: Trades of the version's entry rule
        version: Size, monthly limit and exit
        period: First and last day; only its signals count, and what is open at the end is marked
        starts: Index in `prices.days` of each run's first day
        order: One row per run with a key per trade; of a day's signals the lowest is bought first

    Returns:
        (equity, cash) with one row per run and one column per day of the period, and the trades bought per run.
    """
    first, last = to_dint(period[0]), to_dint(period[1])
    begin, end = np.searchsorted(prices.dints, first), np.searchsorted(prices.dints, last, side="right")
    use = np.flatnonzero((trades.signal >= first) & (trades.signal <= last) & (trades.entry < end))
    sold_on = exit_days(prices, trades, version.exit)
    entry = trades.entry
    runs = len(starts)
    every = np.arange(runs)
    cash = np.full(runs, INIT_EQUITY)
    shares = np.zeros((runs, len(entry)))
    equity, cash_curve = np.empty((runs, end - begin)), np.empty((runs, end - begin))
    bought, this_month = np.zeros(runs, dtype=int), np.zeros(runs, dtype=int)
    opened = np.empty(0, dtype=int)
    waiting = 0
    for day in range(begin, end):
        if day == begin or prices.days[day].month != prices.days[day - 1].month:
            this_month[:] = 0
        due = opened[sold_on[opened] <= day]
        if len(due):
            cash += shares[:, due] @ prices.closes[trades.stock[due], day]
            opened = opened[sold_on[opened] > day]
        stop = waiting
        while stop < len(use) and entry[use[stop]] == day:
            stop += 1
        today, waiting = use[waiting:stop], stop
        if len(today):
            target = version.size * (cash + shares[:, opened] @ prices.closes[trades.stock[opened], day])
            for choice in np.argsort(order[:, today], axis=1, kind="stable").T:
                trade = today[choice]
                buy = (cash + 1e-9 >= target) & (starts <= day)
                if version.monthly is not None:
                    buy &= this_month < version.monthly
                shares[every, trade] = np.where(buy, target / trades.price[trade], 0.0)
                cash -= np.where(buy, target, 0.0)
                bought += buy
                this_month += buy
            opened = np.concatenate([opened, today])
        equity[:, day - begin] = cash + shares[:, opened] @ prices.closes[trades.stock[opened], day]
        cash_curve[:, day - begin] = cash
    return equity, cash_curve, bought


def outcome(prices: Prices, trades: Trades, version: Version, period: tu.Period, *, spread_starts: bool = True) -> Outcome:
    """Run a version over a period and measure every run.

    Args:
        prices: The market
        trades: Trades of the version's entry rule
        version: The version
        period: First and last day
        spread_starts: Start in each of the first STARTS months, rather than all runs on the first day
    """
    begin = int(np.searchsorted(prices.dints, to_dint(period[0])))
    end = int(np.searchsorted(prices.dints, to_dint(period[1]), side="right"))
    days = prices.days[begin:end]
    month = np.array([(d.year - days[0].year) * 12 + d.month - 1 for d in days])
    first_days = np.searchsorted(month, np.arange(STARTS)) if spread_starts else np.zeros(STARTS, dtype=int)
    offsets = np.repeat(first_days, ORDERS)
    draw = np.random.default_rng(comparison.SEED).random((RUNS, len(trades.entry)))
    order = draw - trades.score if version.by_score else draw
    equity, cash, bought = simulate(prices, trades, version, period, offsets + begin, order)

    spy = prices.spy[begin:end]
    daily = equity[:, 1:] / equity[:, :-1] - 1
    spy_daily = spy[1:] / spy[:-1] - 1
    own = [np.arange(len(days) - 1) >= o for o in offsets]
    cagr = np.array([compute_daily_cagr(r[k]) for r, k in zip(daily, own, strict=True)]) * 100
    spy_cagr = np.array([compute_daily_cagr(spy_daily[k]) for k in own]) * 100
    log = np.where(np.array(own), np.log1p(daily), np.nan)
    months = np.stack([np.nansum(log[:, month[1:] == m], axis=1) for m in range(month[-1] + 1)], axis=1)
    started = month[offsets][:, None] <= np.arange(month[-1] + 1)
    year = np.array([d.year for d in days])[1:]
    by_year = np.stack([np.expm1(np.nansum(log[:, year == y], axis=1)) * 100 for y in np.unique(year)], axis=1)
    return Outcome(
        cagr,
        cagr - spy_cagr,
        (equity / np.maximum.accumulate(equity, axis=1) - 1).min(axis=1) * 100,
        np.array([compute_daily_sortino(r[k]) for r, k in zip(daily, own, strict=True)]),
        np.array([(c[o:] / e[o:]).mean() for c, e, o in zip(cash, equity, offsets, strict=True)]) * 100,
        bought,
        (months * started).sum(axis=0) / started.sum(axis=0),
        by_year,
    )


def growth_range(base: list[Outcome], own: list[Outcome]) -> tuple[float, float, float]:
    """Difference in yearly growth to the first row, averaged over the periods, with its 90% range.

    The same months are drawn for both, so what the market did in a month cancels out.

    Args:
        base: The first row's outcome in each period
        own: The version's

    Returns:
        (difference, lower end, upper end), in percentage points.
    """
    rng = np.random.default_rng(comparison.SEED)

    def yearly(log: np.ndarray) -> np.ndarray:
        growth: np.ndarray = np.expm1(log * 12) * 100
        return growth

    points, draws = np.zeros(1), np.zeros(comparison.DRAWS)
    for b, o in zip(base, own, strict=True):
        n = len(b.monthly)
        weights = rng.multinomial(n, np.full(n, 1 / n), comparison.DRAWS) / n
        points += yearly(o.monthly.mean(keepdims=True)) - yearly(b.monthly.mean(keepdims=True))
        draws += yearly(weights @ o.monthly) - yearly(weights @ b.monthly)
    low, high = np.quantile(draws / len(base), [0.05, 0.95])
    return float(points[0]) / len(base), float(low), float(high)


def table(heading: str, base: tuple[str, list[Outcome]], others: list[tuple[str, list[Outcome]]]) -> list[str]:
    """Compare versions with a first row.

    Args:
        heading: Text of the `###` heading
        base: Label and outcomes per period of the first row
        others: The same of every other row
    """

    def cells(results: list[Outcome]) -> str:
        return "".join(
            f" │ {np.median(o.cagr):>+6.1f} {np.median(o.excess):>+6.1f} {np.median(o.max_dd):>6.1f} {np.median(o.sortino):>5.2f}"
            for o in results
        )

    names = "".join(f" │ {f'{first.year}-{last.year}':^26}" for first, last in tu.PERIODS)
    header = f"{'Version':<16}" + f" │ {'CAGR':>6} {'-SPY':>6} {'MaxDD':>6} {'Sort.':>5}" * len(tu.PERIODS)
    header += f" │ {'Better':>6} {'Diff':>6} {'Range':>15}"
    lines = [f"### {heading}", "", f"{'':<16}{names} │", header, "─" * len(header), f"{base[0]:<16}{cells(base[1])} │"]
    for label, own in others:
        pairs = list(zip(own, base[1], strict=True))
        cagr = sum(bool(np.median(o.cagr) > np.median(b.cagr)) for o, b in pairs)
        sortino = sum(bool(np.median(o.sortino) > np.median(b.sortino)) for o, b in pairs)
        diff, low, high = growth_range(base[1], own)
        lines.append(f"{label:<16}{cells(own)} │ {cagr:>4}/{sortino} {diff:>+6.1f} {low:>+6.1f} to {high:>+5.1f}")
    return [*lines, ""]


def luck_table(versions: list[tuple[str, list[Outcome]]]) -> list[str]:
    """How far the runs of each version are apart, and how many beat SPY.

    Args:
        versions: Label and outcomes per period
    """
    header = f"{'Version':<16}" + f" │ {'10%':>6} {'90%':>6} {'>SPY':>5} {'cash':>5} {'buys':>5}" * len(tu.PERIODS)
    names = "".join(f" │ {f'{first.year}-{last.year}':^31}" for first, last in tu.PERIODS)
    lines = ["### Luck: CAGR of the worst and best tenth of the runs, share of runs that beat SPY, cash and trades"]
    lines += ["", f"{'':<16}{names}", header, "─" * len(header)]
    for label, results in versions:
        row = f"{label:<16}"
        for o in results:
            low, high = np.quantile(o.cagr, [0.1, 0.9])
            row += f" │ {low:>+6.1f} {high:>+6.1f} {(o.excess > 0).mean() * 100:>4.0f}% {o.cash.mean():>4.0f}% {np.median(o.taken):>5.0f}"
        lines.append(row)
    return [*lines, ""]


def whole_table(prices: Prices, versions: list[tuple[str, Outcome]]) -> list[str]:
    """One run from 2010 to 2025 without a new start, year by year.

    Args:
        prices: The market
        versions: Label and outcome over `WHOLE`
    """
    years = list(range(WHOLE[0].year, WHOLE[1].year + 1))
    ends = [int(np.searchsorted(prices.dints, to_dint(date(y, 12, 31)), side="right")) - 1 for y in years]
    opens = [0, *ends[:-1]]
    spy = np.array([prices.spy[e] / prices.spy[b] - 1 for b, e in zip(opens, ends, strict=True)]) * 100
    header = f"{'Year':<14} {'SPY':>8}" + "".join(f" {label:>16}" for label, _ in versions)
    lines = [f"### One portfolio from {WHOLE[0].year} to {WHOLE[1].year}: median return of each year", "", header, "─" * len(header)]
    for i, year in enumerate(years):
        lines.append(f"{year:<14} {spy[i]:>+8.1f}" + "".join(f" {np.median(o.by_year[:, i]):>+16.1f}" for _, o in versions))
    lines.append("─" * len(header))

    def per_year(returns: np.ndarray, keep: np.ndarray) -> np.ndarray:
        growth: np.ndarray = (np.prod(1 + returns[..., keep] / 100, axis=-1) ** (1 / keep.sum()) - 1) * 100
        return growth

    for label, keep in (("per year", np.ones(len(years), dtype=bool)), (f"  without {CRASH_YEAR}", np.array(years) != CRASH_YEAR)):
        lines.append(
            f"{label:<14} {per_year(spy, keep):>+8.1f}" + "".join(f" {np.median(per_year(o.by_year, keep)):>+16.1f}" for _, o in versions)
        )
    spy_path = prices.spy[: ends[-1] + 1]
    spy_dd = (spy_path / np.maximum.accumulate(spy_path) - 1).min() * 100
    lines.append(f"{'deepest fall':<14} {spy_dd:>+8.1f}" + "".join(f" {np.median(o.max_dd):>+16.1f}" for _, o in versions))
    lines.append(f"{'runs > SPY':<14} {'':>8}" + "".join(f" {(o.excess > 0).mean() * 100:>15.0f}%" for _, o in versions))
    return [*lines, ""]


def similar_table(prices: Prices, trades: dict[str, Trades]) -> list[str]:
    """Settings close to the exit that passed the first run, a trailing stop that starts after a gain.

    Args:
        prices: The market
        trades: Trades of each of `ENTRIES`
    """
    header = f"{'Trail':<6} {'from':>5} {'sold':>9} │" + "".join(f" {first.year}-{last.year}" for first, last in tu.PERIODS)
    header += f" │ {'2010-2025':>9} {'>SPY':>5} {'MaxDD':>6}"
    rules = [Exit(trail=trail, trail_from=start) for trail in (0.20, 0.25, 0.30) for start in (0.15, 0.25, 0.40, 0.50)]
    rules.append(Exit(trail=0.25, trail_from=0.25, late=1))
    lines: list[str] = []
    for name, base in BASES.items():
        lines += [f"### Similar exits, CAGR minus SPY: {name}", "", header, "─" * len(header)]
        for rule in (Exit(), *rules):
            version = replace(base, exit=rule)
            parts = [np.median(outcome(prices, trades[version.entry], version, period).excess) for period in tu.PERIODS]
            whole = outcome(prices, trades[version.entry], version, WHOLE, spread_starts=False)
            label = f"{'none':<6} {'':>5} {'':>9}"
            if rule.trail is not None:
                label = f"{rule.trail:<6.0%} {rule.trail_from:>+5.0%} {'day after' if rule.late else 'same day':>9}"
            lines.append(
                f"{label} │{''.join(f' {x:>+9.1f}' for x in parts)} │ {np.median(whole.excess):>+9.1f} "
                f"{(whole.excess > 0).mean() * 100:>4.0f}% {np.median(whole.max_dd):>6.1f}"
            )
        lines.append("")
    return lines


def main() -> None:
    setup_logging()
    config = config_table(CONFIG_ROWS)
    print(config, flush=True)
    prices, trades = load(tu.load_cache(), load_company_reports(Settings.from_toml(), WHOLE[1]).checks)

    def runs(version: Version) -> list[Outcome]:
        return [outcome(prices, trades[version.entry], version, period) for period in tu.PERIODS]

    entries = [(label, runs(v)) for label, v in ENTRY_VERSIONS.items()]
    lines = table("Both versions, by buying order", entries[0], entries[1:]) + luck_table(entries)
    for name, base in BASES.items():
        first = runs(base)
        sizes = [(f"{size:.0%}", runs(replace(base, size=size))) for size in SIZES]
        lines += table(f"Size per trade: {name}", (f"{base.size:.0%}", first), sizes)
        limits = [(f"{n} a month", runs(replace(base, monthly=n))) for n in MONTHLY]
        lines += table(f"New trades per month: {name}", ("no limit", first), limits)
        exits = [(label, runs(replace(base, exit=rule))) for label, rule in EXITS.items()]
        lines += table(f"Exit: {name}", (f"hold {qm.HOLD_CAL} days", first), exits)
    whole = {"s12_v2.0 score": V2, f"s20_{baseline.VERSION} random": V3}
    lines += whole_table(prices, [(k, outcome(prices, trades[v.entry], v, WHOLE, spread_starts=False)) for k, v in whole.items()])
    lines += similar_table(prices, trades)
    print("\n".join(lines))
    cohorts.write_result(RESULT_PATH, f"Portfolio of {V3.entry} and {V2.entry}, With Delisted Stocks", config, lines, results_intro=INTRO)


if __name__ == "__main__":
    main()
