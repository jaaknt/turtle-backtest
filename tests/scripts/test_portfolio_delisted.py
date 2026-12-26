"""The portfolio study's fast simulation: same result as portfolio_sim, and when its exits sell."""

import importlib.util
import sys
from collections.abc import Iterator
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path
from types import ModuleType

import numpy as np
import polars as pl
import pytest

from turtlex.research import portfolio_sim as ps

_PATH = Path(__file__).parents[2] / "scripts" / "qullamaggie-portfolio-delisted.py"
_DAYS = [d for d in (date(2020, 1, 1) + timedelta(days=i) for i in range(900)) if d.weekday() < 5]


@pytest.fixture(scope="module")
def study() -> Iterator[ModuleType]:
    spec = importlib.util.spec_from_file_location("portfolio_delisted", _PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # its dataclasses look their module up while it loads
    spec.loader.exec_module(module)
    yield module
    del sys.modules[spec.name]


def _prices(study: ModuleType, closes: np.ndarray) -> object:
    n = closes.shape[1]
    flat = np.zeros(closes.shape, dtype=int)
    return study.Prices(_DAYS[:n], np.array([ps.to_dint(d) for d in _DAYS[:n]]), np.ones(n), np.zeros(n, dtype=int), closes, flat)


def _one_trade(study: ModuleType, path: list[float]) -> tuple[object, object]:
    """A stock bought at 100 on the first day, with the given closes."""
    prices = _prices(study, np.array([path]))
    first = ps.to_dint(_DAYS[0])
    never = first + 10_000
    trades = study.Trades(np.array([0]), np.array([0]), np.array([100.0]), np.array([50]), np.array([first - 1]), np.array([never]))
    return prices, trades


def test_one_run_repeats_the_portfolio_simulator(study: ModuleType) -> None:
    """More signals than the cash can buy, stocks that stop trading, and holds that end within the period."""
    rng = np.random.default_rng(1)
    n, stocks = len(_DAYS), 40
    paths = 50 * np.exp(np.cumsum(rng.normal(0.0005, 0.03, (stocks, n)), axis=1))
    stops = {s: n - 200 if s % 7 == 0 else n for s in range(stocks)}
    bars = pl.concat(
        pl.DataFrame(
            {"symbol": f"S{s:02}", "date": _DAYS[: stops[s]], "adj_close": paths[s, : stops[s]], "adj_open": paths[s, : stops[s]] * 0.99}
        )
        for s in range(stocks)
    )
    market = ps.SimMarket.from_bars(bars, _DAYS)
    rows = sorted((int(rng.integers(0, n - 210)), s, int(rng.integers(20, 100))) for s in range(stocks) for _ in range(4))
    by_day: dict[int, list[dict]] = {}
    for day, s, score in rows:
        fill = {"symbol": f"S{s:02}", "date": _DAYS[day], "ranking": score, "entry_px": paths[s, day + 1] * 0.99}
        by_day.setdefault(ps.to_dint(_DAYS[day + 1]), []).append(fill)
    expected = ps.run_sim(market, by_day, ps.SimParams(0.03, study.INIT_EQUITY))
    assert expected["skipped"] > 0

    signals = pl.DataFrame(
        [
            (
                f"S{s:02}",
                _DAYS[day],
                _DAYS[day + 1],
                paths[s, day + 1] * 0.99,
                score,
                s,
                market.stopped.get(f"S{s:02}", ps.to_dint(_DAYS[-1]) + 999),
            )
            for day, s, score in rows
        ],
        schema=["symbol", "date", "entry_date", "entry_price", "ranking", "stock", "last"],
        orient="row",
    )
    closes = np.array([np.where(np.arange(n) < stops[s], paths[s], paths[s, stops[s] - 1]) for s in range(stocks)])
    prices = _prices(study, closes)
    trades = study.to_trades(signals, prices.dints)  # type: ignore[attr-defined]
    equity, cash, bought = study.simulate(prices, trades, study.NOW, (_DAYS[0], _DAYS[-1]), np.array([0]), -trades.score[None, :])
    assert bought[0] == expected["taken"]
    np.testing.assert_allclose(equity[0], expected["eq"], rtol=1e-9)
    np.testing.assert_allclose(cash[0], expected["cash"], atol=1e-6)


@pytest.mark.parametrize(
    ("rule", "path", "day"),
    [
        ({"stop": 0.20}, [100, 90, 80, 120, 120], 2),
        ({"trail": 0.25}, [100, 140, 110, 104, 200], 3),
        ({"trail": 0.25, "late": 1}, [100, 140, 110, 104, 200], 4),
        ({"trail": 0.25, "trail_from": 0.25}, [100, 110, 75, 130, 97], 4),
        ({"slow_after": 3}, [100, 90, 104, 104, 104], 3),
        ({"hold": 1}, [100, 90, 80, 70, 60], 1),
        ({"stop": 0.50}, [100, 90, 80, 70, 60], 5),
    ],
)
def test_an_exit_sells_at_the_first_close_that_meets_it(study: ModuleType, rule: dict[str, float], path: list[float], day: int) -> None:
    prices, trades = _one_trade(study, [float(p) for p in path])
    assert study.exit_days(prices, trades, study.Exit(**rule))[0] == day


def test_the_monthly_limit_stops_buying_until_the_next_month(study: ModuleType) -> None:
    n = 40
    prices = _prices(study, np.full((1, n), 100.0))
    first = prices.dints[0]  # type: ignore[attr-defined]
    entry = np.arange(n)
    never = np.full(n, first + 10_000)
    trades = study.Trades(np.zeros(n, dtype=int), entry, np.full(n, 100.0), entry, prices.dints, never)  # type: ignore[attr-defined]
    version = replace(study.SIMPLE, monthly=2)
    _, _, bought = study.simulate(prices, trades, version, (_DAYS[0], _DAYS[n - 1]), np.array([0]), entry[None, :])
    assert bought[0] == 2 * len({(d.year, d.month) for d in _DAYS[:n]})


def test_streaks_count_from_the_last_break(study: ModuleType) -> None:
    assert study.streaks(np.array([True, True, False, True, True, True])).tolist() == [1, 2, 0, 1, 2, 3]
