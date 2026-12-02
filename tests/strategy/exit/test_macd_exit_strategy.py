"""Tests for MACDExitStrategy."""

from datetime import date, timedelta
from unittest.mock import Mock

import polars as pl
import pytest

from turtlex.model import Trade
from turtlex.repository.query.daily_bars import DailyBarsQueryRepository
from turtlex.strategy.exit import MACDExitStrategy


class TestMACDExitStrategy:
    """Test cases for MACDExitStrategy."""

    def create_mock_bars_history(self) -> Mock:
        """Create a mock bars history repo for testing."""
        mock_bars_history = Mock(spec=DailyBarsQueryRepository)
        return mock_bars_history

    @staticmethod
    def trending_bars() -> pl.DataFrame:
        """Build 60 consecutive raw daily bars from 2024-01-01 rising 0.5 a day from 100.

        adjusted_close equals close, so the adj_* columns `add_adjusted_columns` derives match the raw ones.
        """
        base = 100.0 + pl.int_range(60, eager=True) * 0.5
        dates = pl.date_range(date(2024, 1, 1), date(2024, 2, 29), eager=True)
        return pl.DataFrame({"date": dates}).with_columns(
            base.alias("open"),
            (base + 1.0).alias("high"),
            (base - 1.0).alias("low"),
            base.alias("close"),
            base.alias("adjusted_close"),
            pl.lit(1000000, dtype=pl.Int64).alias("volume"),
        )

    def calculate_exit_for(self, adj_close: list[float], macd_line: list[float], macd_signal: list[float]) -> Trade:
        """Run calculate_exit over daily bars from 2024-01-01 with the given adjusted closes and MACD values.

        Args:
            adj_close: Adjusted closing prices, the exit price source
            macd_line: MACD line per bar
            macd_signal: MACD signal line per bar
        """
        start = date(2024, 1, 1)
        dates = pl.date_range(start, start + timedelta(days=len(adj_close) - 1), eager=True)
        strategy = MACDExitStrategy(self.create_mock_bars_history())
        strategy.initialize("AAPL", start, dates[-1])
        data = pl.DataFrame(
            {
                "date": dates,
                "adj_close": adj_close,
                "macd_line": macd_line,
                "macd_signal": macd_signal,
            }
        )
        result = strategy.calculate_exit(data)
        assert isinstance(result, Trade)
        return result

    def test_init(self) -> None:
        """Test MACDExitStrategy initialization."""
        mock_bars_history = self.create_mock_bars_history()
        strategy = MACDExitStrategy(mock_bars_history)

        assert hasattr(strategy, "bars_history")
        assert strategy.bars_history == mock_bars_history

    def test_empty_data(self) -> None:
        """Test handling of empty data."""
        mock_bars_history = self.create_mock_bars_history()
        strategy = MACDExitStrategy(mock_bars_history)

        with pytest.raises(ValueError, match="No valid data available"):
            strategy.calculate_exit(pl.DataFrame())

    def test_initialize(self) -> None:
        """Test strategy initialization."""
        mock_bars_history = self.create_mock_bars_history()
        strategy = MACDExitStrategy(mock_bars_history)

        ticker = "AAPL"
        start_date = date(2024, 1, 1)
        end_date = date(2024, 1, 31)

        strategy.initialize(ticker, start_date, end_date, fastperiod=8, slowperiod=21, signalperiod=5)

        assert strategy.ticker == ticker
        assert strategy.start_date == start_date
        assert strategy.end_date == end_date
        assert strategy.fastperiod == 8
        assert strategy.slowperiod == 21
        assert strategy.signalperiod == 5

    def test_calculate_indicators(self) -> None:
        """Test calculate_indicators method."""
        mock_bars_history = self.create_mock_bars_history()
        strategy = MACDExitStrategy(mock_bars_history)

        mock_data = self.trending_bars()
        mock_bars_history.get_bars_pl.return_value = mock_data

        strategy.initialize("AAPL", date(2024, 1, 15), date(2024, 1, 31))
        result = strategy.calculate_indicators()

        assert isinstance(result, pl.DataFrame)
        assert "macd_line" in result.columns
        assert "macd_signal" in result.columns
        assert not result.is_empty()
        # Warm-up bars before the entry date feed the EMAs but are filtered out of the result.
        assert result["date"].min() == date(2024, 1, 15)
        assert mock_bars_history.get_bars_pl.call_args.args[1] == date(2024, 1, 15) - timedelta(days=40)

    def test_calculate_exit_with_signal(self) -> None:
        """Test calculate_exit method with MACD signal data."""
        result = self.calculate_exit_for(
            adj_close=[100.0, 101.0, 102.0, 101.5, 100.5, 99.0, 98.0, 97.0, 96.0, 95.0],
            macd_line=[100.0, 101.0, 102.0, 101.0, 100.0, 98.0, 97.0, 96.0, 95.0, 94.0],
            macd_signal=[99.0, 100.0, 101.0, 101.0, 101.0, 100.0, 99.0, 98.0, 97.0, 96.0],
        )

        assert result.reason == "below_signal"
        # Should exit when macd_line first goes below macd_signal (at index 4)
        assert result.date == date(2024, 1, 5)
        assert result.price == 100.5

    def test_calculate_exit_period_end(self) -> None:
        """Test calculate_exit when no signal is triggered."""
        result = self.calculate_exit_for(
            adj_close=[100.0, 101.0, 102.0, 103.0, 104.0],
            macd_line=[100.0, 101.0, 102.0, 103.0, 104.0],
            macd_signal=[99.0, 100.0, 101.0, 102.0, 103.0],
        )

        assert result.reason == "period_end"
        assert result.date == date(2024, 1, 5)
        assert result.price == 104.0

    def test_default_initialization_parameters(self) -> None:
        """Test strategy with default MACD parameters."""
        mock_bars_history = self.create_mock_bars_history()
        strategy = MACDExitStrategy(mock_bars_history)

        strategy.initialize("AAPL", date(2024, 1, 1), date(2024, 1, 31))

        assert strategy.fastperiod == 12
        assert strategy.slowperiod == 26
        assert strategy.signalperiod == 9
