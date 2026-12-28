#!/usr/bin/env python3
"""
Does any of the ideas in docs/research/test-rules.md beat SPY after costs?

The rules were fixed before the first run: five versions, their similar settings, the costs, what each is
compared with and the six conditions for passing. This script only carries them out, over 2010-2025. Don't
change a setting here because of a result, and don't add a version: that is what the rules are there to prevent.

Versions A and B buy breakouts and sell after a year or at a trailing stop; "+SPY" keeps their idle cash in
SPY. D holds the 30 stocks with the best momentum and trades once a month. Everything is decided at a close
and traded at the next open. All runs of a version go through one simulation side by side.

The stocks come from the local copy of turtlex.research.traded_universe. The momentum ETFs are read once from
the database with the full history (ACTIVE_PROFILE=hetzner-db) and then from a file next to that copy.
"""

from collections.abc import Iterator
from dataclasses import dataclass, replace
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl

from turtlex.backtest.metrics import compute_daily_cagr, compute_daily_sortino
from turtlex.common.report import config_table
from turtlex.config.logging import setup_logging
from turtlex.config.settings import Settings
from turtlex.repository.query.daily_bars import DailyBarsQueryRepository
from turtlex.research import cohorts, comparison
from turtlex.research import qullamaggie as qm
from turtlex.research import traded_universe as tu
from turtlex.research.portfolio_sim import to_dint

INIT_EQUITY = 30_000.0
COST = 0.0025  # of the amount, on every buy and every sale
HIGH_COST = 0.005
SIZE = 0.03  # of the portfolio per trade, versions A and B
STARTS = 12
ORDERS = 10
TRADE_DAYS = (0, 5, 10, 15)  # trading days of the month D trades on, from 0
NEAREST = 50  # a signal's random stand-in is one of this many stocks with the nearest ADR(50)
MONTH = 21  # trading days; D's returns leave out the latest month
WHOLE: tu.Period = (tu.PERIODS[0][0], tu.PERIODS[-1][1])
HISTORY_DAYS = 420  # calendar days of prices before the first period, for D's 12-month return
ETFS = ("MTUM.US", "PDP.US")

RESULT_PATH = Path(__file__).parent.parent / "docs" / "research" / "result-beat-spy.md"


@dataclass(frozen=True)
class Breakout:
    """Versions A and B.

    Attributes:
        above: Minimum distance above the 50-day average
        trail: Sell after a close this fraction below the highest close since the entry; None for no stop
        trail_from: The stop starts once a close was this fraction above the entry price
        spy_cash: Keep idle cash in SPY
    """

    above: float = 0.20
    trail: float | None = None
    trail_from: float = 0.25
    spy_cash: bool = False


@dataclass(frozen=True)
class Momentum:
    """Version D.

    Attributes:
        hold: Number of stocks held
        lookbacks: Trading days the ranked returns go back
        volatile: Fraction of the stocks left out for having the highest ADR(50)
    """

    hold: int = 30
    lookbacks: tuple[int, ...] = (126, 252)
    volatile: float = 0.30

    @property
    def keep(self) -> int:
        """A stock is sold once it isn't among this many best ones."""
        return 2 * self.hold


Version = Breakout | Momentum

A = Breakout()
B = Breakout(trail=0.25)
MAIN: dict[str, Version] = {
    "A": A,
    "B": B,
    "A+SPY": replace(A, spy_cash=True),
    "B+SPY": replace(B, spy_cash=True),
    "D": Momentum(),
}


def similar(version: Version) -> dict[str, Version]:
    """The settings close to a version's that also have to beat SPY, one change at a time.

    Args:
        version: One of `MAIN`
    """
    if isinstance(version, Momentum):
        return {
            "20 stocks": replace(version, hold=20),
            "50 stocks": replace(version, hold=50),
            "6 months only": replace(version, lookbacks=(126,)),
            "12 months only": replace(version, lookbacks=(252,)),
            "volatile 20% out": replace(version, volatile=0.20),
            "volatile 40% out": replace(version, volatile=0.40),
        }
    found: dict[str, Version] = {"16% above": replace(version, above=0.16), "24% above": replace(version, above=0.24)}
    if version.trail is not None:
        found |= {
            "stop 20%": replace(version, trail=0.20),
            "stop 30%": replace(version, trail=0.30),
            "stop from +15%": replace(version, trail_from=0.15),
            "stop from +35%": replace(version, trail_from=0.35),
        }
    return found


CONFIG_ROWS = cohorts.traded_config_rows(
    [
        ("Rules", "[test-rules.md](test-rules.md), fixed before the first run"),
        ("Period", ""),
        ("Runs", f"A and B: **{STARTS} start months × {ORDERS} random orders**; D: {STARTS} start months × {len(TRADE_DAYS)} trading days"),
        ("Start", f"${INIT_EQUITY:,.0f} in cash; idle cash earns nothing unless in SPY"),
        ("Costs", f"**{COST:.2%} of the amount on every buy and sale**, SPY's included"),
        ("Fills", "decided at a close, traded at the next open; a delisted stock is sold at its last close"),
        ("SPY", "dividends included, bought once at the open of each run's first day"),
        ("Universe", ""),
        ("Range", f"90% range from {comparison.DRAWS:,} draws of whole months"),
    ]
)

INTRO = """Medians of the runs, per year. *Lead* is the yearly growth minus SPY's over the same days, *MaxDD* the deepest
fall, *>SPY* the share of the runs that beat SPY.

"""


@dataclass(frozen=True)
class Market:
    """Prices of every stock on SPY's trading days, one row per stock.

    Attributes:
        days: The trading days
        dints: `days` as days since the epoch
        spy_open: SPY's adjusted opens
        spy_close: SPY's adjusted closes
        opens: Adjusted opens; the last close on a day without a bar, so that a delisted stock is sold at it
        closes: Last adjusted close as of each day; nan before the first bar
        traded: Whether the stock has a bar that day
        fits: Whether it meets the traded-value limit and costs more than qm.MIN_PRICE
        cheap: Whether it costs less than qm.MAX_PRICE
        adr: ADR(50); nan until it exists
        last: Index of the last bar of a stock that stopped trading, else one far beyond the data
    """

    days: list[date]
    dints: np.ndarray
    spy_open: np.ndarray
    spy_close: np.ndarray
    opens: np.ndarray
    closes: np.ndarray
    traded: np.ndarray
    fits: np.ndarray
    cheap: np.ndarray
    adr: np.ndarray
    last: np.ndarray

    def window(self, period: tu.Period) -> tuple[int, int]:
        """Index of a period's first day and of the day after its last.

        Args:
            period: First and last day
        """
        begin, end = np.searchsorted(self.dints, [to_dint(period[0]), to_dint(period[1]) + 1])
        return int(begin), int(end)


@dataclass(frozen=True)
class Trades:
    """Signals that got an entry, ordered by entry day.

    Attributes:
        stock: Row of the stock in `Market`
        signal: Index of the signal day
        entry: Index of the entry day
    """

    stock: np.ndarray
    signal: np.ndarray
    entry: np.ndarray


@dataclass(frozen=True)
class Curves:
    """Every run of one version over one period, at each day's close.

    Attributes:
        begin: Index in `Market.days` of the first column
        starts: Index in `Market.days` of each run's first day
        equity: Value of each run; its starting money before its first day
        invested: Value of its stocks, without SPY
        buys: Stocks bought in each run
        sales: D only, stocks sold on each of a run's trading days
    """

    begin: int
    starts: np.ndarray
    equity: np.ndarray
    invested: np.ndarray
    buys: np.ndarray
    sales: list[list[int]]


@dataclass(frozen=True)
class Outcome:
    """What the runs of one version came to over one period.

    Attributes:
        cagr: Yearly growth of each run, in percent
        lead: That minus SPY's over the same days
        max_dd: Deepest fall of each run, in percent
        sortino: Sortino of each run
        invested: Average share of the portfolio in stocks, in percent
        buys: Stocks bought per year
        years: The calendar years
        by_year: Median over the runs of their return minus SPY's in each calendar year, in points
        without_best: Lead of each run without the year of the highest `by_year`
        months: Mean log return of the runs in each month
        spy_months: The same of SPY over the same days
        curves: The runs
    """

    cagr: np.ndarray
    lead: np.ndarray
    max_dd: np.ndarray
    sortino: np.ndarray
    invested: float
    buys: float
    years: np.ndarray
    by_year: np.ndarray
    without_best: np.ndarray
    months: np.ndarray
    spy_months: np.ndarray
    curves: Curves


def load(stocks: tu.TradedUniverse) -> tuple[Market, dict[float, Trades]]:
    """Read the prices of every stock and raise the breakout signals.

    Args:
        stocks: The cached universe

    Returns:
        The prices, and the trades for each distance above the 50-day average that a version uses.
    """
    spy = stocks.market.filter(pl.col("date") >= tu.DATA_START - timedelta(days=HISTORY_DAYS))
    days = spy["date"].to_list()
    dints = np.array([to_dint(d) for d in days])
    calendar = spy.select("date").with_row_index("day")
    versions = [v for main in MAIN.values() for v in (main, *similar(main).values())]
    found: dict[float, list[pl.DataFrame]] = {v.above: [] for v in versions if isinstance(v, Breakout)}
    rows: dict[str, list[np.ndarray]] = {name: [] for name in ("opens", "closes", "traded", "fits", "cheap", "adr", "last")}
    in_window = [pl.col("date") <= WHOLE[1], tu.traded_enough()]
    range_pct = ((pl.col("adj_high") - pl.col("adj_low")) / pl.col("adj_low")).shift(1)
    for part in stocks.parts():
        df = qm.add_indicators(part)
        names = df["symbol"].unique().sort()
        lookup = pl.DataFrame({"symbol": names}).with_row_index("row")
        offset = sum(len(block) for block in rows["last"])
        for above, frames in found.items():
            signals = qm.resolve_entries(qm.get_signals(df, stocks.bull_dates, WHOLE[0], above, extra=in_window), df)
            frames.append(signals.join(lookup, on="symbol").select(pl.col("row") + offset, "date", "entry_date"))

        bars = (
            part.with_columns(
                range_pct.rolling_mean(50, min_samples=50).over("symbol").alias("adr"),
                (tu.traded_enough() & (pl.col("raw_close") > qm.MIN_PRICE)).fill_null(False).alias("fits"),
                (pl.col("raw_close") < qm.MAX_PRICE).alias("cheap"),
            )
            .join(lookup, on="symbol")
            .join(calendar, on="date")
        )
        at = (bars["row"].to_numpy(), bars["day"].to_numpy())
        shape = (len(names), len(days))
        for name, column in (("closes", "adj_close"), ("opens", "adj_open"), ("adr", "adr")):
            block = np.full(shape, np.nan)
            block[at] = bars[column].cast(pl.Float64).fill_null(np.nan).to_numpy()
            rows[name].append(block)
        for name in ("fits", "cheap"):
            flags = np.zeros(shape, dtype=bool)
            flags[at] = bars[name].to_numpy()
            rows[name].append(flags)
        traded = np.zeros(shape, dtype=bool)
        traded[at] = True
        rows["traded"].append(traded)
        closes, opens = rows["closes"][-1], rows["opens"][-1]
        filled = np.maximum.accumulate(np.where(traded, np.arange(len(days)), -1), axis=1)
        closes[:] = np.where(filled >= 0, np.take_along_axis(closes, np.maximum(filled, 0), axis=1), np.nan)
        opens[:] = np.where(opens > 0, opens, closes)
        final = filled[:, -1]
        stopped = np.array([qm.has_stopped(int(dints[f]), int(dints[-1])) for f in final])
        rows["last"].append(np.where(stopped, final, len(days) * 9))

    blocks = {name: np.concatenate(rows.pop(name)) for name in list(rows)}
    market = Market(days, dints, spy["adj_open"].to_numpy(), spy["adj_close"].to_numpy(), **blocks)
    return market, {above: to_trades(pl.concat(frames), calendar) for above, frames in found.items()}


def to_trades(signals: pl.DataFrame, calendar: pl.DataFrame) -> Trades:
    """Turn a signal frame into arrays, in the order the portfolio meets them.

    Args:
        signals: Frame with row, date and entry_date
        calendar: Frame with date and day, its index; a signal entered on any other day is left out
    """
    entries = calendar.rename({"date": "entry_date", "day": "entry"})
    s = signals.join(calendar, on="date").join(entries, on="entry_date").sort("entry", "day", "row")
    return Trades(*(s[name].cast(pl.Int64).to_numpy() for name in ("row", "day", "entry")))


def stand_ins(market: Market, trades: Trades, rng: np.random.Generator) -> Trades:
    """Replace each signal's stock by a random one that was about as volatile on the signal day.

    Args:
        market: The prices
        trades: The signals
        rng: Source of the draw
    """
    stock = trades.stock.copy()
    pick = rng.random(len(stock))
    for k, (own, signal, entry) in enumerate(zip(trades.stock, trades.signal, trades.entry, strict=True)):
        adr = market.adr[:, signal]
        able = market.fits[:, signal] & market.cheap[:, signal] & market.traded[:, entry] & np.isfinite(adr)
        able[own] = False
        pool = np.flatnonzero(able)
        distance = np.abs(adr[pool] - adr[own])
        nearest = pool[np.argsort(distance, kind="stable")[:NEAREST]]
        stock[k] = nearest[int(pick[k] * len(nearest))]
    return replace(trades, stock=stock)


def sale_days(market: Market, trades: Trades, version: Breakout) -> np.ndarray:
    """Index of the day at whose open each trade is sold, the one after the close that decides it.

    Args:
        market: The prices
        trades: The trades
        version: Sets the stop; the hold of qm.HOLD_CAL days always applies
    """
    held_until = np.searchsorted(market.dints, market.dints[trades.entry] + qm.HOLD_CAL)
    decided = np.minimum(held_until, market.last[trades.stock])
    if version.trail is not None:
        for k, (stock, entry) in enumerate(zip(trades.stock, trades.entry, strict=True)):
            ratio = market.closes[stock, entry : decided[k]] / market.opens[stock, entry]
            peak = np.maximum.accumulate(ratio)
            sell = (peak >= 1 + version.trail_from) & (ratio <= peak * (1 - version.trail))
            if sell.any():
                decided[k] = entry + int(sell.argmax())
    sold: np.ndarray = decided + 1
    return sold


def run_breakout(
    market: Market, trades: Trades, version: Breakout, window: tuple[int, int], starts: np.ndarray, order: np.ndarray, cost: float
) -> Curves:
    """Run A or B once per start, all runs side by side.

    Each day, at the open: sell what is due, buy the day's signals at SIZE of the portfolio's value while the
    money lasts, then put what is left into SPY if the version does that.

    Args:
        market: The prices
        trades: The signals
        version: The version
        window: First day and the day after the last; only signals from the first day on count
        starts: Index of each run's first day
        order: One row per run with a key per trade; of a day's signals the lowest is bought first
        cost: Fraction of the amount paid on every buy and sale
    """
    begin, end = window
    use = np.flatnonzero((trades.signal >= begin) & (trades.entry < end))
    stock, entry, order = trades.stock[use], trades.entry[use], order[:, use]
    sold_on = sale_days(market, Trades(stock, trades.signal[use], entry), version)
    every = np.arange(len(starts))
    cash = np.full(len(starts), INIT_EQUITY)
    spy = np.zeros(len(starts))
    shares = np.zeros((len(starts), len(use)))
    buys = np.zeros(len(starts), dtype=int)
    equity, invested = np.empty((len(starts), end - begin)), np.empty((len(starts), end - begin))
    opened = np.empty(0, dtype=int)
    for day in range(begin, end):
        due = opened[sold_on[opened] <= day]
        if len(due):
            cash += shares[:, due] @ market.opens[stock[due], day] * (1 - cost)
            opened = opened[sold_on[opened] > day]
        today = np.arange(*np.searchsorted(entry, [day, day + 1]))
        if len(today):
            target = SIZE * (cash + spy * market.spy_open[day] + shares[:, opened] @ market.opens[stock[opened], day])
            price = target * (1 + cost)
            money = cash + spy * market.spy_open[day] * (1 - cost)
            for trade in today[np.argsort(order[:, today], axis=1, kind="stable").T]:
                buy = (money + 1e-9 >= price) & (starts <= day)
                shares[every, trade] = np.where(buy, target / market.opens[stock[trade], day], 0.0)
                money -= np.where(buy, price, 0.0)
                cash -= np.where(buy, price, 0.0)
                buys += buy
            opened = np.concatenate([opened, today])
        if version.spy_cash:
            # Cash below zero is what the day's buys took from SPY
            amount = np.where(cash > 0, cash / (1 + cost), cash / (1 - cost))
            spy += np.where(starts <= day, amount / market.spy_open[day], 0.0)
            cash = np.where(starts <= day, 0.0, cash)
        invested[:, day - begin] = shares[:, opened] @ market.closes[stock[opened], day]
        equity[:, day - begin] = cash + spy * market.spy_close[day] + invested[:, day - begin]
    return Curves(begin, starts, equity, invested, buys, [])


def ranked(market: Market, version: Momentum, day: int) -> np.ndarray:
    """The stocks D may hold after a day's close, best first.

    Args:
        market: The prices
        version: Settings of the ranking
        day: Index of the day
    """
    longest = market.closes[:, day - 252]
    able = market.fits[:, day] & np.isfinite(longest) & np.isfinite(market.adr[:, day])
    pool = np.flatnonzero(able)
    calm = pool[np.argsort(market.adr[pool, day], kind="stable")[: len(pool) - int(len(pool) * version.volatile)]]
    total = np.zeros(len(calm))
    for back in version.lookbacks:
        gain = market.closes[calm, day - MONTH] / market.closes[calm, day - back]
        total += np.argsort(np.argsort(-gain, kind="stable"), kind="stable")
    best: np.ndarray = calm[np.argsort(total, kind="stable")]
    return best


def run_momentum(
    market: Market, version: Momentum, window: tuple[int, int], cost: float, like: Curves | None = None, seed: int = comparison.SEED
) -> Curves:
    """Run D once per start month and trading day of the month.

    Args:
        market: The prices
        version: The version
        window: First day and the day after the last
        cost: Fraction of the amount paid on every buy and sale
        like: Hold random stocks instead, and sell as many on each trading day as these runs did
        seed: Seed of the random stocks
    """
    begin, end = window
    rng = np.random.default_rng(seed)
    month = np.array([d.year * 12 + d.month for d in market.days[begin:end]])
    firsts = begin + np.flatnonzero(np.diff(month, prepend=0))
    runs = [(m, k) for m in range(STARTS) for k in TRADE_DAYS]
    orders = {int(first + k): ranked(market, version, int(first + k) - 1) for first in firsts for k in TRADE_DAYS if first + k < end}
    equity, invested = np.full((len(runs), end - begin), INIT_EQUITY), np.zeros((len(runs), end - begin))
    buys, sales = np.zeros(len(runs), dtype=int), []
    for run, (m, k) in enumerate(runs):
        dates = [int(d) for d in firsts[m:] + k if d < end]
        cash, held, shares = INIT_EQUITY, np.empty(0, dtype=int), np.empty(0)
        sold = []
        for number, day in enumerate(dates):
            best = orders[day]
            if like is None:
                stay = np.isin(held, best[: version.keep])
            else:
                stay = np.isin(held, best)
                spare = np.flatnonzero(stay)
                extra = min(max(like.sales[run][number] - int((~stay).sum()), 0), len(spare))
                stay[rng.permutation(spare)[:extra]] = False
                best = rng.permutation(best)
            value = shares * market.opens[held, day]
            total = cash + value.sum()
            cash += value[~stay].sum() * (1 - cost)
            sold.append(int((~stay).sum()))
            gone = held[~stay]
            held, shares = held[stay], shares[stay]
            new = best[~np.isin(best, np.concatenate([held, gone])) & market.traded[best, day]][: version.hold - len(held)]
            if len(new):
                amount = min(total / version.hold, cash / (1 + cost) / len(new))
                cash -= amount * (1 + cost) * len(new)
                held, shares = np.concatenate([held, new]), np.concatenate([shares, amount / market.opens[new, day]])
                buys[run] += len(new)
            until = dates[number + 1] if number + 1 < len(dates) else end
            invested[run, day - begin : until - begin] = shares @ market.closes[held, day:until]
            equity[run, day - begin : until - begin] = cash + invested[run, day - begin : until - begin]
        sales.append(sold)
    return Curves(begin, np.array([firsts[m] + k for m, k in runs]), equity, invested, buys, sales)


def spy_curve(market: Market, start: int, end: int, cost: float) -> np.ndarray:
    """What $1 put into SPY at a day's open is worth at each close from then on.

    Args:
        market: The prices
        start: Index of the first day
        end: Index of the day after the last
        cost: Fraction of the amount paid for the purchase
    """
    curve: np.ndarray = market.spy_close[start:end] / market.spy_open[start] / (1 + cost)
    return curve


def daily_returns(curve: np.ndarray, first: float) -> np.ndarray:
    """Returns of each day, the first one against the starting money.

    Args:
        curve: Value at each close
        first: The starting money
    """
    returns: np.ndarray = np.diff(curve, prepend=first) / np.concatenate([[first], curve[:-1]])
    return returns


def measure(market: Market, curves: Curves, cost: float) -> Outcome:
    """Compare every run with SPY.

    Args:
        market: The prices
        curves: The runs
        cost: Cost of SPY's one purchase, the same as in the runs
    """
    end = curves.begin + curves.equity.shape[1]
    days = market.days[curves.begin : end]
    year = np.array([d.year for d in days])
    month = np.array([(d.year - days[0].year) * 12 + d.month - 1 for d in days])
    years = np.unique(year)
    own, spy = [], []
    for start, equity in zip(curves.starts, curves.equity, strict=True):
        own.append(daily_returns(equity[start - curves.begin :], INIT_EQUITY))
        spy.append(daily_returns(spy_curve(market, int(start), end, cost), 1.0))
    since = [year[start - curves.begin :] for start in curves.starts]

    def leads(keep: int | None = None) -> np.ndarray:
        """Lead of each run, without one year if that is given."""
        chosen = [np.ones(len(y), dtype=bool) if keep is None else y != keep for y in since]
        lead = [compute_daily_cagr(o[c]) - compute_daily_cagr(s[c]) for o, s, c in zip(own, spy, chosen, strict=True)]
        in_percent: np.ndarray = np.array(lead) * 100
        return in_percent

    def grown(returns: list[np.ndarray], y: int) -> np.ndarray:
        return np.array([np.prod(1 + r[at == y]) for r, at in zip(returns, since, strict=True)])

    def monthly(returns: list[np.ndarray]) -> np.ndarray:
        total, n = np.zeros(month[-1] + 1), np.zeros(month[-1] + 1)
        for start, r in zip(curves.starts, returns, strict=True):
            at = month[start - curves.begin :]
            total += np.bincount(at, np.log1p(r), len(total))
            n += np.bincount(at, minlength=len(n)) > 0
        mean: np.ndarray = total / n
        return mean

    by_year = np.array([np.median(grown(own, y) - grown(spy, y)) for y in years]) * 100
    path = np.maximum(np.maximum.accumulate(curves.equity, axis=1), INIT_EQUITY)
    length = np.array([len(o) for o in own])
    return Outcome(
        np.array([compute_daily_cagr(o) for o in own]) * 100,
        leads(),
        (curves.equity / path - 1).min(axis=1) * 100,
        np.array([compute_daily_sortino(o) for o in own]),
        float(np.mean([(i[-n:] / e[-n:]).mean() for i, e, n in zip(curves.invested, curves.equity, length, strict=True)])) * 100,
        float(np.median(curves.buys / length * 252)),
        years,
        by_year,
        leads(int(years[by_year.argmax()])),
        monthly(own),
        monthly(spy),
        curves,
    )


class Study:
    """Runs versions over periods on one set of prices."""

    def __init__(self, market: Market, trades: dict[float, Trades]) -> None:
        """Keep the prices and signals.

        Args:
            market: The prices
            trades: Trades for each distance above the 50-day average
        """
        self.market = market
        self.trades = trades
        self.drawn = {}
        if A.above in trades:
            self.drawn = {k: stand_ins(market, trades[A.above], np.random.default_rng([comparison.SEED, k])) for k in range(ORDERS)}

    def _starts(self, window: tuple[int, int]) -> np.ndarray:
        """Index of the first trading day of each of the first STARTS months."""
        days = self.market.days[window[0] : window[1]]
        month = np.array([d.year * 12 + d.month for d in days])
        firsts: np.ndarray = window[0] + np.flatnonzero(np.diff(month, prepend=0))[:STARTS]
        return firsts

    def run(self, version: Version, period: tu.Period, cost: float = COST) -> Outcome:
        """Run a version over a period.

        Args:
            version: The version
            period: First and last day
            cost: Fraction of the amount paid on every buy and sale
        """
        window = self.market.window(period)
        if isinstance(version, Momentum):
            return measure(self.market, run_momentum(self.market, version, window, cost), cost)
        trades = self.trades[version.above]
        starts = self._starts(window)
        keys = np.random.default_rng(comparison.SEED).random((STARTS * ORDERS, len(trades.entry)))
        return measure(self.market, run_breakout(self.market, trades, version, window, np.repeat(starts, ORDERS), keys, cost), cost)

    def run_random(self, version: Version, period: tu.Period, like: Outcome) -> Outcome:
        """Run a version over a period with random stocks in place of its own.

        Args:
            version: One of `MAIN`
            period: First and last day
            like: The version's own outcome over the period
        """
        window = self.market.window(period)
        if isinstance(version, Momentum):
            return measure(self.market, run_momentum(self.market, version, window, COST, like.curves), COST)
        starts = self._starts(window)
        parts = []
        for k, trades in self.drawn.items():
            keys = np.random.default_rng([comparison.SEED, k]).random((STARTS, len(trades.entry)))
            parts.append(run_breakout(self.market, trades, version, window, starts, keys, COST))
        joined = Curves(
            window[0],
            np.concatenate([p.starts for p in parts]),
            np.concatenate([p.equity for p in parts]),
            np.concatenate([p.invested for p in parts]),
            np.concatenate([p.buys for p in parts]),
            [],
        )
        return measure(self.market, joined, COST)


def lead_range(outcome: Outcome) -> tuple[float, float]:
    """The 90% range of a version's lead over SPY, from draws of whole months.

    Args:
        outcome: The version's outcome
    """
    n = len(outcome.months)
    weights = np.random.default_rng(comparison.SEED).multinomial(n, np.full(n, 1 / n), comparison.DRAWS) / n
    lead = np.expm1(weights @ outcome.months * 12) - np.expm1(weights @ outcome.spy_months * 12)
    low, high = np.quantile(lead * 100, [0.05, 0.95])
    return float(low), float(high)


def conditions(whole: Outcome, periods: list[Outcome], near: list[Outcome], chance: Outcome) -> list[tuple[str, bool]]:
    """The six conditions a version has to meet, each with its figure and whether it holds.

    Args:
        whole: The version's outcome over 2010-2025
        periods: Its outcome in each period
        near: Outcomes of its similar settings over 2010-2025
        chance: Outcome of the random stocks over 2010-2025
    """
    lead, rest = float(np.median(whole.lead)), float(np.median(whole.without_best))
    ahead = sum(bool(np.median(p.lead) > 0) for p in periods)
    share = float((whole.lead > 0).mean())
    close = [float(np.median(o.lead)) for o in near]
    over = lead - float(np.median(chance.lead))
    return [
        (f"{lead:+.1f}", lead >= 2),
        (f"{ahead}/3", ahead >= 2),
        (f"{rest:+.1f}", rest > 0),
        (f"{share:.0%}", share >= 0.75),
        (f"{min(close):+.1f}/{np.median(close):+.1f}", min(close) > 0 and float(np.median(close)) >= 1),
        (f"{over:+.1f}", over > 0),
    ]


def summary_row(label: str, o: Outcome) -> str:
    """One version's figures over 2010-2025.

    Args:
        label: Name of the row
        o: The outcome
    """
    low, high = lead_range(o)
    return (
        f"{label:<18} {np.median(o.cagr):>+6.1f} {np.median(o.lead):>+6.1f} {low:>+6.1f} to {high:>+5.1f} {(o.lead > 0).mean():>5.0%} "
        f"{np.median(o.max_dd):>6.1f} {np.median(o.sortino):>5.2f} {o.invested:>8.0f}% {o.buys:>7.0f}"
    )


SUMMARY_HEADER = (
    f"{'Version':<18} {'CAGR':>6} {'Lead':>6} {'90% range':>15} {'>SPY':>5} {'MaxDD':>6} {'Sort.':>5} {'in stocks':>9} {'buys/yr':>7}"
)


def etf_closes(market: Market) -> pl.DataFrame:
    """The momentum ETFs' adjusted bars, read from the database the first time.

    Args:
        market: Its days set the dates to read

    Raises:
        ValueError: If the database lacks one of them.
    """
    path = tu.CACHE_DIR / "etfs.parquet"
    if not path.exists():
        repo = DailyBarsQueryRepository(Settings.from_toml().engine)
        frames = [
            repo.get_bars_pl(e, market.days[0], market.days[-1]).with_columns(symbol=pl.lit(e)).rename({"close": "raw_close"}) for e in ETFS
        ]
        if any(f.is_empty() for f in frames):
            raise ValueError(f"no bars of {' or '.join(ETFS)}; run this with ACTIVE_PROFILE=hetzner-db")
        qm.prepare_bars(pl.concat(frames)).select("symbol", "date", "adj_open", "adj_close").write_parquet(path)
    return pl.read_parquet(path)


def etf_lines(market: Market, whole: dict[str, Outcome]) -> list[str]:
    """The momentum ETFs and the versions, each minus SPY over the years an ETF existed.

    Args:
        market: The prices
        whole: The outcome of each version over 2010-2025
    """
    bars = etf_closes(market)
    lines = ["### Lead over SPY while each momentum ETF existed", ""]
    header = f"{'ETF':<8} {'from':<10} {'ETF':>6}" + "".join(f" {label:>6}" for label in whole)
    lines += [header, "─" * len(header)]
    begin, end = market.window(WHOLE)
    for name in ETFS:
        own = bars.filter((pl.col("symbol") == name) & pl.col("date").is_between(*WHOLE)).sort("date")
        # A year later than SPY's first day, all runs have started
        start = max(int(np.searchsorted(market.dints, to_dint(own["date"][0]))), begin + 252)
        closes = pl.DataFrame({"date": market.days[start - 1 : end]}).join(own, on="date", how="left")["adj_close"]
        closes = closes.fill_null(strategy="forward").drop_nulls()
        start = end - len(closes) + 1
        spy = compute_daily_cagr(np.diff(market.spy_close[start - 1 : end]) / market.spy_close[start - 1 : end - 1])
        etf = compute_daily_cagr(np.diff(closes.to_numpy()) / closes.to_numpy()[:-1])
        row = f"{name.removesuffix('.US'):<8} {market.days[start - 1]} {(etf - spy) * 100:>+6.1f}"
        for o in whole.values():
            curve = o.curves.equity[:, start - 1 - begin :]
            grown = [compute_daily_cagr(c[1:] / c[:-1] - 1) for c in curve]
            row += f" {(float(np.median(grown)) - spy) * 100:>+6.1f}"
        lines.append(row)
    return [*lines, ""]


def report(study: Study) -> Iterator[str]:
    """Run everything the rules ask for and tell the result.

    Args:
        study: The prices and signals
    """
    whole = {label: study.run(v, WHOLE) for label, v in MAIN.items()}
    periods = {label: [study.run(v, p) for p in tu.PERIODS] for label, v in MAIN.items()}
    near = {label: {name: study.run(v, WHOLE) for name, v in similar(main).items()} for label, main in MAIN.items()}
    chance = {label: study.run_random(v, WHOLE, whole[label]) for label, v in MAIN.items()}

    names = ("1 lead ≥2", "2 periods", "3 no best yr", "4 runs ≥75%", "5 similar", "6 vs random")
    header = f"{'Version':<8}" + "".join(f" {n:>15}" for n in names) + f" {'Passes':>7}"
    yield from ("### The pass mark, 2010-2025", "", header, "─" * len(header))
    for label in MAIN:
        met = conditions(whole[label], periods[label], list(near[label].values()), chance[label])
        cells = "".join(f" {text + (' yes' if ok else ' no '):>15}" for text, ok in met)
        yield f"{label:<8}{cells} {'YES' if all(ok for _, ok in met) else 'no':>7}"

    yield from ("", "### 2010-2025, each version and the same with random stocks", "", SUMMARY_HEADER, "─" * len(SUMMARY_HEADER))
    for label in MAIN:
        yield summary_row(label, whole[label])
        yield summary_row("  random stocks", chance[label])

    header = f"{'Version':<8}" + "".join(f" │ {f'{p[0].year}-{p[1].year}':>9} {'>SPY':>5} {'MaxDD':>6}" for p in tu.PERIODS)
    yield from ("", "### Lead over SPY in each period", "", header, "─" * len(header))
    for label, results in periods.items():
        yield f"{label:<8}" + "".join(
            f" │ {np.median(o.lead):>+9.1f} {(o.lead > 0).mean():>5.0%} {np.median(o.max_dd):>6.1f}" for o in results
        )

    for label in MAIN:
        yield from ("", f"### Similar settings: {label}", "", SUMMARY_HEADER, "─" * len(SUMMARY_HEADER))
        yield from (summary_row(name, o) for name, o in near[label].items())

    yield from ("", f"### With costs of {HIGH_COST:.2%}", "", SUMMARY_HEADER, "─" * len(SUMMARY_HEADER))
    yield from (summary_row(label, study.run(v, WHOLE, HIGH_COST)) for label, v in MAIN.items())

    header = f"{'Year':<6}" + "".join(f" {label:>7}" for label in MAIN)
    yield from ("", "### Median lead over SPY in each calendar year, in points", "", header, "─" * len(header))
    for i, year in enumerate(whole["A"].years):
        yield f"{year:<6}" + "".join(f" {o.by_year[i]:>+7.1f}" for o in whole.values())
    yield ""
    yield from etf_lines(study.market, whole)


def main() -> None:
    setup_logging()
    config = config_table(CONFIG_ROWS)
    print(config, flush=True)
    lines = []
    for line in report(Study(*load(tu.load_cache()))):
        print(line, flush=True)
        lines.append(line)
    cohorts.write_result(RESULT_PATH, "Do the ideas beat SPY?", config, lines, results_intro=INTRO)


if __name__ == "__main__":
    main()
