"""Tests for JobRunQueryRepository."""

from datetime import UTC, datetime
from unittest.mock import MagicMock

from turtlex.repository.query.job_run import JobRunQueryRepository


def test_returns_parameters_of_successful_runs_only() -> None:
    engine = MagicMock()
    execute = engine.connect.return_value.__enter__.return_value.execute
    execute.return_value.fetchall.return_value = [MagicMock(parameters={"cli": {"data": "history"}})]

    result = JobRunQueryRepository(engine).get_successful_run_parameters("download-eodhd-data", datetime(2026, 11, 14, tzinfo=UTC))

    assert result == [{"cli": {"data": "history"}}]
    sql = str(execute.call_args.args[0].compile(compile_kwargs={"literal_binds": True}))
    assert "status = 'success'" in sql
    assert "name = 'download-eodhd-data'" in sql
