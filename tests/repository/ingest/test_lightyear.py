"""Tests for turtlex/repository/ingest/lightyear.py LightyearRepository."""

from collections.abc import Callable
from datetime import date, datetime
from decimal import Decimal
from unittest.mock import MagicMock

from sqlalchemy.sql.compiler import SQLCompiler
from sqlalchemy.sql.dml import Insert

from turtlex.model import LightyearTransaction
from turtlex.repository.ingest import LightyearRepository
from turtlex.repository.ingest.lightyear import SIGNAL_LOOKBACK_DAYS, transaction_key


def _make_engine_mock(returned: int) -> tuple[MagicMock, MagicMock]:
    """Mock an Engine whose insert RETURNING clause yields `returned` rows."""
    mock_result = MagicMock()
    mock_result.fetchall.return_value = [MagicMock() for _ in range(returned)]
    # rowcount is deliberately unusable: the real driver reports -1 here, and reading it
    # instead of the RETURNING rows is the regression this guards against.
    mock_result.rowcount = -1
    mock_conn = MagicMock()
    mock_conn.execute.return_value = mock_result
    mock_conn.__enter__ = MagicMock(return_value=mock_conn)
    mock_conn.__exit__ = MagicMock(return_value=False)
    mock_engine = MagicMock()
    mock_engine.begin.return_value = mock_conn
    return mock_engine, mock_conn


def _transaction(reference: str = "OR-AAA", ticker_code: str = "DUOL.US") -> LightyearTransaction:
    return LightyearTransaction(
        reference=reference,
        transacted_at=datetime(2026, 1, 16, 14, 30),
        ticker_code=ticker_code,
        isin="US26603R1068",
        transaction_type="buy",
        quantity=Decimal("8.000000000"),
        currency="USD",
        price=Decimal("130.000000000"),
        gross_amount=Decimal("1041.00"),
        fee=Decimal("1.00"),
        tax=Decimal("0"),
        net_amount=Decimal("1040.00"),
        source_file="statement.csv",
    )


def test_insert_transactions_empty_returns_zero() -> None:
    engine, conn = _make_engine_mock(0)
    repo = LightyearRepository(engine)
    assert repo.insert_transactions([]) == 0
    engine.begin.assert_not_called()
    conn.execute.assert_not_called()


def test_insert_transactions_counts_returned_rows() -> None:
    engine, conn = _make_engine_mock(2)
    repo = LightyearRepository(engine)
    assert repo.insert_transactions([_transaction("OR-AAA"), _transaction("OR-BBB")]) == 2
    conn.execute.assert_called_once()


def test_insert_transactions_skipped_conflicts_are_not_counted() -> None:
    # Two rows sent, one already stored: ON CONFLICT DO NOTHING returns only the new one
    engine, _ = _make_engine_mock(1)
    repo = LightyearRepository(engine)
    assert repo.insert_transactions([_transaction("OR-AAA"), _transaction("OR-BBB")]) == 1


def test_insert_transactions_uses_on_conflict_do_nothing_with_returning(compile_statement: Callable[[MagicMock], SQLCompiler]) -> None:
    engine, conn = _make_engine_mock(1)
    repo = LightyearRepository(engine)
    repo.insert_transactions([_transaction()])

    compiled = str(compile_statement(conn))
    assert "ON CONFLICT (reference) DO NOTHING" in compiled
    assert "RETURNING turtle.lightyear_transaction.reference" in compiled


def test_insert_transactions_payload_omits_db_owned_timestamps(compile_statement: Callable[[MagicMock], SQLCompiler]) -> None:
    engine, conn = _make_engine_mock(1)
    repo = LightyearRepository(engine)
    repo.insert_transactions([_transaction()])

    compiled = compile_statement(conn)
    assert isinstance(compiled.statement, Insert)
    inserted = {c.name for c in compiled.statement.table.columns} & {key.rsplit("_m0", 1)[0] for key in compiled.params}
    assert "created_at" not in inserted
    assert "modified_at" not in inserted
    assert compiled.params["reference_m0"] == "OR-AAA"
    assert compiled.params["transaction_type_m0"] == "buy"
    assert compiled.params["quantity_m0"] == Decimal("8.000000000")


def test_link_signals_counts_returned_rows() -> None:
    engine, conn = _make_engine_mock(3)
    repo = LightyearRepository(engine)
    assert repo.link_signals() == 3
    conn.execute.assert_called_once()


def test_link_signals_updates_only_unlinked_buys_within_the_lookback() -> None:
    engine, conn = _make_engine_mock(0)
    repo = LightyearRepository(engine)
    repo.link_signals()

    stmt, params = conn.execute.call_args.args
    sql = " ".join(str(stmt).split())
    assert "t.transaction_type = 'buy' AND t.signal_id IS NULL" in sql
    assert "s.signal_date < t.transacted_at::date" in sql
    assert "s.signal_date >= t.transacted_at::date - :lookback_days" in sql
    assert "ORDER BY t.reference, s.signal_date DESC, s.ranking DESC, s.id" in sql
    assert params == {"lookback_days": SIGNAL_LOOKBACK_DAYS}
    assert SIGNAL_LOOKBACK_DAYS == 30


def test_get_stored_references_keys_rows_by_trade() -> None:
    row = MagicMock(
        transacted_at=datetime(2026, 1, 16, 14, 30),
        ticker_code="DUOL.US",
        transaction_type="buy",
        quantity=Decimal("8.000000000"),
        reference="OR-AAA",
    )
    engine = MagicMock()
    engine.connect.return_value.__enter__.return_value.execute.return_value.fetchall.return_value = [row, row]
    assert LightyearRepository(engine).get_stored_references() == {transaction_key(_transaction()): ["OR-AAA", "OR-AAA"]}


def test_get_signal_date_uses_the_window_of_link_signals() -> None:
    engine = MagicMock()
    conn = engine.connect.return_value.__enter__.return_value
    conn.execute.return_value.scalar.return_value = date(2026, 1, 15)

    assert LightyearRepository(engine).get_signal_date("DUOL.US", datetime(2026, 1, 16, 14, 30)) == date(2026, 1, 15)

    stmt, params = conn.execute.call_args.args
    assert "s.signal_date < :bought_on AND s.signal_date >= :bought_on - :lookback_days" in " ".join(str(stmt).split())
    assert params == {"symbol": "DUOL.US", "bought_on": date(2026, 1, 16), "lookback_days": SIGNAL_LOOKBACK_DAYS}
