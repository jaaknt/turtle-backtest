"""Tests for the nightly data check."""

import json
import subprocess
from datetime import UTC, date, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock

import polars as pl
import pytest
from pytest_mock import MockerFixture

from turtlex.model import HistoryDownload, JobRun
from turtlex.service.data_check_service import DataCheckService, check_backup, check_bars, check_download, summarize_downloads

# Monday to Friday of two weeks; the check runs on the Saturday after
DAYS = [date(2026, 11, 2) + timedelta(days=i) for i in (0, 1, 2, 3, 4, 7, 8, 9, 10, 11)]
SATURDAY = date(2026, 11, 14)
NOW = datetime(2026, 11, 14, 4, 30, tzinfo=UTC)
MIDNIGHT = datetime(2026, 11, 14, tzinfo=UTC)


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
    result = check_bars(_bars(), set(), SATURDAY)
    assert (result.problems, result.review) == ([], [])


def test_no_bars_is_a_problem() -> None:
    assert "no bars at all" in check_bars(_bars().clear(), set(), SATURDAY).problems[0]


def test_missing_bars_on_the_newest_day_are_a_problem() -> None:
    result = check_bars(_bars({(f"S{i:02}.US", DAYS[-1]): None for i in range(3)}), set(), SATURDAY)
    assert result.problems == ["only 37 of about 40 stocks have a bar for 2026-11-13"]


@pytest.mark.parametrize(("today", "problem"), [(date(2026, 11, 17), False), (date(2026, 11, 18), True)])
def test_newest_bar_may_be_four_days_old(today: date, problem: bool) -> None:
    result = check_bars(_bars(), set(), today)
    assert bool(result.problems) is problem
    assert bool(result.review) is not problem


def test_stray_holiday_bars_do_not_count_as_a_trading_day() -> None:
    """One stock with a bar on a holiday is neither low coverage nor a price move."""
    holiday = date(2026, 11, 16)
    result = check_bars(_bars({("S00.US", holiday): 99.0}), set(), date(2026, 11, 17))
    assert result.problems == []
    assert result.review == ["only 1 of about 40 stocks have a bar for 2026-11-16; normal after a market holiday"]


def test_a_partly_downloaded_day_is_a_problem_and_checked_again() -> None:
    """45% of the stocks is no holiday; the day counts as unchecked until the rest arrives."""
    result = check_bars(_bars({(f"S{i:02}.US", DAYS[-1]): None for i in range(22)}), set(), SATURDAY)
    assert result.problems == ["only 18 of about 40 stocks have a bar for 2026-11-13"]
    assert result.checked_until == DAYS[-2]


@pytest.mark.parametrize(("missed", "reported"), [(2, False), (3, True), (4, False)])
def test_a_stock_without_new_bars_is_listed_once(missed: int, reported: bool) -> None:
    result = check_bars(_bars({("S00.US", day): None for day in DAYS[-missed:]}), set(), SATURDAY, DAYS[-2])
    assert result.problems == []
    assert result.review == ([f"no bars for 3 trading days or more: S00.US (last {DAYS[-4]})"] if reported else [])


def test_only_moves_on_the_newest_day_are_listed() -> None:
    result = check_bars(_bars({("S00.US", DAYS[-1]): 6.0, ("S01.US", DAYS[0]): 5.0}), set(), SATURDAY)
    assert result.review == ["one-day moves over 30%: S00.US -40% on 2026-11-13"]
    assert result.checked_until == DAYS[-1]


def test_a_missed_night_is_made_up_for() -> None:
    """Two new trading days: S00.US went from 2 missed days to 4, S01.US jumped on the first."""
    changes: dict[tuple[str, date], float | None] = {("S00.US", day): None for day in DAYS[-4:]}
    changes |= {("S01.US", DAYS[-2]): 16.0, ("S01.US", DAYS[-1]): 16.0}
    result = check_bars(_bars(changes), set(), SATURDAY, DAYS[-3])
    assert result.review == [
        f"no bars for 3 trading days or more: S00.US (last {DAYS[-5]})",
        "one-day moves over 30%: S01.US +60% on 2026-11-12",
    ]


def test_nothing_is_repeated_without_a_new_trading_day() -> None:
    changes: dict[tuple[str, date], float | None] = {("S00.US", day): None for day in DAYS[-3:]}
    result = check_bars(_bars(changes | {("S01.US", DAYS[-1]): 16.0}), set(), date(2026, 11, 15), DAYS[-1])
    assert (result.problems, result.review) == ([], [])


def test_a_rescaled_stock_is_checked_over_the_whole_window() -> None:
    bars = _bars({("S01.US", DAYS[0]): 5.0, ("S02.US", DAYS[0]): 5.0})
    assert check_bars(bars, {"S01.US"}, SATURDAY).review == ["one-day moves over 30%: S01.US +100% on 2026-11-03"]


@pytest.mark.parametrize(("failed", "empty", "problem"), [(5, 7, False), (0, 16, True), (16, 0, True), (100, 0, True)])
def test_a_download_without_bars_for_many_tickers_is_a_problem(failed: int, empty: int, problem: bool) -> None:
    result = check_download(HistoryDownload(tickers=100, not_stored=["X.US"] * failed, empty=["Y.US"] * empty), set())
    assert result.problems == ([f"the download got no bars for {failed + empty} of 100 tickers"] if problem else [])


def test_download_findings_name_the_universe_and_count_the_rest() -> None:
    download = HistoryDownload(
        tickers=100,
        rescaled={"SMALL.US": 0.1, "S00.US": 0.5, "S01.US": 0.99, "S02.US": 1.0},
        rescaled_close={"S02.US": 2.9},
        not_stored=["A.US", "S03.US", "B.US"],
    )
    assert check_download(download, {"S00.US", "S01.US", "S02.US", "S03.US"}).review == [
        "download failed or was refused, see its log: S03.US; 2 outside the universe",
        "history rescaled by more than 10%: S00.US x0.5",
        "raw prices rescaled by more than 10%: S02.US x2.9",
    ]


def _rclone(mocker: MockerFixture, **kwargs: Any) -> MagicMock:
    run: MagicMock = mocker.patch("turtlex.service.data_check_service.subprocess.run", **kwargs)
    return run


@pytest.mark.parametrize(
    ("times", "expected"),
    [
        (["2026-11-13T04:00:05.000000000Z", "2026-11-14T06:01:05.123456789+02:00"], []),
        # Made by hand yesterday, less than 24 hours ago: last night's backup is still missing
        (["2026-11-13T08:00:05.000000000Z"], ["no backup today, the newest is from 2026-11-13 08:00 UTC"]),
        ([], ["there is no backup in box:daily"]),
    ],
)
def test_backup_age(mocker: MockerFixture, times: list[str], expected: list[str]) -> None:
    _rclone(mocker, return_value=MagicMock(stdout=json.dumps([{"ModTime": t} for t in times])))
    assert check_backup("box:daily", MIDNIGHT) == expected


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
    assert check_backup("box:daily", MIDNIGHT)[0].startswith("can't list the backups in box:daily: ")


def _download(start: datetime = NOW - timedelta(hours=1), run_status: str = "success", **changes: Any) -> JobRun:
    history = changes.pop("history", None)
    cli = {"data": "history", "ticker_limit": None, "end_date": start.date().isoformat()} | changes
    return JobRun(start, run_status, {"cli": cli} | ({"history": history} if history else {}))


def _run(mocker: MockerFixture, downloads: list[JobRun], checks: list[JobRun] | None = None, bars: pl.DataFrame | None = None) -> Any:
    module = "turtlex.service.data_check_service"
    mocker.patch(f"{module}.DailyBarsQueryRepository").return_value.get_qualified_universe_bars_pl.return_value = (
        _bars() if bars is None else bars
    )
    mocker.patch(f"{module}.TickerQueryRepository").return_value.get_qullamaggie_qualified_symbols.return_value = ["S00.US", "S01.US"]
    runs = {"download-eodhd-data": downloads, "check-data": checks or []}
    mocker.patch(f"{module}.JobRunQueryRepository").return_value.get_finished_runs.side_effect = lambda name, since: [
        run for run in runs[name] if run.start_at >= since
    ]
    return DataCheckService(MagicMock()).run(NOW)


NO_DOWNLOAD = ["no full history download succeeded on 2026-11-14"]


@pytest.mark.parametrize(
    ("run", "problems"),
    [
        (_download(), []),
        (_download(data="company"), NO_DOWNLOAD),
        (_download(ticker_limit=10), NO_DOWNLOAD),
        (_download(status="active"), []),
        (_download(status="inactive"), NO_DOWNLOAD),
        (_download(end_date="2024-12-31"), NO_DOWNLOAD),
        (_download(run_status="failed"), NO_DOWNLOAD),
        (_download(start=NOW - timedelta(hours=20)), NO_DOWNLOAD),
    ],
)
def test_service_needs_last_nights_full_download(mocker: MockerFixture, run: JobRun, problems: list[str]) -> None:
    assert _run(mocker, [run]).problems == problems


def test_service_reports_a_failed_renamed_ticker_search(mocker: MockerFixture) -> None:
    run = _download()
    run.parameters["renamed"] = {"error": "boom"}
    assert _run(mocker, [run]).problems == ["the renamed ticker search failed: boom"]


def test_service_reports_what_a_failed_run_rescaled(mocker: MockerFixture) -> None:
    """The retry finds S00.US already on the new scale and reports nothing about it."""
    failed = _download(start=NOW - timedelta(hours=2), run_status="failed", history={"tickers": 40, "rescaled": {"S00.US": 0.5}})
    result = _run(mocker, [failed, _download(history={"tickers": 40})])
    assert result.problems == []
    assert result.review == ["history rescaled by more than 10%: S00.US x0.5"]


def test_service_continues_after_the_last_check_of_an_earlier_day(mocker: MockerFixture) -> None:
    """Thursday's check was the last one; the one from earlier today doesn't count."""
    checks = [
        JobRun(datetime(2026, 11, 12, 4, 30, tzinfo=UTC), "failed", {"result": {"checked_until": "2026-11-11"}}),
        JobRun(datetime(2026, 11, 13, 4, 30, tzinfo=UTC), "failed", {}),
        JobRun(NOW - timedelta(minutes=5), "success", {"result": {"checked_until": "2026-11-13"}}),
    ]
    friday = _download(start=datetime(2026, 11, 13, 3, tzinfo=UTC), history={"tickers": 40, "rescaled": {"S01.US": 2.0}})
    bars = _bars({("S00.US", date(2026, 11, 12)): 16.0, ("S00.US", date(2026, 11, 13)): 16.0})
    result = _run(mocker, [friday, _download()], checks, bars)
    assert result.review == ["history rescaled by more than 10%: S01.US x2", "one-day moves over 30%: S00.US +60% on 2026-11-12"]
    assert result.checked_until == date(2026, 11, 13)


def test_rescalings_of_several_runs_multiply() -> None:
    runs = [
        _download(history={"rescaled": {"S00.US": 0.5}}),
        _download(history={"tickers": 9, "rescaled": {"S00.US": 0.9}, "empty": ["X.US"]}),
    ]
    assert summarize_downloads(runs) == HistoryDownload(tickers=9, rescaled={"S00.US": 0.45}, empty=["X.US"])
