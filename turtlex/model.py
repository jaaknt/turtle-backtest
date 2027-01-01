"""Domain model dataclasses shared across the turtle package."""

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Any

# The share count has to grow by less than this over a year
MAX_SHARE_GROWTH = 0.05


@dataclass(frozen=True)
class CompanyChecks:
    """What the newest SEC report before a signal says about the company.

    Attributes:
        report_filed: Filing date of that 10-Q or 10-K
        cash_flow: Operating cash flow of the last 12 months in dollars, None if the report doesn't give it
        share_growth: Growth of the average share count over a year as a fraction, None if not given. A
            merger paid in shares or a recent IPO raises it too
    """

    report_filed: date
    cash_flow: float | None
    share_growth: float | None

    @property
    def cash_flow_ok(self) -> bool | None:
        """Whether the business brought in cash; None if unknown."""
        return None if self.cash_flow is None else self.cash_flow > 0

    @property
    def no_dilution_ok(self) -> bool | None:
        """Whether the share count grew by less than MAX_SHARE_GROWTH; None if unknown."""
        return None if self.share_growth is None else self.share_growth < MAX_SHARE_GROWTH

    @property
    def passed(self) -> int | None:
        """How many of the two checks hold; None unless both are known."""
        if self.cash_flow_ok is None or self.no_dilution_ok is None:
            return None
        return int(self.cash_flow_ok) + int(self.no_dilution_ok)


@dataclass
class Signal:
    """Ticker signals

    Everything after `ranking` is reporting detail: signal-runner is its only consumer, and
    the selection and backtest paths read only `ranking`. A strategy that does not fill a
    field leaves it empty and the CLI renders "--".

    Attributes:
        ticker (str): Stock symbol code
        date (date): Date when the signal was generated
        ranking (int): Ranking score of the signal (1-100)
        signal_close (float | None): Raw (unadjusted) close on the signal date
        next_open (float | None): Raw open of the next bar -- the first price the signal
            could actually be bought at -- or None when no later bar has been loaded yet.
            The backtest fills at this open scaled by that bar's adjusted_close/close, so
            the two agree only while no corporate action has intervened; see
            turtlex/backtest/processor.py
        indicators (dict[str, float]): Strategy-specific indicator values on the signal
            date, keyed by the strategy's own column names
        checks (CompanyChecks | None): Checks on the company, None when it has no recent SEC report
    """

    ticker: str
    date: date
    ranking: int
    signal_close: float | None = None
    next_open: float | None = None
    indicators: dict[str, float] = field(default_factory=dict)
    checks: CompanyChecks | None = None


@dataclass
class Trade:
    """
    Represents a single trade.

    Attributes:
        ticker: Stock symbol for the trade
        date: Trade date
        price: Price at which the trade was executed
        reason: Reason for entry or exit
    """

    ticker: str
    date: date
    price: float
    reason: str


@dataclass
class Benchmark:
    """
    Represents a benchmark return comparison.

    Attributes:
        ticker: Benchmark ticker symbol (e.g., 'SPY', 'QQQ')
        return_pct: Percentage return for the benchmark over the same period
        entry_date: Date when the benchmark calculation period starts
        exit_date: Date when the benchmark calculation period ends
    """

    ticker: str
    return_pct: float
    entry_date: date
    exit_date: date

    @property
    def annualized_pct(self) -> float:
        """
        Calculate the annualized percentage return.

        Returns:
            Annualized return = ((1 + return_pct/100) ^ (365 / days) - 1) * 100
            Returns return_pct if holding period is zero.
        """
        days = (self.exit_date - self.entry_date).days
        if days <= 0:
            return self.return_pct
        return float(((1 + self.return_pct / 100.0) ** (365.0 / days) - 1) * 100.0)


@dataclass
class FutureTrade:
    """
    Represents a completed trading signal and its outcomes.

    Attributes:
        signal: Signal that is input for calculation
        entry: Trade object containing entry date, price, and reason
        exit: Trade object containing exit date, price, and reason
        benchmark_list: List of benchmark comparisons for the same period
        position_size: Position size in shares or dollar amount (defaults to 1.0)
        entry_signal_ranking: Original signal ranking when position was opened (optional)
    """

    signal: Signal
    entry: Trade
    exit: Trade
    benchmark_list: list[Benchmark]
    position_size: float = 1.0

    @property
    def holding_days(self) -> int:
        """
        Calculate the number of days the position was held.

        Returns:
            Number of days between entry and exit dates
        """
        return (self.exit.date - self.entry.date).days

    @property
    def realized_pnl(self) -> float:
        """
        Calculate the realized profit/loss in dollars.

        Returns:
            Realized profit/loss = (exit_price - entry_price) * position_size
        """
        return (self.exit.price - self.entry.price) * self.position_size

    @property
    def realized_pct(self) -> float:
        """
        Calculate the realized percentage return.

        Returns:
            Percentage return = ((exit_price - entry_price) / entry_price) * 100
        """
        if self.entry.price <= 0:
            raise ValueError(f"Invalid entry price: {self.entry.price}")
        return ((self.exit.price - self.entry.price) / self.entry.price) * 100.0

    @property
    def annualized_pct(self) -> float:
        """
        Calculate the annualized percentage return.

        Returns:
            Annualized return = ((exit_price / entry_price) ^ (365 / holding_days) - 1) * 100
            Returns realized_pct if holding period is zero.
        """
        if self.entry.price <= 0:
            raise ValueError(f"Invalid entry price: {self.entry.price}")
        holding_days = self.holding_days
        if holding_days <= 0:
            return self.realized_pct
        return float(((self.exit.price / self.entry.price) ** (365.0 / holding_days) - 1) * 100.0)

    @property
    def exit_reason(self) -> str:
        """
        Get the exit reason from the exit trade.

        Returns:
            Exit reason string
        """
        return self.exit.reason

    @property
    def ticker(self) -> str:
        """
        Get the ticker symbol from the signal or entry trade.

        Returns:
            Ticker symbol string
        """
        return self.signal.ticker


@dataclass
class Position:
    """
    Represents a single portfolio position.

    Attributes:
        entry: Trade object representing entry trade
        exit: Trade object representing exit trade in future
        position_size: Number of shares held
    """

    entry: Trade
    exit: Trade
    current_price: float
    position_size: int

    @property
    def ticker(self) -> str:
        """Get the ticker symbol from the entry trade."""
        return self.entry.ticker

    @property
    def current_value(self) -> float:
        """Get the current market value of the position."""
        return self.current_price * self.position_size

    @property
    def unrealized_pnl(self) -> float:
        """Get unrealized P&L"""
        return (self.current_price - self.entry.price) * self.position_size

    @property
    def holding_period_days(self) -> int:
        """Get the holding period in days"""
        return (self.exit.date - self.entry.date).days


@dataclass
class DailyPortfolioSnapshot:
    """
    Daily snapshot of portfolio state.

    Attributes:
        date: Snapshot date
        total_value: Total portfolio value
        cash: Available cash
        positions: List of positions at snapshot time
    """

    date: date
    cash: float
    positions: list[Position]

    @property
    def positions_value(self) -> float:
        """Total value of all positions at snapshot time."""
        return sum(position.current_value for position in self.positions)

    @property
    def positions_count(self) -> int:
        """Number of positions at snapshot time."""
        return len(self.positions)

    @property
    def total_value(self) -> float:
        """Total value of all positions at snapshot time."""
        return self.cash + self.positions_value

    def get_position(self, ticker: str) -> Position:
        """Get a position by ticker symbol."""
        for position in self.positions:
            if position.ticker == ticker:
                return position
        raise ValueError(f"Position not found for ticker: {ticker}")

    def add_position(self, position: Position) -> None:
        """Add a new position."""
        self.positions.append(position)
        self.cash -= position.current_value

    def remove_position(self, ticker: str, price: float) -> None:
        """Remove a position by ticker symbol."""
        position = self.get_position(ticker)
        self.cash += position.position_size * price
        self.positions.remove(position)

    def update_position_price(self, ticker: str, new_price: float) -> None:
        """Update the price of an existing position by creating a new exit trade."""
        position = self.get_position(ticker)
        position.current_price = new_price
        return None

    def copy(self) -> DailyPortfolioSnapshot:
        """Create a deep copy of the snapshot."""
        return DailyPortfolioSnapshot(
            date=self.date,
            cash=self.cash,
            positions=[
                Position(
                    entry=Trade(p.entry.ticker, p.entry.date, p.entry.price, p.entry.reason),
                    exit=Trade(p.exit.ticker, p.exit.date, p.exit.price, p.exit.reason),
                    position_size=p.position_size,
                    current_price=p.current_price,
                )
                for p in self.positions
            ],
        )

    def get_tickers(self) -> list[str]:
        """Get a list of all ticker symbols in the portfolio."""
        return [position.ticker for position in self.positions]


@dataclass
class PortfolioState:
    """
    Current state of the portfolio.

    Attributes:
        daily_snapshots: Historical daily snapshots
        future_trades: List of all future trades
    """

    daily_snapshots: list[DailyPortfolioSnapshot] = field(default_factory=list)
    future_trades: list[FutureTrade] = field(default_factory=list)


@dataclass
class LightyearTransaction:
    """
    A single Buy or Sell execution imported from a Lightyear account statement.

    Money values are Decimal rather than float: this is a financial ledger, where
    drift on summed amounts would be a real defect.

    Attributes:
        reference: Lightyear order reference, the unique key used for idempotent re-import;
            generated, with an "MCP-" prefix, for a trade read over MCP
        transacted_at: Execution timestamp exactly as printed in the statement (no time zone)
        ticker_code: Ticker symbol in "TICKER.US" format
        isin: ISIN as reported by the statement
        transaction_type: Already-lowercased side, 'buy' or 'sell' — do not re-normalise
        quantity: Number of shares transacted, always positive — the side is carried by
            transaction_type, so consumers must negate it themselves for sells
        currency: Settlement currency of the transaction
        price: Price per share
        gross_amount: Gross amount as printed — cost including fee on a buy, proceeds
            before fee on a sell
        fee: Broker fee, 0 when the statement cell is empty
        tax: Withholding tax, 0 when the statement cell is empty
        net_amount: Net amount as printed — quantity times price on a buy, proceeds after
            fee on a sell. The quantity-times-price identity holds on buys only; on a sell
            it lands on gross_amount instead
        source_file: File name of the statement the row was read from
    """

    reference: str
    transacted_at: datetime
    ticker_code: str
    isin: str
    transaction_type: str
    quantity: Decimal
    currency: str
    price: Decimal
    gross_amount: Decimal
    fee: Decimal
    tax: Decimal
    net_amount: Decimal
    source_file: str


@dataclass
class HistoryDownload:
    """What a price-history download did beyond adding bars, filled in while it runs.

    Attributes:
        tickers: Number of tickers to download
        rescaled: Ticker code -> factor applied to its stored adjusted closes
        rescaled_close: Ticker code -> factor applied to its stored raw prices, where they changed
        not_stored: Ticker codes whose download failed or was refused
        empty: Ticker codes for which EODHD returned no bars, mostly delisted ones
        too_small: Number of delisted stocks not stored because they never traded enough
    """

    tickers: int = 0
    rescaled: dict[str, float] = field(default_factory=dict)
    rescaled_close: dict[str, float] = field(default_factory=dict)
    not_stored: list[str] = field(default_factory=list)
    empty: list[str] = field(default_factory=list)
    too_small: int = 0


@dataclass(frozen=True)
class JobRun:
    """A finished run read back from turtle.job_runs.

    Attributes:
        start_at: When the run started, timezone-aware
        status: "success" or "failed"
        parameters: Recorded parameter sections, keyed by name ("cli", ...)
    """

    start_at: datetime
    status: str
    parameters: dict[str, Any]


@dataclass(frozen=True)
class DataCheckResult:
    """Findings of the nightly data check.

    Attributes:
        problems: Something is broken and needs fixing
        review: Unusual but possibly right, worth a look
        checked_until: Newest trading day fully checked; the next check starts after it
    """

    problems: list[str]
    review: list[str]
    checked_until: date | None = None
