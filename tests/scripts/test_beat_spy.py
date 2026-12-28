"""The simulators behind docs/research/test-rules.md: fills, costs, idle cash in SPY and the monthly momentum portfolio."""

import importlib.util
import sys
from collections.abc import Iterator
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np
import pytest

from turtlex.research.portfolio_sim import to_dint

_PATH = Path(__file__).parents[2] / "scripts" / "beat-spy.py"
_DAYS = [d for d in (date(2018, 1, 1) + timedelta(days=i) for i in range(1500)) if d.weekday() < 5]
_COST = 0.01


@pytest.fixture(scope="module")
def study() -> Iterator[ModuleType]:
    spec = importlib.util.spec_from_file_location("beat_spy", _PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # its dataclasses look their module up while it loads
    spec.loader.exec_module(module)
    yield module
    del sys.modules[spec.name]


def _market(study: ModuleType, opens: np.ndarray, closes: np.ndarray, spy: np.ndarray | None = None, **changed: np.ndarray) -> Any:
    n = closes.shape[1]
    yes = np.ones(closes.shape, dtype=bool)
    spy = np.ones(n) if spy is None else spy
    market = study.Market(
        days=_DAYS[:n],
        dints=np.array([to_dint(d) for d in _DAYS[:n]]),
        spy_open=spy * 0.999,
        spy_close=spy,
        opens=opens,
        closes=closes,
        traded=yes,
        fits=yes,
        cheap=yes,
        adr=np.tile(np.arange(len(closes), dtype=float)[:, None], n),
        last=np.full(len(closes), n * 9),
    )
    return replace(market, **changed)


def _random_market(study: ModuleType, stocks: int, days: int, seed: int = 1) -> Any:
    rng = np.random.default_rng(seed)
    closes = 50 * np.exp(np.cumsum(rng.normal(0.0005, 0.03, (stocks, days)), axis=1))
    spy = 100 * np.exp(np.cumsum(rng.normal(0.0004, 0.01, days)))
    return _market(study, closes * np.exp(rng.normal(0, 0.01, closes.shape)), closes, spy)


def test_a_stop_is_decided_at_the_close_and_sold_at_the_next_open(study: ModuleType) -> None:
    closes = np.array([[100.0, 110, 130, 97, 50, 50]])
    opens = np.array([[100.0, 100, 110, 130, 90, 50]])
    market = _market(study, opens, closes)
    trades = study.Trades(np.array([0]), np.array([0]), np.array([1]))
    assert study.sale_days(market, trades, study.B)[0] == 4  # the close of 97 is 25.4% below 130

    run = study.run_breakout(market, trades, study.B, (0, 6), np.array([0]), np.zeros((1, 1)), _COST)
    cash = 30_000 - 900 * 1.01
    np.testing.assert_allclose(run.equity[0], [30_000, cash + 990, cash + 1170, cash + 873, *[cash + 9 * 90 * 0.99] * 2])


def test_the_stop_waits_for_the_gain_and_the_hold_ends_a_trade_without_one(study: ModuleType) -> None:
    closes = np.full((1, 300), 100.0)
    closes[0, 1:] = 60.0
    market = _market(study, closes, closes)
    trades = study.Trades(np.array([0]), np.array([0]), np.array([0]))
    for version in (study.A, study.B):
        sold = int(study.sale_days(market, trades, version)[0])
        assert _DAYS[sold - 1] >= _DAYS[0] + timedelta(days=366) > _DAYS[sold - 2]


def test_a_delisted_stock_is_sold_at_its_last_close(study: ModuleType) -> None:
    prices = np.array([[100.0, 100, 40, 40, 40]])
    market = _market(study, prices, prices, last=np.array([2]))
    assert study.sale_days(market, study.Trades(np.array([0]), np.array([0]), np.array([1])), study.A)[0] == 3


def test_idle_cash_in_spy_without_trades_is_spy(study: ModuleType) -> None:
    market = _random_market(study, 1, 700)
    none = study.Trades(*[np.empty(0, dtype=int)] * 3)
    starts = np.array([0, 30])
    run = study.run_breakout(market, none, study.MAIN["A+SPY"], (0, 700), starts, np.empty((2, 0)), _COST)
    result = study.measure(market, run, _COST)
    np.testing.assert_allclose(result.lead, 0, atol=1e-9)
    np.testing.assert_allclose(result.without_best, 0, atol=1e-9)
    np.testing.assert_allclose(run.equity[1, :30], 30_000)


@pytest.mark.parametrize("spy_cash", [False, True])
def test_breakout_runs_repeat_a_simple_simulation(study: ModuleType, spy_cash: bool) -> None:
    """More signals than money, one run at a time, with a dictionary of positions."""
    market = _random_market(study, 30, 600)
    rng = np.random.default_rng(2)
    signal = np.sort(rng.integers(0, 590, 400))
    trades = study.Trades(rng.integers(0, 30, 400), signal, signal + 1)
    version = replace(study.B, spy_cash=spy_cash)
    starts, order = np.array([0, 25]), rng.random((2, 400))
    run = study.run_breakout(market, trades, version, (0, 600), starts, order, _COST)
    sold_on = study.sale_days(market, trades, version)
    for r, start in enumerate(starts):
        cash, spy, buys = 30_000.0, 0.0, 0
        held: dict[int, float] = {}
        for day in range(start, 600):
            for k in [k for k in held if sold_on[k] == day]:
                cash += held.pop(k) * market.opens[trades.stock[k], day] * (1 - _COST)
            value = cash + spy * market.spy_open[day] + sum(n * market.opens[trades.stock[k], day] for k, n in held.items())
            for k in sorted(np.flatnonzero(trades.entry == day).tolist(), key=lambda k: order[r, k]):
                need = 0.03 * value * (1 + _COST)
                if cash < need and spy_cash:
                    part = min(spy, (need - cash) / (1 - _COST) / market.spy_open[day])
                    if cash + part * market.spy_open[day] * (1 - _COST) >= need - 1e-9:
                        spy, cash = spy - part, cash + part * market.spy_open[day] * (1 - _COST)
                if cash >= need - 1e-9:
                    cash -= need
                    held[k] = 0.03 * value / market.opens[trades.stock[k], day]
                    buys += 1
            if spy_cash:
                spy, cash = spy + cash / (1 + _COST) / market.spy_open[day], 0.0
            worth = cash + spy * market.spy_close[day] + sum(n * market.closes[trades.stock[k], day] for k, n in held.items())
            assert run.equity[r, day] == pytest.approx(worth, rel=1e-9)
        assert run.buys[r] == buys
        assert 0 < buys < 400


def test_momentum_leaves_out_volatile_stocks_and_the_latest_month(study: ModuleType) -> None:
    n = 300
    rates = np.linspace(0.0, 0.009, 10)
    closes = 10 * np.exp(rates[:, None] * np.arange(n))
    closes[2, n - 15 :] *= 50  # a jump within the latest month doesn't count
    market = _market(study, closes, closes)
    best = study.ranked(market, study.Momentum(), n - 1)
    assert best.tolist() == [6, 5, 4, 3, 2, 1, 0]  # the ADR rises with the row, so 7, 8 and 9 are out
    poor = market.fits.copy()
    poor[6, n - 1] = False
    assert 6 not in study.ranked(replace(market, fits=poor), study.Momentum(), n - 1)


def test_momentum_only_uses_prices_up_to_the_day_before_it_trades(study: ModuleType) -> None:
    market = _random_market(study, 40, 700)
    version = study.Momentum(hold=5)
    window = (300, 700)
    changed = replace(market, opens=market.opens.copy(), closes=market.closes.copy())
    changed.opens[:, 501:] *= np.linspace(0.5, 2, 40)[:, None]
    changed.closes[:, 500:] *= np.linspace(0.5, 2, 40)[:, None]
    before, after = (study.run_momentum(m, version, window, _COST) for m in (market, changed))
    np.testing.assert_allclose(before.equity[:, :200], after.equity[:, :200])


def test_momentum_pays_its_costs_and_keeps_a_stock_in_the_wider_list(study: ModuleType) -> None:
    n = 700
    closes = 10 * np.exp(np.linspace(0.0, 0.0009, 10)[:, None] * np.arange(n))
    market = _market(study, closes, closes)
    version = study.Momentum(hold=2, volatile=0.0)
    run = study.run_momentum(market, version, (300, n), _COST)
    assert run.buys.tolist() == [2] * 48  # the ranking never changes
    start = run.starts[0]
    amount = 30_000 / 2 / (1 + _COST)
    np.testing.assert_allclose(run.equity[0, start - 300], 2 * amount)
    np.testing.assert_allclose(run.equity[0, -1], (amount * closes[8:, -1] / closes[8:, start]).sum())


def test_random_momentum_stocks_trade_as_often_as_the_real_ones(study: ModuleType) -> None:
    market = _random_market(study, 60, 900)
    version = study.Momentum(hold=5)
    own = study.run_momentum(market, version, (300, 900), _COST)
    chance = study.run_momentum(market, version, (300, 900), _COST, like=own)
    more = [c - o for a, b in zip(chance.sales, own.sales, strict=True) for c, o in zip(a, b, strict=True)]
    assert min(more) >= 0
    assert np.mean(own.buys) > 5
    assert not np.allclose(own.equity, chance.equity)


def test_a_stand_in_is_another_stock_about_as_volatile(study: ModuleType) -> None:
    prices = np.full((200, 5), 50.0)
    market = _market(study, prices, prices)
    market.fits[101, :] = False
    trades = study.Trades(np.full(500, 100), np.zeros(500, dtype=int), np.ones(500, dtype=int))
    drawn = study.stand_ins(market, trades, np.random.default_rng(3)).stock
    assert set(drawn) <= set(range(74, 127)) - {100, 101}
    assert len(set(drawn)) > 40


def test_every_condition_is_needed_to_pass(study: ModuleType) -> None:
    market = _random_market(study, 1, 700)
    run = study.run_breakout(
        market, study.Trades(*[np.empty(0, dtype=int)] * 3), study.A, (0, 700), np.zeros(4, dtype=int), np.empty((4, 0)), 0
    )
    base = study.measure(market, run, 0)

    def made(lead: list[float], rest: float = 1.0) -> Any:
        return replace(base, lead=np.array(lead), without_best=np.full(4, rest))

    good = {
        "whole": made([3.0] * 4),
        "periods": [made([1.0] * 4)] * 2 + [made([-1.0] * 4)],
        "near": [made([1.0] * 4)] * 2,
        "chance": made([0.0] * 4),
    }
    assert all(ok for _, ok in study.conditions(**good))
    failing = [
        {"whole": made([1.9] * 4)},
        {"periods": [made([1.0] * 4)] + [made([-1.0] * 4)] * 2},
        {"whole": made([3.0] * 4, rest=-0.1)},
        {"whole": made([9.0, 9.0, -1.0, -1.0])},
        {"near": [made([-0.1] * 4), made([5.0] * 4)]},
        {"chance": made([3.1] * 4)},
    ]
    for number, change in enumerate(failing):
        assert [ok for _, ok in study.conditions(**(good | change))] == [i != number for i in range(6)]
