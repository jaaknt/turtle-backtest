# Qullamaggie Average-Volume Cohort Analysis

Run date: 2026-12-25 20:49:32 Tallinn time

> **⚠ A sub-floor cohort scoring well is not automatically a relaxation.** The `avg_vol_20 >= 100K` floor is partly a *tradability* constraint rather than a pure alpha filter: a 3-5% portfolio position in a thin name moves the price the backtest measures it at, so these returns are less attainable the lower the cohort sits. The floor is also denominated in **shares, not dollars**, so it is not a constant liquidity bar across the $5-$250 price band — a $200 name at 400K shares ($80M/day) is excluded while a $6 name at 600K shares ($3.6M/day) passes.

## Configuration

| Parameter | Value |
|---|---|
| Period | 2015-01-01 – 2026-06-26 |
| Hold | 366d (calendar) |
| Cohorts | bk50d_s20_v2.0, bk50d_s16_v2.0, bk50d_s12_v2.0 (366d) |
| Cohort variable | avg_vol_20 = mean(volume[-21:-1]) — raw shares, shift-1 |
| Entry | next trading day's split/dividend-adjusted open |
| Filter under study | **`avg_vol_20 >= 100K` — removed, otherwise the sub-floor cohort would be empty; returns as the `>=100K (cap)` row** |
| ⚠ Tradability | **this floor is partly a fill constraint, not pure alpha — a sub-floor cohort scoring well is not necessarily takeable at 3-5% position size. It is also denominated in shares, not dollars** |
| Fixed filters | RSI<70, ADR>=3.0%, ADR_change<90%, roc_12m<100%, vol_surge<2.0x (no tight_range) |
| Ranking gate | QullamaggieRanking >= 44 |
| Market regime | SPY close > 200d SMA |
| Price range | > $5 and < $250 |
| Cooldown | 30 calendar days |
| Universe | US common stocks, market_cap >= 1.5B, excl. Comm/RE |
| Sortino | mean / RMS(min(r,0)) over all N x sqrt(365/hold), min 5 losers (turtlex/backtest/metrics.py) |

## Results

```text
### bk50d_s20_v2.0

Cohort            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
(<100K)          68   +15.89   +65.78    63.2     2.665    6.70    -83.65
[100-250K)      129   +37.82   +60.64    74.4     3.680   10.27    -59.68
[250-500K)      221   +44.44   +58.64    79.2     3.786   10.90    -55.15
[500K-1M)       305   +42.23   +49.34    77.7     3.041    8.89    -57.67
[1-2M)          310   +42.34   +57.46    73.2     3.464    9.55    -57.84
[2-5M)          291   +34.43   +56.72    71.8     3.099    8.14    -60.39
[5-10M)         134   +42.78   +58.58    73.9     3.821    9.47    -47.74
(>10M)          127   +37.01   +56.73    75.6     3.305    9.44    -61.71
─────────────────────────────────────────────────────────────────────────
ALL            1585   +40.05   +56.58    74.6     3.316    9.14    -59.02
>=100K (cap)   1517   +40.74   +56.17    75.1     3.375    9.33    -57.80

### bk50d_s16_v2.0

Cohort            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
(<100K)          83   +12.53   +56.22    62.7     2.188    5.58    -84.83
[100-250K)      152   +37.31   +62.30    75.7     3.702   10.52    -60.99
[250-500K)      247   +43.42   +62.64    77.3     3.835   10.34    -56.00
[500K-1M)       323   +41.34   +52.62    77.1     3.252    9.56    -58.38
[1-2M)          337   +38.53   +55.31    73.3     3.486    9.58    -55.24
[2-5M)          334   +30.77   +54.61    70.7     2.847    7.46    -62.61
[5-10M)         157   +35.52   +54.46    71.3     3.116    7.91    -56.60
(>10M)          144   +36.52   +54.84    71.5     2.993    8.04    -62.27
─────────────────────────────────────────────────────────────────────────
ALL            1777   +37.73   +56.24    73.4     3.190    8.68    -60.41
>=100K (cap)   1694   +38.50   +56.24    74.0     3.281    8.95    -58.90

### bk50d_s12_v2.0

Cohort            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
(<100K)          89    +5.47   +54.56    59.6     1.983    5.03    -90.76
[100-250K)      167   +39.41   +65.59    74.9     3.350    9.45    -67.13
[250-500K)      252   +41.27   +57.51    76.2     3.334    8.87    -58.52
[500K-1M)       328   +41.00   +51.37    76.8     3.044    8.92    -60.52
[1-2M)          355   +37.12   +55.47    73.0     3.446    9.37    -55.76
[2-5M)          342   +29.34   +55.46    70.2     2.869    7.41    -62.13
[5-10M)         164   +34.02   +52.18    70.1     2.924    7.46    -58.08
(>10M)          152   +38.53   +53.71    71.1     2.995    8.01    -62.27
─────────────────────────────────────────────────────────────────────────
ALL            1849   +37.01   +55.45    72.7     3.027    8.18    -62.46
>=100K (cap)   1760   +37.78   +55.50    73.4     3.130    8.48    -60.46

```
