"""Tests for finding the old tickers of renamed companies."""

from datetime import date, timedelta
from typing import Any

import polars as pl
import pytest
from pytest_mock import MockerFixture

from turtlex.service import renamed_ticker_service
from turtlex.service.renamed_ticker_service import MIN_BARS, RenamedTickerService, find_delisted_duplicates, find_renamed

START = date(2026, 1, 1)
RENAMED_ON = 60


def _series(symbol: str, first: int, last: int, price: float, volume: int = 1000) -> pl.DataFrame:
    """Daily bars for days `first` up to `last` (exclusive), with a different close on each."""
    days = range(first, last)
    return pl.DataFrame(
        {
            "symbol": [symbol] * len(days),
            "date": [START + timedelta(days=d) for d in days],
            "close": [price + d for d in days],
            "volume": [volume] * len(days),
        }
    )


OLD = _series("OLD.US", 0, RENAMED_ON, 100.0)
NEW = _series("NEW.US", 0, 100, 100.0)
OTHER = _series("OTHER.US", 0, 100, 500.0)


def test_old_ticker_is_found_and_the_new_one_kept() -> None:
    assert find_renamed(pl.concat([OLD, NEW, OTHER])) == {"OLD.US": "NEW.US"}


@pytest.mark.parametrize(
    "bars",
    [
        pytest.param([OLD, OTHER], id="delisted, nobody has its history"),
        pytest.param([_series("OLD.US", 0, 100, 100.0), NEW], id="two share lines, both trading"),
        pytest.param([_series("OLD.US", 0, 94, 100.0), NEW], id="only a few bars missing"),
        pytest.param([OLD, _series("NEW.US", 0, RENAMED_ON, 100.0), OTHER], id="both stopped together"),
        pytest.param([_series("OLD.US", 0, MIN_BARS - 1, 100.0), NEW], id="too few bars"),
        pytest.param([OLD, _series("NEW.US", 0, 25, 100.0), _series("NEW.US", 25, 100, 200.0)], id="fewer than half the closes"),
    ],
)
def test_nothing_is_found(bars: list[pl.DataFrame]) -> None:
    assert find_renamed(pl.concat(bars)) == {}


def test_another_securitys_bars_after_the_rename_do_not_hide_it() -> None:
    bogus = _series("OLD.US", RENAMED_ON, 80, 0.17)
    assert find_renamed(pl.concat([OLD, bogus, NEW])) == {"OLD.US": "NEW.US"}


def test_zero_volume_bars_do_not_count_as_trading() -> None:
    filler = _series("OLD.US", RENAMED_ON, 100, 3.0, volume=0)
    assert find_renamed(pl.concat([OLD, filler, NEW])) == {"OLD.US": "NEW.US"}


def test_two_renames_lead_to_the_current_ticker() -> None:
    between = _series("MID.US", 0, 80, 100.0)
    assert find_renamed(pl.concat([OLD, between, NEW])) == {"OLD.US": "NEW.US", "MID.US": "NEW.US"}


def _update(mocker: MockerFixture, members: set[str], bars: pl.DataFrame) -> tuple[dict[str, str], Any]:
    query = mocker.patch.object(renamed_ticker_service, "DailyBarsQueryRepository").return_value
    query.get_qualified_universe_bars_pl.return_value = bars
    mocker.patch.object(renamed_ticker_service, "TickerQueryRepository").return_value.get_group_ticker_codes.return_value = members
    groups = mocker.patch.object(renamed_ticker_service, "TickerGroupRepository").return_value
    added = RenamedTickerService(mocker.Mock()).update(START + timedelta(days=100))
    # Without the members' own bars, one that trades again could never be noticed
    assert query.get_qualified_universe_bars_pl.call_args.kwargs["include_renamed"] is True
    return added, groups.update_members


def test_update_adds_only_new_members(mocker: MockerFixture) -> None:
    """KNOWN.US is found again and GONE.US has no bars left in the window; both stay members."""
    known = OLD.with_columns(pl.lit("KNOWN.US").alias("symbol"))
    added, update_members = _update(mocker, {"KNOWN.US", "GONE.US"}, pl.concat([OLD, known, NEW]))
    assert added == {"OLD.US": "NEW.US"}
    update_members.assert_called_once_with("renamed", add={"OLD.US"}, remove=set())


def test_update_drops_a_ticker_that_trades_again(mocker: MockerFixture) -> None:
    added, update_members = _update(mocker, {"OTHER.US"}, pl.concat([NEW, OTHER]))
    assert added == {}
    update_members.assert_called_once_with("renamed", add=set(), remove={"OTHER.US"})


def test_update_keeps_a_member_that_only_gets_another_securitys_bars(mocker: MockerFixture) -> None:
    bogus = _series("OLD.US", RENAMED_ON, 100, 0.17)
    _, update_members = _update(mocker, {"OLD.US"}, pl.concat([OLD, bogus, NEW]))
    update_members.assert_called_once_with("renamed", add=set(), remove=set())


def _match(symbol: str, other: str, same: int, last: int = 0, other_last: int | None = None, weeks: int = 52) -> dict[str, Any]:
    """One row of get_delisted_matches_pl; `other` is a listed ticker unless `other_last` is given."""
    return {
        "symbol": symbol,
        "weeks": weeks,
        "last": START + timedelta(days=last),
        "other": other,
        "other_listed": other_last is None,
        "other_last": None if other_last is None else START + timedelta(days=other_last),
        "same": same,
    }


@pytest.mark.parametrize(
    ("matches", "duplicates"),
    [
        pytest.param([_match("COG", "CTRA", 52)], {"COG": "CTRA"}, id="lives on under a listed ticker"),
        pytest.param([_match("COG", "CTRA", 26)], {"COG": "CTRA"}, id="exactly half the closes"),
        pytest.param([_match("COG", "CTRA", 25)], {}, id="fewer than half"),
        pytest.param([_match("COG", "CTRA", 7, weeks=7)], {}, id="too few weeks"),
        pytest.param(
            [_match("SIVB", "SIVBQ", 50, last=0, other_last=70), _match("SIVBQ", "SIVB", 30, last=70, other_last=0)],
            {"SIVB": "SIVBQ"},
            id="of two delisted ones the longer traded stays",
        ),
        pytest.param(
            [_match("AAA", "BBB", 52, other_last=0), _match("BBB", "AAA", 52, other_last=0)], {"AAA": "BBB"}, id="one of two equals stays"
        ),
        pytest.param(
            [_match("OLD", "MID", 52, other_last=70), _match("OLD", "NEW", 40)], {"OLD": "NEW"}, id="a listed ticker is preferred"
        ),
    ],
)
def test_delisted_duplicates(matches: list[dict[str, Any]], duplicates: dict[str, str]) -> None:
    assert find_delisted_duplicates(pl.DataFrame(matches, schema_overrides={"other_last": pl.Date()})) == duplicates


def test_delisted_update_leaves_members_and_todays_universe_alone(mocker: MockerFixture) -> None:
    bars = mocker.patch.object(renamed_ticker_service, "DailyBarsQueryRepository").return_value
    bars.get_delisted_matches_pl.return_value = pl.DataFrame(
        [_match("COG", "CTRA", 52), _match("BK", "BNY", 52), _match("FDP", "DMC", 52)], schema_overrides={"other_last": pl.Date()}
    )
    tickers = mocker.patch.object(renamed_ticker_service, "TickerQueryRepository").return_value
    tickers.get_group_ticker_codes.return_value = {"BK"}
    tickers.get_qullamaggie_qualified_symbols.return_value = ["FDP"]
    groups = mocker.patch.object(renamed_ticker_service, "TickerGroupRepository").return_value

    assert RenamedTickerService(mocker.MagicMock()).update_delisted() == {"COG": "CTRA"}
    groups.update_members.assert_called_once_with("renamed", add={"COG"}, remove=set())
