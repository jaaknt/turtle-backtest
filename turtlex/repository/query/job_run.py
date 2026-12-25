import logging
from datetime import datetime
from typing import Any

from sqlalchemy import Engine, select

from turtlex.repository.tables import job_runs_table

logger = logging.getLogger(__name__)


class JobRunQueryRepository:
    """Sync Engine-based repository for job-run reads."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def get_successful_run_parameters(self, name: str, since: datetime) -> list[dict[str, Any]]:
        """Return the recorded parameters of a job's successful runs, oldest first.

        Args:
            name: Console-script name of the job, e.g. "download-eodhd-data"
            since: Earliest start time to include (inclusive), timezone-aware

        Returns:
            One parameter mapping per run, keyed by section ("cli", ...)
        """
        t = job_runs_table
        stmt = select(t.c.parameters).where(t.c.name == name, t.c.status == "success", t.c.start_at >= since).order_by(t.c.start_at)
        with self._engine.connect() as conn:
            return [row.parameters for row in conn.execute(stmt).fetchall()]
