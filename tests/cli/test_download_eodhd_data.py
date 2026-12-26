"""Tests for what the download-eodhd-data CLI does around a history download."""

from datetime import date
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from pytest_mock import MockerFixture

from turtlex.cli import common, download_eodhd_data
from turtlex.config.model import JobRunsConfig
from turtlex.model import HistoryDownload


def _patch_cli(mocker: MockerFixture, *arguments: str) -> MagicMock:
    """Patch everything around main() and return the job-run repository."""
    mocker.patch("sys.argv", ["download-eodhd-data", *arguments])
    mocker.patch.object(download_eodhd_data, "setup_logging")
    mocker.patch.object(download_eodhd_data, "Settings").from_toml.return_value.job_runs = JobRunsConfig(enabled=True)
    mocker.patch.object(download_eodhd_data, "EodhdService", return_value=AsyncMock())
    mocker.patch.object(download_eodhd_data, "RenamedTickerService")
    mocker.patch("turtlex.service.job_run_service.resolve_version", return_value="1.0.0+test")
    repository: MagicMock = mocker.patch.object(common, "JobRunRepository").return_value
    return repository


@pytest.mark.parametrize("fails", [False, True])
def test_history_summary_is_recorded_even_if_the_download_fails(mocker: MockerFixture, fails: bool) -> None:
    async def download(summary: HistoryDownload, **_kwargs: Any) -> None:
        summary.rescaled["AAA.US"] = 0.125
        if fails:
            raise RuntimeError("database gone")

    repository = _patch_cli(mocker, "--data", "history")
    service = mocker.patch.object(download_eodhd_data, "EodhdService", return_value=AsyncMock()).return_value
    service.download_historical_data = download

    assert download_eodhd_data.main() == int(fails)
    recorded = repository.finish_run.call_args.kwargs
    assert recorded["status"] == ("failed" if fails else "success")
    assert recorded["parameters"]["history"]["rescaled"] == {"AAA.US": 0.125}


@pytest.mark.parametrize(
    ("arguments", "searched"),
    [
        (["--data", "history"], True),
        (["--data", "history", "--ticker-limit", "10"], False),
        (["--data", "company"], False),
        (["--data", "history", "--status", "inactive"], False),
    ],
)
def test_renamed_tickers_are_searched_after_a_full_history_download(mocker: MockerFixture, arguments: list[str], searched: bool) -> None:
    _patch_cli(mocker, *arguments)
    renamed = mocker.patch.object(download_eodhd_data, "RenamedTickerService")

    assert download_eodhd_data.main() == 0
    assert renamed.return_value.update.called is searched
    assert renamed.return_value.update_delisted.called is ("inactive" in arguments)


def test_a_failed_renamed_ticker_search_is_recorded_but_does_not_fail_the_download(mocker: MockerFixture) -> None:
    repository = _patch_cli(mocker, "--data", "history")
    mocker.patch.object(download_eodhd_data, "RenamedTickerService").return_value.update.side_effect = RuntimeError("boom")

    assert download_eodhd_data.main() == 0
    recorded = repository.finish_run.call_args.kwargs
    assert recorded["status"] == "success"
    assert recorded["parameters"]["renamed"] == {"error": "boom"}


def test_delisted_history_starts_in_2008_by_default(mocker: MockerFixture) -> None:
    repository = _patch_cli(mocker, "--data", "history", "--status", "inactive")
    service = mocker.patch.object(download_eodhd_data, "EodhdService", return_value=AsyncMock()).return_value

    assert download_eodhd_data.main() == 0
    service.download_historical_data.assert_not_awaited()
    kwargs = service.download_delisted_history.await_args.kwargs
    assert (kwargs["start_date"], kwargs["end_date"]) == ("2008-01-01", date.today().isoformat())
    assert repository.finish_run.call_args.kwargs["status"] == "success"


@pytest.mark.parametrize("arguments", [["--data", "company"], ["--data", "history", "--start-date", "2015-01-01"]])
def test_unsuitable_options_are_refused_for_delisted_stocks(mocker: MockerFixture, arguments: list[str]) -> None:
    _patch_cli(mocker, *arguments, "--status", "inactive")
    with pytest.raises(SystemExit):
        download_eodhd_data.main()
