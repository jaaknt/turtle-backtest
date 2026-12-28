# Qullamaggie Backtest v4 — Results

Run date: 2026-12-25 19:40:48 Tallinn time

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
| Eval period | 2016-01-01 – 2020-12-31 |
| Burn-in (indicators only) | 2014-01-01 – 2016-01-01 |
| Universe | US common stocks, market_cap ≥ 1.5B, excl. Comm/RE |
| Sortino | mean / RMS(min(r,0)) over all N × sqrt(365/hold), min 10 losers (turtlex/backtest/metrics.py) |

## Rankings

Each algorithm appears twice on adjacent rows, distinguished by the `Gate` column: `ungated` takes every signal that meets the entering condition, `R>=44` takes a trade only if its `QullamaggieRanking` score (`turtlex/strategy/ranking/qullamaggie.py`) clears the gate. The two rows come from the same signals, held and exited identically, so the difference isolates the gate — the drop in `N` between them is how selective it is. The score uses the same shift-1 indicators the entry filter used (`adr_pct`, `pct_vs_sma50`) plus the raw signal-date close, so it adds no look-ahead. Rows are ordered by SMA threshold (s20, s16, s12), ungated before gated.

```text
Entry Signal      Gate         N   Win%    Mean%     Med%     PF  Sortino    CVaR%   F/mo
─────────────────────────────────────────────────────────────────────────────────────────
bk50d_s20_v2.0    ungated   1084   82.6   +55.11   +44.28  14.31    4.332   -48.84   18.4
bk50d_s20_v2.0    R>=44      891   82.3   +59.16   +47.54  14.87    4.615   -48.77   15.1
bk50d_s16_v2.0    ungated   1651   80.2   +48.84   +40.05  11.28    3.594   -51.01   28.0
bk50d_s16_v2.0    R>=44      959   82.0   +60.25   +47.64  15.14    4.687   -49.07   16.3
bk50d_s12_v2.0    ungated   2351   78.7   +43.40   +35.66   9.44    3.019   -53.16   39.8
bk50d_s12_v2.0    R>=44      978   81.2   +58.70   +46.80  13.70    4.319   -51.41   16.6

Valid combinations: 6
```

## Monthly Mean% / N — bk50d_s12_v2.0 R>=44

Each cell is `Mean%|N` for the trades **entered** in that calendar month, held the full 366 days; `·` marks a month with no entries. The right-hand pair is the year's own aggregate across all its months, not the mean of the cells. Only this one combination is shown — it is the reference algorithm, and a grid per combination would be six tables.

```text
 Year |    Jan        Feb        Mar        Apr        May        Jun        Jul        Aug        Sep        Oct        Nov        Dec     |   Mean%     N
-----------------------------------------------------------------------------------------------------------------------------------------------------------
 2016 |      ·          ·      +50.0|39   +33.6|58   +25.4|14    -0.6|16   +48.4|14   +36.5|14   +88.0|8    +31.3|4     +2.2|1    +20.5|14  |  +36.0%   182
 2017 |   -4.8|5    +28.8|5    +43.1|1        ·       -4.9|2    +37.0|3    +26.2|3    +28.1|4    +60.0|6    +11.8|8   +176.8|2    +32.4|5   |  +32.4%    44
 2018 |  +18.4|7        ·      +19.2|2   +120.3|2    -20.3|8     -4.3|3    +44.9|1   +107.6|1    -26.7|1        ·          ·      -36.6|1   |  +12.4%    26
 2019 |      ·      +24.0|14   -17.0|12    -7.4|5    +67.9|3    +15.5|3    -14.8|11   +65.4|3    +91.8|2    +21.1|10   +33.8|4    +77.2|12  |  +23.2%    79
 2020 |  +33.6|8   +332.5|4        ·          ·      +96.2|225  +65.1|166  +62.3|48   +81.2|31  +176.8|9    +74.1|15   +43.9|44   +33.5|96  |  +73.4%   646
 2021 |  +55.2|1        ·          ·          ·          ·          ·          ·          ·          ·          ·          ·          ·     |  +55.2%     1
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
