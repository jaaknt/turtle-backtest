from collections.abc import Callable
from datetime import date, timedelta
from typing import Any
from unittest.mock import Mock

import polars as pl
import pytest

from turtlex.backtest.benchmark_utils import calculate_benchmark
from turtlex.backtest.processor import SignalProcessor
from turtlex.common.enums import TimeFrameUnit
from turtlex.model import FutureTrade, Signal, Trade
from turtlex.strategy.exit import BuyAndHoldExitStrategy


def _daily_bars(start: date, days: int, base: float, step: float = 1.0) -> pl.DataFrame:
    """
    Build consecutive daily OHLCV bars whose open rises from `base` by `step` a day.

    Each bar has high = open + 2, low = open - 1, close = adjusted_close = open + 1 and volume 1,000,000.

    Args:
        start: Date of the first bar.
        days: Number of bars.
        base: Open of the first bar.
        step: Daily increase of the open.
    """
    opens = [base + i * step for i in range(days)]
    return pl.DataFrame(
        {
            "date": [start + timedelta(days=i) for i in range(days)],
            "open": opens,
            "high": [o + 2 for o in opens],
            "low": [o - 1 for o in opens],
            "close": [o + 1 for o in opens],
            "adjusted_close": [o + 1 for o in opens],
            "volume": [1_000_000] * days,
        }
    )


class TestSignalProcessor:
    """Test SignalProcessor functionality."""

    @pytest.fixture
    def mock_bars_history(self) -> Mock:
        """Create a mock bars history repo."""
        return Mock()

    @pytest.fixture
    def sample_signal(self) -> Signal:
        """Create a sample signal for testing."""
        return Signal(ticker="TEST", date=date(2024, 1, 15), ranking=75)

    @pytest.fixture
    def sample_ticker_data(self) -> pl.DataFrame:
        """Create sample OHLCV data for ticker."""
        return _daily_bars(date(2024, 1, 16), 10, 100.0)

    @pytest.fixture
    def sample_spy_data(self) -> pl.DataFrame:
        """Create sample SPY benchmark data."""
        return _daily_bars(date(2024, 1, 1), 30, 400.0)

    @pytest.fixture
    def sample_qqq_data(self) -> pl.DataFrame:
        """Create sample QQQ benchmark data."""
        return _daily_bars(date(2024, 1, 1), 30, 300.0, step=0.5)

    @pytest.fixture
    def bars_by_ticker(
        self, sample_ticker_data: pl.DataFrame, sample_spy_data: pl.DataFrame, sample_qqq_data: pl.DataFrame
    ) -> Callable[..., pl.DataFrame]:
        """get_bars_pl side effect serving TEST, SPY and QQQ bars, and an empty frame for any other ticker."""
        bars = {"TEST": sample_ticker_data, "SPY": sample_spy_data, "QQQ": sample_qqq_data}

        def get_bars_pl(ticker: str, *args: Any, **kwargs: Any) -> pl.DataFrame:
            return bars.get(ticker, pl.DataFrame())

        return get_bars_pl

    @pytest.fixture
    def exit_strategy(self) -> Mock:
        """Create a mock exit strategy."""
        strategy = Mock(spec=BuyAndHoldExitStrategy)
        return strategy

    def test_initialization(self, mock_bars_history: Mock, exit_strategy: Mock) -> None:
        """Test SignalProcessor initialization."""
        max_holding_period = 30

        processor = SignalProcessor(
            max_holding_period=max_holding_period,
            bars_history=mock_bars_history,
            exit_strategy=exit_strategy,
            benchmark_tickers=["SPY", "QQQ"],
            time_frame_unit=TimeFrameUnit.DAY,
        )

        assert processor.max_holding_period == max_holding_period
        assert processor.bars_history == mock_bars_history
        assert processor.exit_strategy == exit_strategy
        assert processor.benchmark_tickers == ["SPY", "QQQ"]
        assert processor.time_frame_unit == TimeFrameUnit.DAY

    def test_run_without_ticker_data(self, mock_bars_history: Mock, exit_strategy: Mock, sample_signal: Signal) -> None:
        """Test that run() returns None when no ticker data is available."""
        processor = SignalProcessor(
            max_holding_period=30, bars_history=mock_bars_history, exit_strategy=exit_strategy, benchmark_tickers=["SPY", "QQQ"]
        )

        mock_bars_history.get_bars_pl.return_value = pl.DataFrame()

        result = processor.run(sample_signal)
        assert result is None

    def test_run_returns_none_when_exit_calculation_raises(
        self,
        mock_bars_history: Mock,
        exit_strategy: Mock,
        sample_signal: Signal,
        sample_ticker_data: pl.DataFrame,
    ) -> None:
        """Test that run() converts a ValueError from exit calculation into None instead of propagating."""
        processor = SignalProcessor(
            max_holding_period=30, bars_history=mock_bars_history, exit_strategy=exit_strategy, benchmark_tickers=["SPY", "QQQ"]
        )

        mock_bars_history.get_bars_pl.return_value = sample_ticker_data
        exit_strategy.calculate_exit.side_effect = ValueError("No valid data available for exit calculation.")

        result = processor.run(sample_signal)
        assert result is None

    def test_calculate_entry_data_success(
        self,
        mock_bars_history: Mock,
        exit_strategy: Mock,
        sample_signal: Signal,
        sample_ticker_data: pl.DataFrame,
    ) -> None:
        """Test successful entry data calculation."""
        processor = SignalProcessor(
            max_holding_period=30, bars_history=mock_bars_history, exit_strategy=exit_strategy, benchmark_tickers=["SPY", "QQQ"]
        )

        mock_bars_history.get_bars_pl.return_value = sample_ticker_data

        entry = processor.calculate_entry_data(sample_signal)

        assert entry is not None
        assert entry.date == date(2024, 1, 16)
        assert entry.price == 100.0
        assert entry.reason == "next_day_open"

    def test_calculate_entry_data_no_data(self, mock_bars_history: Mock, exit_strategy: Mock, sample_signal: Signal) -> None:
        """Test entry data calculation when no data available."""
        processor = SignalProcessor(
            max_holding_period=30, bars_history=mock_bars_history, exit_strategy=exit_strategy, benchmark_tickers=["SPY", "QQQ"]
        )

        mock_bars_history.get_bars_pl.return_value = pl.DataFrame()

        result = processor.calculate_entry_data(sample_signal)
        assert result is None

    def test_calculate_entry_data_applies_adjustment_factor(
        self, mock_bars_history: Mock, exit_strategy: Mock, sample_signal: Signal
    ) -> None:
        """Entry price is the raw open scaled by adjusted_close/close, not the raw open."""
        processor = SignalProcessor(
            max_holding_period=30, bars_history=mock_bars_history, exit_strategy=exit_strategy, benchmark_tickers=["SPY", "QQQ"]
        )

        # A 2:1 split after this bar halves the factor: 200 raw open -> 100 adjusted.
        mock_bars_history.get_bars_pl.return_value = pl.DataFrame(
            {
                "date": [date(2024, 1, 16)],
                "open": [200.0],
                "high": [204.0],
                "low": [198.0],
                "close": [202.0],
                "adjusted_close": [101.0],
                "volume": [1000000],
            }
        )

        entry = processor.calculate_entry_data(sample_signal)

        assert entry is not None
        assert entry.price == 100.0
        assert entry.reason == "next_day_open"

    @pytest.mark.parametrize("bad_column", ["open", "close", "adjusted_close", "volume"])
    def test_calculate_entry_data_rejects_untradeable_only_bar(
        self, mock_bars_history: Mock, exit_strategy: Mock, sample_signal: Signal, bad_column: str
    ) -> None:
        """If the only bar in the window is untradeable, the entry is rejected rather than mispriced."""
        processor = SignalProcessor(
            max_holding_period=30, bars_history=mock_bars_history, exit_strategy=exit_strategy, benchmark_tickers=["SPY", "QQQ"]
        )

        data: dict[str, list[float] | list[date]] = {
            "date": [date(2024, 1, 16)],
            "open": [100.0],
            "high": [102.0],
            "low": [99.0],
            "close": [101.0],
            "adjusted_close": [101.0],
            "volume": [1000000.0],
        }
        data[bad_column] = [0.0]
        mock_bars_history.get_bars_pl.return_value = pl.DataFrame(data)

        with pytest.raises(ValueError, match="Invalid entry price"):
            processor.calculate_entry_data(sample_signal)

    def test_calculate_entry_data_skips_zero_volume_bar(self, mock_bars_history: Mock, exit_strategy: Mock, sample_signal: Signal) -> None:
        """A zero-volume bar cannot be filled, so the entry moves to the next tradeable bar."""
        processor = SignalProcessor(
            max_holding_period=30, bars_history=mock_bars_history, exit_strategy=exit_strategy, benchmark_tickers=["SPY", "QQQ"]
        )

        mock_bars_history.get_bars_pl.return_value = pl.DataFrame(
            {
                "date": [date(2024, 1, 16), date(2024, 1, 17)],
                "open": [100.0, 110.0],
                "high": [102.0, 112.0],
                "low": [99.0, 109.0],
                "close": [101.0, 111.0],
                "adjusted_close": [101.0, 111.0],
                "volume": [0.0, 1000000.0],
            }
        )

        entry = processor.calculate_entry_data(sample_signal)

        assert entry is not None
        assert entry.date == date(2024, 1, 17)
        assert entry.price == 110.0

    def test_calculate_exit_data_success(
        self,
        mock_bars_history: Mock,
        exit_strategy: Mock,
        sample_signal: Signal,
        sample_ticker_data: pl.DataFrame,
    ) -> None:
        """Test successful exit data calculation."""
        processor = SignalProcessor(
            max_holding_period=30, bars_history=mock_bars_history, exit_strategy=exit_strategy, benchmark_tickers=["SPY", "QQQ"]
        )

        mock_result = Trade(ticker="AAPL", date=date(2024, 1, 20), price=105.0, reason="period_end")
        exit_strategy.calculate_exit.return_value = mock_result
        mock_bars_history.get_bars_pl.return_value = sample_ticker_data

        entry_date = date(2024, 1, 16)
        entry_price = 100.0

        exit = processor.calculate_exit_data(sample_signal, entry_date, entry_price)

        assert exit.date == date(2024, 1, 20)
        assert exit.price == 105.0
        assert exit.reason == "period_end"

    def test_calculate_exit_data_no_historical_data(
        self,
        mock_bars_history: Mock,
        sample_signal: Signal,
    ) -> None:
        """Test exit data calculation when the exit strategy finds no data."""
        exit_strategy = BuyAndHoldExitStrategy(mock_bars_history)
        processor = SignalProcessor(
            max_holding_period=30, bars_history=mock_bars_history, exit_strategy=exit_strategy, benchmark_tickers=["SPY", "QQQ"]
        )

        mock_bars_history.get_bars_pl.return_value = pl.DataFrame()

        with pytest.raises(ValueError, match="No valid data available"):
            processor.calculate_exit_data(sample_signal, date(2024, 1, 16), 100.0)

    def test_calculate_exit_data_single_fetch(
        self,
        mock_bars_history: Mock,
        sample_signal: Signal,
        sample_ticker_data: pl.DataFrame,
    ) -> None:
        """Test that calculate_exit_data fetches bars exactly once (no redundant pre-check fetch)."""
        exit_strategy = BuyAndHoldExitStrategy(mock_bars_history)
        processor = SignalProcessor(
            max_holding_period=30, bars_history=mock_bars_history, exit_strategy=exit_strategy, benchmark_tickers=["SPY", "QQQ"]
        )

        mock_bars_history.get_bars_pl.return_value = sample_ticker_data

        processor.calculate_exit_data(sample_signal, date(2024, 1, 16), 100.0)

        assert mock_bars_history.get_bars_pl.call_count == 1

    def test_calculate_benchmark_empty_after_entry_filter(self) -> None:
        """Test benchmark returns None when all data precedes entry date."""
        past_df = _daily_bars(date(2024, 1, 1), 10, 400.0)
        result = calculate_benchmark(past_df, "SPY", date(2024, 2, 1), date(2024, 2, 5))
        assert result is None

    def test_calculate_benchmark_empty_after_exit_filter(self) -> None:
        """Test benchmark returns None when all data follows exit date."""
        future_df = _daily_bars(date(2024, 3, 1), 10, 400.0)
        result = calculate_benchmark(future_df, "SPY", date(2024, 1, 1), date(2024, 1, 10))
        assert result is None

    def test_calculate_exit_data_strategy_fails(
        self,
        mock_bars_history: Mock,
        exit_strategy: Mock,
        sample_signal: Signal,
        sample_ticker_data: pl.DataFrame,
    ) -> None:
        """Test exit data calculation when strategy fails."""
        processor = SignalProcessor(
            max_holding_period=30, bars_history=mock_bars_history, exit_strategy=exit_strategy, benchmark_tickers=["SPY", "QQQ"]
        )

        exit_strategy.calculate_exit.return_value = None
        mock_bars_history.get_bars_pl.return_value = sample_ticker_data

        entry_date = date(2024, 1, 16)
        entry_price = 100.0

        with pytest.raises(ValueError, match="Exit strategy failed"):
            processor.calculate_exit_data(sample_signal, entry_date, entry_price)

    def test_calculate_single_benchmark_return_success(
        self,
        sample_spy_data: pl.DataFrame,
    ) -> None:
        """Test single benchmark return calculation."""
        entry_date = date(2024, 1, 16)
        exit_date = date(2024, 1, 20)

        benchmark = calculate_benchmark(sample_spy_data, "SPY", entry_date, exit_date)

        # Entry price: open on 2024-01-16 (index 15): 415.0
        # Exit price: close on 2024-01-20 (index 19): 420.0
        # Return: ((420 - 415) / 415) * 100 = ~1.20%
        assert benchmark is not None
        assert benchmark.ticker == "SPY"
        assert abs(benchmark.return_pct - 1.2048192771084338) < 0.01

    def test_calculate_single_benchmark_return_uses_adjusted_basis(self) -> None:
        """Benchmark legs use the adjusted basis so they are comparable with adjusted trade returns."""
        # Entry bar: raw open 200, raw close 202, adjusted_close 101 -> factor 0.5 -> adjusted open 100.
        # Exit bar: adjusted_close 110. Return must be (110 - 100) / 100 = +10%, not (220 - 200) / 200.
        data = pl.DataFrame(
            {
                "date": [date(2024, 1, 16), date(2024, 1, 20)],
                "open": [200.0, 218.0],
                "high": [204.0, 224.0],
                "low": [198.0, 216.0],
                "close": [202.0, 220.0],
                "adjusted_close": [101.0, 110.0],
                "volume": [1000000, 1000000],
            }
        )

        benchmark = calculate_benchmark(data, "SPY", date(2024, 1, 16), date(2024, 1, 20))

        assert benchmark is not None
        assert abs(benchmark.return_pct - 10.0) < 1e-9

    def test_calculate_single_benchmark_return_rejects_nonpositive_entry_close(self) -> None:
        """A non-positive entry close leaves the adjustment factor undefined, so no benchmark is produced."""
        data = pl.DataFrame(
            {
                "date": [date(2024, 1, 16), date(2024, 1, 20)],
                "open": [200.0, 218.0],
                "high": [204.0, 224.0],
                "low": [198.0, 216.0],
                "close": [0.0, 220.0],
                "adjusted_close": [101.0, 110.0],
                "volume": [1000000, 1000000],
            }
        )

        assert calculate_benchmark(data, "SPY", date(2024, 1, 16), date(2024, 1, 20)) is None

    def test_calculate_single_benchmark_return_empty_data(self) -> None:
        """Test benchmark return calculation with empty data."""
        benchmark = calculate_benchmark(pl.DataFrame(), "SPY", date(2024, 1, 16), date(2024, 1, 20))

        assert benchmark is None

    def test_calculate_benchmark_returns(
        self,
        mock_bars_history: Mock,
        exit_strategy: Mock,
        bars_by_ticker: Callable[..., pl.DataFrame],
    ) -> None:
        """Test calculation of both benchmark returns."""
        processor = SignalProcessor(
            max_holding_period=30, bars_history=mock_bars_history, exit_strategy=exit_strategy, benchmark_tickers=["SPY", "QQQ"]
        )

        mock_bars_history.get_bars_pl.side_effect = bars_by_ticker

        entry_date = date(2024, 1, 16)
        exit_date = date(2024, 1, 20)

        benchmarks = processor.calculate_benchmark_returns(entry_date, exit_date)

        assert isinstance(benchmarks, list)
        assert len(benchmarks) == 2

        qqq_benchmark = next(b for b in benchmarks if b.ticker == "QQQ")
        assert isinstance(qqq_benchmark.return_pct, float)
        assert qqq_benchmark.return_pct > 0

        spy_benchmark = next(b for b in benchmarks if b.ticker == "SPY")
        assert isinstance(spy_benchmark.return_pct, float)
        assert spy_benchmark.return_pct > 0

    def test_calculate_benchmark_returns_caches_across_calls(
        self,
        mock_bars_history: Mock,
        exit_strategy: Mock,
        bars_by_ticker: Callable[..., pl.DataFrame],
    ) -> None:
        """Test that benchmark bars are fetched once per ticker and reused for overlapping ranges."""
        processor = SignalProcessor(
            max_holding_period=30, bars_history=mock_bars_history, exit_strategy=exit_strategy, benchmark_tickers=["SPY", "QQQ"]
        )

        mock_bars_history.get_bars_pl.side_effect = bars_by_ticker

        processor.calculate_benchmark_returns(date(2024, 1, 16), date(2024, 1, 20))
        assert mock_bars_history.get_bars_pl.call_count == 2  # one fetch per ticker

        # A second signal with a later, still-covered date range should hit the cache, not refetch.
        processor.calculate_benchmark_returns(date(2024, 1, 17), date(2024, 1, 21))
        assert mock_bars_history.get_bars_pl.call_count == 2

    def test_calculate_benchmark_returns_refetches_when_range_extends_earlier(
        self,
        mock_bars_history: Mock,
        exit_strategy: Mock,
        bars_by_ticker: Callable[..., pl.DataFrame],
    ) -> None:
        """Test that a request outside the cached range triggers a widened refetch."""
        processor = SignalProcessor(
            max_holding_period=30, bars_history=mock_bars_history, exit_strategy=exit_strategy, benchmark_tickers=["SPY", "QQQ"]
        )

        mock_bars_history.get_bars_pl.side_effect = bars_by_ticker

        processor.calculate_benchmark_returns(date(2024, 1, 16), date(2024, 1, 20))
        assert mock_bars_history.get_bars_pl.call_count == 2

        # An earlier entry_date falls outside the cached range and must trigger a widened refetch.
        processor.calculate_benchmark_returns(date(2024, 1, 10), date(2024, 1, 20))
        assert mock_bars_history.get_bars_pl.call_count == 4

        spy_calls = [c for c in mock_bars_history.get_bars_pl.call_args_list if c.args[0] == "SPY"]
        assert spy_calls[-1].args[1] == date(2024, 1, 10)

    def test_calculate_benchmark_returns_widening_earlier_keeps_cached_end(
        self,
        mock_bars_history: Mock,
        exit_strategy: Mock,
        bars_by_ticker: Callable[..., pl.DataFrame],
    ) -> None:
        """Test that widening the cache to an earlier start never shrinks its end."""
        processor = SignalProcessor(
            max_holding_period=30, bars_history=mock_bars_history, exit_strategy=exit_strategy, benchmark_tickers=["SPY"]
        )

        mock_bars_history.get_bars_pl.side_effect = bars_by_ticker

        processor.calculate_benchmark_returns(date(2024, 1, 16), date(2024, 3, 1))  # cached to 2024-03-31
        processor.calculate_benchmark_returns(date(2024, 1, 10), date(2024, 1, 20))  # widen start only
        assert mock_bars_history.get_bars_pl.call_args.args[2] == date(2024, 3, 31)

        # A range inside the original end must still hit the cache.
        processor.calculate_benchmark_returns(date(2024, 1, 16), date(2024, 3, 1))
        assert mock_bars_history.get_bars_pl.call_count == 2

    def test_run_full_integration(
        self,
        mock_bars_history: Mock,
        sample_signal: Signal,
        bars_by_ticker: Callable[..., pl.DataFrame],
    ) -> None:
        """Test full run() method integration."""
        exit_strategy = BuyAndHoldExitStrategy(mock_bars_history)

        processor = SignalProcessor(
            max_holding_period=30, bars_history=mock_bars_history, exit_strategy=exit_strategy, benchmark_tickers=["SPY", "QQQ"]
        )

        mock_bars_history.get_bars_pl.side_effect = bars_by_ticker

        result = processor.run(sample_signal)

        assert isinstance(result, FutureTrade)
        assert result.signal == sample_signal
        assert isinstance(result.entry, Trade)
        assert isinstance(result.exit, Trade)
        assert isinstance(result.realized_pct, float)
        assert isinstance(result.benchmark_list, list)
        assert len(result.benchmark_list) == 2

        tickers = {b.ticker for b in result.benchmark_list}
        assert tickers == {"QQQ", "SPY"}
        for benchmark in result.benchmark_list:
            assert isinstance(benchmark.return_pct, float)

        assert result.entry.price > 0
        assert result.exit.price > 0
        assert result.entry.date >= sample_signal.date

        expected_holding_days = (result.exit.date - result.entry.date).days
        assert result.holding_days == expected_holding_days
        assert isinstance(result.holding_days, int)
        assert result.holding_days >= 0
