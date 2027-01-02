# Design: delisted tickers, stock splits and point-in-time quarterly fundamentals

> **Status:** reviewed 2026-12-26; Part A (delisted stocks) is being implemented, step A1 first.
> Part B (fundamentals) waits for the result of A4. Incorporates live read-only probe results against
> EODHD's active/delisted US symbol lists, delisted EOD bars, `/api/splits/`, demo fundamentals
> (`AAPL.US`, `MCD.US`, `MSFT.US`), and the bars of 1,200 randomly chosen delisted stocks.

## Context

Two structural data gaps limit the research studies in `scripts/`:

1. **Market-cap look-ahead bias.** `DailyBarsQueryRepository.get_qualified_universe_bars_pl()`
   filters the universe on `turtle.company.market_cap >= 1.5B`, which is a *current* snapshot with
   no pre-2026 history (`turtle.company_history` only began monthly snapshots in June 2026). Every
   historical study therefore selects 2015–2025 trades using 2026 market caps, and
   `docs/research/archive-v2/result-qullamaggie-cohorts-market-cap.md` had to be marked descriptive-only.
2. **Survivorship bias.** Until step A1, every row in `turtle.ticker` was active, `EodhdApiClient`
   never requested `delisted=1`, and `TickerRepository.fetch_us_downloadable_tickers()` inner-joins
   `turtle.company` (populated via `us-quote-delayed`, which returns nothing for delisted tickers). Delisted stocks such as `TWTR`,
   `ATVI`, `SIVB`, `FRC`, `WFM`, `LNKD` and `CELG` had no bars and no sectors in the database.

In addition, we want **point-in-time (PIT) quarterly revenue** so we can test revenue-growth and
acceleration cohorts on the baseline `bk50d_s12_v2.0` strategy (`s16`/`s20` alongside) using the
provider evaluation in [us-fundamentals-api-analysis.html](../research/us-fundamentals-api-analysis.html).

### Live EODHD probe findings (2026-12-24)

Before writing migrations or paying for a Fundamentals burst, we probed EODHD live:

1. **`outstandingShares::quarterly` is split-adjusted to today.**
   Testing `AAPL.US` (7:1 split 2014-06-09, 4:1 split 2020-08-31 = 28x) and `MCD.US` (no splits
   since 1999, heavy dividends) proved that both naive market-cap formulas fail:
   - `shares * daily_bars.close` overstates `AAPL.US` on 2014-03-31 by **28x** ($13,218B vs real
     $472.1B).
   - `shares * daily_bars.adjusted_close` understates `MCD.US` on 2010-12-31 by **-35%** ($51.7B vs
     real $79.6B) and `AAPL.US` by **-16%** ($251.9B vs real $301.0B) because `adjusted_close`
     adjusts for dividends as well as splits.
   - **Fix:** `/api/splits/{TICKER}.US` returns HTTP 200 on the existing $19.99/mo EOD plan for both
     active (`AAPL`, `MCD`, `MSFT`) and delisted (`TWTR`, `CELG`) stocks. Storing splits in
     `turtle.stock_split` lets us compute exact unadjusted shares and exact daily PIT market cap.
2. **Delisted US tickers have no duplicate codes and full OHLCV works today.**
   - Active US list: 50,226 rows (5,598 `Common Stock` on `US_EXCHANGES`).
   - Delisted US list (`delisted=1`): 61,198 rows (**16,706** `Common Stock` on `US_EXCHANGES`:
     NASDAQ 10,717, NYSE 5,479, NYSE MKT 482, NYSE ARCA 28).
   - Combined US Common Stocks: **22,304**.
   - **0** duplicate codes within active, **0** within delisted, and **0** overlap between them, so
     delisted rows fit `turtle.ticker` (`status = 'inactive'`) and `turtle.daily_bars` without
     breaking primary keys. The former user of a reused code gets the suffix `_old` (`P_old` is
     Pandora, `AAC_old1` to `AAC_old3` exist too): 1,641 of the 16,706.
   - **Distinct codes are not distinct companies.** Of 801 sampled delisted stocks with enough bars,
     at least 108 repeat the prices of a ticker already in the database (`COG` = `CTRA`).
   - About 2,800 of the 16,706 are warrants, units, rights, when-issued lines or test symbols.
   - Some histories are broken: `AAM_old` jumps by a factor of 100,000 between single days.
   - Full delisted OHLCV works on the existing $19.99/mo plan, including pre-2018 names: `TWTR.US`
     (2013–2022), `SIVB.US` (2010–2023), `ATVI.US` (2010–2023), `WFM.US` (2010–2017), `LNKD.US`
     (2011–2016), `CELG.US` (2010–2019).
   - `Isin` is mostly null on delisted tickers (1,134 / 16,706) and returned `"NA"` even on `AAPL`
     in demo fundamentals, whereas `General::CIK` (`"0000320193"`) was populated.
3. **One filtered Fundamentals call covers metadata, revenue and shares.**
   A single 10-unit request with comma-separated `filter=` returns flat top-level keys
   (`General::Sector`, `General::Industry`, `General::CurrencyCode`, `General::CIK`,
   `Financials::Income_Statement::quarterly`, `outstandingShares::quarterly`). On `AAPL`, `MCD`
   and `MSFT` (67 quarters each since 2010): 0 missing `filing_date`, 0 `filing_date == date`, and
   0 missing `totalRevenue`.

## Decisions (settled with the user)

| Question | Decision |
| --- | --- |
| Primary goal | Fix market-cap look-ahead bias and test quarterly revenue growth in research studies (`2010–2026`). Keep existing `signal-runner` and legacy `v4` studies unchanged until explicitly opted in. |
| Provider path | **EODHD Fundamentals 1-month burst (~€60)** for 1:1 `turtle.ticker` fit, foreign ADRs (~14% of the `>= $1.5B` universe), and delisted sector metadata. |
| Pre-2018 delisted gap | Accepted for the initial rollout: EODHD delisted fundamentals are reliable post-2018 (`2018–2026` is full PIT + delisted; `2010–2017` has delisted prices + active/surviving fundamentals). Schema stays provider-agnostic (`source TEXT`, `cik` stored) so `2010–2017` US delisted fundamentals can be backfilled later from SEC EDGAR ($0) or Sharadar SF1 ($399/yr). |
| Market cap method | Store **unadjusted (`raw`) shares** in `quarterly_fundamentals` (unadjusted from EODHD using `turtle.stock_split` at ingest time) and compute daily PIT market cap at query time using `turtle.stock_split` + `daily_bars.close`. Keep a nullable `market_cap` column for future providers (e.g. Sharadar) that supply it directly. |
| Cron safety | Existing `download-eodhd-data` runs stay active-only (`--status active` is the default, and their queries filter on `status = 'active'`). Delisted tickers are opt-in via `--status inactive`, and `snapshot-company` skips inactive rows once Part B gives them a `company` row. |
| Order (2026-12-26) | Delisted stocks first, without a migration or a purchase (Part A). Fundamentals only if A4 changes conclusions, or for the revenue study (Part B). |
| Size filter without fundamentals (2026-12-26) | Traded value on the signal date: 50-day median of `adjusted_close * volume` at least $10M for signals in 2010-2015, $12M in 2016-2020 and $15M from 2021, following inflation. EODHD adjusts volume for splits but not `close`, so `close * volume` is wrong by the split ratio before every split. Among today's active stocks $15M selects 2,289 against 2,190 at `market_cap >= 1.5B`, with 2,039 in both. |
| Exit when a stock stops trading (2026-12-26) | The last close, plus a stress test for collapses. |

> **Pre-purchase gate (manual, before paying €59.99):** EODHD's public terms are silent on whether
> downloaded fundamentals may be retained after cancelling a 1-month subscription. Confirm retention
> with EODHD support before subscribing.

## Part A — Delisted stocks in the calculations

Needs no migration and no purchase. The live signal scan and the `v4` baseline stay unchanged.

### A1. Download

- `download-eodhd-data --data us_ticker --status inactive` stores EODHD's delisted list with
  `status = 'inactive'`. The weekly active list sets a ticker back to `active` if it is listed again.
- `download-eodhd-data --data history --status inactive` downloads the full history from 2000 on (from 2008 until 2026-12-28):
  - Only delisted tickers **without stored bars**. Their history no longer changes, so once is enough,
    and an interrupted run can simply be started again. Tickers delisted while in the database keep
    their bars, because EODHD may since serve another security's prices under the code (1,214 such
    rows were deleted on 2026-12-25).
  - Leaves out warrants, units, rights, when-issued lines, preferred shares and test symbols
    (`is_share`), by code and name.
  - Doesn't store stocks that never traded $5M a day (50-day median): below the lowest limit of $10M, so
    that lower limits can still be tested.
  - Stores each history in one transaction. It can't be limited by date, because later runs skip
    the stock.
- **Known limit:** if a new company takes over a stored delisted stock's code, the nightly download
  refuses its prices and logs an error, as it already does for listed stocks that change hands. Fix
  such a ticker with `scripts/repair-daily-bars.py`; nothing deletes old bars automatically.
- The nightly queries filter on `status = 'active'`, and `check-data` ignores delisted runs.
- HTTP 429 also means more than 1,000 requests a minute, not only the daily quota. The client waits
  and retries; only a 429 that remains after a minute, or a 402, stops the run.
- Production: after a fresh backup, on the VPS, and only once approved.

### A2. Clean up

- **Duplicates:** the delisted download ends with a search for stocks whose history another ticker
  repeats, and adds them to the `renamed` group: at least half of the last 52 weekly closes equal those
  of a listed stock, or of a delisted one that traded longer. The nightly rule can't find them: it
  needs a $1.5B market cap on both sides and looks back two years. In a local trial, duplicates made up
  202 of the 796 delisted s12 trades.
- **Broken histories:** no automatic rule. Only 4 of the other 594 trades had a day on which the price
  rose fivefold within the trade or the year before it, and at least two of those are real collapses
  (`NOVA`, `FTCHF`), so leaving them out would bring survivorship bias back. The A4 study lists such
  trades instead.

### A3. Exit when a stock stops trading

- A stock that stops trading during the hold is sold at its last close, and the portfolio simulations
  have the cash back that day. Before, `cohorts.forward_returns` dropped such trades (80 of the 588
  delisted s12 trades in the local trial, on average +22%), and the simulations kept the cash locked
  at the last price until day 366.
- A trade counts only if its 366 days are over by the end of the data, also when its stock stopped
  earlier. Otherwise recent takeovers would count while the surviving trades from the same days don't.
- A stock has stopped when its last bar is more than 7 days older than the newest bar loaded.
- The per-trade metrics annualize such a trade as a full 366-day hold, its proceeds idle until then.
- The rule lives in `qm.exit_index`, `qm.last_days_of_stopped` and `cohorts.forward_returns`. It
  covers all studies.
- The last close flatters a collapse: `SIVB` ends at $106.04, but the same shares later traded at
  $0.006 as `SIVBQ`. The A4 study has a stress test for that.

### A4. Measure, all runs on the same day's data

| Run | Stocks | Size filter | Sector filter |
| --- | --- | --- | --- |
| A | Today's universe | Current market cap >= $1.5B | Yes |
| B | Active only | Traded value on the signal date | No |
| C | Active + delisted | Traded value on the signal date | No |

- C minus B is the survivorship effect; B minus A is the effect of changing the filters. No sector
  filter in B and C, because delisted stocks have no sector.
- Report s12, with s16 and s20 alongside, and repeat with fixed limits of $10M, $15M and $20M.
- `scripts/qullamaggie-delisted.py` wrote `docs/research/result-qullamaggie-delisted.md` (removed after `c047477`). Its run A
  repeats the trades of `result-qullamaggie-backtest-v4*.md`. It also reports the traded value limits,
  the stress test and a portfolio simulation of the three runs. Since 2027-01-01 it compares the baseline with
  `bk50d_s12_v2.0` instead: v3.0 in `docs/research/result-qullamaggie-delisted-v3.md`, v3.1 in `…-v3.1.md`, v3.2 in `…-v3.2.md`, v3.3 in `…-v3.3.md`, v3.4 in `…-v3.4.md`, v3.5 in `…-v3.5.md`.
- **False prices:** after a merger or conversion, EODHD can keep bars at a meaningless price, which shows
  as a false loss of over 90%. It also has foreign companies under the tickers of former US ones, and
  splits applied twice. 98 stocks were checked by hand; they are corrected when the local copy of the bars
  is read, not in the database, with the reason for each in `turtlex/research/price_corrections.py`.

### A5. Decide on Part B

Buy the fundamentals month only if C changes conclusions, or for the revenue study.

---

## Part B — Splits and point-in-time fundamentals

- **Phase 1 (existing $19.99/mo plan):** Migration for `turtle.stock_split` and
  `turtle.company.cik`, and the split history download (`--data splits`).
- **Phase 2 (manual verification):** Confirm EODHD retention terms, activate the 1-month
  Fundamentals burst, and verify a 20-ticker edge-case sample (including ADRs, multi-class stocks,
  banks, mid-caps, and post-/pre-2018 delisted stocks) before running the full backfill.
- **Phase 3 (Fundamentals ingest):** Migration for `turtle.quarterly_fundamentals`; `--data
  fundamentals` download with `--min-code` resumability, split-unadjustment of shares, and
  non-destructive backfill of `sector`/`industry`/`cik` into `turtle.company`.
- **Phase 4 (Research PIT layer & studies):** Polars PIT fundamentals helper in `turtlex/research/`
  (safe against late restatements and intra-quarter splits), PIT re-run of
  `scripts/qullamaggie-cohorts-market-cap.py` (git tag `research-v4`), and a new quarterly revenue-growth cohort study.

⚠ **Pre-2018 delisted stocks must not drop out silently.** Phase 4 requires a sector and a market cap,
which many of them won't have; about 30% of the actively traded delisted stocks in the sample stopped
trading before 2018. Studies on `2010-2017` use the A4 filters, or report how many stocks are missing.

---

## Phase 1 — `turtle.stock_split`

### 1.1 Migration — `db/migrations/versions/2026_12_24_000001_create_stock_split_table_and_company_cik.py`

`revision = "c6d7e8f9a0b1"`, `down_revision = "b5c6d7e8f9a0"` (verified current head:
`2026_10_24_000001_add_lightyear_transaction_signal_id.py`).

Follow the repository migration style: pure `op.execute` raw SQL,
`SET search_path TO turtle, public` first, fully-qualified `turtle.*` names, a `COMMENT ON` for the
table and every column (no apostrophes inside SQL string literals), and the `modified_at` trigger.

```sql
CREATE TABLE turtle.stock_split (
    symbol       TEXT        NOT NULL,
    split_date   DATE        NOT NULL,
    split_ratio  FLOAT8      NOT NULL,
    raw_split    TEXT        NOT NULL,
    source       TEXT        NOT NULL DEFAULT 'eodhd',
    created_at   TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    modified_at  TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_stock_split PRIMARY KEY (symbol, split_date),
    CONSTRAINT stock_split_ratio_positive_check CHECK (split_ratio > 0 AND split_ratio < 'Infinity')
);

CREATE TRIGGER stock_split_modified_at
    BEFORE UPDATE ON turtle.stock_split
    FOR EACH ROW
    EXECUTE FUNCTION turtle.update_modified_at_column();

ALTER TABLE turtle.company ADD COLUMN cik TEXT;
```

Notes on the schema:

- **`split_ratio` convention:** `numerator / denominator` from EODHD's `split` string. A 4-for-1
  forward split (`"4.000000/1.000000"`) stores `4.0`; a 1-for-10 reverse split
  (`"1.000000/10.000000"`) stores `0.1`. Multiplying pre-split shares by `split_ratio` yields
  post-split shares.
- **`source TEXT`, not `turtle.data_source_type`:** keeps the table provider-agnostic without
  having to `ALTER TYPE` a Postgres enum (which cannot be downgraded cleanly).
- **`turtle.company.cik`:** nullable 10-digit zero-padded SEC CIK string (e.g. `'0000320193'`).
  `CompanyRepository.upsert_batch` (`us-quote-delayed`) does not include `cik` in its `DO UPDATE`
  clause, so nightly company refreshes preserve it.
- **`downgrade()`:** drop the trigger, drop `turtle.stock_split CASCADE`, and
  `ALTER TABLE turtle.company DROP COLUMN IF EXISTS cik`.

### 1.2 `turtlex/repository/tables.py`

- Add `Column("cik", Text)` to `company_table`.
- Add `stock_split_table` (`symbol`, `split_date`, `split_ratio`, `raw_split`, `source`).

### 1.3 Schema & EODHD client — `turtlex/schema/` and `turtlex/client/eodhd.py`

- **New `turtlex/schema/stock_split.py`** (`StockSplit` Pydantic `BaseModel`):
  - `symbol: str` (`AAPL.US`)
  - `split_date: date` (alias `"date"`)
  - `raw_split: str` (alias `"split"`, e.g. `"4.000000/1.000000"`)
  - `@computed_field` or `@property` `split_ratio -> float`: parses `num/den` and raises
    `ValueError` if malformed or `<= 0`.
- **`EodhdApiClient.get_splits(self, ticker: str, from_date: str = "1980-01-01") -> list[StockSplit]`:**
  - Calls `GET splits/{ticker}?from={from_date}`.
  - Returns `[]` cleanly when EODHD returns an empty list (most tickers have zero splits) or HTTP
    404 (delisted ticker with no split record).

### 1.4 Repositories — `turtlex/repository/ingest/`

- **`TickerRepository` (`turtlex/repository/ingest/ticker.py`):**
  - Add `fetch_us_common_stocks(self, *, status: Literal["active", "inactive", "all"] = "active", min_code: str = "", limit: int | None = None)`:
    shared universe selector for `--data splits` and Phase 3 `--data fundamentals` (`country='USA'`,
    `exchange IN US_EXCHANGES`, `type='Common Stock'`, `is_share` for inactive tickers, optional `status`
    filter, `code >= min_code`, ordered by `code`).
- **New `StockSplitRepository` (`turtlex/repository/ingest/stock_split.py`):**
  - Async `AsyncSession` (matching the other EODHD download repositories).
  - `upsert_batch(self, splits: list[StockSplit]) -> int`: `INSERT ... ON CONFLICT (symbol, split_date) DO UPDATE SET split_ratio, raw_split, source`.
  - `get_splits_for_symbol(self, symbol: str) -> list[tuple[date, float]]`: async helper used by
    Phase 3 fundamentals ingest to unadjust EODHD split-adjusted shares.
- **`turtlex/cli/snapshot_company.py`:**
  - Restrict the monthly copy into `turtle.company_history` to active tickers (`JOIN turtle.ticker t ON t.code = c.ticker_code WHERE t.status = 'active'`) so Phase 3's delisted sector backfill does
    not copy ~16.7k dead rows into `company_history` every month.

### 1.5 Service & CLI — `eodhd_service.py` and `download_eodhd_data.py`

- Extend `download-eodhd-data`:
  - `--data`: add `splits` (and `fundamentals` in Phase 3).
  - `--status`: add `all`, for `splits` and `fundamentals` only.
  - `--min-code`: `str`, `default=""` — skip symbols sorting lexicographically before this code
    (e.g. `--min-code M`), matching `TickerQueryRepository.get_symbol_list`. Using `--min-code`
    gives clean, zero-schema resumability even when tickers legitimately produce 0 rows (a stock
    with zero splits, or a pre-2018 delisted ticker with no fundamentals).
- `EodhdService`:
  - `download_splits(status="active", min_code="", ticker_limit=None)`: batches 10 tickers at a
    time via `asyncio.gather`, upserts non-empty split lists into `turtle.stock_split`.

---

## Phase 2 — Pre-purchase verification checklist

Run these checks before starting the 22.3k-ticker fundamentals backfill:

1. **Confirm EODHD retention terms** with EODHD support for a 1-month Fundamentals backfill.
2. **Run Phase 1 on the existing $19.99/mo plan:**
   - `uv run download-eodhd-data --data splits --status all` (~22.3k API units, ~20 min)
3. **20-ticker Fundamentals edge-case probe** (once the 1-month burst is active, before full run):
   - **Large-cap US with splits / dividends:** `AAPL.US`, `NVDA.US`, `MCD.US`, `MSFT.US`.
   - **Mid-cap `$1.5B–$3B` names:** 3–4 current `>= $1.5B` stocks to check whether EODHD's "~20
     quarters for smaller companies" caveat affects `$1.5B+` names or only micro-caps.
   - **Foreign ADRs:** `TSM.US`, `NVO.US`, `SHOP.US`, `BABA.US` — **specifically verify whether
     `outstandingShares::quarterly` is in ADR-equivalent shares or underlying ordinary shares**
     (e.g. 1 TSM ADR = 5 ordinary shares; if EODHD reports ordinary shares, `shares * ADR_close`
     would be 5x too high and needs ADR-ratio handling or flagging).
   - **Multi-class stocks:** `GOOGL.US`, `GOOG.US`, `META.US`, `BRK-B.US` — verify whether
     `outstandingShares::quarterly` reflects total company shares or single-class shares.
   - **Bank / financial:** `JPM.US` — verify `totalRevenue` is populated and matches reported total
     net revenue.
   - **Post-2018 & pre-2018 delisted:** `TWTR.US`, `SIVB.US`, `ATVI.US`, `CELG.US`, `WFM.US`,
     `LNKD.US` — verify quarterly depth, `filing_date`, and `General::Sector`.

---

## Phase 3 — `turtle.quarterly_fundamentals` and EODHD Fundamentals ingest

### 3.1 Migration — `db/migrations/versions/2026_12_25_000001_create_quarterly_fundamentals_table.py`

`revision = "d7e8f9a0b1c2"`, `down_revision = "c6d7e8f9a0b1"`.

```sql
CREATE TABLE turtle.quarterly_fundamentals (
    symbol                TEXT        NOT NULL,
    fiscal_period_end     DATE        NOT NULL,
    filing_date           DATE        NOT NULL,
    currency              TEXT        NOT NULL DEFAULT 'USD',
    revenue               BIGINT,
    shares_outstanding    BIGINT,
    market_cap            BIGINT,
    is_derived_q4         BOOLEAN     NOT NULL DEFAULT FALSE,
    source                TEXT        NOT NULL,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    modified_at           TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_quarterly_fundamentals PRIMARY KEY (symbol, fiscal_period_end, filing_date, source),
    CONSTRAINT qf_shares_non_negative_check CHECK (shares_outstanding IS NULL OR shares_outstanding >= 0),
    CONSTRAINT qf_market_cap_non_negative_check CHECK (market_cap IS NULL OR market_cap >= 0)
);

CREATE INDEX idx_qf_symbol_filing
    ON turtle.quarterly_fundamentals (symbol, filing_date DESC, fiscal_period_end DESC);

CREATE TRIGGER quarterly_fundamentals_modified_at
    BEFORE UPDATE ON turtle.quarterly_fundamentals
    FOR EACH ROW
    EXECUTE FUNCTION turtle.update_modified_at_column();
```

Schema design choices:

- **No `fiscal_year` / `fiscal_quarter` columns:** EODHD's `Income_Statement::quarterly` supplies
  `date` (`fiscal_period_end`) and `filing_date`, not fiscal year/quarter integers. Guessing fiscal
  quarters from calendar dates breaks on non-December fiscal calendars (Apple, Walmart, Nvidia).
  YoY comparisons match on `fiscal_period_end` ~365 days prior instead.
- **No `revenue >= 0` check:** GAAP filings occasionally report negative quarterly revenue
  (reversals, reinsurance, biotech collaborations). Allowing negative values prevents a single
  unusual quarter from failing a batch.
- **`shares_outstanding` stores raw (unadjusted) shares as of `fiscal_period_end`:**
  - Unadjusted once at ingest time using `turtle.stock_split`:

    $$\text{raw\_shares}(d) = \operatorname{round}\!\left(\frac{\text{eodhd\_shares}(d)}{\prod_{d < s.\text{date} \le T_{\text{ingest}}} s.\text{ratio}}\right)$$

  - Storing raw shares makes the table **permanently immune to future stock splits** after the
    1-month Fundamentals burst expires, and makes EODHD rows schema-compatible with any future SEC
    EDGAR backfill (which also yields raw shares).
- **`market_cap` is NULL for EODHD rows** (computed daily at query time from `shares_outstanding`,
  `stock_split` and `daily_bars.close`), and populated directly if Sharadar rows are ever loaded.
- **Null `filing_date` handling:** rows missing `filing_date` are skipped (and counted in INFO logs)
  rather than falling back to `fiscal_period_end`, which would leak 45–60 days of look-ahead bias.
- **Matching `outstandingShares::quarterly` to `Income_Statement::quarterly`:**
  - Match each income-statement quarter's `date` to the nearest `outstandingShares` entry's
    `dateFormatted` within `+-15` calendar days (exact match is the common case, e.g. 165/165 on
    `AAPL`).
  - Orphan share entries with no matching income-statement quarter are not inserted on their own
    because they carry no `filing_date`.

### 3.2 Filtered request, parsing and `turtle.company` backfill

- **Single filtered call (10 API units/ticker):**

  ```text
  GET /api/fundamentals/{TICKER}.US
      ?filter=General::Code,General::Name,General::CurrencyCode,General::Sector,
              General::Industry,General::CIK,
              Financials::Income_Statement::quarterly,
              outstandingShares::quarterly
  ```

- **Pydantic schema (`turtlex/schema/fundamentals.py`):**
  - Parses decimal-string `totalRevenue` (`"54820000000.00"` -> `round(Decimal(val))` -> `int`),
    integer `shares`, ISO dates (`date`, `filing_date`, `dateFormatted`), and treats `"NA"`/`""`
    for `Sector`, `Industry`, `CIK` as `None`.
- **Non-destructive `turtle.company` metadata upsert (`CompanyRepository.upsert_metadata_batch`):**
  - Inserts `(ticker_code, name, sector, industry, cik)` for tickers missing a `company` row
    (notably delisted stocks), and on conflict fills only missing metadata:

    ```sql
    ON CONFLICT (ticker_code) DO UPDATE SET
        name     = COALESCE(turtle.company.name, EXCLUDED.name),
        sector   = COALESCE(turtle.company.sector, EXCLUDED.sector),
        industry = COALESCE(turtle.company.industry, EXCLUDED.industry),
        cik      = COALESCE(EXCLUDED.cik, turtle.company.cik)
    ```

  - Because `market_cap` stays `NULL` on delisted rows, `signal-runner`, `backtest-runner`,
    `portfolio-runner`, and existing `v4` scripts see **zero change** in their universe until a
    study explicitly opts into PIT market cap.

### 3.3 Quota pacing & failure handling

- Full universe: ~22,304 US Common Stocks × 10 API units = **~223,040 units** (~2.3 days at EODHD's
  100,000/day limit).
- Run in 3 daily chunks of `--ticker-limit 9000` (leaving 10,000 units/day headroom for nightly
  EOD/company runs), advancing `--min-code` from the last logged symbol.
- HTTP `404` or empty JSON object (common on pre-2018 delisted tickers) logs at `DEBUG` and counts
  as skipped rather than failed.
- HTTP `402`, or a `429` that remains after the client's retries (daily quota reached), aborts the download loop immediately and logs the exact
  `--min-code` value needed to resume the next day, so the job never burns retries or skips
  unfetched tickers.

---

## Phase 4 — Research PIT helper & cohort studies

### 4.1 Read repositories & Polars helper

- **New `turtlex/repository/query/fundamentals.py` (`FundamentalsQueryRepository`):**
  - Sync `Engine`, returning Polars DataFrames:
    - `get_quarterly_fundamentals_pl(symbols: list[str] | None = None, source: str | None = None) -> pl.DataFrame`
    - `get_stock_splits_pl(symbols: list[str] | None = None) -> pl.DataFrame`
- **New `turtlex/research/fundamentals.py`:**
  - **`attach_pit_fundamentals(bars_df: pl.DataFrame, fundamentals_df: pl.DataFrame, splits_df: pl.DataFrame) -> pl.DataFrame`**
  - **Late-amendment-safe PIT join:**
    A naive `bars.join_asof(fundamentals, left_on="date", right_on="filing_date", by="symbol", strategy="backward")`
    has a subtle bug: if a company files an amendment for Q2 2024 in January 2025 *after* Q3 2024
    was filed in November 2024, `join_asof` on `filing_date` rolls backward to Q2 2024.
    - Fix (O(N), vectorized in Polars): sort fundamentals by `(symbol, filing_date,
      fiscal_period_end)`, compute `cum_max("fiscal_period_end").over("symbol")`, and drop rows
      where `fiscal_period_end < cum_max` before `join_asof`. When multiple rows share the same
      `filing_date`, keep the latest `fiscal_period_end`.
  - **Daily split-aware PIT market cap:**
    - For each symbol, build cumulative split factor $S(t) = \prod_{s.\text{date} \le t} s.\text{ratio}$
      (defaulting to `1.0` before the first split or for tickers with no splits).
    - `join_asof` $S(t)$ onto both `bars_df` (at `bar.date`) and `fundamentals_df` (at
      `fiscal_period_end`), then compute:

      $$\text{pit\_market\_cap}(t) = \text{shares\_outstanding} \times \frac{S(t)}{S(\text{fiscal\_period\_end})} \times \text{close}(t)$$

    - This handles both splits *before* the period end (already stripped into `shares_outstanding`)
      and splits *between* `fiscal_period_end` and breakout date $t$ (intra-quarter splits).
    - Falls back to stored `market_cap` when `shares_outstanding` is null (future Sharadar rows).
  - **YoY quarterly revenue growth (`rev_yoy_pct`):**
    - For each quarter row `(symbol, fiscal_period_end, filing_date, currency)`, match the prior-year
      quarter of the same `symbol` and **same `currency`** with `prior_period_end` in
      `[fiscal_period_end - 385d, fiscal_period_end - 345d]` (accommodating 52/53-week fiscal
      calendars) and `prior_filing_date <= filing_date` (strictly PIT).
    - Compute `(revenue - prior_revenue) / prior_revenue * 100` only when `prior_revenue > 0`
      (otherwise `NULL`). Notice that YoY growth is **currency-invariant** for ADRs reporting in
      TWD/DKK/EUR/CAD as long as both quarters share the same `currency`.
    - Optional second metric: `rev_yoy_accel` (`rev_yoy_pct(q) - rev_yoy_pct(q-1)`).
- **PIT universe read (`DailyBarsQueryRepository.get_pit_universe_bars_pl` or research helper):**
  - Reads `daily_bars` joined with `ticker` (`country='USA'`, `type='Common Stock'`,
    `status IN ('active', 'inactive')`) and `company` (`sector IS NOT NULL`,
    `sector NOT IN EXCLUDED_SECTORS`), **without** filtering on `company.market_cap`.
  - Applies `pit_market_cap >= min_market_cap` in Polars *on each signal date* after attaching PIT
    fundamentals.
  - Because reading all active + delisted bars across 15 years can exceed 4 GB if loaded at once,
    stream/slab by symbol prefix (alphabetical chunks) rather than by `company.market_cap` slabs,
    keeping memory safely inside the `MemoryMax=4G` cgroup cap.

### 4.2 First research studies

1. **PIT Market-Cap & Survivorship comparison:**
   - Re-run `scripts/qullamaggie-cohorts-market-cap.py` (git tag `research-v4`) (or add a PIT variant) using `pit_market_cap`
     on both active-only and active+delisted (`2018–2026`), directly measuring how much of the old
     market-cap gradient was look-ahead artifact and how much survivorship bias affected
     `bk50d_s12_v2.0`.
2. **Quarterly Revenue Growth cohort study (`scripts/qullamaggie-cohorts-revenue.py`):**
   - Built on `turtlex/research/cohorts.py` across `bk50d_s12_v2.0` (`s16`/`s20`
     alongside): buckets on `rev_yoy_pct` (e.g. `<0%`, `[0–10%)`, `[10–25%)`, `[25–50%)`,
     `[50–100%)`, `>=100%`, plus `missing`) and `rev_yoy_accel`.

---

## Tests

Mirroring the source tree (`tests/`):

| File | Key assertions |
| --- | --- |
| `tests/schema/test_stock_split.py` | Parses `"4.000000/1.000000"` -> `4.0`, `"1.000000/10.000000"` -> `0.1`; rejects zero/negative/malformed strings. |
| `tests/schema/test_fundamentals.py` | Parses flat filtered EODHD payload (`General::*`, `Financials::Income_Statement::quarterly`, `outstandingShares::quarterly`), decimal string revenue, `"NA"` -> `None`, skips rows missing `filing_date`, matches shares within `+-15d`. |
| `tests/client/test_eodhd.py` | `get_splits` handles empty list and 404; `get_fundamentals` sends the exact `filter=` parameter and raises distinct error on 402/429. |
| `tests/repository/ingest/test_stock_split.py` | Compiled SQL `ON CONFLICT (symbol, split_date) DO UPDATE`; empty list is a no-op. |
| `tests/repository/ingest/test_quarterly_fundamentals.py` | Compiled SQL `ON CONFLICT (symbol, fiscal_period_end, filing_date, source) DO UPDATE`; unadjusts shares correctly across multi-split history; `CompanyRepository.upsert_metadata_batch` uses `COALESCE` and never touches `market_cap`. |
| `tests/research/test_fundamentals.py` | **Regression suite for every known gotcha:** (1) `AAPL`-like 7:1 + 4:1 split exact market cap; (2) `MCD`-like dividend drift absent (`raw_shares * close` unaffected by `adjusted_close`); (3) intra-quarter split between `fiscal_period_end` and breakout date; (4) late amendment of an older quarter never masks a newer quarter in `join_asof`; (5) strict PIT (`filing_date > signal_date` never visible); (6) YoY revenue growth handles 52/53-week calendars, skips currency mismatches, returns `NULL` when prior revenue `<= 0`. |

## Verification

After Phase 1 (against local Docker Postgres — never under `ACTIVE_PROFILE=hetzner-db`):

```bash
uv run alembic upgrade head
uv run alembic downgrade -1 && uv run alembic upgrade head
uv run download-eodhd-data --data splits --status all --ticker-limit 50
```

Confirm:

1. Existing `uv run download-eodhd-data --data company --ticker-limit 5` and
   `uv run signal-runner --start-date 2026-06-01 --end-date 2026-06-30` produce identical results to
   before Phase 1.
2. `SELECT * FROM turtle.stock_split WHERE symbol = 'AAPL.US' ORDER BY split_date;` matches
   2000 (2:1), 2005 (2:1), 2014 (7:1), 2020 (4:1).

After Phase 3 (post-20-ticker verification and full backfill):

1. Spot-check `AAPL.US` (2014-03-31 -> ~$472B, 2020-06-30 -> ~$1,589B), `MCD.US` (2010-12-31 ->
   ~$79.6B), `TWTR.US`, `SIVB.US`, `TSM.US`, `GOOGL.US` via the Polars PIT helper against known
   historical market caps and reported quarterly revenues.
2. Verify `turtle.company` has `sector` populated for post-2018 delisted tickers while their
   `market_cap` remains `NULL`, and `uv run snapshot-company` copies only active tickers.
3. Full local gate before commit:

```bash
bash .githooks/pre-commit && uv run pyright && uv run pytest && npx markdownlint-cli2
```

## Deliberately rejected

- **Multiplying EODHD `outstandingShares` directly by `daily_bars.close` or `adjusted_close`.**
  Proven wrong by the live probe (28x error on `AAPL` with raw `close`; -35% error on `MCD` with
  `adjusted_close`). `turtle.stock_split` is small, included in the existing $19.99/mo plan, and
  makes market cap exact.
- **Altering `turtle.data_source_type` enum for `'sharadar'` / `'sec_edgar'`.** Postgres enum
  additions are awkward to downgrade and unnecessary here; `TEXT` matches `job_runs.status` and
  `signal.trading_strategy`.
- **Adding a `fundamentals_fetch_log` table for resume tracking.** `--min-code` on sorted symbols
  handles zero-row tickers cleanly with zero extra schema, matching `TickerQueryRepository`.
- **Replacing `company.market_cap` inside `signal-runner` right away.** Keep live scanning and
  historical baseline numbers comparable until the PIT market-cap and revenue cohort studies prove
  whether the filters should change.
- **Building the SEC EDGAR XBRL parser upfront.** Only worth the 2–4+ day engineering cost if the
  `2018–2026` EODHD studies show that pre-2018 delisted fundamentals materially change conclusions.
