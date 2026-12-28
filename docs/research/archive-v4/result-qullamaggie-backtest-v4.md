# Qullamaggie Backtest v4 — Results

Run date: 2026-12-25 19:42:07 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Algorithm version | 2.0 (encoded as `_v2.0` in the names below) |
| Breakout | 50d high |
| Entry | next trading day's adjusted open (within 7 cal days of the signal) |
| Exit | close of the first bar at or after entry + hold |
| SMA thresh sweep | 12%, 16%, 20% |
| Tight range | disabled (commented out) |
| Hold sweep | 366d (calendar); entries without 366d of forward data are skipped |
| Ranking | QullamaggieRanking (ADR 40 / SMA50 35 / price 25) |
| Ranking gate sweep | ungated, ≥ 44 |
| vol_dry_up | disabled (commented out) |
| vol_surge | volume/avg_vol_50 < 2.0× (no lower bound) |
| roc_12m_cap | 12m ROC < 100% |
| RSI | RSI(14) < 70 |
| ADR | mean((high-low)/low, last 20d, shift-1) ≥ 3.0% |
| ADR change | ADR%(10d) / ADR%(50d) < 90% |
| SMA alignment | disabled (commented out) |
| Market regime | SPY close > 200d SMA |
| Price range | > $5 and < $250 |
| Min avg vol (20d) | ≥ 100K |
| Min history | ≥ 300 trading days |
| Cooldown | 30 calendar days |
| Eval period | 2021-01-01 – 2025-12-31 |
| Burn-in (indicators only) | 2019-01-02 – 2021-01-01 |
| Universe | US common stocks, market_cap ≥ 1.5B, excl. Comm/RE |
| Sortino | mean / RMS(min(r,0)) over all N × sqrt(365/hold), min 10 losers (turtlex/backtest/metrics.py) |

## Rankings

Each algorithm appears twice on adjacent rows, distinguished by the `Gate` column: `ungated` takes every signal that meets the entering condition, `R>=44` takes a trade only if its `QullamaggieRanking` score (`turtlex/strategy/ranking/qullamaggie.py`) clears the gate. The two rows come from the same signals, held and exited identically, so the difference isolates the gate — the drop in `N` between them is how selective it is. The score uses the same shift-1 indicators the entry filter used (`adr_pct`, `pct_vs_sma50`) plus the raw signal-date close, so it adds no look-ahead. Rows are ordered by SMA threshold (s20, s16, s12), ungated before gated.

```text
Entry Signal      Gate         N   Win%    Mean%     Med%     PF  Sortino    CVaR%   F/mo
─────────────────────────────────────────────────────────────────────────────────────────
bk50d_s20_v2.0    ungated    638   64.9   +50.11   +22.01   6.22    2.541   -62.61   10.8
bk50d_s20_v2.0    R>=44      509   65.0   +51.07   +24.75   6.09    2.484   -64.56    8.6
bk50d_s16_v2.0    ungated   1087   63.5   +40.37   +16.92   5.06    2.022   -61.74   18.4
bk50d_s16_v2.0    R>=44      599   63.6   +48.78   +20.13   5.59    2.296   -65.08   10.2
bk50d_s12_v2.0    ungated   1716   62.0   +34.66   +13.50   4.56    1.789   -60.23   29.1
bk50d_s12_v2.0    R>=44      631   64.2   +49.58   +21.75   5.65    2.309   -65.78   10.7

Valid combinations: 6
```

## Monthly Mean% / N — bk50d_s12_v2.0 R>=44

Each cell is `Mean%|N` for the trades **entered** in that calendar month, held the full 366 days; `·` marks a month with no entries. The right-hand pair is the year's own aggregate across all its months, not the mean of the cells. Only this one combination is shown — it is the reference algorithm, and a grid per combination would be six tables.

```text
 Year |    Jan        Feb        Mar        Apr        May        Jun        Jul        Aug        Sep        Oct        Nov        Dec     |   Mean%     N
-----------------------------------------------------------------------------------------------------------------------------------------------------------
 2021 |  +53.1|67   +40.5|29    -4.1|2     +8.2|3        ·      +63.2|18   -42.7|2    +28.5|2    -22.7|2     -9.5|5    -24.2|3        ·     |  +42.8%   133
 2022 |  +14.1|2    +75.0|5     +9.9|18   +23.4|12       ·          ·          ·          ·          ·          ·          ·      +10.9|46  |  +16.4%    83
 2023 |   +4.0|23   +34.4|24   +23.6|8     +7.7|7    +63.3|16   +35.7|21   +11.8|34   +13.7|5    +91.0|3        ·      +39.2|11   +47.6|39  |  +31.2%   191
 2024 |  +63.8|26   +34.9|14   -13.6|7    -20.5|4    +46.8|7    +42.7|10  +101.2|10   +23.3|17   +67.9|10   +80.4|14    +5.4|10   +15.8|7   |  +44.9%   136
 2025 |  +67.1|6    +39.3|9   +1248.2|1        ·      +90.7|15  +156.3|57       ·          ·          ·          ·          ·          ·     | +139.5%    88
```

## Findings & Caveats

### Ideas to improve

- source point-in-time market cap (or shares outstanding × price at entry) instead of a static snapshot
- source a delisted-ticker history if available to address survivorship
- add a slippage/commission assumption on top of the next-day-open fill
- widen the gate sweep past 44 to find where the score stops separating outcomes
- report the ranking's own decile spread within a fixed X so the gate's effect can be read independently of the SMA threshold
- account for trade overlap (e.g. block-bootstrap or effective-sample-size adjustment) when judging Sortino confidence
- re-run all three windows (2010-2015, 2016-2020, 2021-present) before accepting any parameter change — a change that only improves the window it was chosen on is fitted to that window
- pick the ranking gate per SMA threshold rather than one R≥44 across s12/s16/s20; the same score rejects a very different share of each, so it is not the same filter at each
- report per-year Sortino again — the Yrs+/Consistent columns were dropped from the table, so a combination that only works in one year is no longer visible at a glance
