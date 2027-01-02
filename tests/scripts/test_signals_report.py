"""The outcome of a signal in the signal report."""

import importlib.util
import sys
from datetime import date
from pathlib import Path
from types import ModuleType

import pytest

_PATH = Path(__file__).parents[2] / "scripts" / "qullamaggie-signals.py"
_DATES = [date(2026, 9, 21), date(2026, 9, 22), date(2026, 9, 23), date(2026, 9, 24)]


@pytest.fixture(scope="module")
def report() -> ModuleType:
    spec = importlib.util.spec_from_file_location("qullamaggie_signals", _PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_a_split_is_no_loss(report: ModuleType) -> None:
    # 8 for 1 before the last day, and a fall from 1,600 to 1,200 in old shares
    outcome = report.evaluate_signal(_DATES[1], _DATES, [1500.0, 1600.0, 1600.0, 150.0], [187.5, 200.0, 200.0, 150.0])
    assert outcome.change_pct == pytest.approx(-25.0)
    assert outcome.mdd == pytest.approx(0.25)
    assert outcome.max_day_chg == pytest.approx(0.25)
    assert outcome.curr == 150.0
    assert outcome.split


def test_a_dividend_is_no_split(report: ModuleType) -> None:
    outcome = report.evaluate_signal(_DATES[1], _DATES, [100.0, 100.0, 100.0, 99.0], [98.0, 98.0, 98.0, 99.0])
    assert outcome.change_pct == pytest.approx(1.0 / 98.0 * 100)
    assert not outcome.split
