"""Tests for the check-data CLI's exit code."""

import pytest
from pytest_mock import MockerFixture

from turtlex.cli.check_data import main
from turtlex.config.model import JobRunsConfig
from turtlex.model import DataCheckResult


@pytest.mark.parametrize(
    ("result", "exit_code"),
    [(DataCheckResult([], []), 0), (DataCheckResult([], ["a large move"]), 0), (DataCheckResult(["no backup"], []), 1)],
)
def test_only_a_problem_fails_the_run(mocker: MockerFixture, result: DataCheckResult, exit_code: int) -> None:
    mocker.patch("sys.argv", ["check-data", "--backup-remote", "box:daily"])
    mocker.patch("turtlex.cli.check_data.Settings").from_toml.return_value.job_runs = JobRunsConfig(enabled=False)
    mocker.patch("turtlex.cli.check_data.setup_logging")
    run = mocker.patch("turtlex.cli.check_data.DataCheckService").return_value.run
    run.return_value = result

    assert main() == exit_code
    assert run.call_args.args[1] == "box:daily"
