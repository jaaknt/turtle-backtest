import logging

from sqlalchemy import Engine, delete
from sqlalchemy.dialects.postgresql import insert as pg_insert

from turtlex.repository.tables import ticker_group_table

logger = logging.getLogger(__name__)


class TickerGroupRepository:
    """Sync Engine-based repository for ticker group writes."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def update_members(self, group_code: str, add: set[str], remove: set[str]) -> None:
        """Add and remove members of a group in one transaction; other members stay.

        Args:
            group_code: Group identifier in turtle.ticker_group (e.g. "renamed")
            add: Ticker codes to add; one that is already a member is left as it is
            remove: Ticker codes to remove
        """
        tg = ticker_group_table
        with self._engine.begin() as conn:
            if add:
                values = [{"code": group_code, "ticker_code": ticker} for ticker in sorted(add)]
                conn.execute(pg_insert(tg).values(values).on_conflict_do_nothing())
            if remove:
                conn.execute(delete(tg).where(tg.c.code == group_code, tg.c.ticker_code.in_(sorted(remove))))
        logger.debug("Ticker group %s: %d added, %d removed", group_code, len(add), len(remove))
