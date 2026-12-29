import logging
from dataclasses import asdict
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Engine, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert

from turtlex.model import LightyearTransaction
from turtlex.repository.tables import lightyear_transaction_table

logger = logging.getLogger(__name__)

# How far before a buy its triggering signal may sit, in calendar days
SIGNAL_LOOKBACK_DAYS = 30

# Marks a reference generated for a trade read over MCP, which carries no Lightyear reference
MCP_REFERENCE_PREFIX = "MCP-"

# What identifies a trade without its reference: time to the second, ticker code, side, quantity
type TransactionKey = tuple[datetime, str, str, Decimal]

# Which signals a buy may have been made off, shared by linking stored buys and previewing new ones
_SIGNAL_WINDOW = """s.symbol = {symbol}
                  AND s.signal_date <  {bought_on}
                  AND s.signal_date >= {bought_on} - :lookback_days"""

# Join form rather than a correlated subquery in SET: only matched rows are updated, so the
# modified_at trigger never fires on a buy that still has no signal.
_LINK_SIGNALS_SQL = text(f"""
    UPDATE turtle.lightyear_transaction lt
    SET    signal_id = m.signal_id
    FROM  (SELECT DISTINCT ON (t.reference) t.reference, s.id AS signal_id
           FROM   turtle.lightyear_transaction t
           JOIN   turtle.signal s
                  ON  {_SIGNAL_WINDOW.format(symbol="t.ticker_code", bought_on="t.transacted_at::date")}
           WHERE  t.transaction_type = 'buy' AND t.signal_id IS NULL
           ORDER  BY t.reference, s.signal_date DESC, s.ranking DESC, s.id) m
    WHERE  lt.reference = m.reference
    RETURNING lt.reference
""")

_SIGNAL_DATE_SQL = text(f"""
    SELECT MAX(s.signal_date)
    FROM   turtle.signal s
    WHERE  {_SIGNAL_WINDOW.format(symbol=":symbol", bought_on=":bought_on")}
""")


def transaction_key(transaction: LightyearTransaction) -> TransactionKey:
    """Return what identifies a trade when its reference cannot.

    Args:
        transaction: The trade to identify
    """
    return (transaction.transacted_at, transaction.ticker_code, transaction.transaction_type, transaction.quantity)


class LightyearRepository:
    """Sync Engine-based repository for Lightyear transaction writes."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def insert_transactions(self, transactions: list[LightyearTransaction]) -> int:
        """Insert transactions, skipping any whose reference is already stored.

        Conflicts do nothing, so a reference already stored from an earlier file keeps
        its original source_file — first seen wins. This is intended: overlapping
        statements repeat the same transaction by design.

        Args:
            transactions: Buy/Sell rows to store

        Returns:
            int: Number of rows actually inserted
        """
        if not transactions:
            return 0

        # LightyearTransaction's field names are the insert columns one for one, and it
        # carries no DB-owned created_at/modified_at, so asdict is the whole payload.
        values = [asdict(t) for t in transactions]
        stmt = pg_insert(lightyear_transaction_table).values(values)
        # RETURNING, not rowcount: rowcount is unreliable here (psycopg reports -1), while
        # ON CONFLICT DO NOTHING returns a row only for the inserts it actually accepted.
        on_conflict_stmt = stmt.on_conflict_do_nothing(index_elements=[lightyear_transaction_table.c.reference]).returning(
            lightyear_transaction_table.c.reference
        )
        with self._engine.begin() as conn:
            inserted = len(conn.execute(on_conflict_stmt).fetchall())
        logger.debug("Inserted %d of %d Lightyear transactions", inserted, len(transactions))
        return inserted

    def get_stored_references(self) -> dict[TransactionKey, list[str]]:
        """Return the references of the stored transactions by what identifies the trade.

        A key has several references when equal orders filled in the same second.

        Returns:
            dict[TransactionKey, list[str]]: Trade key, as built by transaction_key, to references
        """
        t = lightyear_transaction_table.c
        stmt = select(t.transacted_at, t.ticker_code, t.transaction_type, t.quantity, t.reference)
        references: dict[TransactionKey, list[str]] = {}
        with self._engine.connect() as conn:
            for r in conn.execute(stmt).fetchall():
                references.setdefault((r.transacted_at, r.ticker_code, r.transaction_type, r.quantity), []).append(r.reference)
        return references

    def get_signal_date(self, ticker_code: str, bought_at: datetime) -> date | None:
        """Return the date of the newest signal a buy may have been made off, by link_signals' rule.

        Args:
            ticker_code: Ticker symbol in "TICKER.US" format
            bought_at: Execution time of the buy

        Returns:
            date | None: The signal date, None if no signal fired in the lookback
        """
        params = {"symbol": ticker_code, "bought_on": bought_at.date(), "lookback_days": SIGNAL_LOOKBACK_DAYS}
        with self._engine.connect() as conn:
            signal_date: date | None = conn.execute(_SIGNAL_DATE_SQL, params).scalar()
        return signal_date

    def link_signals(self) -> int:
        """Point every unlinked buy at the signal it was most plausibly bought off.

        Covers all stored buys with a NULL signal_id, not just this run's inserts, so a buy
        imported before its signal was persisted is linked by a later import. A candidate signal
        has the buy's symbol and a signal_date within SIGNAL_LOOKBACK_DAYS calendar days strictly
        before the buy — a signal fires on a closed bar, so a same-day one cannot be the trigger.
        The newest wins, then the highest ranking. No ranking threshold applies. Sells are never
        linked.

        Returns:
            int: Number of buys linked by this call
        """
        with self._engine.begin() as conn:
            linked = len(conn.execute(_LINK_SIGNALS_SQL, {"lookback_days": SIGNAL_LOOKBACK_DAYS}).fetchall())
        logger.debug("Linked %d Lightyear buys to a signal", linked)
        return linked
