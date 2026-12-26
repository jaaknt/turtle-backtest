"""The universe chosen by traded value: its size filter, its cache and the comparison with SPY."""

from datetime import date, timedelta
from pathlib import Path
from unittest.mock import MagicMock

import polars as pl
import pytest

from turtlex.research import qullamaggie as qm
from turtlex.research import traded_universe as tu

D0 = date(2020, 1, 1)


def test_traded_value_is_the_median_of_the_days_before() -> None:
    n = tu.TRADED_VALUE_DAYS
    bars = pl.DataFrame(
        {
            "symbol": ["A"] * (n + 2) + ["B"],
            "date": [D0 + timedelta(days=i) for i in range(n + 2)] + [D0],
            "adj_close": [2.0] * (n + 3),
            "volume": [100] * n + [10**9, 100, 100],  # the spike is only visible the day after, and only to the mean
        }
    )
    out = tu.add_traded_value(bars)["traded_value"].to_list()
    assert out[:n] == [None] * n
    assert out[n:] == [200.0, 200.0, None]


def test_the_traded_value_limit_rises_by_period() -> None:
    days = [date(2008, 6, 1), date(2015, 12, 31), date(2016, 1, 1), date(2020, 12, 31), date(2021, 1, 1), date(2025, 12, 31)]
    limits = [10e6, 10e6, 12e6, 12e6, 15e6, 15e6]
    for offset, passes in ((0.0, True), (-1.0, False)):
        bars = pl.DataFrame({"symbol": "X", "date": days, "traded_value": [limit + offset for limit in limits]})
        assert bars.select(tu.traded_enough()).to_series().to_list() == [passes] * len(days)


def _bars(symbol: str, volume: int, first: date = tu.DATA_START - timedelta(days=qm.WARMUP_DAYS)) -> pl.DataFrame:
    days = [first + timedelta(days=i) for i in range(400)]
    prices = dict.fromkeys(("open", "high", "low", "close", "adjusted_close"), 10.0)
    return pl.DataFrame({"symbol": symbol, "date": days, **{c: [p] * len(days) for c, p in prices.items()}, "volume": volume})


def _repositories(market: pl.DataFrame) -> tuple[MagicMock, MagicMock]:
    stocks = {"BIG.US": 10_000_000, "GONE.US": 10_000_000, "SMALL.US": 100, "TODAY.US": 100}
    repo, tickers = MagicMock(), MagicMock()
    repo.get_bars_pl.return_value = market.drop("symbol")
    repo.get_symbols_bars_pl.side_effect = lambda symbols, _start, _end: pl.concat(_bars(s, stocks[s]) for s in symbols)
    tickers.get_stocks_with_bars.return_value = [(s, f"{s} Inc", s != "GONE.US") for s in stocks]
    tickers.get_qullamaggie_qualified_symbols.return_value = ["BIG.US", "TODAY.US"]
    return repo, tickers


def test_the_cache_keeps_large_stocks_and_todays_universe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tu, "PART_SIZE", 3)  # two parts
    tu.build_cache(*_repositories(_bars("SPY.US", 1000)), tmp_path)
    universe = tu.load_cache(tmp_path)

    parts = list(universe.parts())
    assert [p["symbol"].unique().sort().to_list() for p in parts] == [["BIG.US", "GONE.US"], ["TODAY.US"]]
    assert parts[0].columns == tu.BAR_COLUMNS
    assert universe.listed == {"BIG.US", "SMALL.US", "TODAY.US"}
    assert universe.today == {"BIG.US", "TODAY.US"}
    assert universe.names["GONE.US"] == "GONE.US Inc"


def test_a_database_without_the_full_history_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="hetzner-db"):
        tu.build_cache(*_repositories(_bars("SPY.US", 1000, first=date(2016, 12, 27))), tmp_path)


def test_an_interrupted_build_is_not_read(tmp_path: Path) -> None:
    repo, tickers = _repositories(_bars("SPY.US", 1000))
    tu.build_cache(repo, tickers, tmp_path)
    repo.get_symbols_bars_pl.side_effect = ConnectionError
    with pytest.raises(ConnectionError):
        tu.build_cache(repo, tickers, tmp_path)
    with pytest.raises(FileNotFoundError, match="--build-cache"):
        tu.load_cache(tmp_path)


def test_market_return_covers_the_full_hold_and_keeps_the_order() -> None:
    later = D0 + timedelta(days=1)
    market = pl.DataFrame(
        {
            "date": [D0, later, D0 + timedelta(days=qm.HOLD_CAL + 2)],
            "adj_open": [10.0, 20.0, 1.0],
            "adj_close": [11.0, 21.0, 30.0],
        }
    )
    trades = pl.DataFrame({"symbol": ["B", "A"], "entry_date": [later, D0]})
    out = tu.add_market_return(trades, market)
    assert out["symbol"].to_list() == ["B", "A"]
    assert out["spy_ret"].to_list() == pytest.approx([0.5, 2.0])


def _priced(symbol: str, day: date, raw: float, adjusted: float, volume: int = 1000) -> dict[str, object]:
    prices = dict.fromkeys(("adj_open", "adj_close", "adj_high", "adj_low"), adjusted)
    return {"symbol": symbol, "date": day, "raw_close": raw, **prices, "volume": volume, "traded_value": 1.0}


def test_corrections_drop_stray_bars_and_leave_other_stocks_alone() -> None:
    rows = [
        _priced("AAA.US", date(2022, 1, 3), 5.0, 4.0),
        _priced("BPY.US", date(2021, 7, 26), 18.59, 18.59),
        _priced("BPY.US", date(2021, 7, 27), 1.11, 1.11),
        _priced("ECA.US", date(2015, 12, 30), 1.49, 1.44),
        _priced("ECA.US", date(2016, 1, 4), 5.13, 4.96),
        _priced("ZZZ.US", date(2022, 1, 3), 5.0, 4.0),
    ]
    df = pl.DataFrame(rows).select(tu.BAR_COLUMNS)
    out = tu.correct_prices(df)
    kept = [("AAA.US", date(2022, 1, 3)), ("BPY.US", date(2021, 7, 26)), ("ECA.US", date(2016, 1, 4)), ("ZZZ.US", date(2022, 1, 3))]
    assert out.select("symbol", "date").rows() == kept
    others = pl.col("symbol").is_in(["AAA.US", "ZZZ.US"])
    assert out.filter(others).equals(df.filter(others))


def test_corrections_put_split_prices_on_one_scale() -> None:
    rows = [
        _priced("BAS.US", date(2015, 12, 31), 1531.4, 873052.4),
        _priced("BAS.US", date(2016, 1, 4), 2.58, 1470.8, volume=570_090),
        _priced("BAS.US", date(2016, 12, 23), 257.2, 146627.1),
        _priced("BAS.US", date(2016, 12, 27), 36.0, 36.0),
        _priced("PTX.US", date(2016, 10, 13), 4.167, 41.67),
        _priced("PTX.US", date(2016, 10, 14), 4.29, 4.29),
    ]
    out = tu.correct_prices(pl.DataFrame(rows).select(tu.BAR_COLUMNS))
    assert out["adj_close"].to_list() == pytest.approx([1531.4, 1470.8, 257.2, 36.0, 4.167, 4.29])
    assert out["adj_low"].to_list() == pytest.approx(out["adj_close"].to_list())
    assert out["volume"].to_list() == [1000] * 6


def test_every_correction_has_a_reason_and_an_effect() -> None:
    assert set(tu.CORRECTIONS) == {*tu.REAL_BARS, "PTX.US", "BAS.US"}
