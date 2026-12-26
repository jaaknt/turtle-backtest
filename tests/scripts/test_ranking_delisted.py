"""The month-by-month ordering and the matched selections of the ranking study."""

import importlib.util
from datetime import date
from pathlib import Path
from types import ModuleType

import polars as pl
import pytest

from turtlex.research import qullamaggie as qm
from turtlex.research import traded_universe as tu

_PATH = Path(__file__).parents[2] / "scripts" / "qullamaggie-ranking-delisted.py"


@pytest.fixture(scope="module")
def study() -> ModuleType:
    spec = importlib.util.spec_from_file_location("ranking_delisted", _PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _trades(scores: list[int], rets: list[float], months: list[int]) -> pl.DataFrame:
    """One trade per item, repeated in the first year of every period."""
    frames = [
        pl.DataFrame({"ranking": scores, "ret": rets, "date": [date(first.year, m, 5) for m in months]}).with_row_index("symbol")
        for first, _ in tu.PERIODS
    ]
    return pl.concat(frames)


def test_a_perfect_order_within_each_month(study: ModuleType) -> None:
    trades = _trades([30, 40, 50, 30, 40, 50], [0.1, 0.2, 0.3, 0.5, 0.6, 0.7], [1, 1, 1, 2, 2, 2])
    _, correlation = study.gap_and_correlation(study.order_in_month(trades, "ranking", tu.PERIODS[0]).sum(axis=0))
    assert correlation == pytest.approx(1.0)


def test_a_score_that_is_only_high_in_good_months_orders_nothing(study: ModuleType) -> None:
    """High scores in the good month, but within each month the returns don't follow the score."""
    trades = _trades([30, 31, 32, 80, 81, 82], [0.0, 0.3, 0.0, 1.0, 1.3, 1.0], [1, 1, 1, 2, 2, 2])
    gap, correlation = study.gap_and_correlation(study.order_in_month(trades, "ranking", tu.PERIODS[0]).sum(axis=0))
    assert gap == pytest.approx(0.0) and correlation == pytest.approx(0.0)
    chosen = trades.filter(pl.col("ranking") >= 80)
    assert study.versus_month(trades, chosen, tu.PERIODS[0]) == pytest.approx(0.0)


def test_another_score_keeps_as_many_trades_in_each_period(study: ModuleType) -> None:
    trades = _trades([30, 50, 60, 40], [0.1, 0.2, 0.3, 0.4], [1, 1, 2, 2]).with_columns(pl.col("ret").alias("other"))
    kept = study.same_number(trades, "other")
    assert kept.height == trades.filter(pl.col("ranking") >= qm.MIN_RANKING).height
    assert set(kept["ret"]) == {0.3, 0.4}


def test_the_parts_add_up_to_the_score(study: ModuleType) -> None:
    """Each point is left out of exactly one of the three partial scores."""
    trades = pl.DataFrame({"date": [date(2020, 1, 2)], "raw_close": [15.0], "adr_pct": [0.06], "pct_vs_sma50": [0.25]})
    scored = study.add_scores(qm.add_ranking(trades)).row(0, named=True)
    assert scored["no_adr"] + scored["no_distance"] + scored["no_price"] == 2 * scored["ranking"]
