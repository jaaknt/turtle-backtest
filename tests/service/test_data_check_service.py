"""Tests for the nightly data check."""

import json
import subprocess
from datetime import UTC, date, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock

import polars as pl
import pytest
from pytest_mock import MockerFixture

from turtlex.model import HistoryDownload
from turtlex.service.data_check_service import DataCheckService, check_backup, check_bars

# Monday to Friday of two weeks; the check runs on the Saturday after
DAYS = [date(2026, 11, 2) + timedelta(days=i) for i in (0, 1, 2, 3, 4, 7, 8, 9, 10, 11)]
SATURDAY = date(2026, 11, 14)
NOTHING = HistoryDownload(rescaled={}, not_stored=[])
NOW = datetime(2026, 11, 14, 4, 30, tzinfo=UTC)


def _bars(changes: dict[tuple[str, date], float | None] | None = None) -> pl.DataFrame:
    """Forty stocks at 10.0 on every day; a change of None removes the bar."""
    rows: dict[tuple[str, date], float | None] = {(f"S{i:02}.US", day): 10.0 for i in range(40) for day in DAYS}
    rows.update(changes or {})
    return pl.DataFrame(
        [(symbol, day, price) for (symbol, day), price in rows.items() if price is not None],
        schema={"symbol": pl.String, "date": pl.Date, "adjusted_close": pl.Float64},
        orient="row",
    )


def test_good_bars_give_no_findings() -> None:
    result = check_bars(_bars(), NOTHING, SATURDAY)
    assert (result.problems, result.review) == ([], [])


def test_no_bars_is_a_problem() -> None:
    assert "no bars at all" in check_bars(_bars().clear(), NOTHING, SATURDAY).problems[0]


def test_missing_bars_on_the_newest_day_are_a_problem() -> None:
    result = check_bars(_bars({(f"S{i:02}.US", DAYS[-1]): None for i in range(3)}), NOTHING, SATURDAY)
    assert result.problems == ["only 37 of about 40 stocks have a bar for 2026-11-13"]


@pytest.mark.parametrize(("today", "problem"), [(date(2026, 11, 17), False), (date(2026, 11, 18), True)])
def test_newest_bar_may_be_four_days_old(today: date, problem: bool) -> None:
    result = check_bars(_bars(), NOTHING, today)
    assert bool(result.problems) is problem
    assert bool(result.review) is not problem


def test_stray_holiday_bars_do_not_count_as_a_trading_day() -> None:
    """One stock with a bar on a holiday is neither low coverage nor a price move."""
    holiday = date(2026, 11, 16)
    result = check_bars(_bars({("S00.US", holiday): 99.0}), NOTHING, date(2026, 11, 17))
    assert result.problems == []
    assert result.review == ["only 1 of about 40 stocks have a bar for 2026-11-16; normal after a market holiday"]


@pytest.mark.parametrize(("missed", "reported"), [(2, False), (3, True), (4, False)])
def test_a_stock_without_new_bars_is_listed_once(missed: int, reported: bool) -> None:
    result = check_bars(_bars({("S00.US", day): None for day in DAYS[-missed:]}), NOTHING, SATURDAY)
    assert result.problems == []
    assert result.review == ([f"no bars since {DAYS[-4]}: S00.US"] if reported else [])


def test_only_moves_on_the_newest_day_are_listed() -> None:
    result = check_bars(_bars({("S00.US", DAYS[-1]): 6.0, ("S01.US", DAYS[0]): 5.0}), NOTHING, SATURDAY)
    assert result.review == ["one-day moves over 30%: S00.US -40% on 2026-11-13"]


def test_a_rescaled_stock_is_checked_over_the_whole_window() -> None:
    bars = _bars({("S01.US", DAYS[0]): 5.0, ("S02.US", DAYS[0]): 5.0})
    result = check_bars(bars, HistoryDownload(rescaled={"S01.US": 0.5, "S02.US": 0.99}, not_stored=[]), SATURDAY)
    assert result.review == [
        "history rescaled by more than 10%: S01.US x0.5",
        "one-day moves over 30%: S01.US +100% on 2026-11-03",
    ]


def _rclone(mocker: MockerFixture, **kwargs: Any) -> MagicMock:
    run: MagicMock = mocker.patch("turtlex.service.data_check_service.subprocess.run", **kwargs)
    return run


@pytest.mark.parametrize(
    ("times", "expected"),
    [
        (["2026-11-13T04:00:05.000000000Z", "2026-11-14T06:01:05.123456789+02:00"], []),
        (["2026-11-13T04:00:05.000000000Z"], ["the newest backup is from 2026-11-13 04:00 UTC"]),
        ([], ["there is no backup in box:daily"]),
    ],
)
def test_backup_age(mocker: MockerFixture, times: list[str], expected: list[str]) -> None:
    _rclone(mocker, return_value=MagicMock(stdout=json.dumps([{"ModTime": t} for t in times])))
    assert check_backup("box:daily", NOW) == expected


@pytest.mark.parametrize(
    "error",
    [
        subprocess.CalledProcessError(1, "rclone", stderr="no such remote\n"),
        FileNotFoundError("rclone"),
        subprocess.TimeoutExpired("rclone", 120),
    ],
)
def test_unreadable_backup_is_a_problem(mocker: MockerFixture, error: Exception) -> None:
    _rclone(mocker, side_effect=error)
    assert check_backup("box:daily", NOW)[0].startswith("can't list the backups in box:daily: ")


def _service(mocker: MockerFixture, runs: list[dict[str, Any]]) -> DataCheckService:
    module = "turtlex.service.data_check_service"
    mocker.patch(f"{module}.DailyBarsQueryRepository").return_value.get_qualified_universe_bars_pl.return_value = _bars()
    mocker.patch(f"{module}.JobRunQueryRepository").return_value.get_successful_run_parameters.return_value = runs
    return DataCheckService(MagicMock())


def _run(data: str = "history", ticker_limit: int | None = None, **sections: Any) -> dict[str, Any]:
    return {"cli": {"data": data, "ticker_limit": ticker_limit}, **sections}


def test_service_reports_what_the_download_did(mocker: MockerFixture) -> None:
    history = {"rescaled": {"S00.US": 0.5}, "not_stored": ["CSAN.US"]}
    result = _service(mocker, [_run("company"), _run(history=history), _run(history=history)]).run(NOW)
    assert result.problems == []
    assert result.review == ["nothing stored by the download, see its log: CSAN.US", "history rescaled by more than 10%: S00.US x0.5"]


@pytest.mark.parametrize("runs", [[], [_run("company")], [_run(ticker_limit=10)]])
def test_service_needs_a_full_history_download(mocker: MockerFixture, runs: list[dict[str, Any]]) -> None:
    assert _service(mocker, runs).run(NOW).problems == ["no history download succeeded in the last 24 hours"]


def test_service_accepts_a_run_recorded_without_history(mocker: MockerFixture) -> None:
    result = _service(mocker, [_run()]).run(NOW)
    assert (result.problems, result.review) == ([], [])
