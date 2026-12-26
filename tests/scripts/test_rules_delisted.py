"""The uncertainty range and the versions of the entry rule study."""

import importlib.util
from datetime import date
from pathlib import Path
from types import ModuleType

import polars as pl
import pytest

from turtlex.research import qullamaggie as qm
from turtlex.research import traded_universe as tu

_PATH = Path(__file__).parents[2] / "scripts" / "qullamaggie-rules-delisted.py"


@pytest.fixture(scope="module")
def study() -> ModuleType:
    spec = importlib.util.spec_from_file_location("rules_delisted", _PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _trades(offset: float) -> pl.DataFrame:
    days = [date(year, month, 5) for first, last in tu.PERIODS for year in range(first.year, last.year + 1) for month in range(1, 13)]
    return pl.DataFrame({"date": days, "ret": [0.01 * (day.month + day.year % 7) + offset for day in days]})


def test_what_the_market_did_in_a_month_cancels_out(study: ModuleType) -> None:
    """Returns that differ by the same amount in every month leave no uncertainty."""
    assert study.difference_range(_trades(0.0), _trades(0.02)) == pytest.approx((2.0, 2.0, 2.0))


def test_a_difference_from_one_month_is_uncertain(study: ModuleType) -> None:
    lucky = _trades(0.0).with_columns(pl.when(pl.col("date") == date(2018, 3, 5)).then(20.0).otherwise("ret").alias("ret"))
    diff, low, high = study.difference_range(_trades(0.0), lucky)
    assert low == pytest.approx(0.0) and high > diff > 0


def test_every_version_drops_a_known_rule(study: ModuleType) -> None:
    known = qm.entry_filters(set(), 0.12).keys()
    assert all(set(version.drop) <= known for version in study.VERSIONS)
