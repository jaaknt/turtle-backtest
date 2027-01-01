"""Tests for the scan of the whole database; the rules themselves are covered by the parity test."""

from datetime import date, timedelta
from unittest.mock import MagicMock

import numpy as np
import polars as pl
import pytest

from turtlex.model import CompanyChecks
from turtlex.research import baseline
from turtlex.research import qullamaggie as qm
from turtlex.research import traded_universe as tu

N = 340
FIRST = date(2024, 1, 2)
END = FIRST + timedelta(days=N - 1)


def _bars(symbol: str, breakout: bool) -> pl.DataFrame:
    """Bars that pass every filter but the breakout, which is on the fifth bar from the end if there is one."""
    closes = np.array([100.0 + i % 2 for i in range(N)])
    if breakout:
        closes[N - 5] = 123.0
    quiet = np.arange(N) >= N - 30
    return pl.DataFrame(
        {
            "symbol": symbol,
            "date": [FIRST + timedelta(days=i) for i in range(N)],
            "open": closes,
            "high": closes * np.where(quiet, 1.035, 1.05),
            "low": closes,
            "close": closes,
            "adjusted_close": closes,
            "volume": np.where(quiet, 2_400_000, 4_000_000),
        }
    )


def test_scan_reads_all_stocks_in_parts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tu, "PART_SIZE", 1)
    stocks = {"ZZZ.US": True, "FLAT.US": False, "AAA.US": True}
    repo, tickers = MagicMock(), MagicMock()
    repo.get_symbols_bars_pl.side_effect = lambda symbols, _start, _end: pl.concat(_bars(s, stocks[s]) for s in symbols)
    spy = [END - timedelta(days=i) for i in reversed(range(900))]
    repo.get_bars_pl.return_value = pl.DataFrame({"date": spy, "close": np.linspace(300.0, 500.0, 900)})
    tickers.get_stocks_with_bars.return_value = [(s, s, True) for s in stocks]
    start = END - timedelta(days=10)

    signals, bars = baseline.scan(repo, tickers, start, END, lambda _symbol, _day: CompanyChecks(FIRST, 1.0, 0.0))

    assert signals.select("symbol", "date").rows() == [("AAA.US", END - timedelta(days=4)), ("ZZZ.US", END - timedelta(days=4))]
    assert bars["symbol"].unique().sort().to_list() == ["AAA.US", "ZZZ.US"]  # a stock without a signal is left out
    assert bars.height == 2 * N
    assert repo.get_symbols_bars_pl.call_args.args[1:] == (start - timedelta(days=qm.WARMUP_DAYS), END)


def test_old_shares_are_checked_under_the_ticker_of_the_company() -> None:
    df = qm.add_indicators(tu.add_traded_value(qm.prepare_bars(_bars("WLL_1.US", breakout=True).rename({"close": "raw_close"}))))
    asked: set[str] = set()

    def checks(symbol: str, _day: date) -> CompanyChecks:
        asked.add(symbol)
        return CompanyChecks(FIRST, 1.0, 0.0)

    signals = baseline.get_signals(df, set(df["date"]), date.min, checks)

    assert asked == {"WLL.US"}
    assert set(signals["symbol"]) == {"WLL_1.US"}


def test_size_and_share_limits() -> None:
    df = qm.add_indicators(tu.add_traded_value(qm.prepare_bars(_bars("AAA.US", breakout=True).rename({"close": "raw_close"}))))
    too_small = df.with_columns(pl.lit(1.0).alias("traded_value"))

    def count(size: pl.Expr | None) -> int:
        return baseline.get_signals(too_small, set(df["date"]), date.min, lambda _s, _d: CompanyChecks(FIRST, 1.0, 0.0), size=size).height

    def traded(volume: float, drop: tuple[str, ...] = ()) -> int:
        few = df.with_columns(pl.lit(volume).alias("shares_traded"))
        return baseline.get_signals(few, set(df["date"]), date.min, lambda _s, _d: CompanyChecks(FIRST, 1.0, 0.0), drop=drop).height

    assert (traded(1_000_000), traded(999_999), traded(999_999, ("avg_vol",))) == (1, 0, 1)
    assert count(None) == 0
    assert count(pl.col("symbol") == "AAA.US") == 1
