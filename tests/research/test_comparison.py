"""The uncertainty range of a difference between two versions."""

from datetime import date

import polars as pl
import pytest

from turtlex.research import comparison
from turtlex.research import traded_universe as tu


def _trades(offset: float) -> pl.DataFrame:
    days = [date(year, month, 5) for first, last in tu.PERIODS for year in range(first.year, last.year + 1) for month in range(1, 13)]
    return pl.DataFrame({"date": days, "ret": [0.01 * (day.month + day.year % 7) + offset for day in days]})


def test_what_the_market_did_in_a_month_cancels_out() -> None:
    """Returns that differ by the same amount in every month leave no uncertainty."""
    assert comparison.difference_range(_trades(0.0), _trades(0.02)) == pytest.approx((2.0, 2.0, 2.0))


def test_a_difference_from_one_month_is_uncertain() -> None:
    lucky = _trades(0.0).with_columns(pl.when(pl.col("date") == date(2018, 3, 5)).then(20.0).otherwise("ret").alias("ret"))
    diff, low, high = comparison.difference_range(_trades(0.0), lucky)
    assert low == pytest.approx(0.0) and high > diff > 0
