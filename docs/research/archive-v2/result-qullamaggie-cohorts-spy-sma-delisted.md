# Qullamaggie SPY Regime (market SMA) Cohort Analysis With Delisted Stocks

Run date: 2026-12-26 16:41:37 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2010-01-01 – 2025-12-31, one table per period |
| Hold | 366d (calendar); a stock that stops trading is sold at its last close |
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
| Universe | **US common stocks, listed and delisted, with a 50-day median traded value before the signal date of at least $10M from 2010, $12M from 2016, $15M from 2021; no sector filter** |
| Sortino | mean / RMS(min(r,0)) over all N x sqrt(365/hold), min 5 losers (turtlex/backtest/metrics.py) |

## Results

Each row is the **whole** signal population under that regime setting, so the rows overlap and do not sum to `regime off` — a signal clearing SMA150 usually clears SMA350 too. `SMA200 *` is the production setting; `regime off` applies no market filter at all. The gate runs before the 30-day cooldown, as in production, so a different lookback also changes which triggers win the cooldown slot — the row counts are not a pure subset relationship either.

```text
### 2010-01-01 – 2015-12-31 — bk50d_s20_v2.0

Regime            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
SMA150          292    -1.49    +8.20    49.0     0.280    1.46    -74.76
SMA200 *        276    -1.44    +8.06    49.3     0.271    1.45    -75.88
SMA250          273    -1.54    +7.66    48.7     0.256    1.42    -75.88
SMA300          302    -4.57    +6.92    47.7     0.234    1.38    -74.63
SMA350          310    -3.13    +7.29    48.1     0.248    1.40    -74.63
regime off      316    -3.13    +7.42    48.1     0.254    1.42    -74.63

### 2010-01-01 – 2015-12-31 — bk50d_s16_v2.0

Regime            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
SMA150          363    -4.56    +5.05    46.8     0.167    1.27    -78.58
SMA200 *        342    -3.84    +5.18    47.7     0.169    1.28    -79.66
SMA250          335    -4.15    +5.40    47.5     0.176    1.29    -80.33
SMA300          374    -5.41    +4.42    46.3     0.146    1.24    -78.94
SMA350          381    -4.15    +5.00    47.0     0.166    1.27    -78.28
regime off      392    -3.41    +5.75    47.2     0.193    1.32    -78.28

### 2010-01-01 – 2015-12-31 — bk50d_s12_v2.0

Regime            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
SMA150          394    -4.54    +5.31    47.2     0.176    1.29    -78.51
SMA200 *        372    -4.07    +5.34    47.8     0.175    1.29    -79.53
SMA250          366    -3.84    +5.66    48.1     0.184    1.30    -79.53
SMA300          407    -4.99    +4.63    46.9     0.154    1.25    -78.23
SMA350          413    -3.70    +5.15    47.7     0.171    1.28    -78.23
regime off      424    -2.80    +5.72    48.3     0.193    1.32    -77.66

### 2016-01-01 – 2020-12-31 — bk50d_s20_v2.0

Regime            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
SMA150         1041   +42.51   +51.12    76.8     2.572    7.55    -69.31
SMA200 *       1042   +42.49   +51.00    76.7     2.543    7.46    -69.80
SMA250         1062   +43.13   +52.07    77.0     2.640    7.75    -68.90
SMA300         1106   +43.79   +52.66    77.3     2.665    7.84    -69.16
SMA350         1159   +43.39   +52.83    77.5     2.688    7.95    -69.33
regime off     1209   +42.57   +52.93    77.2     2.704    8.01    -69.17

### 2016-01-01 – 2020-12-31 — bk50d_s16_v2.0

Regime            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
SMA150         1125   +40.34   +49.51    74.6     2.330    6.75    -74.08
SMA200 *       1126   +40.46   +49.53    74.6     2.318    6.72    -74.48
SMA250         1135   +40.74   +50.36    74.8     2.362    6.84    -74.51
SMA300         1174   +41.05   +50.63    74.9     2.370    6.86    -74.59
SMA350         1229   +40.99   +50.86    75.0     2.389    6.95    -74.51
regime off     1279   +39.79   +50.98    74.8     2.398    6.99    -74.87

### 2016-01-01 – 2020-12-31 — bk50d_s12_v2.0

Regime            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
SMA150         1154   +37.78   +47.65    73.1     2.174    6.17    -74.54
SMA200 *       1154   +38.06   +47.67    73.1     2.164    6.15    -74.88
SMA250         1165   +38.20   +48.40    73.2     2.197    6.23    -74.61
SMA300         1206   +39.04   +48.75    73.4     2.213    6.28    -74.68
SMA350         1262   +39.12   +49.08    73.6     2.240    6.38    -74.56
regime off     1317   +37.76   +49.18    73.6     2.253    6.45    -74.91

### 2021-01-01 – 2025-12-31 — bk50d_s20_v2.0

Regime            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
SMA150          500    +4.11   +25.73    52.0     0.833    2.45    -85.57
SMA200 *        472    +3.43   +25.90    51.7     0.822    2.42    -86.60
SMA250          451    +3.99   +26.95    52.1     0.847    2.46    -87.10
SMA300          447    +4.36   +28.17    52.6     0.890    2.55    -87.10
SMA350          432    +4.64   +29.49    53.2     0.938    2.64    -87.48
regime off      656    -3.50   +17.90    47.6     0.561    1.93    -85.15

### 2021-01-01 – 2025-12-31 — bk50d_s16_v2.0

Regime            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
SMA150          559    +0.98   +22.63    50.8     0.730    2.26    -85.75
SMA200 *        528    +1.04   +23.14    50.8     0.733    2.26    -86.29
SMA250          502    +0.76   +23.88    50.8     0.746    2.28    -86.74
SMA300          498    +2.98   +25.38    51.8     0.798    2.38    -87.23
SMA350          481    +3.05   +26.31    52.0     0.827    2.43    -87.06
regime off      729    -4.81   +15.73    46.5     0.490    1.80    -84.52

### 2021-01-01 – 2025-12-31 — bk50d_s12_v2.0

Regime            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
SMA150          588    +1.28   +22.33    50.7     0.701    2.21    -87.33
SMA200 *        553    +0.77   +22.45    50.3     0.690    2.18    -88.29
SMA250          526    +0.50   +23.12    50.4     0.698    2.19    -88.74
SMA300          523    +2.91   +24.66    51.4     0.749    2.29    -88.74
SMA350          505    +2.91   +25.42    51.5     0.770    2.32    -89.12
regime off      760    -5.43   +15.79    46.6     0.482    1.79    -85.99

```
