# Scripts

This document describes the command-line scripts that provide convenient interfaces for common operations using the turtle backtest services.

All strategy name → class mappings used by `--trading-strategy`, `--exit-strategy`, and `--ranking-strategy` flags are defined in `turtlex/strategy/factory.py`. Add new strategies there to make them available across all scripts.

Every console script records its invocation in `turtle.job_runs` — arguments, duration, exit code and error, plus the resolved strategy parameters for the three analysis runners — when `[job_runs] enabled` is set in the resolved configuration — off in the base file, switched on by the `hetzner` profile that the VPS runs under. See [specs/run_jobs.md](specs/run_jobs.md).

Return/risk statistics come from `turtlex/backtest/metrics.py`, which owns the canonical definitions. It covers two sampling regimes, and they must not be mixed:

- **Trade series** — `compute_trade_metrics` (Win%, PF, Sortino, Med%, Mean%, CVaR, mean per-trade MaxDD), annualized by the mean holding period.
- **Daily equity-curve series** — `compute_daily_sortino`, annualized by `sqrt(252)`.

In both, Sortino's downside deviation is the RMS of `min(r, 0)` over **all N** observations, and the ratio — not its inputs — is annualized. Every `scripts/qullamaggie-*.py` study, plus `backtest-runner` and `portfolio-runner`, now goes through one of the two, so Sortino columns are directly comparable within each regime. They are *not* comparable across regimes: a daily-series Sortino and a trade-series Sortino answer different questions.

Until 2026-08-01 most studies divided instead by the RMS of the losers only — a different statistic, smaller in the denominator and so **larger** in the ratio by exactly `sqrt(N / n_losers)`. Because that factor depends on each series' own win rate it reordered cohorts rather than merely rescaling them (17 of 255 pairwise comparisons flipped on migration), which is why every affected result doc was regenerated. **Result docs published before 2026-08-01 are not comparable with the current ones.**

`tests/scripts/test_metric_conventions.py` enforces this: a study that reports a Sortino must import one of the two helpers, and must not also hand-roll an RMS itself. The second rule exists because an import-only check let the former `exit-sweep` study keep a private losers-only daily Sortino alongside the imported trade helper.

For a daily series, `quantstats.stats.sortino` uses the same all-N denominator and agrees with `compute_daily_sortino` by construction. quantstats itself is not a dependency: `compute_daily_metrics` reproduces its daily figures (CAGR, Sharpe, Sortino, Calmar, drawdowns, period returns), and `tests/backtest/test_metrics.py` holds them to quantstats' own numbers through a committed oracle file.

Equity-curve **CAGR** has one convention too: `compute_daily_cagr`, which counts years as the number of daily returns over 252 trading days. `portfolio-runner` and every study use it, and `test_no_calendar_day_cagr` rejects a study that annualizes an equity curve over 365 calendar days. Until 2026-11-15 the studies used `(end / start) ** (365 / calendar_days)`, so CAGR figures in result docs dated before then are on that older base; the portfolio-v4, exit-sweep and ranking-weights docs were regenerated on 2026-11-15. Per-trade annualization (`ann_mean_pct`, `FutureTrade.annualized_pct`) still uses `365 / holding_days`: it annualizes a holding period counted in calendar days, a different measure. Because years are now counted in returns, the calendar a study walks matters: every one walks SPY's trading days (`qm.load_trading_days`), never the union of universe bar dates, which includes the market holidays a few symbols carry bars on.

## download-eodhd-data

The `download-eodhd-data` console script downloads bulk data from the EODHD API and stores it in the database. It covers four datasets: exchanges, US ticker lists, company fundamentals, and full historical price data. Use this for initial database population or large historical backfills.

**Key Features:**

- Selective dataset download via `--data` flag
- Concurrent API requests with configurable batch sizes and rate-limit delays
- Upsert semantics — safe to re-run without duplicating data
- `--ticker-limit` flag for testing with a small subset
- Custom date range support for historical price downloads

**Datasets:**

- `exchange` — Exchange reference data (name, country, currency)
- `us_ticker` — Full US ticker list for NYSE and NASDAQ (stored in `turtle.ticker`); with `--status inactive`, the delisted tickers
- `company` — Extended fundamentals per ticker: sector, industry, market cap, P/E, volume (stored in `turtle.company`)
- `history` — Full OHLCV price history per ticker (stored in `turtle.daily_bars`), followed by the [renamed ticker](#renamed-tickers) search

**Delisted stocks:** `--data history --status inactive` downloads the full history, from 2000 on, of each delisted US stock that has no bars yet. It leaves out warrants, units, rights and test symbols, and doesn't store stocks that never traded $5M a day (50-day median). An interrupted run can simply be started again. The other downloads read active tickers only, and the universe queries don't return the downloaded stocks, because they have no `turtle.company` row.

**Usage:**

```bash
# Download exchange reference data
uv run download-eodhd-data --data exchange

# Download only US ticker list
uv run download-eodhd-data --data us_ticker

# Download company fundamentals, limited to 10 tickers (for testing)
uv run download-eodhd-data --data company --ticker-limit 10

# Download historical price data for a specific date range
uv run download-eodhd-data --data history --start-date 2024-01-01 --end-date 2024-12-31

# Test historical download with 10 tickers
uv run download-eodhd-data --data history --ticker-limit 10 --start-date 2024-06-01 --end-date 2024-06-30

# Download delisted stocks: their list first, then their full price history
uv run download-eodhd-data --data us_ticker --status inactive
uv run download-eodhd-data --data history --status inactive
```

**Options:**

- `--data` — Dataset to download: `exchange`, `us_ticker`, `company`, `history` (required)
- `--status` — `active` (default) for listed stocks, `inactive` for delisted ones; `inactive` works with `us_ticker` and `history`
- `--ticker-limit` — Limit processing to first N tickers (useful for testing)
- `--start-date` — Start date for historical data in `YYYY-MM-DD` format (default: 30 days ago)
- `--end-date` — End date for historical data in `YYYY-MM-DD` format (default: today). Neither date works with `--status inactive`, which downloads each history once, from 2000 to today
- `--verbose` — Enable detailed logging

**Recommended first-run order:**

```bash
# 1. Populate exchange reference data
uv run download-eodhd-data --data exchange

# 2. Download US ticker list
uv run download-eodhd-data --data us_ticker

# 3. Download company fundamentals
uv run download-eodhd-data --data company

# 4. Download full price history (long-running — thousands of tickers)
uv run download-eodhd-data --data history --start-date 2020-01-01 --end-date 2024-12-31
```

**Notes:**

- Requires `EODHD_API_KEY` environment variable
- Historical download is rate-limited (configurable batch size and delay)
- A split or dividend rescales `adjusted_close` (a split also `volume`) on every earlier bar.
  `--data history` measures the factor on the bars it downloads again and applies it to the stored
  history, so no new history is needed. After a gap it downloads from before the last stored bar
- A ticker whose downloaded closes differ irregularly from the stored ones may now be another company
  or listing (a merger or relisting). Nothing is stored for it, an ERROR is logged on
  every run, and `scripts/repair-daily-bars.py` is the place to add its correct source

### Renamed tickers

When a company changes its ticker, EODHD gives the new ticker the full history, while the old one stays in
the database with its own copy. Both would then be in the $1.5B+ universe, and every trade before the
rename would be counted twice. After each `--data history` run without `--ticker-limit`, the old tickers are
added to `turtle.ticker_group` under the code `renamed`, and the Qullamaggie signal scan, the studies and
`check-data` leave that group out. The new ticker stays, with the whole history.

A ticker counts as renamed when another one traded for at least 7 more days and has the same raw close
on at least half of the old ticker's last 250 trading days. Both have to be in the $1.5B+ universe, because
smaller stocks can match by chance; studies that read below that floor (the relax sweep, the market-cap
cohorts) can still count such a company twice. A ticker that trades again as another company is taken out
of the group. The `active` group is not changed. A failed search doesn't fail the
download; `check-data` reports it as a problem.

A full `--status inactive` history download adds delisted stocks to the same group if at least half of their
last 52 weekly closes equal those of a listed stock, or of a delisted one that traded longer. This search
covers the whole history and stocks of any size, but leaves stocks still in the $1.5B+ universe to the nightly search.

```sql
SELECT ticker_code, created_at FROM turtle.ticker_group WHERE code = 'renamed' ORDER BY created_at DESC;
```

## download-sec-reports

Downloads the SEC company reports (10-Q and 10-K) behind the two company checks that `signal-runner` and
`scripts/qullamaggie-signals-v4.py` show next to each signal:

- **Cash 12m** — operating cash flow of the last 12 months; passes above zero
- **Shares 1y** — growth of the average share count over a year; passes below 5%. A merger paid in shares or a
  recent IPO raises it too
- **Checks** — how many of the two pass; `--` if either is unknown

They come from the newest report filed **before** the signal date. `QullamaggieStrategy` only gives a signal if both
pass, and stops with an error if the stored reports are missing or end more than 30 days before the scanned period does. The pair was picked by looking at past results, so only new
signals can show whether it helps.

```bash
uv run download-sec-reports
```

It needs `SEC_USER_AGENT="<name> <email>"` in the environment: the SEC refuses requests without a contact.

The source is the SEC's own [bulk file](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)
of about 1.4 GB, rebuilt every night. Every run downloads it in full and keeps about 5 MB in `.cache/sec-reports/`, on
each machine separately. The weekly download job runs this on the VPS every Sunday, so a report can be up to a week
late. The command logs the newest filing date, and the signal report prints it.

**Unknown (`--`)** means the company files no 10-Q or 10-K, as is usual for foreign ones, or its newest stored report
is more than 135 days old, so that a newer one must be missing from the data.

**Old SEC numbers.** A company that gets a new holding company mostly gets a new SEC number, and its older reports stay
under the old one. `turtlex/service/company_report_service.csv` lists the old numbers of 81 companies, so that their
checks don't go unknown for up to a year, and `download-sec-reports` reads both as one. A new case has to be added by
hand, with the last filing date to read from the old number.

The command also stores the SEC's company number (CIK) of every current ticker in `turtle.ticker.cik`; the
checks don't read it yet. A delisted
stock drops off the SEC's ticker list but keeps the number it has. If its code goes to another company, the number is
cleared; `match-delisted-cik.py` can then find it again for the old company's `_old` code.

## match-delisted-cik

`scripts/match-delisted-cik.py` fills `turtle.ticker.cik` for stocks delisted before the column existed. It looks their
names up in the SEC's list of all current and former company names, and accepts the one company of that name whose last
10-Q or 10-K was filed around the last trading day. If several companies fit, or the one that fits has another ticker
today, the stock is listed as unclear and left empty. Run `download-sec-reports` first.

Run it against production: the local mirror has only five years of bars, and `update-local-db.sh` replaces its tickers.

```bash
# Dry run: print the matches
ACTIVE_PROFILE=hetzner-db uv run scripts/match-delisted-cik.py

# Store them
ACTIVE_PROFILE=hetzner-db uv run scripts/match-delisted-cik.py --apply
```

Tested on 2026-12-31: of 4,164 listed stocks it matched, whose number is known, 16 (0.4%) were wrong, mostly trusts and
utilities with a subsidiary of the same name. It finds about half of the stocks delisted since mid-2010. The others are
mostly foreign companies and funds without a 10-Q, or companies that went on reporting under a new name.

## repair-daily-bars

`scripts/repair-daily-bars.py` rebuilds the history of tickers for which EODHD serves the wrong prices,
from the ticker's former code or from the local database. Each case is an entry in `REPAIRS`.

```bash
# Dry run: print what would change
ACTIVE_PROFILE=hetzner-db uv run scripts/repair-daily-bars.py

# Write one ticker
ACTIVE_PROFILE=hetzner-db uv run scripts/repair-daily-bars.py --ticker AZN.US --apply
```

## signal-runner

The `signal-runner` console script scans the strategy's ticker universe and lists all signals in a date range. Architecture and flow diagrams are in [signal_runner.md](signal_runner.md).

**Usage:**

```bash
# Scan all symbols for signals on a given day
uv run signal-runner --start-date 2024-06-01 --end-date 2024-06-01

# Limit the universe scan size
uv run signal-runner --start-date 2024-06-01 --end-date 2024-06-01 --max-tickers 500

# Use a different strategy
uv run signal-runner --start-date 2024-06-01 --end-date 2024-06-01 --trading-strategy mars

# Show only signals with a ranking of at least 44
uv run signal-runner --start-date 2024-06-01 --end-date 2024-06-01 --min-signal-ranking 44

# Store a run in turtle.signal under a variant label. Use a multi-day window: a signal on the
# window's last bar has no next bar yet, so its next_open stays empty until a later --end-date covers it
uv run signal-runner --start-date 2024-06-01 --end-date 2024-06-30 --persist --persist-label bk50d_s20_v3.0
```

**Options:**

- `--start-date` / `--end-date` — Date range (required)
- `--trading-strategy` — `darvas_box`, `mars`, `momentum`, `qullamaggie` (default: `qullamaggie`)
- `--ranking-strategy` — `momentum`, `volume_momentum`, `breakout_quality`, `qullamaggie` (default: `qullamaggie`)
- `--trading-param KEY=VALUE` — Override a trading-strategy constructor parameter, e.g. `--trading-param sma_thresh=0.20` (repeatable)
- `--min-signal-ranking` — Drop signals scoring below this ranking (default: 0, keep all). The reference algorithm keeps all; the count kept is logged at INFO
- `--persist` — Write every emitted signal to `turtle.signal` (default: off). Requires a strategy that reports the signal-date close, which today means `qullamaggie`; anything else raises a descriptive `ValueError` after the scan and before the write. A scan that emits no signals writes nothing and logs a warning, whatever the strategy
- `--persist-label LABEL` — Value stored in `turtle.signal.trading_strategy`, e.g. `bk50d_s20_v3.0` (default: the `--trading-strategy` name). Ignored without `--persist`
- `--max-tickers` — Maximum symbols to scan (default: all)
- `--verbose` — Enable detailed logging

**Persistence:**

`--persist` upserts into `turtle.signal`, keyed on `(trading_strategy, symbol, signal_date)`. It
writes **before** the `--min-signal-ranking` gate is applied, so the gate only ever narrows the
printed table — readers apply their own threshold, and a gated write would destroy rows nothing can
recover without a full rescan. `--persist-label` is what keeps the s12/s16/s20 variants of one
strategy from overwriting each other, since they share a `--trading-strategy` name.

Re-running the same window upserts the same rows rather than duplicating them, deliberately
rewriting `ranking`, `ranking_strategy` and `signal_close`. `parameters` is rewritten by the latest run
except for `next_open` and the company checks (`cash_flow_12m`, `share_growth_1y`, `cash_flow_ok`, `no_dilution_ok`,
`report_filed`), which are carried over when the new run does not have them.

That matters for `next_open`, which is absent for a signal on the window's last bar because no
later bar has been loaded. A run whose `--end-date` is later fills it in — provided its
`--start-date` still covers the older signal date; otherwise the row is never revisited and
`next_open` stays empty. The merge is what stops the reverse: a re-run with a *narrower* `--end-date` would otherwise delete a
`next_open` an earlier, wider run had already stored.

Row counts are stable when the same window is re-run; `modified_at` is not — the upsert rewrites every row it
carries, so use `created_at` for first-seen.

**Output:**

One fixed-width row per signal, sorted by date then ticker: identity, the signal-date
indicators, the [company checks](#download-sec-reports), then ranking and the two prices.

```text
Date       │ Symbol │ Sector                 │ %abv SMA50 │   ADR% │ ADR_CHG │ VOL_DRY │  RSI14 │    TR% │  ROC252% │  Cash 12m │ Shares 1y │ Checks │ Ranking │  Signal $ │ Next Open $
2026-06-01 │ FA.US  │ Industrials            │     +30.8% │   5.4% │    0.83 │    0.62 │   50.5 │   7.4% │    +0.2% │    +$225M │     +0.7% │    2/2 │      75 │     17.07 │       17.15
```

The seven indicator columns carry the value each column holds on the signal-date row (most are
computed from prior-day data — see `QullamaggieStrategy.calculate_indicators_pl`) and share their
layout with the signal table of `scripts/qullamaggie-signals-v4.py`. `Sector` comes from `turtle.company`. Every
signal is listed unless `--min-signal-ranking` is passed.

`Signal $` is the signal date's **raw** close — the bar every filter was evaluated on, already
closed by the time the signal appears. `Next Open $` is the following bar's raw open, the first
price the signal could actually be acted on, and is blank when no later bar has been loaded: for
the newest signals that means the market has not opened again yet, but note the window ends at
`--end-date`, so a historical end date leaves its final day blank too. The backtest fills at this
same open scaled by that bar's `adjusted_close / close`, so the two agree only while no split or
dividend has intervened.

Only `qullamaggie` fills these columns. `darvas_box`, `mars` and `momentum` emit a bare signal, so
for them the indicators and both prices render `--` and only `Date`, `Symbol`, `Sector` and
`Ranking` populate.

## backtest-runner

The `backtest-runner` console script provides comprehensive backtesting capabilities by combining signal generation with exit strategy analysis. It runs complete signal-to-exit backtests using configurable trading and exit strategies.

**Key Features:**

- Complete signal-to-exit backtesting workflow
- Multiple trading strategies (Darvas Box, Mars, Momentum, Qullamaggie)
- Multiple exit strategies (Buy and Hold, Profit/Loss, EMA, MACD, ATR, Trailing Percentage Loss)
- Configurable ranking strategies
- Flexible ticker selection and limiting
- Multiple analysis modes (list, signal, top)
- Comprehensive signal processing with benchmark comparisons

**Usage:**

```bash
# Basic backtest with Darvas Box strategy and EMA exit
uv run backtest-runner --start-date 2024-01-01 --end-date 2024-01-31 --trading-strategy darvas_box --exit-strategy ema

# Test specific tickers with ATR exit strategy
uv run backtest-runner --start-date 2024-01-01 --end-date 2024-01-31 --tickers AAPL MSFT NVDA --exit-strategy atr --verbose

# Mars strategy with profit/loss exits and limited ticker count
uv run backtest-runner --start-date 2024-02-01 --end-date 2024-02-29 --trading-strategy mars --exit-strategy profit_loss --max-tickers 50

# Top 20 signals mode with MACD exits
uv run backtest-runner --start-date 2024-01-15 --end-date 2024-01-15 --mode top --exit-strategy macd
```

**Required Options:**

- `--start-date` - Start date for analysis (YYYY-MM-DD format)
- `--end-date` - End date for analysis (YYYY-MM-DD format)

**Optional Parameters:**

- `--tickers` - Space-separated list of specific ticker symbols to test
- `--trading-strategy` - Signal generation strategy (default: qullamaggie)
  - `darvas_box` - Darvas Box trend-following strategy
  - `mars` - Mars momentum strategy (@marsrides)
  - `momentum` - Traditional momentum strategy
  - `qullamaggie` (default) - Qullamaggie-style 50-day-high breakout strategy
- `--exit-strategy` - Exit timing strategy (default: buy_and_hold)
  - `buy_and_hold` - Hold for a fixed number of calendar days (default 30)
  - `profit_loss` - Exit on profit target or stop loss
  - `ema` - Exit when price closes below EMA
  - `macd` - Exit on MACD bearish signals
  - `atr` - Volatility-based stop losses using ATR
  - `trailing_percentage_loss` - Trailing stop set as a fixed percentage below the running max close
- `--exit-param KEY=VALUE` - Override an exit-strategy parameter, e.g. `--exit-param profit_target=15` (repeatable)
- `--ranking-strategy` - Signal ranking method (default: qullamaggie)
  - `momentum` - Momentum-based ranking
  - `volume_momentum` - Volume-weighted momentum ranking
  - `breakout_quality` - Breakout event strength ranking
  - `qullamaggie` (default) - Cohort-derived Sortino ranking for Qullamaggie breakouts
- `--trading-param KEY=VALUE` - Override a trading-strategy constructor parameter, e.g. `--trading-param sma_thresh=0.20` (repeatable)
- `--max-tickers` - Maximum number of tickers to test (default: all)
- `--mode` - Analysis mode (default: list)
  - `list` - Get all tickers with signals in date range
  - `signal` - Check specific ticker signals
  - `top` - Get top 20 signals for the period
- `--verbose` - Enable detailed logging output

**Exit Strategy Details:**

- **Buy and Hold**: Hold for a fixed holding period (default 30 calendar days), selling at the first bar on/after the cutoff
- **Profit/Loss**: Configurable profit targets and stop losses with early exit
- **EMA**: Technical analysis exit when price closes below exponential moving average
- **MACD**: Exit based on MACD indicator bearish crossovers
- **ATR**: Volatility-adjusted stop losses using Average True Range multipliers
- **Trailing Percentage Loss**: Trailing stop set as a fixed percentage below the running maximum close price; stop only moves up, never down

**Output:**

- Signal processing results with entry/exit analysis
- Return calculations for individual positions
- Benchmark comparisons against QQQ and SPY indices
- Detailed logging of signal analysis workflow

## portfolio-runner

The `portfolio-runner` console script provides sophisticated portfolio-level backtesting using the PortfolioService class. It simulates realistic trading with capital constraints, position sizing, and daily portfolio management across multiple strategies and time periods.

**Key Features:**

- **Realistic Portfolio Simulation**: Daily trading simulation with capital constraints and position overlap management
- **Multi-Strategy Support**: Configurable trading, exit, and ranking strategies
- **Risk Management**: Position sizing as a configurable fraction of portfolio value
- **Performance Analytics**: Printed trade summary and equity-curve metrics (CAGR, Sharpe, Sortino, drawdowns, yearly returns)
- **Flexible Universe**: Support for specific tickers or full symbol database
- **Benchmark Analysis**: Automatic comparison against SPY, QQQ, or custom benchmarks
- **Signal Quality Control**: Ranking threshold filtering for high-quality entries only

**Strategy Options:**

**Trading Strategies:**

- `darvas_box` - Darvas Box trend-following strategy
- `mars` - Mars momentum strategy (@marsrides)
- `momentum` - Traditional momentum strategy
- `qullamaggie` - Qullamaggie-style 50-day-high breakout strategy

**Exit Strategies:**

- `buy_and_hold` (default) - Hold for a fixed number of calendar days (default 30)
- `profit_loss` - Exit on profit targets or stop losses
- `ema` - Exit when price closes below exponential moving average
- `macd` - Exit on MACD bearish signals
- `atr` - Volatility-based stop losses using Average True Range
- `trailing_percentage_loss` - Trailing stop set as a fixed percentage below the running max close

**Ranking Strategies:**

- `momentum` - Momentum-based signal ranking
- `volume_momentum` - Volume-weighted momentum ranking
- `breakout_quality` - Breakout event strength ranking
- `qullamaggie` - Cohort-derived Sortino ranking for Qullamaggie breakouts

**Usage:**

```bash
# Basic portfolio backtest with default settings
uv run portfolio-runner --start-date 2024-01-01 --end-date 2024-12-31

# Advanced backtest with custom parameters
uv run portfolio-runner \
    --start-date 2024-01-01 --end-date 2024-12-31 \
    --trading-strategy mars --exit-strategy profit_loss \
    --initial-capital 50000 --min-signal-ranking 80 --verbose

# Test specific ticker universe
uv run portfolio-runner \
    --start-date 2024-01-01 --end-date 2024-06-30 \
    --tickers AAPL MSFT GOOGL AMZN NVDA \
    --trading-strategy darvas_box --exit-strategy atr \
    --position-size-pct 0.05 --verbose

# High-ranking signals only, compared against a custom benchmark
uv run portfolio-runner \
    --start-date 2024-01-01 --end-date 2024-12-31 \
    --min-signal-ranking 85 --max-tickers 500 \
    --benchmark-ticker SPY.US
```

**Required Options:**

- `--start-date` - Start date for backtest (YYYY-MM-DD format)
- `--end-date` - End date for backtest (YYYY-MM-DD format)

**Strategy Configuration:**

- `--trading-strategy` - Trading strategy: darvas_box, mars, momentum, qullamaggie (default: qullamaggie)
- `--exit-strategy` - Exit strategy: buy_and_hold, profit_loss, ema, macd, atr, trailing_percentage_loss (default: buy_and_hold)
- `--exit-param KEY=VALUE` - Override an exit-strategy parameter, e.g. `--exit-param holding_days=365` (repeatable)
- `--ranking-strategy` - Ranking strategy: momentum, volume_momentum, breakout_quality, qullamaggie (default: qullamaggie)
- `--trading-param KEY=VALUE` - Override a trading-strategy constructor parameter, e.g. `--trading-param sma_thresh=0.20` (repeatable)

**Portfolio Parameters:**

- `--initial-capital` - Starting capital amount (default: 30000.0)
- `--position-size-pct` - Fraction of portfolio value per position, compounding as the portfolio grows (default: 0.04 = 4%)
- `--min-signal-ranking` - Minimum signal ranking threshold 0-100 (default: 0, keep all)

**Universe Selection:**

- `--max-tickers` - Maximum number of tickers from database (default: all)
- `--tickers` - Specific ticker symbols to test (space-separated list)
- `--benchmark-ticker` - Symbol the portfolio's equity curve is compared against, in database convention with the `.US` suffix; its bars also set the trading calendar (default: `QQQ.US`)

**Output and Analysis:**

- `--verbose` - Enable detailed logging output

**Portfolio Management Process:**

1. **Daily Snapshots**: Records portfolio state each trading day
2. **Exit Processing**: Closes positions that reach scheduled exit dates
3. **Signal Generation**: Scans universe for new trading opportunities
4. **Quality Filtering**: Applies ranking threshold and avoids duplicate positions
5. **Position Sizing**: Calculates optimal position sizes within constraints
6. **Entry Execution**: Opens new positions with available capital
7. **Price Updates**: Marks existing positions to market daily

**Performance Analytics:**

- **Daily Portfolio Values**: Cash, positions, and total portfolio value tracking
- **Trade Analysis**: Individual trade performance with entry/exit details
- **Risk Metrics**: Drawdown analysis and risk-adjusted returns
- **Benchmark Comparison**: Performance vs. market indices
- **Position Management**: Analysis of position sizing and capital utilization

**Advantages over Simple Backtesting:**

- **Capital Realism**: Cannot allocate more money than available
- **Position Overlap Control**: Prevents duplicate positions in same stock
- **Signal Quality Filter**: Only trades high-ranking signals above threshold
- **Risk Management**: Built-in position sizing and concentration limits
- **Performance Tracking**: Complete portfolio analytics and reporting
- **Market Simulation**: Realistic trading constraints and cash flow management

**Example Workflows:**

**Strategy Comparison:**

```bash
# Test different trading strategies with same exit logic
uv run portfolio-runner --start-date 2024-01-01 --end-date 2024-12-31 --trading-strategy darvas_box
uv run portfolio-runner --start-date 2024-01-01 --end-date 2024-12-31 --trading-strategy mars
uv run portfolio-runner --start-date 2024-01-01 --end-date 2024-12-31 --trading-strategy momentum
```

**Exit Strategy Analysis:**

```bash
# Compare exit strategies with same trading approach
uv run portfolio-runner --start-date 2024-01-01 --end-date 2024-12-31 --exit-strategy buy_and_hold
uv run portfolio-runner --start-date 2024-01-01 --end-date 2024-12-31 --exit-strategy atr
uv run portfolio-runner --start-date 2024-01-01 --end-date 2024-12-31 --exit-strategy ema
```

**Risk Management Testing:**

```bash
# Test different position sizing and signal quality thresholds
uv run portfolio-runner --start-date 2024-01-01 --end-date 2024-12-31 --min-signal-ranking 60 --position-size-pct 0.02
uv run portfolio-runner --start-date 2024-01-01 --end-date 2024-12-31 --min-signal-ranking 90 --position-size-pct 0.08
```

## snapshot-company

The `snapshot-company` console script copies the current `turtle.company` rows into `turtle.company_history`, stamping them with `snapshot_date` set to the last day of the previous month. Intended to run on the 1st of each month via `deploy/snapshot_company.timer`. The operation is idempotent — running it twice for the same month skips the second write.

**Usage:**

```bash
# Take this month's snapshot
uv run snapshot-company
```

**Options:**

- `--verbose` — Enable detailed logging

## check-data

The `check-data` console script checks last night's download and the database backup. It only reads and reports; it never changes a price. `deploy/check-data.timer` runs it every day at 06:30, after the download and the backup. It looks at stocks of $1.5B+, not at the smaller ones that the strategy has also scanned since 2027-01-01.

It continues where the last check of an earlier day stopped, so a missed night is made up for and nothing is listed twice when there is no new trading day. A second run on the same day repeats the findings.

**Problems** make the run fail (exit code 1, `failed` in `turtle.job_runs`):

- no full `download-eodhd-data --data history` run up to yesterday or today succeeded since midnight. This reads `turtle.job_runs`, so where `[job_runs]` is disabled it is always reported
- that download got no bars for more than 15% of its tickers; about 7% are delisted and normally return none
- the [renamed ticker](#renamed-tickers) search after that download failed
- the newest bars are more than 4 days old, or fewer than 95% of the usual number of stocks have a bar on the newest day
- the newest backup is missing, unreadable or from before midnight

**Lines to review** are unusual but often right, and don't fail the run:

- one-day moves over 30%, about one every other night; for a stock whose adjusted prices were rescaled by more than 10%, over the last 45 days
- stocks whose adjusted or raw prices were rescaled by more than 10%, with the factor
- tickers whose download failed or was refused. Those outside the universe are only counted; `parameters->'history'` of the download's row in `turtle.job_runs` has them all
- stocks with no bar for three trading days, usually a merger or delisting
- no bars for the last weekday, usually a market holiday

**Usage:**

```bash
uv run check-data

# Also check the backup (needs rclone)
uv run check-data --backup-remote hetzner-backup:turtle/daily
```

**Options:**

- `--backup-remote REMOTE:PATH` — rclone path of the daily backups. Default: don't check the backup
- `--verbose` — Enable detailed logging

Findings of the last week:

```sql
SELECT start_at::date, status, parameters->'result'->'problems' AS problems, parameters->'result'->'review' AS review
FROM turtle.job_runs WHERE name = 'check-data' AND start_at > now() - interval '7 days' ORDER BY start_at DESC;
```

## lightyear-import

The `lightyear-import` console script parses every `*.csv` account statement in a drop folder and stores the real Buy/Sell executions in `turtle.lightyear_transaction`, giving the repo a durable ledger of what is actually held. Files are left in place. Only rows whose `Type` is `Buy` or `Sell`, whose `CCY` is `USD`, and whose `TICKER.US` code is a member of the named `turtle.ticker_group` are imported — the currency rule is what keeps a EUR sale of an Amsterdam listing from being recorded as a sale of the same-named US ADR. `Dividend` and `Conversion` rows are parsed and skipped.

The `reference` column is the unique key and inserts use `ON CONFLICT DO NOTHING`, so re-importing overlapping statements never double-counts. A second run over an unchanged folder reports 0 inserted.

After inserting, every run links each stored buy whose `signal_id` is still NULL to the `turtle.signal` row it was most plausibly bought off: same symbol, `signal_date` within the 30 calendar days strictly before the buy, newest first, then highest ranking. No ranking gate is applied, so a buy off a low-ranked signal still links. Because it covers all unlinked buys, not just this run's inserts, a buy imported before `signal-runner --persist` stored its signal is linked by the next import. Sells are never linked. The summary line reports the count as `buys linked to a signal`.

The ticker group is a watchlist. A trade imported with `--activity … --confirm` (below) adds its ticker; the CSV import never writes the group. Seed it with SQL before the first run, or every row is silently dropped:

```sql
INSERT INTO turtle.ticker_group (code, ticker_code)
VALUES ('lightyear', 'DUOL.US'), ('lightyear', 'PRGS.US')
ON CONFLICT DO NOTHING;
```

An empty group aborts the run with an error rather than reporting a misleading "0 inserted". A *single* symbol missing from the group is named in a `WARNING` — check that warning before concluding the parser dropped something.

A damaged statement fails in isolation: the file is named with its offending row, **nothing from that file is stored** (the insert happens once, after the whole file parses), and the remaining files still import. The run exits `1` so the failure cannot pass unnoticed, but the summary for the healthy files is printed first. Malformed headers, truncated rows, unparseable dates and non-numeric amounts are all caught this way; a UTF-8 BOM is tolerated.

**Usage:**

```bash
# Download the statement from Lightyear, drop it in, then:
mkdir -p data/lightyear
uv run lightyear-import

# Scan a different folder against a different watchlist
uv run lightyear-import --folder /path/to/statements --ticker-group lightyear
```

**Options:**

- `--folder PATH` — Folder to scan for `*.csv` statements (default: `data/lightyear`)
- `--ticker-group CODE` — `turtle.ticker_group` code listing held symbols (default: `lightyear`)
- `--activity FILE` — List the trades of a saved `listActivity` response instead of importing CSVs; stores nothing
- `--symbol SYMBOL` and `--date YYYY-MM-DD` — With `--activity`: list only that trade (UTC date), signal or not
- `--confirm REF [REF…]` — With `--activity`: store the trades with these references
- `--verbose` — Enable detailed logging

### Importing over MCP

The `/lightyear-import` skill replaces the CSV download: it saves the response of the Lightyear MCP tool `listActivity`, previews it with `--activity`, asks which trades to import and stores those with `--confirm`.

- **Which trades are proposed:** a buy with a `turtle.signal` row in the 30 days before it (the same window that links signals), and a sell of a symbol with an earlier imported buy. The rest are listed as `SKIPPED` and can still be confirmed. The ticker group is not used as a filter here; every confirmed ticker is added to it.
- **Duplicates:** MCP returns no `OR-` reference, so rows get a generated `MCP-` one. A trade counts as stored if symbol, side, quantity and time to the second match a stored row, and the CSV import skips trades already stored over MCP. A trade the statement splits over several rows would not be recognised.
- **Orders from a draft or plan** are unpacked, since Lightyear does not list them on their own. An order that is partly filled but not complete, or with amounts in another currency than its price, is skipped with a warning.
- **Checks:** an order whose quantity, price, value, fees and total contradict each other fails the whole file, as does a response with more pages. `fee` is the sum of all fees, `tax` is 0.

`data/lightyear/` is gitignored: statements are personal financial records. `docs/specs/lightyear-example.csv` is an anonymised fixture of the format.

## update-local-db.sh

`scripts/update-local-db.sh` refreshes the local Docker Postgres from the Hetzner VPS over Tailscale. The VPS is the authoritative copy — its timers run the EODHD downloads — so this pulls its tables back down instead of downloading locally, which would spend API quota twice. It is a plain shell script, not a console script, so it does not record a `turtle.job_runs` row.

It mirrors `company`, `company_history`, `exchange`, `signal`, `lightyear_transaction`, `ticker` and `ticker_group` in full, and `daily_bars` for the last `BARS_YEARS` years. Each table is truncated and refilled in a single transaction, so upstream deletions propagate and a dropped stream rolls back to the old contents; row counts are then checked against the VPS. The VPS side is read-only — every statement sent there is a `SELECT` or `\copy … TO STDOUT`.

**Usage:**

```bash
# Last 5 years of bars, every other table in full
scripts/update-local-db.sh

# Widen the daily_bars window
BARS_YEARS=10 scripts/update-local-db.sh
```

**Environment:**

- `DB_APP_PASSWORD` — the VPS's `app_user` password (required)
- `BARS_YEARS` — years of `daily_bars` to keep (default: `5`)
- `REMOTE_HOST`, `REMOTE_USER`, `REMOTE_DB`, `CONTAINER`, `LOCAL_USER`, `LOCAL_DB` — connection overrides (defaults: `hetzner`, `app_user`, `trading`, `turtledb`, `postgres`, `trading`)

Requires a running `turtledb` container (`docker-compose up -d`). If the VPS is unreachable after a server reboot, Postgres there likely bound before the Tailscale IP existed — `systemctl restart postgresql` on the VPS. A column mismatch aborts before anything is copied; run `uv run alembic upgrade head` on the side that is behind (never under `ACTIVE_PROFILE=hetzner-db`, which would migrate production).

This is a mirror, not a merge:

- Bars older than the window are deleted locally, not kept. Re-run with a wider `BARS_YEARS` to pull deep history back.
- `signal` is cleared with `DELETE`, not `TRUNCATE`, because `lightyear_transaction.signal_id` references it. The foreign key's `ON DELETE SET NULL` only blanks the links until `lightyear_transaction` is refilled straight after, and the identity sequence is reset to the copied ids so a local `signal-runner --persist` keeps working.
- `lightyear_transaction` is replaced wholesale, so a statement imported only locally is lost. Import statements on the VPS, or re-run `uv run lightyear-import` locally afterwards.
