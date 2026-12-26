import logging
from datetime import date
from typing import Any

import polars as pl
from sqlalchemy import Engine, Select, and_, select, text

from turtlex.common.enums import TimeFrameUnit
from turtlex.repository.tables import (
    COMMON_STOCK_TYPE,
    EXCLUDED_SECTORS,
    RENAMED_TICKERS,
    company_table,
    daily_bars_table,
    ticker_table,
)

logger = logging.getLogger(__name__)

# Server-side cursor batch for get_qualified_universe_bars_pl; see the note there.
LOAD_BATCH_ROWS = 200_000

# Schema of the frame get_qualified_universe_bars_pl returns, in select order. Only used for the
# no-rows case: a bare pl.DataFrame() has no columns at all, so a caller that renames or filters
# a column dies with ColumnNotFoundError instead of seeing an empty result. Studies walk fixed
# windows and can legitimately land on one the data does not cover, so empty is a normal answer
# and must carry the same shape as a full one.
UNIVERSE_BARS_SCHEMA: dict[str, pl.DataType] = {
    "symbol": pl.String(),
    "date": pl.Date(),
    "open": pl.Float64(),
    "high": pl.Float64(),
    "low": pl.Float64(),
    "close": pl.Float64(),
    "adjusted_close": pl.Float64(),
    "volume": pl.Int64(),
}


class DailyBarsQueryRepository:
    """Dedicated repository for bulk analytical reads from daily_bars.

    Bypasses ORM hydration — returns DataFrames directly.
    Accepts Engine (not Session) because it manages its own connections
    for read-only analytical queries.
    """

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def _build_stmt(self, ticker: str, start_date: date, end_date: date) -> Select[*tuple[Any, ...]]:
        t = daily_bars_table
        return (
            select(t.c.date, t.c.open, t.c.high, t.c.low, t.c.close, t.c.adjusted_close, t.c.volume)
            .where(t.c.symbol == ticker)
            .where(t.c.date >= start_date)
            .where(t.c.date <= end_date)
            .order_by(t.c.date)
        )

    def get_bars_pl(
        self,
        ticker: str,
        start_date: date,
        end_date: date,
        time_frame_unit: TimeFrameUnit = TimeFrameUnit.DAY,
    ) -> pl.DataFrame:
        """Return OHLCV bars as a Polars DataFrame.

        Columns: date, open, high, low, close, adjusted_close, volume.
        Supports DAY and WEEK resampling via time_frame_unit.
        Returns empty DataFrame if no data found.
        """
        stmt = self._build_stmt(ticker, start_date, end_date)
        with self._engine.connect() as conn:
            df = pl.read_database(query=stmt, connection=conn)
        if df.is_empty() or time_frame_unit == TimeFrameUnit.DAY:
            return df
        if time_frame_unit != TimeFrameUnit.WEEK:
            raise ValueError(f"Unsupported time_frame_unit: {time_frame_unit!r}")
        return (
            df.sort("date")
            .group_by_dynamic("date", every="1w")
            .agg(
                pl.col("open").first(),
                pl.col("high").max(),
                pl.col("low").min(),
                pl.col("close").last(),
                pl.col("adjusted_close").last(),
                pl.col("volume").sum(),
            )
            .sort("date")
        )

    def get_qualified_universe_bars_pl(
        self,
        start_date: date,
        end_date: date,
        min_market_cap: int = 1_500_000_000,
        max_market_cap: int | None = None,
        excluded_sectors: list[str] | None = None,
        symbols: list[str] | None = None,
        include_renamed: bool = False,
    ) -> pl.DataFrame:
        """Return daily bars for every fundamentals-qualified US common stock in one query.

        The per-ticker `get_bars_pl` serves the runner, which walks the universe one ticker at
        a time. This bulk read serves the whole-universe research studies in
        `turtlex/research/`, where a parameter sweep re-filters an in-memory frame instead of
        re-querying. Bars are returned as stored — non-positive or zero-volume rows are the
        caller's concern, so this matches what the per-ticker read returns.

        The result is streamed through a server-side cursor and concatenated batch by batch
        rather than buffered whole. The widest study universe is ~7M rows, and a plain
        buffered read materialises every one of them as a Python row tuple before the
        DataFrame exists — several GB of interpreter objects that live alongside the frame
        being built. On WSL, where every user process shares one unbounded cgroup, that has
        OOM-killed the whole distro. `iter_batches` bounds the tuple spike to LOAD_BATCH_ROWS.

        Args:
            start_date: First bar date to include (inclusive)
            end_date: Last bar date to include (inclusive)
            min_market_cap: Minimum company market capitalisation (inclusive)
            max_market_cap: Optional exclusive upper bound, so a caller that cannot hold the
                whole universe at once can read it in market-cap slabs. Market cap is a
                per-symbol attribute and the studies' per-symbol logic never crosses symbols,
                so slabbed reads reproduce a single wide read exactly.
            excluded_sectors: Sectors to exclude; defaults to `EXCLUDED_SECTORS` (repository/tables.py).
                An empty list lifts the exclusion. A company with no sector is always left out
            symbols: Optional ticker codes to restrict the read to, still subject to every filter
                above — for a caller that needs a few named symbols on the universe's terms
            include_renamed: Also return the old tickers of renamed companies, whose bars repeat
                those of the new ticker

        Returns:
            Columns: symbol, date, open, high, low, close, adjusted_close, volume — ordered by
            symbol then date. A frame with those columns and no rows if nothing qualifies, so a
            caller can filter or rename it without special-casing the empty result.
        """
        if excluded_sectors is None:
            excluded_sectors = list(EXCLUDED_SECTORS)

        b, t, c = daily_bars_table, ticker_table, company_table
        stmt = (
            select(b.c.symbol, b.c.date, b.c.open, b.c.high, b.c.low, b.c.close, b.c.adjusted_close, b.c.volume)
            .select_from(b.join(t, t.c.code == b.c.symbol).join(c, c.c.ticker_code == t.c.code))
            .where(
                and_(
                    t.c.country == "USA",
                    t.c.type == COMMON_STOCK_TYPE,
                    c.c.market_cap >= min_market_cap,
                    *([c.c.market_cap < max_market_cap] if max_market_cap is not None else []),
                    # Explicit, not left to `NOT IN`: that drops a NULL sector only while the
                    # list is non-empty, and renders always-true for an empty one.
                    c.c.sector.is_not(None),
                    c.c.sector.not_in(excluded_sectors),
                    *([] if include_renamed else [t.c.code.not_in(RENAMED_TICKERS)]),
                    *([b.c.symbol.in_(symbols)] if symbols is not None else []),
                    b.c.date >= start_date,
                    b.c.date <= end_date,
                )
            )
            .order_by(b.c.symbol, b.c.date)
        )
        return self._stream(stmt)

    def get_symbols_bars_pl(self, symbols: list[str], start_date: date, end_date: date) -> pl.DataFrame:
        """Return the daily bars of the given symbols, whatever their market cap, sector or status.

        For a study that chooses its stocks itself, such as one that reads delisted stocks, which
        have no company row. Streamed like `get_qualified_universe_bars_pl`.

        Args:
            symbols: Ticker codes to read
            start_date: First bar date to include (inclusive)
            end_date: Last bar date to include (inclusive)

        Returns:
            The columns of `get_qualified_universe_bars_pl`, ordered by symbol then date, also
            without rows.
        """
        b = daily_bars_table
        return self._stream(
            select(b.c.symbol, b.c.date, b.c.open, b.c.high, b.c.low, b.c.close, b.c.adjusted_close, b.c.volume)
            .where(and_(b.c.symbol.in_(symbols), b.c.date >= start_date, b.c.date <= end_date))
            .order_by(b.c.symbol, b.c.date)
        )

    def _stream(self, stmt: Select[*tuple[Any, ...]]) -> pl.DataFrame:
        """Read a multi-symbol bar query batch by batch; see `get_qualified_universe_bars_pl`."""
        with self._engine.connect().execution_options(stream_results=True, max_row_buffer=LOAD_BATCH_ROWS) as conn:
            batches = list(pl.read_database(query=stmt, connection=conn, iter_batches=True, batch_size=LOAD_BATCH_ROWS))
        if not batches:
            return pl.DataFrame(schema=UNIVERSE_BARS_SCHEMA)
        return pl.concat(batches, rechunk=True)

    def get_delisted_matches_pl(self, weeks: int) -> pl.DataFrame:
        """Return which tickers share weekly closes with each delisted common stock.

        Compares the raw closes of each delisted stock's newest Wednesdays with those of every other
        common stock on the same dates. The database does the comparison, because the bars of all
        stocks don't fit into the memory of a small machine.

        Args:
            weeks: Number of a delisted stock's newest weekly closes to compare

        Returns:
            Columns: symbol, weeks (closes compared), last (its newest), other, other_listed,
            other_last (the newest weekly close of a delisted `other`, else null) and same (number
            of equal closes).
        """
        stmt = text("""
            with weekly as (
                select b.symbol, b.date, b.close, row_number() over (partition by b.symbol order by b.date desc) as age
                  from turtle.daily_bars b
                       inner join turtle.ticker t on t.code = b.symbol
                 where t.status = 'inactive' and t.type = 'Common Stock'
                   and extract(isodow from b.date) = 3 and b.volume > 0
            ), recent as materialized (
                select symbol, date, close from weekly where age <= :weeks
            ), stocks as materialized (
                select symbol, count(*) as weeks, max(date) as last from recent group by symbol
            ), pairs as (
                select r.symbol, b.symbol as other, count(*) as same
                  from recent r
                       inner join turtle.daily_bars b on b.date = r.date and b.close = r.close and b.symbol <> r.symbol
                 where b.volume > 0
                 group by r.symbol, b.symbol
            )
            select p.symbol, s.weeks, s.last, p.other, t.status = 'active' as other_listed, o.last as other_last, p.same
              from pairs p
                   inner join stocks s on s.symbol = p.symbol
                   inner join turtle.ticker t on t.code = p.other and t.type = 'Common Stock'
                   left join stocks o on o.symbol = p.other
             where p.same * 10 >= s.weeks
             order by p.symbol, p.other
        """)
        schema = {
            "symbol": pl.String(),
            "weeks": pl.Int64(),
            "last": pl.Date(),
            "other": pl.String(),
            "other_listed": pl.Boolean(),
            "other_last": pl.Date(),
            "same": pl.Int64(),
        }
        with self._engine.connect() as conn:
            return pl.DataFrame([tuple(row) for row in conn.execute(stmt, {"weeks": weeks})], schema=schema, orient="row")
