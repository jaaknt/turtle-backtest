import logging

from sqlalchemy import Engine, text

logger = logging.getLogger(__name__)

# Raw SQL rather than Core: DISTINCT ON, a LAG window and FILTER aggregates read far more
# plainly here than their SQLAlchemy spellings.
_OPEN_POSITIONS_SQL = text("""
    WITH holding AS (
        SELECT ticker_code,
               SUM(CASE WHEN transaction_type = 'buy' THEN quantity ELSE -quantity END) AS shares,
               MIN(transacted_at) FILTER (WHERE transaction_type = 'buy')               AS entry_date,
               SUM(price * quantity) FILTER (WHERE transaction_type = 'buy')
                 / SUM(quantity) FILTER (WHERE transaction_type = 'buy')                AS avg_price
        FROM   turtle.lightyear_transaction
        GROUP  BY ticker_code
        HAVING SUM(CASE WHEN transaction_type = 'buy' THEN quantity ELSE -quantity END) > 0
    ),
    latest AS (
        SELECT DISTINCT ON (symbol) symbol, close::float8 AS curr_price, date::date AS last_date,
               adjusted_close::float8
                 / NULLIF(LAG(adjusted_close::float8) OVER (PARTITION BY symbol ORDER BY date), 0) AS day_ratio
        FROM   turtle.daily_bars
        WHERE  symbol IN (SELECT ticker_code FROM holding) AND close > 0 AND volume > 0
        ORDER  BY symbol, date DESC
    )
    SELECT h.ticker_code, h.entry_date::date, h.avg_price::float8, h.shares::float8, l.curr_price, l.last_date,
           l.day_ratio
    FROM   holding h
    LEFT   JOIN latest l ON l.symbol = h.ticker_code
    ORDER  BY h.ticker_code
""")


class LightyearQueryRepository:
    """Sync Engine-based repository for Lightyear portfolio reads."""

    def __init__(self, engine: Engine) -> None:
        """Create the repository.

        Args:
            engine: Sync engine for the trading database
        """
        self._engine = engine

    def get_open_positions(self) -> list[dict]:
        """Open Lightyear positions, marked to each symbol's latest raw close.

        Buys and sells are netted per ticker and only open positions (Shares > 0) are kept.
        Avg Price is the quantity-weighted mean over *buys* only, so a partial sell leaves the
        cost basis unmoved, and it is the per-share `price` — the statement's fee and tax sit in
        their own columns and are deliberately not folded in, so PL reads slightly better than
        the realised result.

        Curr Price is the raw close, not the adjusted one: the statement records the actual
        fill price, so only the unadjusted series is comparable with it. Day Ratio, for Day
        change %, is the latest adjusted close over the previous bar's (same close > 0 and
        volume > 0 filter): adjusted, so a split or dividend on the latest bar is not read as a move.

        Returns:
            list[dict]: One row per open position, ordered by ticker code, with keys symbol,
                entry_date, avg_price, shares, curr_price, last_date and day_ratio. `curr_price`
                and `last_date` are None when the symbol has no usable bar in turtle.daily_bars;
                `day_ratio` is None when it has fewer than two.
        """
        with self._engine.connect() as conn:
            rows = conn.execute(_OPEN_POSITIONS_SQL).fetchall()
        return [
            {
                "symbol": r[0],
                "entry_date": r[1],
                "avg_price": float(r[2]),
                "shares": float(r[3]),
                "curr_price": r[4],
                "last_date": r[5],
                "day_ratio": r[6],
            }
            for r in rows
        ]
