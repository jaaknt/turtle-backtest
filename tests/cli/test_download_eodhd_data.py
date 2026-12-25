"""Tests for what the download-eodhd-data CLI records about a history download."""

from typing import Any
from unittest.mock import AsyncMock

import pytest
from pytest_mock import MockerFixture

from turtlex.cli import common, download_eodhd_data
from turtlex.config.model import JobRunsConfig
from turtlex.model import HistoryDownload


@pytest.mark.parametrize("fails", [False, True])
def test_history_summary_is_recorded_even_if_the_download_fails(mocker: MockerFixture, fails: bool) -> None:
    async def download(summary: HistoryDownload, **_kwargs: Any) -> None:
        summary.rescaled["AAA.US"] = 0.125
        if fails:
            raise RuntimeError("database gone")

    mocker.patch("sys.argv", ["download-eodhd-data", "--data", "history"])
    mocker.patch.object(download_eodhd_data, "setup_logging")
    mocker.patch.object(download_eodhd_data, "Settings").from_toml.return_value.job_runs = JobRunsConfig(enabled=True)
    service = mocker.patch.object(download_eodhd_data, "EodhdService").return_value
    service.download_historical_data = download
    service.close = AsyncMock()
    mocker.patch("turtlex.service.job_run_service.resolve_version", return_value="1.0.0+test")
    repository = mocker.patch.object(common, "JobRunRepository").return_value

    assert download_eodhd_data.main() == int(fails)
    recorded = repository.finish_run.call_args.kwargs
    assert recorded["status"] == ("failed" if fails else "success")
    assert recorded["parameters"]["history"]["rescaled"] == {"AAA.US": 0.125}
