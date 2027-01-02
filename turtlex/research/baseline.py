"""The signals of the baseline bk50d_s20_v3.5, for studies and reports; the rules are in docs/research/baseline-v3.md.

`turtlex.research.qullamaggie` keeps the entry filters of the v2.0 algorithms, which the studies with
delisted stocks compare. This puts the changes of v3.0 to v3.5 on top of them: twice the traded value
of `traded_universe` instead of a number of shares, both company checks, a 20-day instead of a 50-day high, a
limit of 200% instead of 100% on the 12-month return, and no limit on the price.
`tests/research/test_qullamaggie_parity.py` keeps it identical to `QullamaggieStrategy`.
"""

from collections.abc import Callable, Collection
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import polars as pl

from turtlex.model import CompanyChecks
from turtlex.repository.query.daily_bars import DailyBarsQueryRepository
from turtlex.repository.query.ticker import TickerQueryRepository
from turtlex.research import price_corrections as fixes
from turtlex.research import qullamaggie as qm
from turtlex.research import traded_universe as tu

VERSION = "v3.5"  # also the end of the names of the studies' result documents
LABEL = f"bk50d_s20_{VERSION}"
BREAKOUT = pl.col("adj_close") > pl.col("max_c_baseline")
OWN_FILTERS = {"breakout": BREAKOUT, "roc": pl.col("roc_252d") < qm.BASELINE_ROC_CAP}  # replace v2.0's filters of the same name
NOT_USED = frozenset({"avg_vol", "price"})  # filters of v2.0 without a replacement
TRADED_VALUE_TIMES = 2  # the baseline's traded value limits, as a multiple of `tu.TRADED_VALUE_LIMITS`
LIMITS_TEXT = tu.limits_text(TRADED_VALUE_TIMES)

Checks = Callable[[str, date], CompanyChecks | None]


def traded_enough(times: float = 1.0) -> pl.Expr:
    """The baseline's size filter: the traded value reaches its limit of the date.

    Args:
        times: Factor on every limit, for a study of other limits; the cache lacks stocks below 1 / TRADED_VALUE_TIMES
    """
    return tu.traded_enough(TRADED_VALUE_TIMES * times)


def get_signals(
    df: pl.DataFrame,
    bull_dates: set[date],
    start_date: date,
    company_checks: Checks,
    sma_thresh: float = qm.SMA_THRESH,
    drop: Collection[str] = (),
    size: pl.Expr | None = None,
) -> pl.DataFrame:
    """Apply the rules of the baseline.

    Args:
        df: Indicator frame from `qm.add_indicators`, with `traded_value`
        bull_dates: Dates passing the SPY regime gate, from `qm.load_spy_regime`
        start_date: Earliest date a signal may be emitted for
        company_checks: Returns the checks of a ticker as known on a date, None when unknown
        sma_thresh: Minimum fraction the adjusted close must sit above the 50-day SMA
        drop: Names from `qm.entry_filters` to leave out, for a study that measures one of them;
            leaves out the one of `OWN_FILTERS` too. Those of `NOT_USED` never apply
        size: The size filter, for a study that compares others; None for the baseline's, `traded_enough()`

    Returns:
        The signals sorted by (date, symbol), as from `qm.get_signals`.
    """
    extra = [traded_enough() if size is None else size, *(rule for name, rule in OWN_FILTERS.items() if name not in drop)]
    breakouts = qm.get_signals(df, bull_dates, date.min, sma_thresh, drop=NOT_USED.union(OWN_FILTERS, drop), extra=extra, cooldown=0)
    checks = [company_checks(fixes.company_ticker(symbol), day) for symbol, day in breakouts.select("symbol", "date").iter_rows()]
    passed = pl.Series([c is not None and c.passed == 2 for c in checks], dtype=pl.Boolean)
    # The cooldown comes last: a breakout of a company that fails the checks is no signal, so it starts none
    return qm.apply_cooldown(breakouts.filter(passed), start_date)


def scan(
    bars_history: DailyBarsQueryRepository,
    tickers: TickerQueryRepository,
    start_date: date,
    end_date: date,
    company_checks: Checks,
    add_columns: Callable[[pl.DataFrame], pl.DataFrame] | None = None,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Find the signals of every US common stock in the database, listed or delisted.

    The stocks are read a few hundred at a time, because the bars of all don't fit into memory together.

    Args:
        bars_history: Repository for bar reads
        tickers: Repository for ticker reads
        start_date: Earliest date a signal may be emitted for; the bars start `qm.WARMUP_DAYS` earlier
        end_date: Last bar date
        company_checks: Returns the checks of a ticker as known on a date, None when unknown
        add_columns: Adds further columns to the indicator frame, which the signals then carry

    Returns:
        The signals sorted by (date, symbol), and all bars of the stocks that have one.
    """
    bull_dates = qm.load_spy_regime(bars_history, start_date, end_date)
    symbols = [code for code, _name, _listed in tickers.get_stocks_with_bars(start_date)]
    first_bar = start_date - timedelta(days=qm.WARMUP_DAYS)

    def one(start: int) -> tuple[pl.DataFrame, pl.DataFrame]:
        bars = tu.read_part(bars_history, symbols[start : start + tu.PART_SIZE], first_bar, end_date)
        df = qm.add_indicators(bars)
        found = get_signals(add_columns(df) if add_columns else df, bull_dates, start_date, company_checks)
        return found, bars.filter(pl.col("symbol").is_in(found["symbol"].unique().to_list()))

    with ThreadPoolExecutor(tu.READERS) as pool:
        signals, bars = zip(*pool.map(one, range(0, len(symbols), tu.PART_SIZE)), strict=True)
    return pl.concat(signals).sort("date", "symbol"), pl.concat(bars)
