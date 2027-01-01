import logging
from collections.abc import Callable
from datetime import date, timedelta

import polars as pl

from turtlex.common.enums import TimeFrameUnit
from turtlex.model import CompanyChecks, Signal
from turtlex.repository.query.daily_bars import DailyBarsQueryRepository
from turtlex.repository.query.ticker import TickerQueryRepository
from turtlex.strategy.ranking.base import RankingStrategy

from .base import TradingStrategy

logger = logging.getLogger(__name__)

# How much adjusted close / raw close must grow from one bar to the next to be a split and not a dividend
SPLIT_STEP = 1.2


def split_factor(adjusted_close: pl.Expr, close: pl.Expr) -> pl.Expr:
    """What EODHD's volume, which counts shares after later splits, times this gives the shares really traded.

    Bars carry no splits, only the adjusted close, which also undoes dividends. Both change adjusted/raw close from one
    bar to the next: a dividend raises it by its yield, a split by its ratio, and only a reverse split lowers it. So this
    multiplies the large steps alone; a split below SPLIT_STEP (a stock dividend) is missed, and a larger special dividend
    counts as a split. The last bar's own factor can't be taken apart and is
    used whole, so a scan that ends on a past date still counts too few shares of a stock that paid dividends after it.

    Args:
        adjusted_close: Close adjusted for splits and dividends, one stock in date order
        close: Raw close
    """
    factor = adjusted_close / close
    step = (factor / factor.shift(1)).fill_null(1.0)
    splits = pl.when((step >= SPLIT_STEP) | (step <= 0.95)).then(step).otherwise(1.0).cum_prod()
    return factor.last() * splits / splits.last()


class QullamaggieStrategy(TradingStrategy):
    """Qullamaggie-style 50-day-high breakout strategy (bk50d_s20_v3.1).

    The rules are in docs/research/baseline-v3.md:
    adjusted close breaks above the max of the prior 50 closes while sitting
    more than `sma_thresh` (20% by default) above the 50-day SMA, with a
    volume-surge cap, a 12-month ROC cap, RSI/ADR filters, a $5-$250
    raw-close band, and a SPY > 200d SMA market-regime gate. The stock must
    have traded enough at the time (`TRADED_VALUE_LIMITS` and `MIN_SHARES`), and its company
    must pass both checks of `CompanyChecks`; unknown counts as failed. Signals
    within 30 calendar days of the previous accepted trigger are suppressed.

    The `vol_dry_up` condition (`avg_vol_10 < 0.90 x avg_vol_50`) was dropped
    on 2026-08-01: `docs/research/archive-v2/result-qullamaggie-cohorts-vol-dry-up.md`
    found it removed ~33% of signals while *lowering* both Mean% and Sortino
    at s20/s16/s12, and `result-qullamaggie-relax-sweep.md` reached the same
    conclusion independently via its `vdu1.0` variant.

    All rolling indicators are computed on shift-1 (prior-day) values so every
    filter only uses information available at the prior close; the breakout and
    SMA-distance checks compare the current adjusted close against them.
    Despite the historical label, no 1.2x volume-surge floor is enforced — the
    validated backtest code has none.
    """

    # Raised 12% -> 20% on 2026-12-29, together with dropping the ranking limit of 44. With delisted
    # stocks it is the only filter with a large, reliable effect, but the strategy still trails SPY. See
    # docs/research/summary-delisted-stocks.md.
    SMA_THRESH = 0.20
    # Median dollars traded a day, by first date. Replaced the market cap of today, which knows the
    # future, and the minimum volume of 100K shares on 2027-01-01. The first also covers earlier dates.
    TRADED_VALUE_LIMITS = ((date(2010, 1, 1), 10_000_000), (date(2016, 1, 1), 12_000_000), (date(2021, 1, 1), 15_000_000))
    TRADED_VALUE_DAYS = 50
    # Mean shares a day over the prior SHARES_DAYS, as really traded: EODHD's volume counts the shares after
    # later splits, so it knows which stocks later merged theirs. Added on 2027-01-01 (v3.1).
    MIN_SHARES = 1_000_000
    SHARES_DAYS = 20
    MIN_PRICE = 5.0
    MAX_PRICE = 250.0
    COOLDOWN_DAYS = 30
    VOL_SURGE_MAX = 2.0
    ROC_CAP = 1.00
    RSI_CAP = 70.0
    ADR_MIN = 0.03
    ADR_CHANGE_CAP = 0.90
    MARKET_TICKER = "SPY.US"
    # Extra calendar days of SPY history so its 200d SMA is warm for the
    # earliest ticker bar (200 trading days ~ 290 calendar days).
    MARKET_SMA_WARMUP_DAYS = 300
    # Carried on each Signal for signal-runner to print, at their signal-date row value.
    # All are entry filters except vol_dry_up_ratio (retired 2026-08-01) and tight_range_ratio,
    # which are reported for inspection only. Order is the table's column order.
    REPORTED_INDICATORS = (
        "pct_vs_sma50",
        "adr_pct",
        "adr_pct_change",
        "vol_dry_up_ratio",
        "rsi14",
        "tight_range_ratio",
        "roc_252d",
    )

    def __init__(
        self,
        bars_history: DailyBarsQueryRepository,
        ranking_strategy: RankingStrategy,
        time_frame_unit: TimeFrameUnit = TimeFrameUnit.DAY,
        warmup_period: int = 730,  # 2 years: covers 252d ROC lookback + 50d windows + shift
        min_bars: int = 300,  # backtest's minimum-history rule
        sma_thresh: float = SMA_THRESH,
        company_checks: Callable[[str, date], CompanyChecks | None] | None = None,
    ):
        """
        Initialize the Qullamaggie breakout strategy.

        Args:
            bars_history: Repository for accessing historical bar data
            ranking_strategy: Strategy for ranking signals
            time_frame_unit: Time frame for analysis (DAY expected)
            warmup_period: Number of days of historical data needed for indicators
            min_bars: Minimum number of bars required for analysis
            sma_thresh: Minimum fraction the adjusted close must sit above the 50-day SMA
                on the breakout day (0.20 = 20%)
            company_checks: Returns the checks of a ticker as known on a date, None when unknown. Has to
                be given here or set before the first signals are asked for
        """
        super().__init__(bars_history, ranking_strategy, time_frame_unit, warmup_period, min_bars)
        self.sma_thresh = sma_thresh
        self.company_checks = company_checks
        self._regime_dates: set[date] = set()
        self._regime_dates_key: tuple[date, date] | None = None

    def describe_parameters(self) -> dict[str, object]:
        """
        Return the base parameters plus this strategy's breakout filter thresholds.

        sma_thresh comes off the instance so a --trading-param override shows up;
        the rest are class constants and are reported as such.

        Returns:
            dict[str, object]: Parameter name → effective value
        """
        return super().describe_parameters() | {
            "sma_thresh": self.sma_thresh,
            "traded_value_limits": {str(first): value for first, value in self.TRADED_VALUE_LIMITS},
            "min_shares": self.MIN_SHARES,
            "min_price": self.MIN_PRICE,
            "max_price": self.MAX_PRICE,
            "cooldown_days": self.COOLDOWN_DAYS,
            "vol_surge_max": self.VOL_SURGE_MAX,
            "roc_cap": self.ROC_CAP,
            "rsi_cap": self.RSI_CAP,
            "adr_min": self.ADR_MIN,
            "adr_change_cap": self.ADR_CHANGE_CAP,
            "market_ticker": self.MARKET_TICKER,
        }

    def get_universe(self, ticker_repo: TickerQueryRepository, limit: int | None = None) -> list[str]:
        """
        Return every US common stock with bars instead of a symbol group.

        Args:
            ticker_repo: Repository used to query the ticker universe
            limit: Optional maximum number of symbols to return

        Returns:
            list[str]: Listed and delisted stocks, without the old tickers of renamed companies. Size is
            judged on the signal date instead (`TRADED_VALUE_LIMITS`)
        """
        return [code for code, _name, _listed in ticker_repo.get_stocks_with_bars()][:limit]

    def collect_data(self, ticker: str, start_date: date, end_date: date) -> bool:
        """
        Collect ticker bars plus the SPY market-regime data for the same window.

        Args:
            ticker: The stock symbol to collect data for
            start_date: The start date for data collection
            end_date: The end date for data collection

        Bars with a non-positive close, adjusted close or zero volume are dropped, then the
        minimum-history rule is re-applied to what survives. Keeping them would skew the
        rolling volume averages for the ~5% of symbols carrying at least one zero-volume bar.

        Returns:
            bool: True if sufficient ticker data was collected, False otherwise
        """
        if not super().collect_data(ticker, start_date, end_date):
            return False
        self.pl_df = self.pl_df.filter((pl.col("close") > 0) & (pl.col("adjusted_close") > 0) & (pl.col("volume") > 0))
        if self.pl_df.shape[0] < self.min_bars or self.pl_df["date"].max() < start_date:  # type: ignore[operator]
            return False  # too short, or delisted before the period
        self._load_regime_dates(start_date, end_date)
        return True

    def _load_regime_dates(self, start_date: date, end_date: date) -> None:
        """Cache the set of dates where SPY closed above its prior-day 200d SMA.

        The result is cached per (start_date, end_date) so the runner's
        per-ticker loop over the universe fetches SPY only once.
        """
        key = (start_date, end_date)
        if self._regime_dates_key == key:
            return
        fetch_start = start_date - timedelta(days=self.warmup_period + self.MARKET_SMA_WARMUP_DAYS)
        spy = self.bars_history.get_bars_pl(self.MARKET_TICKER, fetch_start, end_date, self.time_frame_unit)
        if spy.is_empty():
            logger.warning(f"No {self.MARKET_TICKER} bars available - market-regime filter blocks all signals")
            self._regime_dates = set()
        else:
            spy = spy.sort("date").with_columns(pl.col("close").shift(1).rolling_mean(200, min_samples=200).alias("sma200"))
            self._regime_dates = set(spy.filter(pl.col("close") > pl.col("sma200"))["date"].to_list())
        self._regime_dates_key = key

    def calculate_indicators_pl(self) -> None:
        """Calculate technical indicators using the polars DataFrame (self.pl_df).

        Prices are split/dividend-adjusted first (high/low scaled by
        adjusted_close/close); the raw close column is left untouched for the
        absolute price-band filter. Adds the following columns:
        - rsi14: RSI(14) of the prior-day adjusted close (simple rolling means)
        - sma50: 50-day SMA of the prior-day adjusted close
        - avg_vol_10 / avg_vol_50: rolling means of prior-day volume
        - traded_value: median dollars traded a day over the prior TRADED_VALUE_DAYS
        - shares_traded: mean shares traded a day over the prior SHARES_DAYS, as really traded (`split_factor`)
        - max_c_50d: rolling max of the prior 50 adjusted closes (breakout level)
        - adr_pct: 20-day mean of prior-day (high-low)/low on adjusted prices
        - adr_pct_change: 10-day / 50-day ADR ratio (contraction check)
        - pct_vs_sma50: adjusted close vs sma50, as a fraction
        - roc_252d: 12-month rate of change of the adjusted close
        - vol_dry_up_ratio: avg_vol_10 / avg_vol_50
        - tight_range_ratio: 10-day (max-min)/mean of the prior-day adjusted close
          -- both are reported by signal-runner and filtered on by nothing
        - max_close_20, ema_10/20/50/200, ema_volume_10, macd, macd_signal:
          raw-close indicators required by the ranking strategies (same
          definitions as MomentumStrategy)
        """
        factor = pl.col("adjusted_close") / pl.col("close")
        df = (
            self.pl_df.sort("date")
            .with_columns(
                pl.col("adjusted_close").alias("adj_close"),
                (pl.col("high") * factor).alias("adj_high"),
                (pl.col("low") * factor).alias("adj_low"),
                pl.col("close").rolling_max(20).alias("max_close_20"),
                pl.col("close").ewm_mean(span=10, adjust=False).alias("ema_10"),
                pl.col("close").ewm_mean(span=20, adjust=False).alias("ema_20"),
                pl.col("close").ewm_mean(span=50, adjust=False).alias("ema_50"),
                pl.col("close").ewm_mean(span=200, adjust=False).alias("ema_200"),
                pl.col("volume").ewm_mean(span=10, adjust=False).alias("ema_volume_10"),
                (pl.col("close").ewm_mean(span=12, adjust=False) - pl.col("close").ewm_mean(span=26, adjust=False)).alias("macd"),
            )
            .with_columns(
                pl.col("macd").ewm_mean(span=9, adjust=False).alias("macd_signal"),
            )
        )
        df = df.with_columns(
            pl.col("adj_close").shift(1).alias("_c1"),
            pl.col("volume").cast(pl.Float64).shift(1).alias("_v1"),
            ((pl.col("adj_high") - pl.col("adj_low")) / pl.col("adj_low")).shift(1).alias("_rp1"),
            # EODHD adjusts volume for splits but not the raw close, so this needs the adjusted one
            (pl.col("adj_close") * pl.col("volume"))
            .shift(1)
            .rolling_median(self.TRADED_VALUE_DAYS, min_samples=self.TRADED_VALUE_DAYS)
            .alias("traded_value"),
            (pl.col("volume") * split_factor(pl.col("adj_close"), pl.col("close")))
            .shift(1)
            .rolling_mean(self.SHARES_DAYS, min_samples=self.SHARES_DAYS)
            .alias("shares_traded"),
        )
        # RSI(14) on the prior-day close, simple rolling means (not Wilder smoothing)
        df = df.with_columns(pl.col("_c1").diff(1).alias("_diff"))
        df = df.with_columns(
            pl.when(pl.col("_diff") > 0).then(pl.col("_diff")).otherwise(0.0).alias("_gain"),
            pl.when(pl.col("_diff") < 0).then(-pl.col("_diff")).otherwise(0.0).alias("_loss"),
        )
        df = df.with_columns(
            pl.col("_gain").rolling_mean(14, min_samples=14).alias("_avg_gain"),
            pl.col("_loss").rolling_mean(14, min_samples=14).alias("_avg_loss"),
        )
        df = df.with_columns((100.0 - 100.0 / (1.0 + pl.col("_avg_gain") / pl.col("_avg_loss"))).alias("rsi14"))
        # Rolling averages and reference levels
        df = df.with_columns(
            pl.col("_c1").rolling_mean(50, min_samples=50).alias("sma50"),
            pl.col("_v1").rolling_mean(50, min_samples=50).alias("avg_vol_50"),
            pl.col("_v1").rolling_mean(10, min_samples=10).alias("avg_vol_10"),
            pl.col("_c1").rolling_max(50, min_samples=50).alias("max_c_50d"),
            pl.col("_rp1").rolling_mean(20, min_samples=20).alias("adr_pct"),
            pl.col("_rp1").rolling_mean(10, min_samples=10).alias("_adr10"),
            pl.col("_rp1").rolling_mean(50, min_samples=50).alias("_adr50"),
            pl.col("_c1").shift(251).alias("_c_252d"),
            pl.col("_c1").rolling_max(10, min_samples=10).alias("_tr_max"),
            pl.col("_c1").rolling_min(10, min_samples=10).alias("_tr_min"),
            pl.col("_c1").rolling_mean(10, min_samples=10).alias("_tr_mean"),
        )
        df = df.with_columns(
            ((pl.col("adj_close") / pl.col("sma50")) - 1.0).alias("pct_vs_sma50"),
            (pl.col("_adr10") / pl.col("_adr50")).alias("adr_pct_change"),
            (pl.col("adj_close") / pl.col("_c_252d") - 1.0).alias("roc_252d"),
            (pl.col("avg_vol_10") / pl.col("avg_vol_50")).alias("vol_dry_up_ratio"),
            ((pl.col("_tr_max") - pl.col("_tr_min")) / pl.col("_tr_mean")).alias("tight_range_ratio"),
        )
        self.pl_df = df.drop(
            ["_c1", "_v1", "_rp1", "_diff", "_gain", "_loss", "_avg_gain", "_avg_loss", "_adr10", "_adr50", "_c_252d"]
            + ["_tr_max", "_tr_min", "_tr_mean"]
        )

    def _traded_value_limit(self) -> pl.Expr:
        """The traded value a stock must reach, by the date of the row."""
        limit = pl.lit(self.TRADED_VALUE_LIMITS[0][1])
        for first, value in self.TRADED_VALUE_LIMITS[1:]:
            limit = pl.when(pl.col("date") >= first).then(value).otherwise(limit)
        return limit

    def _get_polars_signals(self, ticker: str, start_date: date) -> list[Signal]:
        if self.company_checks is None:
            raise ValueError("QullamaggieStrategy needs company_checks; every company would be unknown without them")
        self.calculate_indicators_pl()
        candidates = self.pl_df.filter(
            pl.col("sma50").is_not_null()
            & pl.col("max_c_50d").is_not_null()
            & pl.col("rsi14").is_not_null()
            & pl.col("roc_252d").is_not_null()
            & pl.col("adr_pct_change").is_not_null()
            & (pl.col("rsi14") < self.RSI_CAP)
            & (pl.col("close") > self.MIN_PRICE)
            & (pl.col("close") < self.MAX_PRICE)
            & (pl.col("traded_value") >= self._traded_value_limit())
            & (pl.col("shares_traded") >= self.MIN_SHARES)
            & (pl.col("adr_pct") >= self.ADR_MIN)
            & (pl.col("adr_pct_change") < self.ADR_CHANGE_CAP)
            & (pl.col("adj_close") > pl.col("max_c_50d"))
            & (pl.col("pct_vs_sma50") >= self.sma_thresh)
            & (pl.col("volume").cast(pl.Float64) < self.VOL_SURGE_MAX * pl.col("avg_vol_50"))
            & (pl.col("roc_252d") < self.ROC_CAP)
            & pl.col("date").is_in(sorted(self._regime_dates))
        ).sort("date")
        if candidates.is_empty():
            logger.debug(f"{ticker} - no candidate breakout days")
            return []

        # Cooldown runs over the full fetched window (warmup included) so a
        # trigger just before start_date suppresses an early in-range signal.
        # A breakout of a company that fails the checks is no signal, so it starts none.
        checks_by_date: dict[date, CompanyChecks] = {}
        last_trigger: date | None = None
        for d in candidates["date"].to_list():
            if last_trigger is not None and (d - last_trigger).days <= self.COOLDOWN_DAYS:
                continue
            checks = self.company_checks(ticker, d)
            if checks is None or checks.passed != 2:
                continue
            last_trigger = d
            if d >= start_date:
                checks_by_date[d] = checks
        rows_by_date = {row["date"]: row for row in candidates.iter_rows(named=True)}
        # `close`/`open` are the raw columns throughout, so both reported prices are the ones a
        # broker screen shows. A signal on the final loaded bar has no next open yet -- and the
        # window ends at end_date, so a historical --end-date leaves that last day empty too.
        ordered = self.pl_df.sort("date")
        dates, opens = ordered["date"].to_list(), ordered["open"].to_list()
        next_open_by_date = {d: float(opens[i + 1]) for i, d in enumerate(dates[:-1])}
        return [
            Signal(
                ticker=ticker,
                date=d,
                ranking=self.ranking_strategy.ranking(self.pl_df, date=d),
                signal_close=float(rows_by_date[d]["close"]),
                next_open=next_open_by_date.get(d),
                indicators={name: float(rows_by_date[d][name]) for name in self.REPORTED_INDICATORS if rows_by_date[d][name] is not None},
                checks=checks,
            )
            for d, checks in checks_by_date.items()
        ]
