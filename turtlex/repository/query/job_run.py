import logging
from datetime import datetime

from sqlalchemy import Engine, select

from turtlex.model import JobRun
from turtlex.repository.tables import job_runs_table

logger = logging.getLogger(__name__)


class JobRunQueryRepository:
    """Sync Engine-based repository for job-run reads."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def get_finished_runs(self, name: str, since: datetime) -> list[JobRun]:
        """Return a job's successful and failed runs, oldest first.

        Args:
            name: Console-script name of the job, e.g. "download-eodhd-data"
            since: Earliest start time to include (inclusive), timezone-aware
        """
        t = job_runs_table
        stmt = (
            select(t.c.start_at, t.c.status, t.c.parameters)
            .where(t.c.name == name, t.c.status != "running", t.c.start_at >= since)
            .order_by(t.c.start_at)
        )
        with self._engine.connect() as conn:
            return [JobRun(row.start_at, row.status, row.parameters) for row in conn.execute(stmt).fetchall()]
