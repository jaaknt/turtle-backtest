# Turtle Strategy Backtester

Python library to backtest different trading strategies with US stocks

## Features

- Download all relevant data from EODHD API (exchanges, tickers, company fundamentals, OHLCV history)
- Trading strategies: Qullamaggie, Darvas Box, Mars, Momentum
- Exit strategies: Buy and Hold, Profit/Loss, EMA, MACD, ATR, Trailing Percentage Loss
- Ranking strategies: Qullamaggie, Momentum, Volume Momentum, Breakout Quality
- Single-ticker backtesting with benchmark comparison
- Portfolio-level backtesting with capital constraints and position sizing
- Equity-curve analytics (CAGR, Sharpe, Sortino, drawdowns) against a benchmark

## Installation

```bash
# Install uv if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv sync --extra lint

# Enable the check-only pre-commit hook (ruff, ruff format check, mypy), once per clone
git config core.hooksPath .githooks

# Activate python virtualenv in bash
source ./.venv/bin/activate
```

## Development

```bash
# Start PostgreSQL database
docker-compose up -d

# Apply database migrations
uv run alembic upgrade head
```

## Download Data

### EODHD Exchange Data

To download exchange data from EODHD, you first need to configure your EODHD API key.

1. **Configure API Keys and secrets**
    Copy .env.example -> .env and add your database password and EODHD Api key.

    ```text
    DB_PASSWORD=
    EODHD_API_KEY=
    ```

    Leave `ACTIVE_PROFILE` unset on a dev machine — that gives the localhost defaults in
    `config/settings.toml`. A profile names the machine you are running on: the VPS sets
    `ACTIVE_PROFILE=hetzner`, which layers `config/settings-hetzner.toml` on top to switch
    job-run logging on.

2. **Run the Download Script:**
    Run the `download-eodhd-data` command to fetch and store exchange data in your local PostgreSQL database:

    ```bash
    uv run download-eodhd-data --data exchange
    ```

    This script will fetch the latest list of exchanges and upsert them into the `turtle.exchange` table.

### Downloading Data

Use the `download-eodhd-data` command for bulk data downloads:

```bash
# Download US ticker list
uv run download-eodhd-data --data us_ticker

# Download historical data with a ticker limit (useful for testing)
uv run download-eodhd-data --data history --ticker-limit 10

# Download historical data for a specific date range
uv run download-eodhd-data --data history --start-date 2024-01-01 --end-date 2024-12-31
```

**Data Sources:**

- **Symbol lists**: EODHD API
- **Company fundamentals**: EODHD API
- **OHLCV historical data**: EODHD API

## Strategy Testing

For comprehensive strategy analysis and performance testing, use the command-line scripts:

- **`signal-runner`** (console script) - Scan the ticker universe and list trading signals for a date range
- **`backtest-runner`** (console script) - Complete signal-to-exit backtesting with configurable strategies
- **`portfolio-runner`** (console script) - Portfolio-level backtesting with capital constraints
- **`download-sec-reports`** (console script) - Download the SEC reports behind the company checks of each signal
- **`check-data`** (console script) - Nightly check of the downloaded prices and the database backup

See [docs/scripts.md](docs/scripts.md) for complete documentation, usage examples, and all available options.

## Research

The reference strategy is `bk50d_s20_v3.5`: a 20-day-high breakout at least 20% above the 50-day
SMA, of a stock that trades at least $30M a day and is up less than 200% in 12 months, and a company with positive cash flow and no dilution, entered at the next day's adjusted open and held for 366
calendar days. See the [rules and results](docs/research/baseline-v3.md).

**It isn't proven to beat SPY:** the two company checks, the traded value limits, the 20-day high and the 12-month return limit were chosen, and the price limit was dropped, after seeing past results. The
[earlier results](docs/research/archive-v2/result-qullamaggie-backtest-v4.md) of v2.0 are far too optimistic, because they
leave out delisted companies; see the [summary](docs/research/summary-delisted-stocks.md).

Studies live in `scripts/` and can load millions of rows, so run them with a memory cap:

```bash
systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 uv run scripts/<name>.py
```

## Services

For detailed information about the core service classes that provide the business logic layer, see [docs/service.md](docs/service.md).

## Deployment

For a guide on deploying to a Hetzner VPS (server sizing, PostgreSQL setup, systemd timers, backups), see [docs/implementation.md](docs/implementation.md).

## Architecture & Design Decisions

### Layered Architecture

```text
scripts/               ← Research studies
turtlex/cli/           ← CLI entry points (argparse, asyncio.run)
turtlex/service/       ← Business logic orchestration
turtlex/strategy/trading/         ← Trading signal strategies
turtlex/strategy/exit/           ← Exit strategies
turtlex/strategy/ranking/        ← Signal ranking strategies
turtlex/portfolio/      ← Multi-position portfolio management
turtlex/backtest/       ← Backtesting engine
turtlex/research/       ← Whole-universe signals, delisted stocks, portfolio simulation
turtlex/repository/   ← Repository pattern (all SQL lives here)
turtlex/model.py        ← Domain model dataclasses
turtlex/client/        ← External API clients (async)
turtlex/config/         ← Configuration loading
turtlex/common/         ← Shared utilities (iso_date_type)
turtlex/strategy/factory.py    ← Strategy factory functions (string → class mapping for CLI)
```

### Key Design Patterns

**Strategy Pattern** — All pluggable behaviours (signals, exits, rankings) implement a shared abstract base class. Services depend on the abstract type; concrete implementations are swapped at runtime. See `turtlex/strategy/trading/base.py` and `turtlex/strategy/trading/darvas_box.py`.

**Repository Pattern** — All database access is isolated in `turtlex/repository/`. No SQL outside this layer. `query/` holds the sync `Engine` reads for analysis; `ingest/` holds the ingest paths' reads and writes, async (`AsyncSession`) for EODHD downloads and sync for the Lightyear importer, signal persistence and job runs.

**Dependency Injection** — All dependencies flow through constructors. The connection pool is built once in `Settings.from_toml()` and passed explicitly through `Service → Repo`. No globals or service locators.

**Configuration via Factory Method** — `Settings.from_toml()` is the single entry point for all config. It loads `config/settings.toml`, deep-merges the `config/settings-<ACTIVE_PROFILE>.toml` overlay if that variable is set, validates required environment variables (raises `ValueError` if missing — secrets are never read from TOML), and builds the connection pool.

### Async Boundary

External API clients (`turtlex/client/`) are `async`/`await` using `httpx.AsyncClient`. Services that need concurrent API requests use `asyncio.gather`. The EODHD ingest repositories are async too. **Everything outside the download path is synchronous**: query repositories, strategies, backtesting and portfolio logic. `download-eodhd-data` enters async code through `asyncio.run()`.

### Domain Models

- **Dataclasses** for all internal domain objects (`Signal`, `Trade`, `Position`). Computed fields use `@property`; no setters.
- **Pydantic `BaseModel`** only for external API responses where field aliasing is needed (e.g. `Exchange`, `Ticker` in `turtlex/schema/`).

### Database

PostgreSQL via SQLAlchemy — async `AsyncSession` for EODHD downloads, sync `Engine` for everything else. All tables live in the `turtle` schema. Table definitions in `turtlex/repository/tables.py`. Migrations managed by Alembic in standalone mode with raw SQL (`db/migrations/versions/`).

### Adding a New Strategy

1. Create `turtlex/strategy/trading/my_strategy.py` extending `TradingStrategy`
2. Implement `_get_polars_signals(ticker, start_date) -> list[Signal]`, reading the bars from `self.pl_df`
3. Register in `turtlex/strategy/factory.py` (`TRADING_STRATEGIES` dict)
4. Add tests in `tests/strategy/trading/test_my_strategy.py`
