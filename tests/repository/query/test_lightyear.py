"""Tests for LightyearQueryRepository's open-position read."""

from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from turtlex.repository.query.lightyear import LightyearQueryRepository


def _make_engine_mock(rows: list[tuple]) -> MagicMock:
    mock_result = MagicMock()
    mock_result.fetchall.return_value = rows
    mock_conn = MagicMock()
    mock_conn.execute.return_value = mock_result
    mock_conn.__enter__ = MagicMock(return_value=mock_conn)
    mock_conn.__exit__ = MagicMock(return_value=False)
    mock_engine = MagicMock()
    mock_engine.connect.return_value = mock_conn
    return mock_engine


def test_get_open_positions_names_each_column() -> None:
    row = ("DUOL.US", date(2026, 3, 2), Decimal("250.5"), Decimal("4"), 300.0, date(2026, 6, 26), 1.02)
    positions = LightyearQueryRepository(_make_engine_mock([row])).get_open_positions()

    assert positions == [
        {
            "symbol": "DUOL.US",
            "entry_date": date(2026, 3, 2),
            "avg_price": 250.5,
            "shares": 4.0,
            "curr_price": 300.0,
            "last_date": date(2026, 6, 26),
            "day_ratio": 1.02,
        }
    ]
    # Decimal("250.5") == 250.5, so equality alone would not catch a missing float()
    assert type(positions[0]["avg_price"]) is float
    assert type(positions[0]["shares"]) is float


def test_get_open_positions_keeps_a_position_without_bars() -> None:
    """A held symbol with no usable bar still appears, with no price, date or day ratio."""
    row = ("NEW.US", date(2026, 6, 1), Decimal("10"), Decimal("100"), None, None, None)
    position = LightyearQueryRepository(_make_engine_mock([row])).get_open_positions()[0]

    assert (position["curr_price"], position["last_date"], position["day_ratio"]) == (None, None, None)


def test_get_open_positions_empty() -> None:
    assert LightyearQueryRepository(_make_engine_mock([])).get_open_positions() == []
