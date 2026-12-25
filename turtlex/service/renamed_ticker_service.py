"""Finds renamed companies, which the database holds under both their tickers.

EODHD gives the new ticker the company's full history and the old one keeps its own copy, so
without this a study counts every trade before the rename twice.
"""

import logging
from datetime import date, timedelta

import polars as pl
from sqlalchemy import Engine

from turtlex.repository.ingest import TickerGroupRepository
from turtlex.repository.query.daily_bars import DailyBarsQueryRepository
from turtlex.repository.query.ticker import TickerQueryRepository
from turtlex.repository.tables import RENAMED_GROUP

logger = logging.getLogger(__name__)

# Long enough for COMPARED_BARS of a ticker that stopped up to a year ago
BARS_WINDOW_DAYS = 730
# The old ticker's newest bars, about a year; fewer than MIN_BARS could match by chance
COMPARED_BARS = 250
MIN_BARS = 20
# Real pairs share 96-100% of their closes, unrelated $1.5B+ stocks at most 4%. The room below 96%
# is for another security's bars, which EODHD sometimes serves under the old ticker for some months
MIN_SAME_CLOSES = 0.5
# Calendar days the new ticker must have traded on after the old one's last bar, so that a few
# missing bars don't make a live ticker look stopped
STOPPED_DAYS = 7


def _same_history(traded: pl.DataFrame, symbols: list[str]) -> pl.DataFrame:
    """Return which other tickers share at least MIN_SAME_CLOSES of the given tickers' newest closes.

    Args:
        traded: Columns symbol, date and close, without zero-volume bars
        symbols: Tickers to compare with all others

    Returns:
        pl.DataFrame: Columns symbol, new (the other ticker) and same (number of equal closes)
    """
    compared = (
        traded.filter(pl.col("symbol").is_in(symbols))
        .filter(pl.col("date").rank("ordinal", descending=True).over("symbol") <= COMPARED_BARS)
        .with_columns(pl.len().over("symbol").alias("bars"))
        .filter(pl.col("bars") >= MIN_BARS)
    )
    return (
        compared.join(traded.rename({"symbol": "new"}), on=["date", "close"])
        .filter(pl.col("symbol") != pl.col("new"))
        .group_by("symbol", "bars", "new")
        .len("same")
        .filter(pl.col("same") >= pl.col("bars") * MIN_SAME_CLOSES)
        .select("symbol", "new", "same")
    )


def find_renamed(bars: pl.DataFrame) -> dict[str, str]:
    """Return the tickers that stopped trading and live on under another one, old -> new.

    Args:
        bars: Columns symbol, date, close and volume. Closes must be raw: adjusted ones can
            differ between the two tickers
    """
    traded = bars.filter(pl.col("volume") > 0).select("symbol", "date", "close")
    last_bars = traded.group_by("symbol").agg(pl.col("date").max().alias("last"))
    stopped = last_bars.filter(pl.col("last") <= pl.col("last").max() - timedelta(days=STOPPED_DAYS))
    pairs = (
        _same_history(traded, stopped["symbol"].to_list())
        .join(stopped, on="symbol")
        .join(last_bars.rename({"symbol": "new", "last": "new_last"}), on="new")
        .filter(pl.col("new_last") >= pl.col("last") + timedelta(days=STOPPED_DAYS))
        # After two renames both later tickers match; the one still trading is the current one
        .sort("symbol", "new_last", "same", "new")
    )
    return dict(pairs.select("symbol", "new").iter_rows())


class RenamedTickerService:
    """Keeps the "renamed" ticker group, whose members the $1.5B+ universe leaves out."""

    def __init__(self, engine: Engine) -> None:
        """Create the service.

        Args:
            engine: Database holding the bars and the ticker groups
        """
        self._bars = DailyBarsQueryRepository(engine)
        self._tickers = TickerQueryRepository(engine)
        self._groups = TickerGroupRepository(engine)

    def update(self, today: date) -> dict[str, str]:
        """Add newly renamed tickers to the group and drop those that trade again as another company.

        New bars alone don't prove that: EODHD sometimes serves another security's bars under the
        old ticker, so a member stays while most of its compared closes still equal another
        ticker's. Members without new bars are kept, also once theirs are older than the window.

        Args:
            today: Date up to which bars are read

        Returns:
            dict[str, str]: The tickers added, old -> new
        """
        bars = self._bars.get_qualified_universe_bars_pl(
            today - timedelta(days=BARS_WINDOW_DAYS), today, excluded_sectors=[], include_renamed=True
        )
        members = self._tickers.get_group_ticker_codes(RENAMED_GROUP)
        added = {old: new for old, new in find_renamed(bars).items() if old not in members}
        traded = bars.filter(pl.col("volume") > 0)
        recent = traded.filter(pl.col("date") > pl.col("date").max() - timedelta(days=STOPPED_DAYS))
        with_new_bars = members & set(recent["symbol"])
        trading_again = with_new_bars - set(_same_history(traded, sorted(with_new_bars))["symbol"])

        self._groups.update_members(RENAMED_GROUP, add=set(added), remove=trading_again)
        for old, new in added.items():
            logger.info(f"{old} was renamed to {new}, leaving {old} out of the universe")
        for ticker in sorted(trading_again):
            logger.info(f"{ticker} trades again, back in the universe")
        return added
