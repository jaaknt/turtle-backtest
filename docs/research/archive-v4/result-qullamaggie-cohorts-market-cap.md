# Qullamaggie Market-Cap Cohort Analysis

Run date: 2026-12-25 20:46:50 Tallinn time

> **⚠ Descriptive only — this cohort variable carries look-ahead.** `company.market_cap` is a current snapshot with no history, so a 2015 trade is bucketed by its company's market cap *today*. The `(<300M)` bucket is therefore not 'small companies' but 'companies that are small in 2026' — ones that fell or stagnated over the following decade — and `(>100B)` is companies that grew into it. Trades are sorted partly by their own outcome, so a 'large caps did better' reading would be an artifact, not a finding. Every other cohort study measures its variable on the signal date; this one cannot until a point-in-time cap (shares outstanding x close) is available.

## Configuration

| Parameter | Value |
|---|---|
| Period | 2015-01-01 – 2026-06-26 |
| Hold | 366d (calendar) |
| Cohorts | bk50d_s20_v2.0, bk50d_s16_v2.0, bk50d_s12_v2.0 (366d) |
| Cohort variable | **`company.market_cap` — a current snapshot, NOT a signal-date value** |
| Entry | next trading day's split/dividend-adjusted open |
| Filter under study | **`market_cap >= 1.5B` — removed, otherwise the three sub-floor cohorts would be empty; returns as the `>=1.5B (cap)` row** |
| ⚠ Look-ahead | **market_cap has no history, so a 2015 trade is bucketed by its 2026 cap — trades are sorted partly by their own outcome. Descriptive only; do not read as 'size predicts returns'** |
| Fixed filters | RSI<70, ADR>=3.0%, ADR_change<90%, roc_12m<100%, vol_surge<2.0x (no tight_range) |
| Ranking gate | QullamaggieRanking >= 44 |
| Market regime | SPY close > 200d SMA |
| Price range | > $5 and < $250 |
| Min avg vol (20d) | >= 100K |
| Cooldown | 30 calendar days |
| Universe | US common stocks, excl. Comm/RE — **no market-cap floor** |
| Universe read | 2 market-cap slabs, lossless vs one wide read (see docstring) |
| Sortino | mean / RMS(min(r,0)) over all N x sqrt(365/hold), min 5 losers (turtlex/backtest/metrics.py) |

## Results

```text
### bk50d_s20_v2.0

Cohort            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
(<300M)         447   -20.22    +1.85    36.5     0.046    1.07    -87.44
[300M-1B)       544    +5.85   +18.74    53.9     0.660    2.17    -79.64
[1B-1.5B)       226   +14.74   +42.69    56.2     1.809    4.18    -67.38
[1.5-3B)        454   +27.23   +37.37    66.7     1.806    4.85    -66.02
[3-10B)         707   +46.72   +65.06    77.5     4.096   11.44    -55.81
[10-30B)        220   +44.28   +49.81    78.6     3.743   11.25    -49.46
[30-100B)       118   +57.90   +87.41    83.1    10.415   31.23    -33.00
(>100B)          18   +42.70   +53.87    94.4       n/a  144.54     -6.75
─────────────────────────────────────────────────────────────────────────
ALL            2734   +24.21   +38.73    63.0     1.542    4.06    -75.45
>=1.5B (cap)   1517   +40.74   +56.17    75.1     3.375    9.33    -57.80

### bk50d_s16_v2.0

Cohort            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
(<300M)         550   -19.47    +1.74    36.9     0.043    1.06    -87.63
[300M-1B)       656    +6.18   +19.28    54.4     0.680    2.20    -79.13
[1B-1.5B)       269   +10.73   +39.70    54.3     1.650    3.87    -67.98
[1.5-3B)        535   +27.38   +39.94    66.4     1.894    5.00    -66.03
[3-10B)         791   +43.42   +64.31    76.4     3.924   10.83    -57.30
[10-30B)        231   +42.62   +50.08    77.1     3.920   11.57    -47.99
[30-100B)       122   +56.97   +86.81    83.6     9.825   29.36    -32.64
(>100B)          16   +43.15   +55.99    93.8       n/a  133.62     -6.75
─────────────────────────────────────────────────────────────────────────
ALL            3170   +21.87   +37.72    61.8     1.476    3.88    -75.83
>=1.5B (cap)   1695   +38.48   +56.22    74.0     3.281    8.95    -58.90

### bk50d_s12_v2.0

Cohort            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
(<300M)         603   -19.68    +0.12    36.7     0.003    1.00    -87.00
[300M-1B)       741    +5.20   +18.74    53.6     0.656    2.15    -79.36
[1B-1.5B)       296   +11.17   +36.91    55.1     1.514    3.68    -71.05
[1.5-3B)        570   +25.26   +38.96    65.3     1.769    4.66    -67.24
[3-10B)         813   +43.42   +63.81    76.6     3.887   10.77    -57.47
[10-30B)        238   +42.82   +49.22    76.1     3.489   10.30    -54.03
[30-100B)       125   +51.03   +88.10    81.6     9.775   27.55    -32.30
(>100B)          15   +43.79   +58.99    93.3       n/a  132.00     -6.75
─────────────────────────────────────────────────────────────────────────
ALL            3401   +19.28   +36.04    61.0     1.382    3.66    -76.44
>=1.5B (cap)   1761   +37.75   +55.48    73.4     3.130    8.48    -60.46

```
