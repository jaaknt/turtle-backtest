# Research Prompts

Prompts for the live scan and maintenance. Those behind the studies of the v2.0 rules are in the
[archive](archive-v2/prompts.md), and what is left of their results is in the
[summary with delisted stocks](summary-delisted-stocks.md).

## Live signal generation

### Signals: s20 with cohorts

**Goal:** Provide `bk50d_s20_v3.4` signals ([rules](baseline-v3.md)) for period 2026-06-01 : today.

- **Output columns:**

  ```text
  Date │ Symbol │ Sector │ %abv SMA50 │ ADR% │ ADR_CHG │ VOL_DRY │ RSI14 │ TR% │ ROC252% │ Last date │ Ranking │ Entry $ │ Curr Price │ Change %
  ```

  - `Ranking`, `Entry $`, `Curr Price` and `Change %` sit at the end on purpose: they are what the eye
    lands on, so they read off the right edge rather than from between `Sector` and the indicator block.
  - `%abv SMA50`, `ADR%`, `ADR_CHG`, `VOL_DRY`, `RSI14`, `TR%`, `ROC252%` must be calculated on the **signal** date, since that is the bar every filter is evaluated on.
  - `Sector` = `turtle.company.sector`, for information only.
  - `VOL_DRY` = `mean(volume[-11:-1]) / mean(volume[-51:-1])`, both shift-1 — the old `vol_dry_up < 0.90`
    filter, **retired 2026-08-01** (see [Vol dry-up cohorts](archive-v2/prompts.md#vol-dry-up-cohorts)). Shown for information
    only, like `TR%`; values at or above 0.90 now appear where they previously could not.
  - `Last date` = latest date when stock data is available in the `turtle.daily_bars` table.
  - `Ranking` - ranking calculated according to @turtlex/strategy/ranking/qullamaggie.py

- Write also a separate table with aggregated results where `%abv SMA50` is in cohorts [20-25), [25-30), [30-40), (>=40):

  ```text
  Cohort | N | Med% | Mean% | Win% | PF | Sortino | Max DD
  ```

- Write also a separate table with aggregated results where `Ranking` is in cohorts [0-10), [10-20), [20-30), [30-40), [40-50), [50-60), [60-70), [70-80), [80-90), (>=90):

  ```text
  Cohort | N | Med% | Mean% | Win% | PF | Sortino | Max DD
  ```

- Write current investments value, source table is `turtle.lightyear_transaction` + add Curr Price and Change% from `turtle.daily_bars`,
  exclude shares where `Shares` <= 0
  - `Entry date` - First buy date from `turtle.lightyear_transaction`
  - `Signal date` - Closest date before `Entry date` when a signal was generated: the newest
    signal at 12% above the 50-day SMA, the baseline's distance until 2026-12-29 — sitting **strictly**
    before the buy and no more than 50 calendar days earlier, so a stale trigger cannot attach
    itself to an unrelated buy. The window is deliberately wider than the 30-day cooldown — a buy
    placed weeks after the breakout still finds its trigger — so unlike a cooldown-width window it
    can hold two signals, and the newest one wins. `--` when no such signal exists: either the
    newest one falls outside the 50-day window, or the symbol never signalled at all.
  - `Days` - calendar days held, `Last date` − `Entry date`. The operands are this way round so a
    holding period reads positive; `Last date` is the symbol's latest usable bar — the same one
    `Curr Price` comes from — and is not shown as a column of its own.
  - `Ranking` - `QullamaggieRanking` scored on the `Signal date`; `--` exactly when `Signal date` is `--`, since there is no bar
    to score the ranking on.
  - `Avg Price` - quantity-weighted average ticker price over the **buys** in
    `turtle.lightyear_transaction`. Sells reduce `Shares` but never move the cost basis, so `PL` is
    purely unrealized — the realized gain on shares already sold is not shown. It is the per-share
    `price`; the statement's `fee` and `tax` columns are deliberately not folded in, so `PL` reads
    slightly better than the realised result.
  - `Shares` - total number shares `turtle.lightyear_transaction` calculated over same ticker buys and sells
  - `Curr Price` - the symbol's latest **raw** close in `turtle.daily_bars`; the statement records the
    actual fill price, so only the unadjusted series is comparable with `Avg Price`
  - `Day change %` - `(latest adjusted close / previous adjusted close − 1) × 100`, the move on the
    latest bar; adjusted so a split or dividend on that bar does not read as a move
  - `Change %` - `(Curr Price / Avg Price − 1) × 100`
  - `PL` - `(Curr Price − Avg Price) × Shares` Profit/Loss of current investment, in dollars
  - A `TOTAL` row closes the table with portfolio cost, value, change and PL — the "value" this bullet asks for

  ```text
  Symbol │ Sector │ Signal date │ Entry date │ Days │ Ranking │ Avg Price │ Shares │ Curr Price │ Day change % │ Change % │ PL
  ```

- Compare also mean(Mean%) with SPY.US and QQQ.US return for the whole period. Exclude LC.US and other suspicious data points.
- **Script:** `scripts/qullamaggie-signals.py`
- **Output:** screen
- **References:** `docs/research/baseline-v3.md`
- **Note:** the script prints the full report — signal table, exclusions, both cohort tables, current investments and the benchmark comparison — to stdout. It used to also write `docs/research/result-qullamaggie-signals-v4.md`; that doc was deleted 2026-07-25 because the report is only meaningful for the day it is run.
- **Note:** the ranking is shown but no longer limits the signals. The buckets below 20 stay empty: a signal at least 20% above its 50-day SMA scores at least 25, or 34 if it costs less than $250.

### Trades: s20 open-trade performance

**Goal:** Provide `bk50d_s20_v3.4` signals ([rules](baseline-v3.md)) for period 2025-07-01 : today.

- **Output columns:**

  ```text
  Signal │ Entry │ Symbol │ Entry $ │ Curr Price │ Change % │ %abv SMA50 │ ADR% │ ADR_CHG │ RSI14 │ ROC252% │ Latest Data
  ```

  - `Signal` = the breakout bar; `Entry` = the next trading bar, which is where the position is opened.
  - `%abv SMA50`, `ADR%`, `ADR_CHG`, `RSI14`, `ROC252%` are calculated on the **signal** date, since every
    filter is evaluated on that bar.
  - `Entry $` = the entry bar's split/dividend-adjusted open (`open × adjusted_close / close`).
  - `Curr Price` = the symbol's latest available adjusted close; `Change %` marks the open position to it.
  - `Latest Data` = the symbol's latest *usable* bar in `turtle.daily_bars` (zero-volume and
    non-positive-close bars are dropped before indicators, so they cannot appear here).

- Provide mean trade performance and trade count if all trades are closed at the latest available adjusted close.
- **Script:** `scripts/qullamaggie-trades.py`
- **Results:** `docs/research/result-qullamaggie-trades.md`
- **References:** `turtlex/research/baseline.py` (shared signal layer), `tests/research/test_qullamaggie_parity.py` (parity harness), `docs/research/baseline-v3.md`
- **Note:** the signal layer is imported from `turtlex/research/baseline.py`, which is parity-tested against
  `QullamaggieStrategy` — the strategy behind `backtest-runner --trading-strategy qullamaggie` — so this report and
  the runner agree on `(symbol, signal_date, entry_date, entry_price)`.
  Indicators are split/dividend-adjusted; there is no price limit. `tight_range` is not
  part of the strategy, so the former informational `TR%` column is gone.

## Maintenance

### Maintenance: lint & tests

Run Ruff + mypy + pyright + pytest.
