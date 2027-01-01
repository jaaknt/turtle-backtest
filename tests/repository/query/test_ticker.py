"""Tests for TickerQueryRepository sync ticker list reads."""

from decimal import Decimal
from unittest.mock import MagicMock

from turtlex.repository.query.ticker import TickerQueryRepository
from turtlex.repository.tables import EXCLUDED_SECTORS


def _make_engine_mock(rows: list[MagicMock]) -> MagicMock:
    mock_result = MagicMock()
    mock_result.fetchall.return_value = rows
    mock_conn = MagicMock()
    mock_conn.execute.return_value = mock_result
    mock_conn.__enter__ = MagicMock(return_value=mock_conn)
    mock_conn.__exit__ = MagicMock(return_value=False)
    mock_engine = MagicMock()
    mock_engine.connect.return_value = mock_conn
    return mock_engine


def test_ticker_query_get_symbol_list_returns_codes() -> None:
    rows = [MagicMock(code=c) for c in ["AAPL.US", "AMZN.US", "TSLA.US"]]
    engine = _make_engine_mock(rows)
    repo = TickerQueryRepository(engine)
    result = repo.get_symbol_list("USA")
    assert result == ["AAPL.US", "AMZN.US", "TSLA.US"]


def test_ticker_query_get_symbol_list_empty() -> None:
    engine = _make_engine_mock([])
    repo = TickerQueryRepository(engine)
    result = repo.get_symbol_list("USA")
    assert result == []


def test_ticker_query_get_symbol_list_min_code_filter() -> None:
    rows = [MagicMock(code=c) for c in ["AAPL.US", "AMZN.US", "GOOGL.US", "MSFT.US", "TSLA.US"]]
    engine = _make_engine_mock(rows)
    repo = TickerQueryRepository(engine)
    assert repo.get_symbol_list("USA", min_code="MSFT.US") == ["MSFT.US", "TSLA.US"]
    assert repo.get_symbol_list("USA", min_code="Z") == []
    assert repo.get_symbol_list("USA", min_code="") == ["AAPL.US", "AMZN.US", "GOOGL.US", "MSFT.US", "TSLA.US"]


def test_ticker_query_get_symbol_list_limit() -> None:
    rows = [MagicMock(code=c) for c in ["AAPL.US", "AMZN.US", "TSLA.US"]]
    engine = _make_engine_mock(rows)
    repo = TickerQueryRepository(engine)
    assert repo.get_symbol_list("USA", limit=2) == ["AAPL.US", "AMZN.US"]
    assert repo.get_symbol_list("USA", limit=None) == ["AAPL.US", "AMZN.US", "TSLA.US"]


def test_ticker_query_get_qullamaggie_qualified_symbols_returns_codes() -> None:
    rows = [MagicMock(code=c) for c in ["AAPL.US", "NVDA.US"]]
    engine = _make_engine_mock(rows)
    repo = TickerQueryRepository(engine)
    assert repo.get_qullamaggie_qualified_symbols() == ["AAPL.US", "NVDA.US"]


def test_ticker_query_get_qullamaggie_qualified_symbols_limit() -> None:
    rows = [MagicMock(code=c) for c in ["AAPL.US", "AMZN.US", "NVDA.US"]]
    engine = _make_engine_mock(rows)
    repo = TickerQueryRepository(engine)
    assert repo.get_qullamaggie_qualified_symbols(limit=2) == ["AAPL.US", "AMZN.US"]


def test_ticker_query_get_group_ticker_codes_returns_set() -> None:
    rows = [MagicMock(ticker_code=c) for c in ["DUOL.US", "PRGS.US", "GENI.US"]]
    engine = _make_engine_mock(rows)
    repo = TickerQueryRepository(engine)
    assert repo.get_group_ticker_codes("lightyear") == {"DUOL.US", "PRGS.US", "GENI.US"}


def test_ticker_query_get_group_ticker_codes_unknown_group_is_empty() -> None:
    engine = _make_engine_mock([])
    repo = TickerQueryRepository(engine)
    assert repo.get_group_ticker_codes("nope") == set()


def test_ticker_query_get_group_ticker_codes_does_not_join_ticker_table() -> None:
    engine = _make_engine_mock([])
    repo = TickerQueryRepository(engine)
    repo.get_group_ticker_codes("lightyear")

    sql = str(engine.connect.return_value.execute.call_args.args[0])
    assert "turtle.ticker_group" in sql
    assert "JOIN" not in sql.upper()


def test_ticker_query_get_sectors_maps_code_to_sector() -> None:
    rows = [
        MagicMock(ticker_code="AAPL.US", sector="Information Technology"),
        MagicMock(ticker_code="JNJ.US", sector="Health Care"),
    ]
    repo = TickerQueryRepository(_make_engine_mock(rows))
    assert repo.get_sectors() == {"AAPL.US": "Information Technology", "JNJ.US": "Health Care"}


def test_ticker_query_get_sectors_empty() -> None:
    repo = TickerQueryRepository(_make_engine_mock([]))
    assert repo.get_sectors() == {}


def test_ticker_query_get_market_caps_maps_code_to_int_cap() -> None:
    rows = [
        MagicMock(ticker_code="AAPL.US", market_cap=Decimal("3000000000000")),
        MagicMock(ticker_code="DUOL.US", market_cap=9_000_000_000),
    ]
    repo = TickerQueryRepository(_make_engine_mock(rows))
    caps = repo.get_market_caps()
    assert caps == {"AAPL.US": 3_000_000_000_000, "DUOL.US": 9_000_000_000}
    assert all(type(cap) is int for cap in caps.values())


def test_ticker_query_get_market_caps_empty() -> None:
    repo = TickerQueryRepository(_make_engine_mock([]))
    assert repo.get_market_caps() == {}


def test_ticker_query_get_market_caps_keeps_only_positive_caps() -> None:
    engine = _make_engine_mock([])
    TickerQueryRepository(engine).get_market_caps()

    sql = str(engine.connect.return_value.execute.call_args.args[0])
    assert "turtle.company.market_cap >" in sql


def test_ticker_query_qualified_symbols_keep_null_sectors_out_when_no_sector_is_excluded() -> None:
    """An empty exclusion still leaves companies with no sector out."""
    engine = _make_engine_mock([])
    TickerQueryRepository(engine).get_qullamaggie_qualified_symbols(excluded_sectors=[])

    sql = str(engine.connect.return_value.execute.call_args.args[0])
    assert "turtle.company.sector IS NOT NULL" in sql


def test_ticker_query_qualified_symbols_exclude_the_shared_sectors_by_default() -> None:
    engine = _make_engine_mock([])
    TickerQueryRepository(engine).get_qullamaggie_qualified_symbols()

    params = engine.connect.return_value.execute.call_args.args[0].compile().params
    assert list(EXCLUDED_SECTORS) in params.values()


def test_ticker_query_qualified_symbols_leave_renamed_tickers_out() -> None:
    engine = _make_engine_mock([])
    TickerQueryRepository(engine).get_qullamaggie_qualified_symbols()

    stmt = engine.connect.return_value.execute.call_args.args[0]
    assert "turtle.ticker.code NOT IN (SELECT turtle.ticker_group.ticker_code" in str(stmt)
    assert "renamed" in stmt.compile().params.values()


def test_get_stocks_with_bars_reads_delisted_stocks_without_a_company() -> None:
    engine = _make_engine_mock([MagicMock(code="A.US", status="active"), MagicMock(code="GONE.US", status="inactive")])
    rows = TickerQueryRepository(engine).get_stocks_with_bars()
    assert [(code, listed) for code, _name, listed in rows] == [("A.US", True), ("GONE.US", False)]
    sql = str(engine.connect.return_value.execute.call_args.args[0])
    assert "turtle.company" not in sql
    assert "EXISTS (SELECT" in sql
    assert "ticker_group" in sql  # the renamed tickers stay out


def test_get_ciks_maps_tickers_to_company_numbers() -> None:
    engine = _make_engine_mock([MagicMock(code="A.US", cik="0000000001"), MagicMock(code="GONE.US", cik="0000000002")])
    assert TickerQueryRepository(engine).get_ciks() == {"A.US": "0000000001", "GONE.US": "0000000002"}
