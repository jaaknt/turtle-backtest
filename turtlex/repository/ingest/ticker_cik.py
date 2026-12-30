"""Reads and writes of the SEC company number (CIK) in turtle.ticker."""

import logging
from collections.abc import Mapping
from datetime import date

from sqlalchemy import Engine, Text, column, func, select, update, values

from turtlex.repository.ingest.ticker import common_stocks, is_share
from turtlex.repository.tables import TickerStatus, daily_bars_table, ticker_table

logger = logging.getLogger(__name__)


class TickerCikRepository:
    """Sync Engine-based repository for turtle.ticker.cik."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def set_ciks(self, ciks: Mapping[str, str], status: TickerStatus) -> int:
        """Store the company numbers of tickers; those of all other tickers stay as they are.

        Args:
            ciks: Company number by ticker code in "TICKER.US" format; unknown codes are left out
            status: Only tickers with this status are changed. A delisted ticker's code can belong to
                another company in a list of current tickers.

        Returns:
            Number of tickers whose company number changed
        """
        if not ciks:
            return 0
        t = ticker_table
        given = values(column("code", Text), column("cik", Text), name="given").data(list(ciks.items()))
        stmt = (
            update(t)
            .values(cik=given.c.cik)
            .where(t.c.code == given.c.code, t.c.status == status, t.c.cik.is_distinct_from(given.c.cik))
            .returning(t.c.code)
        )
        with self._engine.begin() as conn:
            changed = len(conn.execute(stmt).fetchall())
        logger.info(f"Stored the SEC company number of {changed} {status} tickers")
        return changed

    def fetch_delisted_without_cik(self) -> list[tuple[str, str, date]]:
        """Fetch the delisted US shares with bars but no company number.

        Returns:
            Code in "TICKER.US" format, name, and date of the last bar of each
        """
        t, b = ticker_table, daily_bars_table
        last_bar = select(func.max(b.c.date)).where(b.c.symbol == t.c.code).scalar_subquery()
        stmt = (
            select(t.c.code, t.c.exchange_code, t.c.name, last_bar.label("last_bar"))
            .where(common_stocks("USA", "inactive"), t.c.cik.is_(None))
            .order_by(t.c.code)
        )
        with self._engine.connect() as conn:
            rows = conn.execute(stmt).fetchall()
        return [(r.code, r.name, r.last_bar) for r in rows if r.last_bar is not None and is_share(r.exchange_code, r.name)]
