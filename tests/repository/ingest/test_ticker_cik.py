"""Tests for turtlex/repository/ingest/ticker_cik.py TickerCikRepository."""

from datetime import date
from unittest.mock import MagicMock

from sqlalchemy.dialects import postgresql

from turtlex.repository.ingest import TickerCikRepository


def test_set_ciks_changes_only_tickers_with_the_status() -> None:
    engine = MagicMock()
    conn = engine.begin.return_value.__enter__.return_value
    conn.execute.return_value.fetchall.return_value = [("AAA.US",)]

    assert TickerCikRepository(engine).set_ciks({"AAA.US": "0000000001", "BBB.US": "0000000002"}, "active") == 1

    compiled = conn.execute.call_args.args[0].compile(dialect=postgresql.dialect())  # type: ignore[no-untyped-call]
    sql = str(compiled)
    assert "SET cik=given.cik" in sql
    assert "ticker.status = " in sql
    assert "IS DISTINCT FROM given.cik" in sql
    assert {"AAA.US", "0000000001", "BBB.US", "0000000002", "active"} <= set(compiled.params.values())


def test_set_ciks_without_any_never_touches_the_engine() -> None:
    engine = MagicMock()

    assert TickerCikRepository(engine).set_ciks({}, "active") == 0
    engine.begin.assert_not_called()


def test_fetch_delisted_leaves_out_warrants_and_stocks_without_bars() -> None:
    engine = MagicMock()
    rows = [
        MagicMock(code="AAA.US", exchange_code="AAA", last_bar=date(2020, 5, 1)),
        MagicMock(code="BBB-WS.US", exchange_code="BBB-WS", last_bar=date(2020, 5, 1)),
        MagicMock(code="CCC.US", exchange_code="CCC", last_bar=None),
    ]
    for row in rows:
        row.name = "Some Company"  # `name` is a MagicMock argument of its own
    engine.connect.return_value.__enter__.return_value.execute.return_value.fetchall.return_value = rows

    assert TickerCikRepository(engine).fetch_delisted_without_cik() == [("AAA.US", "Some Company", date(2020, 5, 1))]
