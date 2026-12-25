"""Tests for turtlex/repository/ingest/ticker_group.py TickerGroupRepository."""

from collections.abc import Callable
from unittest.mock import MagicMock

from sqlalchemy.sql.compiler import SQLCompiler

from turtlex.repository.ingest import TickerGroupRepository


def _update(add: set[str], remove: set[str]) -> MagicMock:
    """Run update_members on a mocked engine and return its connection."""
    engine = MagicMock()
    TickerGroupRepository(engine).update_members("renamed", add=add, remove=remove)
    conn: MagicMock = engine.begin.return_value.__enter__.return_value
    return conn


def test_adds_members_and_leaves_existing_ones(compile_statement: Callable[[MagicMock], SQLCompiler]) -> None:
    conn = _update({"BK.US", "ASGN.US"}, set())
    conn.execute.assert_called_once()
    compiled = compile_statement(conn)
    assert str(compiled).startswith("INSERT INTO turtle.ticker_group")
    assert "ON CONFLICT DO NOTHING" in str(compiled)
    assert list(compiled.params.values()) == ["renamed", "ASGN.US", "renamed", "BK.US"]


def test_removes_only_from_the_named_group(compile_statement: Callable[[MagicMock], SQLCompiler]) -> None:
    conn = _update(set(), {"BK.US"})
    conn.execute.assert_called_once()
    compiled = compile_statement(conn)
    assert str(compiled).startswith("DELETE FROM turtle.ticker_group")
    assert "ticker_group.code = " in str(compiled)
    assert list(compiled.params.values()) == ["renamed", ["BK.US"]]


def test_nothing_to_change_writes_nothing() -> None:
    _update(set(), set()).execute.assert_not_called()
