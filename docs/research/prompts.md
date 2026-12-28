# Research Prompts

Prompts for the live scan and maintenance. Those behind the v4 studies are in the
[archive](archive-v4/prompts.md), and what is left of their results is in the
[summary with delisted stocks](summary-delisted-stocks.md).

## Live signal generation

### Signals: s12 with cohorts

**Goal:** Provide `bk50d_s12_v2.0` signals (`MIN_RANKING >= 44`) for period 2026-06-01 : today.

- **Output columns:**

  ```text
  Date │ Symbol │ Sector │ %abv SMA50 │ ADR% │ ADR_CHG │ VOL_DRY │ RSI14 │ TR% │ ROC252% │ Last date │ Ranking │ Entry $ │ Curr Price │ Change %
  ```

  - `Ranking`, `Entry $`, `Curr Price` and `Change %` sit at the end on purpose: they are what the eye
    lands on, so they read off the right edge rather than from between `Sector` and the indicator block.
  - `%abv SMA50`, `ADR%`, `ADR_CHG`, `VOL_DRY`, `RSI14`, `TR%`, `ROC252%` must be calculated on the **signal** date, since that is the bar every filter is evaluated on.
  - `Sector` = `turtle.company.sector`. The signal universe excludes Communication Services and Real
    Estate, so neither ever appears here — the current-investments table below reads the same column
    but over whatever is actually held, so both sectors can show up there.
  - `VOL_DRY` = `mean(volume[-11:-1]) / mean(volume[-51:-1])`, both shift-1 — the old `vol_dry_up < 0.90`
    filter, **retired 2026-08-01** (see [Vol dry-up cohorts](archive-v4/prompts.md#vol-dry-up-cohorts)). Shown for information
    only, like `TR%`; values at or above 0.90 now appear where they previously could not.
  - `Last date` = latest date when stock data is available in the `turtle.daily_bars` table.
  - `Ranking` - ranking calculated according to @turtlex/strategy/ranking/qullamaggie.py

- Write also a separate table with aggregated results where `%abv SMA50` is in cohorts [12-15), [15-17.5), [17.5-20), (>20):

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
    `bk50d_s12_v2.0` signal — **ungated**, no `QullamaggieRanking` filter — sitting **strictly**
    before the buy and no more than 50 calendar days earlier, so a stale trigger cannot attach
    itself to an unrelated buy. The window is deliberately wider than the 30-day cooldown — a buy
    placed weeks after the breakout still finds its trigger — so unlike a cooldown-width window it
    can hold two signals, and the newest one wins. `--` when no such signal exists: either the
    newest one falls outside the 50-day window, or the symbol never signalled at all.
  - `Days` - calendar days held, `Last date` − `Entry date`. The operands are this way round so a
    holding period reads positive; `Last date` is the symbol's latest usable bar — the same one
    `Curr Price` comes from — and is not shown as a column of its own.
  - `Ranking` - `QullamaggieRanking` scored on the `Signal date`. Ungated like the signal it comes
    from, so a score below the 44 the signal table gates on is printed as it stands and a buy made
    off a weak signal stays visible; `--` exactly when `Signal date` is `--`, since there is no bar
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
- **Script:** `scripts/qullamaggie-signals-v4.py`
- **Output:** screen
- **References:** `docs/research/qullamaggie-backtest-v4.md`, `scripts/qullamaggie-backtest-v4.py`
- **Note:** the script prints the full report — signal table, exclusions, both cohort tables, current investments and the benchmark comparison — to stdout. It used to also write `docs/research/result-qullamaggie-signals-v4.md`; that doc was deleted 2026-07-25 because the report is only meaningful for the day it is run.
- **Note:** the signal table is gated at `MIN_RANKING >= 44`, but both cohort tables are computed over the *ungated* s12 signals on purpose. Gating them would leave the `[0-10)` through `[30-40)` ranking buckets permanently empty and destroy the only thing those tables measure — whether the score separates outcomes at all. The summary line reports how many signals the gate dropped so the two views reconcile.

### Trades: s12 open-trade performance

**Goal:** Provide `bk50d_s12_v2.0` signals for period 2025-07-01 : today.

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
- **Script:** `scripts/qullamaggie-trades-v4.py`
- **Results:** `docs/research/result-qullamaggie-trades-v4.md`
- **References:** `turtlex/research/qullamaggie.py` (shared signal layer), `tests/research/test_qullamaggie_parity.py` (parity harness), `docs/research/qullamaggie-backtest-v4.md`, `docs/research/archive-v4/result-qullamaggie-backtest-v4.md`
- **Note:** the signal layer is imported from `turtlex/research/qullamaggie.py`, which is parity-tested against
  `QullamaggieStrategy` — the strategy behind `backtest-runner --trading-strategy qullamaggie` — so this report and
  the runner agree on `(symbol, signal_date, entry_date, entry_price)`. The variant follows the strategy's
  `SMA_THRESH`, which moved 0.15 -> **0.12** on 2026-07-30 so this study reports the standard `s12` algorithm;
  indicators are split/dividend-adjusted and the `$5-$250` band stays on the raw close. `tight_range` is not
  part of the strategy, so the former informational `TR%` column is gone. Filters: RSI<70, ADR>=3.0%,
  ADR_change<90%, roc_12m<100%, vol_surge<2.0x, SPY>200d SMA, raw close>$5&<$250,
  avg_vol>=100K, >12% above the 50d SMA, cooldown 30d, mcap>=1.5B excl Comm/RE.

## Maintenance

### Maintenance: lint & tests

Run Ruff + mypy + pyright + pytest.
