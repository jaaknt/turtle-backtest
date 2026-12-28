# Qullamaggie SPY Regime (market SMA) Cohort Analysis

Run date: 2026-12-25 20:38:48 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Periods | **2006-01-01 – 2010-12-31, 2018-01-01 – 2023-12-31** — each straddles a bear market |
| Hold | 366d (calendar) |
| Cohorts | bk50d_s20_v2.0, bk50d_s16_v2.0, bk50d_s12_v2.0 (366d) |
| Cohort variable | **the regime lookback N in `spy_close > mean(spy_close[-(N+1):-1])`** |
| Entry | next trading day's split/dividend-adjusted open |
| Filter under study | **SPY > 200d SMA — swept over N = 150/200/250/300/350 and switched off entirely; `SMA200 *` is the production setting and `regime off` the dropped-filter reference** |
| Rows overlap | **variant sweep, not a partition — rows do not sum to `regime off`** |
| Fixed filters | RSI<70, ADR>=3.0%, ADR_change<90%, roc_12m<100%, vol_surge<2.0x (no tight_range) |
| Ranking gate | QullamaggieRanking >= 44 |
| Price range | > $5 and < $250 |
| Min avg vol (20d) | >= 100K |
| Cooldown | 30 calendar days, applied after the regime gate as in production |
| Universe | US common stocks, market_cap >= 1.5B, excl. Comm/RE |
| Sortino | mean / RMS(min(r,0)) over all N x sqrt(365/hold), min 5 losers (turtlex/backtest/metrics.py) |

## Results

Each row is the **whole** signal population under that regime setting, so the rows overlap and do not sum to `regime off` — a signal clearing SMA150 usually clears SMA350 too. `SMA200 *` is the production setting; `regime off` applies no market filter at all. The gate runs before the 30-day cooldown, as in production, so a different lookback also changes which triggers win the cooldown slot — the row counts are not a pure subset relationship either.

Both windows deliberately straddle a bear market, since that is the only condition under which a regime filter can pay for itself: 2006-2010 covers the 2008 crash, 2018-2023 covers 2018 Q4, the 2020 Covid crash and 2022. They are **not** comparable with the other cohort studies, which all run 2015-2026.

```text
### 2006-01-01 – 2010-12-31 — bk50d_s20_v2.0

Regime            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
SMA150          592   +25.92   +32.74    76.0     2.571    7.81    -45.97
SMA200 *        366   +13.71   +22.99    66.7     1.503    4.37    -51.76
SMA250          218    +6.41   +14.13    58.7     0.749    2.47    -61.66
SMA300          196    +4.36   +11.75    55.6     0.596    2.13    -62.99
SMA350          139    +5.71   +13.20    57.6     0.613    2.17    -68.79
regime off     1066   +29.59   +38.91    76.4     2.659    8.20    -54.19

### 2006-01-01 – 2010-12-31 — bk50d_s16_v2.0

Regime            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
SMA150          653   +27.96   +33.10    76.4     2.754    8.25    -43.09
SMA200 *        416   +18.05   +24.57    69.2     1.782    5.08    -46.33
SMA250          246   +10.01   +17.06    63.0     1.036    3.13    -52.26
SMA300          219    +7.44   +13.99    58.9     0.806    2.57    -54.75
SMA350          156   +10.09   +15.70    61.5     0.850    2.70    -59.35
regime off     1221   +28.97   +37.36    75.3     2.541    7.71    -53.60

### 2006-01-01 – 2010-12-31 — bk50d_s12_v2.0

Regime            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
SMA150          674   +28.65   +33.46    77.3     2.764    8.35    -43.55
SMA200 *        443   +19.15   +25.40    70.9     1.774    5.22    -48.87
SMA250          273   +10.66   +17.95    64.8     1.052    3.24    -56.56
SMA300          239    +8.41   +14.18    59.4     0.774    2.53    -59.32
SMA350          171    +8.86   +14.89    60.8     0.730    2.47    -66.79
regime off     1292   +28.26   +36.11    74.8     2.335    7.06    -56.09

### 2018-01-01 – 2023-12-31 — bk50d_s20_v2.0

Regime            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
SMA150         1064   +43.93   +55.00    77.3     3.348    9.80    -59.16
SMA200 *       1024   +44.78   +56.35    78.4     3.488   10.38    -58.93
SMA250         1010   +46.71   +59.39    80.3     3.806   11.61    -57.81
SMA300         1038   +48.56   +60.83    81.1     3.969   12.29    -57.59
SMA350         1064   +49.57   +61.76    82.0     4.018   12.75    -58.11
regime off     1330   +42.55   +53.23    75.8     3.078    8.74    -61.09

### 2018-01-01 – 2023-12-31 — bk50d_s16_v2.0

Regime            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
SMA150         1169   +41.56   +53.34    75.8     3.144    8.97    -59.82
SMA200 *       1131   +43.01   +54.72    77.0     3.286    9.54    -59.64
SMA250         1096   +44.88   +57.48    78.5     3.514   10.36    -58.95
SMA300         1118   +46.32   +58.91    79.2     3.631   10.82    -59.28
SMA350         1138   +47.86   +59.99    79.9     3.671   11.11    -59.97
regime off     1440   +40.16   +51.05    73.7     2.817    7.77    -62.17

### 2018-01-01 – 2023-12-31 — bk50d_s12_v2.0

Regime            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
SMA150         1198   +41.46   +52.51    75.3     2.980    8.48    -62.12
SMA200 *       1159   +42.57   +54.05    76.4     3.127    9.04    -61.90
SMA250         1122   +44.59   +56.70    78.0     3.335    9.81    -61.05
SMA300         1146   +45.64   +57.86    78.6     3.425   10.17    -61.36
SMA350         1169   +46.96   +58.78    79.3     3.443   10.36    -62.28
regime off     1481   +39.55   +50.07    73.4     2.689    7.43    -63.80

```
