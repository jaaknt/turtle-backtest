import logging
import re
from collections.abc import Sequence

from sqlalchemy import ColumnElement, and_, case, exists, or_, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.engine import Row
from sqlalchemy.ext.asyncio import AsyncSession

from turtlex.repository.tables import COMMON_STOCK_TYPE, US_EXCHANGES, TickerStatus, daily_bars_table, ticker_table
from turtlex.schema import Ticker

logger = logging.getLogger(__name__)

# EODHD's delisted "Common Stock" includes warrants, units, rights, when-issued lines, preferred
# shares and exchange test symbols. Nasdaq marks them with a fifth letter (W, U, R), the NYSE with a
# suffix (-WS, -UN). A single letter such as -A or -B is a share class.
_NOT_A_SHARE_CODE = re.compile(
    r"""(?: [A-Z]{4}[WUR]
          | [A-Z]TEST (?:-.*)?
          | Z[A-Z]ZZ[A-Z]*  # Nasdaq's test symbols, such as ZAZZT
          | .*-(?:WS|WT[A-Z]?|WD|WI|W|UN|U|RW|RI|RT|R|CL|V|P[A-Z]?) (?:-[A-Z]+)?
        ) (?:_old\d*)?""",
    re.VERBOSE,
)
_NOT_A_SHARE_NAME = re.compile(r"\b(?:warrants?|wt|test stock|listed test)\b", re.IGNORECASE)


def common_stocks(country: str, status: TickerStatus) -> ColumnElement[bool]:
    """Condition for a country's common stocks on the major US exchanges.

    Args:
        country: Country of listing, such as "USA"
        status: "active" for listed stocks, "inactive" for delisted ones
    """
    t = ticker_table
    return and_(t.c.country == country, t.c.exchange.in_(US_EXCHANGES), t.c.type == COMMON_STOCK_TYPE, t.c.status == status)


def is_share(exchange_code: str, name: str) -> bool:
    """Tell a delisted company's shares from the other securities EODHD calls common stock.

    Args:
        exchange_code: Ticker without the ".US" suffix; "_old" marks a code used again since
        name: Name of the security
    """
    return not _NOT_A_SHARE_CODE.fullmatch(exchange_code) and not _NOT_A_SHARE_NAME.search(name)


class TickerRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def upsert(self, tickers: list[Ticker], batch_size: int = 1000, status: TickerStatus = "active") -> int:
        """Store tickers, overwriting those already there.

        Args:
            tickers: Tickers from one EODHD list
            batch_size: Rows per INSERT
            status: "inactive" for the delisted list

        Returns:
            Number of tickers stored
        """
        total = 0
        for i in range(0, len(tickers), batch_size):
            batch = tickers[i : i + batch_size]
            values = [
                {
                    "code": t.code + ".US",
                    "exchange_code": t.code,
                    "name": t.name,
                    "country": t.country,
                    "exchange": t.exchange,
                    "currency": t.currency,
                    "type": t.type,
                    "isin": t.isin,
                    "source": "eodhd",
                    "status": status,
                }
                for t in batch
            ]
            stmt = pg_insert(ticker_table).values(values)
            # The code may now belong to another company; download-sec-reports fills in its number again
            taken_over = and_(
                stmt.excluded.status == "active",
                or_(ticker_table.c.status != "active", ticker_table.c.name != stmt.excluded.name),
            )
            on_conflict_stmt = stmt.on_conflict_do_update(
                index_elements=[ticker_table.c.code],
                set_={
                    "exchange_code": stmt.excluded.exchange_code,
                    "name": stmt.excluded.name,
                    "country": stmt.excluded.country,
                    "exchange": stmt.excluded.exchange,
                    "currency": stmt.excluded.currency,
                    "type": stmt.excluded.type,
                    "isin": stmt.excluded.isin,
                    "cik": case((taken_over, None), else_=ticker_table.c.cik),
                    "source": stmt.excluded.source,
                    "status": stmt.excluded.status,
                },
            )
            await self._session.execute(on_conflict_stmt)
            total += len(batch)
            logger.info(f"Processed batch {i // batch_size + 1}: {total}/{len(tickers)} tickers")

        await self._session.commit()
        return total

    async def fetch_tickers(self, country: str, limit: int | None = None) -> Sequence[Row]:
        """Fetch all listed common stocks on major US exchanges for a given country.

        Used for bulk data downloads (e.g. company fundamentals) where exchange
        and type filters matter but active-group membership does not.
        Returns rows with code in "TICKER.US" format.
        """
        stmt = select(ticker_table.c.code).where(common_stocks(country, "active")).order_by(ticker_table.c.code)
        result = await self._session.execute(stmt)
        rows = result.fetchall()
        if limit is not None:
            rows = rows[:limit]
        return rows

    async def fetch_us_downloadable_tickers(self) -> Sequence[Row]:
        """Fetch the full universe of listed tickers for historical OHLCV downloads.

        Common Stock tickers with a company sector, plus a fixed set of index
        and sector ETFs. Returns rows with code in "TICKER.US" format.
        """
        stmt = text("""
            select t.code
              from turtle.ticker t
                   inner join turtle.company c
                           on c.ticker_code = t.code
             where t.type = 'Common Stock'
               and c.sector is not null
               and t.status = 'active'
            union
            select t.code
              from turtle.ticker t
             where t.code in ('SPY.US', 'QQQ.US', 'XLB.US', 'XLC.US', 'XLE.US', 'XLF.US',
                              'XLI.US', 'XLK.US', 'XLP.US', 'XLRE.US', 'XLU.US', 'XLV.US',
                              'XLY.US', 'XBI.US', 'XAR.US')
             order by code
        """)
        result = await self._session.execute(stmt)
        return result.fetchall()

    async def fetch_delisted_without_bars(self) -> list[str]:
        """Fetch the delisted US shares that have no stored bars yet, in "TICKER.US" format.

        A delisted ticker's history no longer changes, so it is downloaded once. One that was
        delisted while in the database keeps its bars: EODHD may since serve another security's
        prices under the code.
        """
        t, b = ticker_table, daily_bars_table
        stmt = (
            select(t.c.code, t.c.exchange_code, t.c.name)
            .where(common_stocks("USA", "inactive"), ~exists().where(b.c.symbol == t.c.code))
            .order_by(t.c.code)
        )
        result = await self._session.execute(stmt)
        return [row.code for row in result.fetchall() if is_share(row.exchange_code, row.name)]
