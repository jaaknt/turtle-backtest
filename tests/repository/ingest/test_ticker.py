"""Tests for turtlex/repository/ingest/ticker.py TickerRepository."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.dialects import postgresql

from turtlex.repository.ingest import TickerRepository
from turtlex.repository.ingest.ticker import is_share
from turtlex.schema import Ticker


def _ticker(code: str = "AAPL") -> Ticker:
    return Ticker(Code=code, Name="Apple", Country="USA", Exchange="NASDAQ", Currency="USD", Type="Common Stock")


@pytest.mark.anyio
async def test_ticker_upsert_returns_total_count(session: AsyncMock) -> None:
    repo = TickerRepository(session)
    tickers = [_ticker("AAPL"), _ticker("MSFT"), _ticker("GOOG")]
    total = await repo.upsert(tickers, batch_size=2)
    assert total == 3
    assert session.execute.call_count == 2  # two batches: [0:2] and [2:3]
    session.commit.assert_called_once()


@pytest.mark.anyio
async def test_ticker_upsert_appends_us_suffix(session: AsyncMock) -> None:
    """Verifies the INSERT values use `code + '.US'` for the ticker code column."""
    captured: list = []

    async def capture_stmt(stmt):  # type: ignore[no-untyped-def]
        captured.append(stmt)

    session.execute.side_effect = capture_stmt

    repo = TickerRepository(session)
    await repo.upsert([_ticker("AAPL")])

    # The statement carries compiled values; inspect via the INSERT clause
    stmt = captured[0]
    # pg_insert statement stores values in .statement.parameters or directly
    # We verify by inspecting the compile-level parameters on the insert
    compiled = stmt.compile(compile_kwargs={"literal_binds": True})
    sql = str(compiled)
    assert "AAPL.US" in sql
    assert "AAPL" in sql


@pytest.mark.anyio
async def test_ticker_upsert_clears_the_company_number_of_a_code_that_changed_hands(session: AsyncMock) -> None:
    await TickerRepository(session).upsert([_ticker("AAPL")])

    sql = " ".join(str(session.execute.call_args.args[0].compile(dialect=postgresql.dialect())).split())  # type: ignore[no-untyped-call]
    assert "cik = CASE WHEN (excluded.status = " in sql
    assert "turtle.ticker.name != excluded.name)) THEN NULL ELSE turtle.ticker.cik END" in sql


@pytest.mark.anyio
async def test_fetch_us_downloadable_tickers(session: AsyncMock) -> None:
    mock_rows = [MagicMock(code=f"TICK{i}.US") for i in range(5)]
    mock_result = MagicMock()
    mock_result.fetchall.return_value = mock_rows
    session.execute.return_value = mock_result

    repo = TickerRepository(session)
    result = await repo.fetch_us_downloadable_tickers()

    assert result == mock_rows
    session.execute.assert_called_once()


@pytest.mark.anyio
async def test_fetch_tickers_no_limit(session: AsyncMock) -> None:
    mock_rows = [MagicMock(exchange_code=f"TICK{i}") for i in range(5)]
    mock_result = MagicMock()
    mock_result.fetchall.return_value = mock_rows
    session.execute.return_value = mock_result

    repo = TickerRepository(session)
    result = await repo.fetch_tickers(country="USA", limit=None)

    assert result == mock_rows
    session.execute.assert_called_once()


@pytest.mark.anyio
async def test_fetch_tickers_with_limit(session: AsyncMock) -> None:
    mock_rows = [MagicMock(exchange_code=f"TICK{i}") for i in range(5)]
    mock_result = MagicMock()
    mock_result.fetchall.return_value = mock_rows
    session.execute.return_value = mock_result

    repo = TickerRepository(session)
    result = await repo.fetch_tickers(country="USA", limit=2)

    assert result == mock_rows[:2]


@pytest.mark.anyio
async def test_ticker_upsert_stores_the_status(session: AsyncMock) -> None:
    await TickerRepository(session).upsert([_ticker("TWTR")], status="inactive")
    assert "inactive" in session.execute.call_args.args[0].compile().params.values()


@pytest.mark.anyio
async def test_nightly_downloads_read_only_active_tickers(session: AsyncMock) -> None:
    session.execute.return_value = MagicMock()
    repo = TickerRepository(session)
    await repo.fetch_us_downloadable_tickers()
    await repo.fetch_tickers(country="USA")
    history, company = (str(call.args[0].compile(compile_kwargs={"literal_binds": True})) for call in session.execute.call_args_list)
    assert "t.status = 'active'" in history
    assert "ticker.status = 'active'" in company


@pytest.mark.anyio
async def test_delisted_without_bars_leaves_out_other_securities(session: AsyncMock) -> None:
    rows = [("TWTR", "Twitter Inc"), ("AEVA-WS", "AEVA-WS"), ("P_old", "Pandora Media Inc")]
    result = MagicMock()
    result.fetchall.return_value = [SimpleNamespace(code=f"{code}.US", exchange_code=code, name=name) for code, name in rows]
    session.execute.return_value = result

    assert await TickerRepository(session).fetch_delisted_without_bars() == ["TWTR.US", "P_old.US"]
    sql = str(session.execute.call_args.args[0].compile(compile_kwargs={"literal_binds": True}))
    assert "ticker.status = 'inactive'" in sql
    assert "NOT (EXISTS" in sql


@pytest.mark.parametrize("code", ["TWTR", "P_old", "AAC_old3", "RDS-A", "JW-B", "UNT", "GOOGL", "SNOW", "BLUR", "ZVO", "ZZZOD"])
def test_is_share_keeps_shares(code: str) -> None:
    assert is_share(code, "Unit Corporation")


@pytest.mark.parametrize(
    "code",
    [
        "AEVA-WS",
        "BAC-WS-A",
        "AAC-UN",
        "GCMGW",
        "TDACU_old",
        "CNACR",
        "CELG-R_old",
        "ARMK-WI",
        "CFC-P-B",
        "NTEST-V",
        "ZTEST",
        "ZAZZT",
        "ZVZZCNX",
    ],
)
def test_is_share_rejects_other_securities_by_code(code: str) -> None:
    assert not is_share(code, "Some Company Inc")


@pytest.mark.parametrize("name", ["Ouster, Inc. Warrants", "Zions Bancorporation WT EXP 111418", "NASDAQ TEST STOCK"])
def test_is_share_rejects_other_securities_by_name(name: str) -> None:
    assert not is_share("ABCDZ", name)
