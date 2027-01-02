"""Polars path signal tests for QullamaggieStrategy."""

from datetime import date, timedelta
from unittest.mock import MagicMock

import numpy as np
import polars as pl
import pytest

from turtlex.model import CompanyChecks
from turtlex.strategy.trading.qullamaggie import QullamaggieStrategy

N = 320  # > min_bars=300, > 253 bars needed for roc_252d
QUIET = 30  # last QUIET bars: low volume (dry-up) and contracted range (ADR change)
PASSED = CompanyChecks(date(2020, 1, 1), 1e6, 0.01)


def _build_ohlcv(
    n: int = N,
    breakouts: dict[int, float] | None = None,
    early_close_scale: float = 1.0,
    last_volume: float | None = None,
    pre_breakout_closes: list[float] | None = None,
) -> pl.DataFrame:
    """Build n daily bars that satisfy every filter except the breakout itself.

    Close alternates 100/101 (RSI ~50, 20d max = 101, SMA50 ~100.5); the last
    QUIET bars have 2.4M volume vs 4M before (volume dry-up, no surge) and a
    3.5% daily range vs 5% before (ADR >= 3% with ADR10/ADR50 < 0.9).

    Args:
        n: Number of bars
        breakouts: Optional {index: close} overrides to create breakout days
        early_close_scale: Scale applied to the first n-252 closes (drives roc_252d up)
        last_volume: Optional volume override for the final bar (volume-surge test)
        pre_breakout_closes: Optional 15 closes for indices n-16..n-2 — exactly the
            values whose 14 diffs form the shift-1 RSI(14) window of the final bar,
            letting a test pin the breakout day's RSI
    """
    closes = np.array([100.0 + (i % 2) for i in range(n)])
    if early_close_scale != 1.0:
        closes[: n - 252] *= early_close_scale
    if pre_breakout_closes is not None:
        closes[n - 16 : n - 1] = pre_breakout_closes
    if breakouts:
        for idx, px in breakouts.items():
            closes[idx] = px
    ranges = np.where(np.arange(n) >= n - QUIET, 0.035, 0.05)
    volumes = np.where(np.arange(n) >= n - QUIET, 2_400_000.0, 4_000_000.0)
    if last_volume is not None:
        volumes[-1] = last_volume

    start = date(2020, 1, 2)
    return pl.DataFrame(
        {
            "date": [start + timedelta(days=i) for i in range(n)],
            "open": closes - 0.5,
            "high": closes * (1.0 + ranges),
            "low": closes,
            "close": closes,
            "adjusted_close": closes,
            "volume": volumes,
        }
    )


def _build_spy(last_date: date, n: int = 650, bull: bool = True) -> pl.DataFrame:
    """Build n SPY bars ending on last_date, trending up (bull) or down (bear)."""
    closes = np.linspace(300.0, 400.0, n) if bull else np.linspace(400.0, 300.0, n)
    return pl.DataFrame(
        {
            "date": [last_date - timedelta(days=n - 1 - i) for i in range(n)],
            "close": closes,
        }
    )


def _make_strategy(
    ticker_df: pl.DataFrame, spy_df: pl.DataFrame, sma_thresh: float = QullamaggieStrategy.SMA_THRESH
) -> QullamaggieStrategy:
    mock_repo = MagicMock()
    mock_repo.get_bars_pl.side_effect = lambda ticker, start, end, tf: spy_df if ticker == "SPY.US" else ticker_df
    mock_ranking = MagicMock()
    mock_ranking.ranking.return_value = 50
    return QullamaggieStrategy(
        bars_history=mock_repo, ranking_strategy=mock_ranking, sma_thresh=sma_thresh, company_checks=lambda _ticker, _day: PASSED
    )


def test_breakout_produces_signal() -> None:
    ohlcv = _build_ohlcv(breakouts={N - 1: 123.0})
    last_date = ohlcv["date"][-1]
    strategy = _make_strategy(ohlcv, _build_spy(last_date))
    signals = strategy.get_signals("TEST.US", last_date, last_date)
    assert len(signals) == 1
    assert signals[0].ticker == "TEST.US"
    assert signals[0].date == last_date
    assert signals[0].ranking == 50
    assert signals[0].checks == PASSED


def test_higher_sma_thresh_blocks_breakout() -> None:
    # the 123 breakout sits ~22% above the ~100.5 SMA50: a 25% threshold rejects it
    ohlcv = _build_ohlcv(breakouts={N - 1: 123.0})
    last_date = ohlcv["date"][-1]
    strategy = _make_strategy(ohlcv, _build_spy(last_date), sma_thresh=0.25)
    assert strategy.get_signals("TEST.US", last_date, last_date) == []


def test_lower_sma_thresh_admits_smaller_breakout() -> None:
    # a 105 close clears the 20d max (101) but is only ~4.5% above the SMA50: blocked at
    # the 20% default, accepted at 4%
    ohlcv = _build_ohlcv(breakouts={N - 1: 105.0})
    last_date = ohlcv["date"][-1]
    assert _make_strategy(ohlcv, _build_spy(last_date)).get_signals("TEST.US", last_date, last_date) == []
    signals = _make_strategy(ohlcv, _build_spy(last_date), sma_thresh=0.04).get_signals("TEST.US", last_date, last_date)
    assert [s.date for s in signals] == [last_date]


@pytest.mark.parametrize(("bars_before", "expected"), [(20, 0), (21, 1)])
def test_close_must_exceed_the_last_20_closes(bars_before: int, expected: int) -> None:
    # the company passes only on the last day, so the earlier, higher close starts no cooldown
    ohlcv = _build_ohlcv(breakouts={N - 1 - bars_before: 130.0, N - 1: 123.0})
    last_date = ohlcv["date"][-1]
    strategy = _make_strategy(ohlcv, _build_spy(last_date))
    strategy.company_checks = lambda _ticker, day: PASSED if day == last_date else None
    assert len(strategy.get_signals("TEST.US", last_date, last_date)) == expected


@pytest.mark.parametrize("price_scale", [0.02, 5.0])
def test_price_has_no_limit(price_scale: float) -> None:
    # $2.46 and $615 on the signal date; the limits until v3.4 were $5 and $250
    ohlcv = _build_ohlcv(breakouts={N - 1: 123.0}).with_columns(
        pl.col("open", "high", "low", "close", "adjusted_close") * price_scale, pl.col("volume") / price_scale
    )
    last_date = ohlcv["date"][-1]
    assert len(_make_strategy(ohlcv, _build_spy(last_date)).get_signals("TEST.US", last_date, last_date)) == 1


def test_bear_regime_blocks_signal() -> None:
    ohlcv = _build_ohlcv(breakouts={N - 1: 123.0})
    last_date = ohlcv["date"][-1]
    strategy = _make_strategy(ohlcv, _build_spy(last_date, bull=False))
    assert strategy.get_signals("TEST.US", last_date, last_date) == []


def test_volume_surge_blocks_signal() -> None:
    # 8.0M > 2x avg_vol_50 (~3.04M) on the breakout day
    ohlcv = _build_ohlcv(breakouts={N - 1: 123.0}, last_volume=8_000_000.0)
    last_date = ohlcv["date"][-1]
    strategy = _make_strategy(ohlcv, _build_spy(last_date))
    assert strategy.get_signals("TEST.US", last_date, last_date) == []


@pytest.mark.parametrize(("early_close_scale", "expected"), [(0.45, 1), (0.39, 0)])
def test_stock_up_less_than_200_percent_gives_a_signal(early_close_scale: float, expected: int) -> None:
    # the close 252 bars ago is scaled down, for a 12-month return of about 170% and 212%; the limit was 100% until v3.2
    ohlcv = _build_ohlcv(breakouts={N - 1: 123.0}, early_close_scale=early_close_scale)
    last_date = ohlcv["date"][-1]
    strategy = _make_strategy(ohlcv, _build_spy(last_date))
    assert len(strategy.get_signals("TEST.US", last_date, last_date)) == expected


# 14 diffs: 12 gains of +0.5 and 2 losses of 1.0 → avg_gain/avg_loss = 3 → RSI = 75 (>= 70, blocked)
_RSI_75_CLOSES = [100.0, 100.5, 101.0, 101.5, 102.0, 102.5, 103.0, 102.0, 102.5, 103.0, 103.5, 104.0, 104.5, 105.0, 104.0]


def test_rsi_above_70_blocks_signal() -> None:
    ohlcv = _build_ohlcv(breakouts={N - 1: 123.0}, pre_breakout_closes=_RSI_75_CLOSES)
    last_date = ohlcv["date"][-1]
    strategy = _make_strategy(ohlcv, _build_spy(last_date))
    assert strategy.get_signals("TEST.US", last_date, last_date) == []


def test_cooldown_suppresses_second_trigger() -> None:
    # two breakout days 10 calendar days apart: only the first one signals
    ohlcv = _build_ohlcv(breakouts={N - 11: 121.0, N - 1: 123.0})
    first_breakout = ohlcv["date"][N - 11]
    last_date = ohlcv["date"][-1]
    strategy = _make_strategy(ohlcv, _build_spy(last_date))
    signals = strategy.get_signals("TEST.US", first_breakout, last_date)
    assert [s.date for s in signals] == [first_breakout]


def test_cooldown_from_warmup_suppresses_in_range_signal() -> None:
    # a trigger 10 days before start_date suppresses the in-range breakout
    ohlcv = _build_ohlcv(breakouts={N - 11: 121.0, N - 1: 123.0})
    last_date = ohlcv["date"][-1]
    strategy = _make_strategy(ohlcv, _build_spy(last_date))
    assert strategy.get_signals("TEST.US", last_date, last_date) == []


def test_returns_empty_when_insufficient_data() -> None:
    ohlcv = _build_ohlcv(n=200)  # 200 bars < min_bars=300
    last_date = ohlcv["date"][-1]
    strategy = _make_strategy(ohlcv, _build_spy(last_date))
    assert strategy.get_signals("TEST.US", last_date, last_date) == []


def test_missing_spy_data_blocks_all_signals() -> None:
    # empty SPY frame (e.g. empty/wrong database): regime filter blocks every signal
    ohlcv = _build_ohlcv(breakouts={N - 1: 123.0})
    last_date = ohlcv["date"][-1]
    strategy = _make_strategy(ohlcv, pl.DataFrame())
    assert strategy.get_signals("TEST.US", last_date, last_date) == []
    assert strategy._regime_dates == set()


def test_universe_is_every_stock_with_bars() -> None:
    ohlcv = _build_ohlcv()
    strategy = _make_strategy(ohlcv, _build_spy(ohlcv["date"][-1]))
    mock_ticker_repo = MagicMock()
    mock_ticker_repo.get_stocks_with_bars.return_value = [("AAA.US", "A", True), ("GONE.US", "B", False)]
    assert strategy.get_universe(mock_ticker_repo) == ["AAA.US", "GONE.US"]
    assert strategy.get_universe(mock_ticker_repo, limit=1) == ["AAA.US"]


@pytest.mark.parametrize(
    ("checks", "expected"),
    [
        (PASSED, 1),
        (CompanyChecks(date(2020, 1, 1), 0.0, 0.01), 0),  # cash flow has to be above 0
        (CompanyChecks(date(2020, 1, 1), 1e6, 0.05), 0),  # share growth has to be below 5%
        (CompanyChecks(date(2020, 1, 1), 1e6, None), 0),  # one figure unknown
        (None, 0),
    ],
)
def test_company_must_pass_both_checks(checks: CompanyChecks | None, expected: int) -> None:
    ohlcv = _build_ohlcv(breakouts={N - 1: 123.0})
    last_date = ohlcv["date"][-1]
    strategy = _make_strategy(ohlcv, _build_spy(last_date))
    strategy.company_checks = lambda _ticker, _day: checks
    assert len(strategy.get_signals("TEST.US", last_date, last_date)) == expected


def test_company_checks_are_required() -> None:
    ohlcv = _build_ohlcv(breakouts={N - 1: 123.0})
    last_date = ohlcv["date"][-1]
    strategy = _make_strategy(ohlcv, _build_spy(last_date))
    strategy.company_checks = None
    with pytest.raises(ValueError, match="company_checks"):
        strategy.get_signals("TEST.US", last_date, last_date)


def test_a_breakout_that_fails_the_checks_starts_no_cooldown() -> None:
    ohlcv = _build_ohlcv(breakouts={N - 11: 121.0, N - 1: 123.0})
    first_breakout, last_date = ohlcv["date"][N - 11], ohlcv["date"][-1]
    strategy = _make_strategy(ohlcv, _build_spy(last_date))
    strategy.company_checks = lambda _ticker, day: PASSED if day > first_breakout else None
    assert [s.date for s in strategy.get_signals("TEST.US", first_breakout, last_date)] == [last_date]


@pytest.mark.parametrize(("price_scale", "expected"), [(0.1, 1), (0.09, 0)])
def test_traded_value_limit_follows_the_date(price_scale: float, expected: int) -> None:
    # the bars are from 2020, when the limit is $24M; the second case would pass the $20M of 2010
    ohlcv = _build_ohlcv(breakouts={N - 1: 123.0}).with_columns(pl.col("open", "high", "low", "close", "adjusted_close") * price_scale)
    last_date = ohlcv["date"][-1]
    assert last_date.year == 2020
    value = (ohlcv["adjusted_close"] * ohlcv["volume"])[-51:-1].median()
    assert isinstance(value, float)
    assert (value >= 24_000_000) == bool(expected)
    assert len(_make_strategy(ohlcv, _build_spy(last_date)).get_signals("TEST.US", last_date, last_date)) == expected


def test_a_stock_delisted_before_the_period_is_skipped() -> None:
    ohlcv = _build_ohlcv(breakouts={N - 1: 123.0})
    after = ohlcv["date"][-1] + timedelta(days=30)
    assert _make_strategy(ohlcv, _build_spy(after)).collect_data("GONE.US", after, after) is False


def test_zero_volume_bars_are_dropped_before_indicators() -> None:
    """Zero-volume bars would skew the rolling volume averages, so they never reach the filters."""
    ohlcv = _build_ohlcv(breakouts={N - 1: 123.0})
    with_gaps = ohlcv.with_columns(
        pl.when(pl.col("date").is_in([ohlcv["date"][5], ohlcv["date"][6]])).then(0.0).otherwise(pl.col("volume")).alias("volume")
    )
    last_date = with_gaps["date"][-1]
    strategy = _make_strategy(with_gaps, _build_spy(last_date))

    assert strategy.collect_data("TEST.US", last_date, last_date) is True
    assert strategy.pl_df.shape[0] == N - 2
    assert strategy.pl_df.filter(pl.col("volume") == 0).is_empty()


def test_min_bars_is_applied_after_dropping_unusable_bars() -> None:
    """A ticker whose raw count clears min_bars but whose usable count does not is rejected."""
    ohlcv = _build_ohlcv(n=305)
    zero_dates = ohlcv["date"][:10].to_list()
    with_gaps = ohlcv.with_columns(pl.when(pl.col("date").is_in(zero_dates)).then(0.0).otherwise(pl.col("volume")).alias("volume"))
    last_date = with_gaps["date"][-1]
    strategy = _make_strategy(with_gaps, _build_spy(last_date))

    assert with_gaps.shape[0] >= strategy.min_bars  # raw count would have passed
    assert strategy.collect_data("TEST.US", last_date, last_date) is False


def test_describe_parameters_reports_effective_sma_thresh() -> None:
    """A --trading-param override must be logged, not the SMA_THRESH class default."""
    ohlcv = _build_ohlcv()
    strategy = _make_strategy(ohlcv, _build_spy(ohlcv["date"][-1]), sma_thresh=0.25)
    params = strategy.describe_parameters()

    assert params["sma_thresh"] == 0.25
    assert params["rsi_cap"] == QullamaggieStrategy.RSI_CAP
    assert params["market_ticker"] == QullamaggieStrategy.MARKET_TICKER
    assert params["min_bars"] == strategy.min_bars  # inherited from the base strategy


def test_signal_carries_every_reported_indicator() -> None:
    ohlcv = _build_ohlcv(breakouts={N - 1: 123.0})
    last_date = ohlcv["date"][-1]
    strategy = _make_strategy(ohlcv, _build_spy(last_date))

    signal = strategy.get_signals("TEST.US", last_date, last_date)[0]

    assert set(signal.indicators) == set(QullamaggieStrategy.REPORTED_INDICATORS)
    # Both values are hand-derivable from the fixture, so a changed window or a dropped
    # shift-1 moves them. avg_vol_10 = 600K (all inside QUIET); avg_vol_50 spans 29 quiet
    # bars and 21 loud ones = 768K; 600/768 = 0.78125. Note QUIET=30 covers the 20-bar
    # window too, so this fixture cannot distinguish avg_vol_10 from a 20-day average.
    assert signal.indicators["vol_dry_up_ratio"] == pytest.approx(600_000 / 768_000)
    # closes alternate 100/101 over the 10 prior bars: (101 - 100) / 100.5
    assert signal.indicators["tight_range_ratio"] == pytest.approx(1.0 / 100.5)


def test_signal_carries_signal_close_and_next_open() -> None:
    """Signal $ is the signal bar's close; Next Open $ is the FOLLOWING bar's open.

    The fixture's open sits 0.5 below its close, and the breakout is five bars from the end,
    so reading the wrong column or the wrong bar both fail here.
    """
    breakout_idx = N - 5
    ohlcv = _build_ohlcv(breakouts={breakout_idx: 123.0})
    signal_date, last_date = ohlcv["date"][breakout_idx], ohlcv["date"][-1]
    strategy = _make_strategy(ohlcv, _build_spy(last_date))

    signals = strategy.get_signals("TEST.US", signal_date, last_date)

    assert len(signals) == 1
    assert signals[0].date == signal_date
    assert signals[0].signal_close == 123.0
    assert signals[0].next_open == ohlcv["open"][breakout_idx + 1]
    assert signals[0].next_open != ohlcv["close"][breakout_idx + 1]


def test_next_open_is_none_on_the_newest_bar() -> None:
    """No bar follows the last one loaded, so the price the signal could be acted on is unknown."""
    ohlcv = _build_ohlcv(breakouts={N - 1: 123.0})
    last_date = ohlcv["date"][-1]
    strategy = _make_strategy(ohlcv, _build_spy(last_date))

    signal = strategy.get_signals("TEST.US", last_date, last_date)[0]

    assert signal.signal_close == 123.0
    assert signal.next_open is None
