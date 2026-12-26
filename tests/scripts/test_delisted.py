"""The parts of the survivorship check that no other study covers.

Run A repeats the published backtest-v4 numbers, which checks the shared pipeline. What only this
script has are the traded value filter and the flags behind its stress test.
"""

import importlib.util
import sys
from datetime import date, timedelta
from pathlib import Path
from types import ModuleType

import polars as pl
import pytest

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "qullamaggie-delisted.py"
D0 = date(2020, 1, 1)


@pytest.fixture(scope="module")
def study() -> ModuleType:
    """The script module, imported by path."""
    spec = importlib.util.spec_from_file_location("qullamaggie_delisted", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look their module up there
    spec.loader.exec_module(module)
    return module


def test_traded_value_is_the_median_of_the_days_before(study: ModuleType) -> None:
    n = study.TRADED_VALUE_DAYS
    bars = pl.DataFrame(
        {
            "symbol": ["A"] * (n + 2) + ["B"],
            "date": [D0 + timedelta(days=i) for i in range(n + 2)] + [D0],
            "adj_close": [2.0] * (n + 3),
            "volume": [100] * n + [10**9, 100, 100],  # the spike is only visible the day after, and only to the mean
        }
    )
    out = study.add_traded_value(bars)["traded_value"].to_list()
    assert out[:n] == [None] * n
    assert out[n:] == [200.0, 200.0, None]


def test_history_flags(study: ModuleType) -> None:
    """GONE stops during the hold. FELL, ROSE and EXIT (on its exit bar) change fivefold, OLD and LATE outside the window."""
    prices = {
        "FINE": [(-900, 10.0), (0, 10.0), (400, 20.0)],
        "GONE": [(0, 10.0), (100, 12.0)],
        "FELL": [(0, 10.0), (100, 2.0), (400, 2.0)],
        "ROSE": [(-300, 1.0), (-299, 5.0), (400, 5.0)],
        "EXIT": [(0, 10.0), (365, 10.0), (368, 1.0)],
        "LATE": [(0, 10.0), (367, 10.0), (368, 1.0)],
        "OLD": [(-900, 1.0), (-800, 5.0), (0, 5.0), (400, 5.0)],
    }
    bars = pl.DataFrame([{"symbol": s, "date": D0 + timedelta(days=d), "adj_close": p} for s, days in prices.items() for d, p in days])
    signals = pl.DataFrame([{"symbol": s, "date": D0, "entry_date": D0, "entry_price": 10.0} for s in prices])
    out = study.add_history_flags(study.cohorts.forward_returns(signals, bars), bars.sort("symbol", "date"))
    assert out["symbol"].to_list() == list(prices)
    assert out.filter("stopped")["symbol"].to_list() == ["GONE"]
    assert out.filter("jump")["symbol"].to_list() == ["FELL", "ROSE", "EXIT"]


def test_run_filters_split_the_trades(study: ModuleType) -> None:
    trades = pl.DataFrame({"symbol": ["X", "X", "GONE", "GONE"], "min_value": [0, 15_000_000, 15_000_000, 10_000_000]})
    runs = study.run_filters(frozenset({"X"}))
    assert {run: trades.filter(condition).height for run, condition in runs.items()} == {"A": 1, "B": 1, "C": 2}
