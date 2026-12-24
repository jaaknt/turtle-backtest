"""Tests for turtlex/repository/ingest/daily_bars.py DailyBarsRepository."""

from collections.abc import Callable
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.sql.compiler import SQLCompiler

from turtlex.repository.ingest import DailyBarsRepository
from turtlex.repository.ingest.daily_bars import StoredBar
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
async def test_fetch_stored_bars_groups_by_symbol_and_date(session: AsyncMock) -> None:
    row = SimpleNamespace(symbol="AAPL.US", date=date(2024, 1, 2), close=104.0, adjusted_close=103.0, volume=5)
    session.execute.return_value = MagicMock(fetchall=MagicMock(return_value=[row]))
    bars = await DailyBarsRepository(session).fetch_stored_bars(["AAPL.US", "NEW.US"], date(2024, 1, 1), date(2024, 1, 31))
    assert bars == {"AAPL.US": {date(2024, 1, 2): StoredBar(104.0, 103.0, 5)}}


@pytest.mark.anyio
async def test_fetch_last_dates_maps_symbol_to_date(session: AsyncMock) -> None:
    row = SimpleNamespace(symbol="AAPL.US", last_date=date(2024, 1, 2))
    session.execute.return_value = MagicMock(fetchall=MagicMock(return_value=[row]))
    assert await DailyBarsRepository(session).fetch_last_dates(["AAPL.US"], date(2024, 2, 1)) == {"AAPL.US": date(2024, 1, 2)}


@pytest.mark.anyio
async def test_rescale_history_is_one_committed_update(session: AsyncMock, compile_statement: Callable[[MagicMock], SQLCompiler]) -> None:
    await DailyBarsRepository(session).rescale_history("AAPL.US", date(2024, 1, 2), 0.125, 1.0, 8.0)
    sql = str(compile_statement(session))
    assert sql.startswith("UPDATE turtle.daily_bars")
    assert "daily_bars.date <=" in sql
    session.commit.assert_awaited_once()


@pytest.mark.anyio
async def test_replace_history_deletes_and_inserts_in_one_transaction(session: AsyncMock) -> None:
    records = [_daily_bar(bar_date=date(2024, 1, 2)), _daily_bar(bar_date=date(2024, 1, 3))]
    assert await DailyBarsRepository(session).replace_history("AAPL.US", date(2024, 1, 4), records) == 2
    assert [str(call.args[0]).split()[0] for call in session.execute.await_args_list] == ["DELETE", "INSERT"]
    session.commit.assert_awaited_once()


@pytest.mark.anyio
@pytest.mark.parametrize("records", [[], [_daily_bar(ticker="MSFT.US")], [_daily_bar(bar_date=date(2024, 1, 4))]])
async def test_replace_history_rejects_bars_that_do_not_belong(session: AsyncMock, records: list[DailyBar]) -> None:
    with pytest.raises(ValueError, match="replacement bars"):
        await DailyBarsRepository(session).replace_history("AAPL.US", date(2024, 1, 4), records)
    session.execute.assert_not_awaited()
