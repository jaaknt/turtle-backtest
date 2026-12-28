"""The filter check's verdicts, and that removing a filter removes only that one."""

import importlib.util
import sys
from collections.abc import Iterator
from datetime import date, timedelta
from pathlib import Path
from types import ModuleType

import polars as pl
import pytest

from turtlex.research import qullamaggie as qm

_PATH = Path(__file__).parents[2] / "scripts" / "qullamaggie-filter-check.py"


@pytest.fixture(scope="module")
def study() -> Iterator[ModuleType]:
    spec = importlib.util.spec_from_file_location("filter_check", _PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # its dataclasses look their module up while it loads
    spec.loader.exec_module(module)
    yield module
    del sys.modules[spec.name]


@pytest.mark.parametrize(("diff", "high", "word"), [(0.0, 1.0, "drop"), (2.0, 3.0, "drop"), (-1.0, -0.1, "helps"), (-1.0, 0.0, "unclear")])
def test_verdict(study: ModuleType, diff: float, high: float, word: str) -> None:
    assert study.verdict(diff, high) == word


def test_every_filter_can_be_removed_on_its_own(study: ModuleType) -> None:
    assert set(study.FILTERS) == qm.entry_filters(set(), 0.1).keys() | {"cooldown", "ranking"}
    seen = [study.NOW.without(name) for name in study.FILTERS]
    assert len(set(seen)) == len(study.FILTERS)
    assert study.NOW not in seen
    both = study.NOW.without("rsi").without("price")
    assert both.drop == {"rsi", "price"}
    assert both.above == study.NOW.above


@pytest.mark.parametrize(("cooldown", "kept"), [(0, 40), (10, 4), (30, 2), (366, 1)])
def test_cooldown_length(cooldown: int, kept: int) -> None:
    """A stock that qualifies on 40 days in a row."""
    days = [date(2020, 1, 1) + timedelta(days=i) for i in range(40)]
    frame = pl.DataFrame({"symbol": "A", "date": days}).with_columns(
        *(pl.lit(1.0).alias(c) for c in ("sma50", "max_c_50d", "rsi14", "roc_252d", "adr_pct_change"))
    )
    signals = qm.get_signals(
        frame.with_columns(
            *(pl.lit(1.0).alias(c) for c in ("adj_close", "raw_close", "avg_vol_20", "avg_vol_50", "adr_pct", "pct_vs_sma50", "volume"))
        ),
        set(),
        days[0],
        drop=qm.entry_filters(set(), 0.1).keys(),
        cooldown=cooldown,
    )
    assert signals.height == kept
