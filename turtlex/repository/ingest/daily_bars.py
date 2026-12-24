import logging
from datetime import date

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from turtlex.repository.tables import daily_bars_table
from turtlex.schema import DailyBar

logger = logging.getLogger(__name__)


class DailyBarsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def fetch_adjusted_closes(self, symbols: list[str], start_date: date, end_date: date) -> dict[tuple[str, date], float]:
        """Return the stored adjusted closes of the given symbols over a date range.

        Args:
            symbols: Ticker codes in "TICKER.US" format
            start_date: First bar date to include (inclusive)
            end_date: Last bar date to include (inclusive)

        Returns:
            (symbol, date) -> adjusted close; a missing bar or a null value is absent
        """
        t = daily_bars_table
        stmt = (
            select(t.c.symbol, t.c.date, t.c.adjusted_close)
            .where(t.c.symbol.in_(symbols))
            .where(t.c.date.between(start_date, end_date))
            .where(t.c.adjusted_close.is_not(None))
        )
        result = await self._session.execute(stmt)
        return {(row.symbol, row.date): row.adjusted_close for row in result.fetchall()}

    async def fetch_symbols_with_bars_before(self, symbols: list[str], before: date) -> set[str]:
        """Return which of the given symbols have any stored bar older than a date.

        Args:
            symbols: Ticker codes in "TICKER.US" format
            before: Exclusive upper bound on the bar date
        """
        t = daily_bars_table
        stmt = select(t.c.symbol).distinct().where(t.c.symbol.in_(symbols)).where(t.c.date < before)
        result = await self._session.execute(stmt)
        return {row.symbol for row in result.fetchall()}

    async def upsert_batch(self, records: list[DailyBar]) -> int:
        if not records:
            return 0

        values = [
            {
                "symbol": record.ticker,
                "date": record.date,
                "open": record.open,
                "high": record.high,
                "low": record.low,
                "close": record.close,
                "adjusted_close": record.adjusted_close,
                "volume": record.volume,
                "source": "eodhd",
            }
            for record in records
        ]
        stmt = pg_insert(daily_bars_table).values(values)
        on_conflict_stmt = stmt.on_conflict_do_update(
            index_elements=[daily_bars_table.c.symbol, daily_bars_table.c.date],
            set_={
                "open": stmt.excluded.open,
                "high": stmt.excluded.high,
                "low": stmt.excluded.low,
                "close": stmt.excluded.close,
                "adjusted_close": stmt.excluded.adjusted_close,
                "volume": stmt.excluded.volume,
                "source": stmt.excluded.source,
            },
        )
        await self._session.execute(on_conflict_stmt)
        await self._session.commit()
        return len(values)
