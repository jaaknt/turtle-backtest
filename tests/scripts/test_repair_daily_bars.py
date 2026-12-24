"""Tests for how scripts/repair-daily-bars.py joins a source to the bars that are kept."""

import importlib.util
import sys
from datetime import date
from pathlib import Path

import pytest

from turtlex.schema import DailyBar

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "repair-daily-bars.py"
spec = importlib.util.spec_from_file_location("repair_daily_bars", SCRIPT)
assert spec is not None and spec.loader is not None
repair = importlib.util.module_from_spec(spec)
sys.modules["repair_daily_bars"] = repair  # dataclasses look their module up here
spec.loader.exec_module(repair)

D = [date(2026, 1, 28), date(2026, 1, 29), date(2026, 1, 30), date(2026, 2, 2)]


def _bar(day: date, close: float, adjusted: float, volume: int, ticker: str = "AAA.US") -> DailyBar:
    return DailyBar(ticker=ticker, date=day, open=close, high=close, low=close, close=close, adjusted_close=adjusted, volume=volume)


def test_former_code_is_scaled_by_share_exchange_and_later_dividends() -> None:
    current = [_bar(D[2], 1.0, 1.0, 1), _bar(D[3], 200.0, 190.0, 500)]
    bars = repair.rebuild("AAA.US", repair.Repair("OLD.US", before=D[3], shares=2.0), current, [_bar(D[2], 100.0, 100.0, 1000, "OLD.US")])
    assert [(b.ticker, b.date, b.close, b.volume) for b in bars] == [("AAA.US", D[2], 100.0, 500)]
    assert bars[0].adjusted_close == pytest.approx(190.0)


def test_local_source_also_corrects_the_bars_it_does_not_cover() -> None:
    current = [_bar(D[0], 1600.0, 400.0, 25), _bar(D[1], 1616.0, 404.0, 50), _bar(D[2], 1632.0, 408.0, 75), _bar(D[3], 26.0, 13.0, 400)]
    local = [_bar(D[1], 101.0, 50.5, 200), _bar(D[2], 102.0, 51.0, 300), _bar(D[3], 26.0, 26.0, 400)]
    bars = repair.rebuild("AAA.US", repair.Repair(repair.LOCAL, before=D[3]), current, local)
    assert [(b.date, b.close, b.adjusted_close, b.volume) for b in bars] == [
        (D[0], 100.0, 25.0, 100),
        (D[1], 101.0, 25.25, 200),
        (D[2], 102.0, 25.5, 300),
    ]


def test_whole_history_is_cut_at_until() -> None:
    source = [_bar(d, 5.0, 5.0, 10, "NEW.US") for d in D]
    bars = repair.rebuild("AAA.US", repair.Repair("NEW.US", until=D[1]), [], source)
    assert [(b.ticker, b.date) for b in bars] == [("AAA.US", D[0]), ("AAA.US", D[1])]
