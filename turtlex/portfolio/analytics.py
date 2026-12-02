"""Portfolio performance analytics: the trade summary and the equity curve's metrics against a benchmark."""

import logging
import math
from collections.abc import Callable, Collection
from datetime import date
from itertools import pairwise
from typing import NamedTuple

import polars as pl

from turtlex.backtest.metrics import DailyMetrics, DailyReturns, compute_daily_metrics, metrics_from_future_trades, yearly_returns
from turtlex.model import PortfolioState
from turtlex.repository.query.daily_bars import DailyBarsQueryRepository

logger = logging.getLogger(__name__)

# Database convention keeps the `.US` suffix (turtle.daily_bars); a bare "QQQ" matches no rows.
DEFAULT_BENCHMARK_TICKER = "QQQ.US"


def _pct(v: float | None) -> str:
    return f"{v * 100:+.2f}%" if v is not None else "n/a"


def _share(v: float | None) -> str:
    return f"{v * 100:.2f}%" if v is not None else "n/a"


def _ratio(v: float | None) -> str:
    return f"{v:.2f}" if v is not None else "n/a"


def _row(label: str, cells: list[str]) -> str:
    """Render one report line: the label, then each cell right-aligned in its column."""
    return f"{label:<18}" + "".join(f"  {c:>10}" for c in cells)


def _step_returns(calendar: list[date], level: dict[date, float]) -> list[float]:
    """Return each calendar day's change in `level` from the previous calendar day."""
    return [level[b] / level[a] - 1.0 for a, b in pairwise(calendar)]


class _Column(NamedTuple):
    """One report column: its header, daily returns and the metrics computed from them."""

    name: str
    returns: DailyReturns
    metrics: DailyMetrics


# One row per printed metric: label and how to render it from DailyMetrics
_METRIC_ROWS: list[tuple[str, Callable[[DailyMetrics], str]]] = [
    ("Cumulative return", lambda m: _pct(m.cumulative_return)),
    ("CAGR", lambda m: _pct(m.cagr)),
    ("Volatility (ann.)", lambda m: _share(m.volatility)),
    ("Sharpe", lambda m: _ratio(m.sharpe)),
    ("Sortino", lambda m: _ratio(m.sortino)),
    ("Calmar", lambda m: _ratio(m.calmar)),
    ("Max drawdown", lambda m: _pct(m.max_drawdown)),
    ("Longest drawdown", lambda m: f"{m.longest_drawdown_days}d"),
    ("Best day", lambda m: _pct(m.best_day)),
    ("Worst day", lambda m: _pct(m.worst_day)),
    ("Best month", lambda m: _pct(m.best_month)),
    ("Worst month", lambda m: _pct(m.worst_month)),
    ("Win rate (days)", lambda m: _share(m.win_rate_days)),
    ("Win rate (months)", lambda m: _share(m.win_rate_months)),
]


class PortfolioAnalytics:
    """
    Portfolio performance analytics: prints the closed trades' summary and the daily equity
    curve's metrics beside a benchmark's, using the quantstats conventions of
    `turtlex.backtest.metrics`.
    """

    def __init__(self, ohlcv_repo: DailyBarsQueryRepository, benchmark_ticker: str = DEFAULT_BENCHMARK_TICKER) -> None:
        """
        Configure where the benchmark the equity curve is compared against comes from.

        Args:
            ohlcv_repo: Repository the benchmark bars are read from
            benchmark_ticker: Symbol the portfolio is compared against, in database convention
                (with the `.US` suffix)
        """
        self.ohlcv_repo = ohlcv_repo
        self.benchmark_ticker = benchmark_ticker

    def generate_results(self, portfolio_state: PortfolioState, start_date: date, end_date: date) -> None:
        """Print the trade summary and the equity-curve metrics.

        Args:
            portfolio_state: Portfolio state holding the daily snapshots and trades
            start_date: Backtest start date, used for the benchmark window
            end_date: Backtest end date, used for the benchmark window
        """
        logger.info("Generating portfolio performance results")

        # Trades are summarized independently of the snapshots the equity curve needs
        self.print_trade_summary(portfolio_state)

        if len(portfolio_state.daily_snapshots) < 2:
            logger.warning("Fewer than 2 daily snapshots: no equity curve to analyze")
            return

        portfolio, benchmark = self._daily_returns(portfolio_state, start_date, end_date)
        self.print_equity_metrics(portfolio, benchmark)

    def print_trade_summary(self, portfolio_state: PortfolioState) -> None:
        """
        Print aggregate metrics for the portfolio's round-trip trades.

        The equity metrics describe the curve; this describes the trades that produced it.
        Columns match the backtest runner's bucket table so the two reports are comparable.

        Args:
            portfolio_state: Portfolio state holding the completed trades
        """
        metrics = metrics_from_future_trades(portfolio_state.future_trades)
        if metrics is None:
            logger.warning("No closed trades to summarize")
            return

        header = f"{'N':>4}  {'Mean%':>8}  {'Med%':>8}  {'AnnMean%':>9}  {'Win%':>6}  {'PF':>6}  {'Sortino':>7}  {'CVaR95%':>8}"
        pf_str = f"{metrics.profit_factor:>6.2f}" if math.isfinite(metrics.profit_factor) else f"{'inf':>6}"
        sortino_str = f"{metrics.sortino:>7.2f}" if not math.isnan(metrics.sortino) else f"{'n/a':>7}"
        print("\nTrade Summary:")
        print(header)
        print("─" * len(header))
        print(
            f"{metrics.n:>4}  {metrics.mean_pct:>+7.2f}%  {metrics.median_pct:>+7.2f}%  {metrics.ann_mean_pct:>+8.2f}%  "
            f"{metrics.win_pct:>5.1f}%  {pf_str}  {sortino_str}  {metrics.cvar95_pct:>+7.2f}%"
        )

    def print_equity_metrics(self, portfolio: DailyReturns, benchmark: DailyReturns | None) -> None:
        """
        Print the equity curve's metrics and yearly returns, beside the benchmark's when given.

        Args:
            portfolio: The portfolio's daily returns; must not be empty
            benchmark: The benchmark's daily returns on the same dates, or None to print the
                portfolio alone
        """
        port_m = compute_daily_metrics(portfolio, benchmark)
        columns = [_Column("Portfolio", portfolio, port_m)]
        if benchmark is not None:
            columns.append(_Column(self.benchmark_ticker, benchmark, compute_daily_metrics(benchmark)))

        print(f"\nEquity Curve ({portfolio.dates[0]} to {portfolio.dates[-1]}, {len(portfolio.values)} trading days):")
        header = _row("Metric", [c.name for c in columns])
        print(header)
        print("─" * len(header))
        for label, render in _METRIC_ROWS:
            print(_row(label, [render(c.metrics) for c in columns]))
        if benchmark is not None:
            print(_row("Beta", [_ratio(port_m.beta)]))
            print(_row("Correlation", [_ratio(port_m.correlation)]))

        _print_yearly_returns(columns)

    def _daily_returns(self, portfolio_state: PortfolioState, start_date: date, end_date: date) -> tuple[DailyReturns, DailyReturns | None]:
        """
        Build the portfolio's and the benchmark's daily returns on a shared trading calendar.

        PortfolioService steps through the benchmark's bar dates, so its snapshots are already
        trading days; only snapshot dates with a usable benchmark close are kept, so both series
        share one calendar. Without benchmark bars the portfolio is returned alone, on every
        snapshot day, and the benchmark is None.

        Args:
            portfolio_state: Portfolio state holding at least 2 daily snapshots
            start_date: Benchmark window start
            end_date: Benchmark window end

        Returns:
            The portfolio's returns and the benchmark's on the same dates (or None)
        """
        values = {s.date: s.total_value for s in portfolio_state.daily_snapshots}
        closes = self._benchmark_closes(start_date, end_date, trading_days=values.keys())

        if len(closes) < 2:
            logger.warning(f"Insufficient {self.benchmark_ticker} bars: reporting the portfolio alone, on every snapshot day")
            calendar = sorted(values)
            bench = None
        else:
            calendar = sorted(closes)
            bench = DailyReturns(calendar[1:], _step_returns(calendar, closes))
        portfolio = DailyReturns(calendar[1:], _step_returns(calendar, values))
        return portfolio, bench

    def _benchmark_closes(self, start_date: date, end_date: date, trading_days: Collection[date]) -> dict[date, float]:
        """
        Read the benchmark's usable adjusted closes on the given days.

        Args:
            start_date: Benchmark window start
            end_date: Benchmark window end
            trading_days: Days to keep a close for (the portfolio's snapshot dates)

        Returns:
            Close by date; empty when no usable bar falls on one of the trading days
        """
        bars = self.ohlcv_repo.get_bars_pl(self.benchmark_ticker, start_date, end_date)
        if bars.is_empty():
            return {}
        # A null, NaN or non-positive close has no return to take; that day leaves the calendar.
        # Polars orders NaN above every number, so `> 0` alone would keep it.
        close = pl.col("adjusted_close")
        usable = bars.filter(pl.col("date").is_in(list(trading_days)) & (close > 0) & close.is_not_nan())
        return dict(zip(usable["date"].to_list(), usable["adjusted_close"].to_list(), strict=True))


def _print_yearly_returns(columns: list[_Column]) -> None:
    """
    Print one row per calendar year with each column's return, a partial year marked with `*`.

    Args:
        columns: Report columns, their returns all on the same dates
    """
    print("\nYearly Returns (* partial year):")
    print(_row("Year", [c.name for c in columns]))
    for row in zip(*(yearly_returns(c.returns) for c in columns), strict=True):
        label = f"{row[0].year}{'*' if row[0].partial else ''}"
        print(_row(label, [_pct(y.value) for y in row]))
