"""Shared benchmark calculation utilities."""

import logging
from datetime import date

import polars as pl

from turtlex.model import Benchmark
from turtlex.strategy.exit.base import add_adjusted_columns

logger = logging.getLogger(__name__)


def calculate_benchmark(
    df: pl.DataFrame,
    ticker: str,
    entry_date: date,
    exit_date: date,
) -> Benchmark | None:
    """
    Calculate benchmark for a single benchmark ticker.

    Args:
        df: DataFrame with benchmark data
        ticker: Ticker symbol for logging
        entry_date: Position entry date
        exit_date: Position exit date

    Returns:
        Benchmark with ticker and percentage return, or None if calculation fails
    """
    try:
        if df.is_empty():
            logger.warning(f"No {ticker} data available for benchmark calculation")
            return None

        entry_data = df.filter(pl.col("date") >= entry_date)
        if entry_data.is_empty():
            logger.warning(f"No {ticker} entry data available on or after {entry_date}")
            return None

        exit_data = df.filter(pl.col("date") <= exit_date)
        if exit_data.is_empty():
            logger.warning(f"No {ticker} exit data available on or before {exit_date}")
            return None

        # Both legs on the adjusted basis, matching how trade returns are computed, so the
        # comparison is like-for-like instead of pitting a total return against a price-only one.
        entry_price = _adjusted_entry_price(entry_data, ticker)
        if entry_price is None:
            return None
        exit_price_raw = exit_data["adjusted_close"][-1]
        if exit_price_raw is None:
            logger.warning(f"Null {ticker} adjusted close price on exit")
            return None
        exit_price = float(exit_price_raw)

        return_pct = ((exit_price - entry_price) / entry_price) * 100.0
        return Benchmark(ticker=ticker, return_pct=return_pct, entry_date=entry_date, exit_date=exit_date)

    except Exception as e:
        logger.error(f"Error calculating {ticker} benchmark return: {e}")
        return None


def _adjusted_entry_price(entry_data: pl.DataFrame, ticker: str) -> float | None:
    """
    Put the first bar's open on the adjusted basis via `add_adjusted_columns`.

    Args:
        entry_data: Bars on or after the entry date; the first row is the entry bar
        ticker: Ticker symbol for logging

    Returns:
        The adjusted entry price, or None if it is null or not positive
    """
    entry_price = add_adjusted_columns(entry_data.head(1))["adj_open"][0]
    if entry_price is None or entry_price <= 0:
        logger.warning(f"Invalid {ticker} adjusted entry price: {entry_price}")
        return None
    return float(entry_price)
