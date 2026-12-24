"""Tests for turtlex/repository/ingest/daily_bars.py DailyBarsRepository."""

from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from turtlex.repository.ingest import DailyBarsRepository
from turtlex.schema import DailyBar


def _daily_bar(ticker: str = "AAPL.US", bar_date: date = date(2024, 1, 2)) -> DailyBar:
    return DailyBar(ticker=ticker, date=bar_date, open=100.0, high=105.0, low=99.0, close=103.0, adjusted_close=103.0, volume=1000000)


@pytest.mark.anyio
async def test_daily_bars_upsert_empty_returns_zero(session: AsyncMock) -> None:
    repo = DailyBarsRepository(session)
    count = await repo.upsert_batch([])
    assert count == 0
    session.execute.assert_not_called()
    session.commit.assert_not_called()


@pytest.mark.anyio
async def test_daily_bars_upsert_valid_records(session: AsyncMock) -> None:
    repo = DailyBarsRepository(session)
    records = [_daily_bar(bar_date=date(2024, 1, 2)), _daily_bar(bar_date=date(2024, 1, 3))]
    count = await repo.upsert_batch(records)
    assert count == 2
    session.execute.assert_called_once()
    session.commit.assert_called_once()


@pytest.mark.anyio
async def test_fetch_adjusted_closes_keys_by_symbol_and_date(session: AsyncMock) -> None:
    row = SimpleNamespace(symbol="AAPL.US", date=date(2024, 1, 2), adjusted_close=103.0)
    session.execute.return_value = MagicMock(fetchall=MagicMock(return_value=[row]))
    closes = await DailyBarsRepository(session).fetch_adjusted_closes(["AAPL.US"], date(2024, 1, 1), date(2024, 1, 31))
    assert closes == {("AAPL.US", date(2024, 1, 2)): 103.0}


@pytest.mark.anyio
async def test_fetch_symbols_with_bars_before_returns_a_set(session: AsyncMock) -> None:
    session.execute.return_value = MagicMock(fetchall=MagicMock(return_value=[SimpleNamespace(symbol="AAPL.US")]))
    symbols = await DailyBarsRepository(session).fetch_symbols_with_bars_before(["AAPL.US", "NEW.US"], date(2024, 1, 1))
    assert symbols == {"AAPL.US"}
