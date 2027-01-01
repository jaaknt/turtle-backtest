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


def test_old_shares_lead_back_to_the_ticker_of_the_company() -> None:
    assert [fixes.company_ticker(symbol) for symbol in ("WLL_1.US", "DYN_old_1.US", "AAPL.US")] == ["WLL.US", "DYN_old.US", "AAPL.US"]


def test_foreign_stocks_are_dropped_unless_part_of_the_bars_is_american() -> None:
    rows = [_priced("UCG.US", date(2015, 1, 5), 20.0, 20.0), _priced("SKS.US", date(2013, 11, 4), 15.99, 15.99)]
    rows.append(_priced("SKS.US", date(2014, 9, 3), 5.8, 5.8))
    assert fixes.correct_prices(pl.DataFrame(rows)).select("symbol", "date").rows() == [("SKS.US", date(2013, 11, 4))]


def test_every_correction_has_a_reason_and_an_effect() -> None:
    rescaled = set(fixes.RESCALED["symbol"])
    assert set(fixes.CORRECTIONS) == {*fixes.REAL_BARS, *fixes.FALSE_BARS, *fixes.NEW_SHARES, *rescaled}
    assert set(fixes.UNADJUSTED_VOLUME) <= {*rescaled, "KEG.US"}
    assert len(fixes.dropped() | fixes.CORRECTIONS.keys()) == 101


def test_checked_rows_drop_and_multiply_only_the_days_they_name(monkeypatch: pytest.MonkeyPatch) -> None:
    checked = pl.DataFrame(
        [
            ("AAA.US", "", "drop", date.min, date(2020, 1, 2), None),
            ("AAA.US", "", "price", date.min, date(2020, 1, 3), 0.5),
            ("AAA.US", "", "price", date(2020, 1, 3), date(2020, 1, 3), 0.1),
            ("AAA.US", "", "volume", date.min, date(2020, 1, 3), 0.01),
        ],
        schema=fixes.CHECKED.schema,
        orient="row",
    )
    monkeypatch.setattr(fixes, "CHECKED", checked)
    days = [date(2020, 1, 2), date(2020, 1, 3), date(2020, 1, 6)]
    df = pl.DataFrame([_priced(symbol, day, 10.0, 20.0) for symbol in ("AAA.US", "BBB.US") for day in days])
    out = fixes.correct_prices(df)
    assert out.schema == df.schema
    corrected = out.filter(pl.col("symbol") == "AAA.US")
    assert corrected["date"].to_list() == days[1:]
    assert corrected["adj_close"].to_list() == pytest.approx([1.0, 20.0])
    assert corrected["adj_open"].to_list() == pytest.approx([1.0, 20.0])
    assert corrected["raw_close"].to_list() == [10.0, 10.0]
    assert corrected["volume"].to_list() == [10, 1000]
    assert out.filter(pl.col("symbol") == "BBB.US").equals(df.filter(pl.col("symbol") == "BBB.US"))


def test_checked_rows_apply_to_the_old_and_the_new_shares() -> None:
    rows = [_priced("SI_old1.US", date(2014, 5, 15), 132.7, 132.7), _priced("SI_old1.US", date(2014, 5, 16), 19.33, 19.33)]
    assert fixes.correct_prices(pl.DataFrame(rows))["symbol"].to_list() == ["SI_old1.US", "SI_old1_1.US"]


def test_the_file_of_checked_rows_is_well_formed() -> None:
    checked = fixes.CHECKED
    assert checked.height > 2000
    assert set(checked["action"]) == {"drop", "price", "volume"}
    assert checked.filter(pl.col("factor").is_null() != (pl.col("action") == "drop")).is_empty()
    assert checked.filter((pl.col("factor") <= 0) | (pl.col("first") > pl.col("last"))).is_empty()
    assert checked.filter(pl.col("symbol").is_null() | pl.col("problem").is_null() | ~pl.col("symbol").str.ends_with(".US")).is_empty()
    assert not checked.is_duplicated().any()
    assert not set(checked["symbol"]) & fixes.dropped()
