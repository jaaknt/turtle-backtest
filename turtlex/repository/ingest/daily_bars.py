import logging
from datetime import date
from typing import NamedTuple

from sqlalchemy import BigInteger, cast, delete, func, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from turtlex.repository.tables import daily_bars_table
from turtlex.schema import DailyBar

logger = logging.getLogger(__name__)


# Rows per INSERT when a whole history is replaced; PostgreSQL allows 65535 parameters a statement
REPLACE_BATCH_SIZE = 1000


class StoredBar(NamedTuple):
    """The stored values of one bar that a fresh download is compared with."""

    close: float
    adjusted_close: float
    volume: int


class DailyBarsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def fetch_stored_bars(self, symbols: list[str], start_date: date, end_date: date) -> dict[str, dict[date, StoredBar]]:
        """Return the stored bars of the given symbols over a date range.

        Args:
            symbols: Ticker codes in "TICKER.US" format
            start_date: First bar date to include (inclusive)
            end_date: Last bar date to include (inclusive)

        Returns:
            symbol -> date -> bar; a symbol without a complete bar in the range is absent
        """
        t = daily_bars_table
        stmt = (
            select(t.c.symbol, t.c.date, t.c.close, t.c.adjusted_close, t.c.volume)
            .where(t.c.symbol.in_(symbols))
            .where(t.c.date.between(start_date, end_date))
            .where(t.c.close.is_not(None), t.c.adjusted_close.is_not(None), t.c.volume.is_not(None))
        )
        result = await self._session.execute(stmt)
        bars: dict[str, dict[date, StoredBar]] = {}
        for row in result.fetchall():
            bars.setdefault(row.symbol, {})[row.date] = StoredBar(row.close, row.adjusted_close, row.volume)
        return bars

    async def fetch_last_dates(self, symbols: list[str], before: date) -> dict[str, date]:
        """Return the date of each symbol's newest stored bar older than a date.

        Args:
            symbols: Ticker codes in "TICKER.US" format
            before: Exclusive upper bound on the bar date

        Returns:
            symbol -> date; a symbol without an older bar is absent
        """
        t = daily_bars_table
        stmt = (
            select(t.c.symbol, func.max(t.c.date).label("last_date")).where(t.c.symbol.in_(symbols), t.c.date < before).group_by(t.c.symbol)
        )
        result = await self._session.execute(stmt)
        return {row.symbol: row.last_date for row in result.fetchall()}

    async def rescale_history(
        self, symbol: str, last_date: date, adjusted_factor: float, close_factor: float, volume_factor: float
    ) -> None:
        """Move a symbol's stored history onto the scale EODHD uses after a split or dividend.

        One UPDATE in its own transaction, so an interrupted run can't apply the factor twice:
        the bars it was measured on are rescaled along with the rest.

        Args:
            symbol: Ticker code in "TICKER.US" format
            last_date: Newest bar still on the old scale (inclusive)
            adjusted_factor: Multiplier for adjusted_close
            close_factor: Multiplier for open, high, low and close; 1.0 for a split
            volume_factor: Multiplier for volume; 1.0 for a dividend
        """
        t = daily_bars_table
        stmt = (
            update(t)
            .where(t.c.symbol == symbol, t.c.date <= last_date)
            .values(
                open=t.c.open * close_factor,
                high=t.c.high * close_factor,
                low=t.c.low * close_factor,
                close=t.c.close * close_factor,
                adjusted_close=t.c.adjusted_close * adjusted_factor,
                volume=cast(func.round(t.c.volume * volume_factor), BigInteger),
            )
        )
        await self._session.execute(stmt)
        await self._session.commit()

    async def replace_history(self, symbol: str, before: date, records: list[DailyBar]) -> int:
        """Replace every bar of a symbol older than a date, in one transaction.

        Args:
            symbol: Ticker code in "TICKER.US" format
            before: Exclusive upper bound on the replaced dates
            records: The bars to store instead, all of this symbol and older than `before`

        Returns:
            Number of bars stored
        """
        if not records or any(r.ticker != symbol or r.date >= before for r in records):
            raise ValueError(f"replacement bars for {symbol} must be non-empty, of that symbol and older than {before}")
        t = daily_bars_table
        await self._session.execute(delete(t).where(t.c.symbol == symbol, t.c.date < before))
        for i in range(0, len(records), REPLACE_BATCH_SIZE):
            await self._session.execute(pg_insert(t).values(self._to_rows(records[i : i + REPLACE_BATCH_SIZE])))
        await self._session.commit()
        return len(records)

    @staticmethod
    def _to_rows(records: list[DailyBar]) -> list[dict[str, object]]:
        return [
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

    async def upsert_batch(self, records: list[DailyBar]) -> int:
        if not records:
            return 0

        values = self._to_rows(records)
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
