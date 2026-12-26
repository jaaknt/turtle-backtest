"""The hand-checked false prices: what is dropped, rescaled or split, and that every entry has a reason."""

from datetime import date

import polars as pl
import pytest

from turtlex.research import price_corrections as fixes


def _priced(symbol: str, day: date, raw: float, adjusted: float, volume: int = 1000) -> dict[str, object]:
    prices = dict.fromkeys(("adj_open", "adj_close", "adj_high", "adj_low"), adjusted)
    return {"symbol": symbol, "date": day, "raw_close": raw, **prices, "volume": volume}


def test_corrections_drop_stray_bars_and_leave_other_stocks_alone() -> None:
    rows = [
        _priced("AAA.US", date(2022, 1, 3), 5.0, 4.0),
        _priced("BPY.US", date(2021, 7, 26), 18.59, 18.59),
        _priced("BPY.US", date(2021, 7, 27), 1.11, 1.11),
        _priced("ECA.US", date(2015, 12, 30), 1.49, 1.44),
        _priced("ECA.US", date(2016, 1, 4), 5.13, 4.96),
        _priced("ZZZ.US", date(2022, 1, 3), 5.0, 4.0),
    ]
    df = pl.DataFrame(rows)
    out = fixes.correct_prices(df)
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
    out = fixes.correct_prices(pl.DataFrame(rows))
    assert out["adj_close"].to_list() == pytest.approx([1531.4, 1470.8, 257.2, 36.0, 4.167, 4.29])
    assert out["adj_low"].to_list() == pytest.approx(out["adj_close"].to_list())
    assert out["volume"].to_list() == [1000] * 6


def test_old_shares_of_a_bankrupt_company_become_their_own_stock() -> None:
    rows = [_priced("WLL.US", date(2020, 9, 1), 0.5665, 0.5625), _priced("WLL.US", date(2020, 9, 2), 19.5, 19.36)]
    assert fixes.correct_prices(pl.DataFrame(rows))["symbol"].to_list() == ["WLL.US", "WLL_1.US"]


def test_foreign_stocks_are_dropped_unless_part_of_the_bars_is_american() -> None:
    rows = [_priced("UCG.US", date(2015, 1, 5), 20.0, 20.0), _priced("SKS.US", date(2013, 11, 4), 15.99, 15.99)]
    rows.append(_priced("SKS.US", date(2014, 9, 3), 5.8, 5.8))
    assert fixes.correct_prices(pl.DataFrame(rows)).select("symbol", "date").rows() == [("SKS.US", date(2013, 11, 4))]


def test_every_correction_has_a_reason_and_an_effect() -> None:
    rescaled = set(fixes.RESCALED["symbol"])
    assert set(fixes.CORRECTIONS) == {*fixes.REAL_BARS, *fixes.FALSE_BARS, *fixes.NEW_SHARES, *rescaled}
    assert set(fixes.UNADJUSTED_VOLUME) <= {*rescaled, "KEG.US"}
    assert len(fixes.dropped() | fixes.CORRECTIONS.keys()) == 98
