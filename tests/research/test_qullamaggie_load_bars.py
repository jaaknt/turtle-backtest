"""`load_bars` must read the universe its `Universe` describes.

The studies that widen the universe (market-cap slabs, the sector cohorts, the relax sweep)
used to copy `load_bars` because it hardcoded the market-cap floor and the sector exclusion.
They now pass a `Universe`, so the repository call has to carry every field through.
"""

from datetime import date, timedelta
from unittest.mock import MagicMock

import polars as pl

from turtlex.repository.query.daily_bars import UNIVERSE_BARS_SCHEMA
from turtlex.research import qullamaggie as research

START = date(2020, 1, 1)
END = date(2020, 6, 30)


def _repo() -> MagicMock:
    repo = MagicMock()
    repo.get_qualified_universe_bars_pl.return_value = pl.DataFrame(schema=UNIVERSE_BARS_SCHEMA)
    return repo


def test_default_universe_reads_the_production_universe() -> None:
    repo = _repo()

    research.load_bars(repo, START, END)

    repo.get_qualified_universe_bars_pl.assert_called_once_with(
        START - timedelta(days=research.WARMUP_DAYS),
        END,
        min_market_cap=research.MIN_MARKET_CAP,
        max_market_cap=None,
        excluded_sectors=list(research.EXCLUDED_SECTORS),
        symbols=None,
        include_renamed=False,
    )


def test_universe_fields_reach_the_repository() -> None:
    repo = _repo()
    universe = research.Universe(
        min_market_cap=0,
        max_market_cap=research.MIN_MARKET_CAP,
        symbols=["A.US"],
        excluded_sectors=(),
        include_renamed=True,
    )

    research.load_bars(repo, START, END, universe)

    repo.get_qualified_universe_bars_pl.assert_called_once_with(
        START - timedelta(days=research.WARMUP_DAYS),
        END,
        min_market_cap=0,
        max_market_cap=research.MIN_MARKET_CAP,
        excluded_sectors=[],
        symbols=["A.US"],
        include_renamed=True,
    )
