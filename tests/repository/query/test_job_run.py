"""Tests for JobRunQueryRepository."""

from datetime import UTC, datetime
from unittest.mock import MagicMock

from turtlex.model import JobRun
from turtlex.repository.query.job_run import JobRunQueryRepository


def test_returns_finished_runs_of_the_job() -> None:
    engine = MagicMock()
    execute = engine.connect.return_value.__enter__.return_value.execute
    start = datetime(2026, 11, 14, 3, tzinfo=UTC)
    execute.return_value.fetchall.return_value = [MagicMock(start_at=start, status="failed", parameters={"cli": {}})]

    assert JobRunQueryRepository(engine).get_finished_runs("check-data", start) == [JobRun(start, "failed", {"cli": {}})]
    sql = str(execute.call_args.args[0].compile(compile_kwargs={"literal_binds": True}))
    assert "status != 'running'" in sql
    assert "name = 'check-data'" in sql
