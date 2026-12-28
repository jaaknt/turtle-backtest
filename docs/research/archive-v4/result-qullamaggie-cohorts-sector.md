# Qullamaggie Sector Cohort Analysis

Run date: 2026-12-25 20:41:18 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2015-01-01 – 2026-06-26 |
| Hold | 366d (calendar) |
| Cohorts | bk50d_s20_v2.0, bk50d_s16_v2.0, bk50d_s12_v2.0 (366d) |
| Cohort variable | company GICS sector |
| Entry | next trading day's split/dividend-adjusted open |
| Filter under study | **Comm Services / Real Estate universe exclusion — removed; returns as the `excl Comm/RE (cap)` row** |
| Fixed filters | RSI<70, ADR>=3.0%, ADR_change<90%, roc_12m<100%, vol_surge<2.0x (no tight_range) |
| Ranking gate | QullamaggieRanking >= 44 |
| Market regime | SPY close > 200d SMA |
| Price range | > $5 and < $250 |
| Min avg vol (20d) | >= 100K |
| Cooldown | 30 calendar days |
| Universe | **US common stocks, market_cap >= 1.5B — sector exclusion lifted (the cohort variable)** |
| Sortino | mean / RMS(min(r,0)) over all N x sqrt(365/hold), min 5 losers (turtlex/backtest/metrics.py) |

## Results

```text
### bk50d_s20_v2.0

Cohort                        N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────────────
Communication Services       55   +24.15   +55.59    63.6     2.511    5.86    -67.99
Consumer Discretionary      232   +47.07   +65.66    83.2     5.344   18.02    -47.84
Consumer Staples             25   +39.59   +72.20    76.0     7.774   24.93    -33.36
Energy                      220   +35.13   +43.56    75.5     2.738    7.82    -56.37
Financials                  206   +47.01   +49.82    84.0     3.491   11.47    -55.56
Health Care                 311   +27.95   +51.64    64.6     2.457    6.01    -64.54
Industrials                 209   +49.74   +70.32    78.9     6.421   19.28    -41.30
Information Technology      149   +33.46   +60.64    70.5     2.826    7.00    -66.32
Materials                   154   +40.66   +55.00    72.7     3.184    8.20    -55.17
Real Estate                  49   +42.67   +43.72    91.8       n/a   77.06    -12.59
Utilities                    11    -4.37    +5.23    45.5     0.191    1.31    -69.57
─────────────────────────────────────────────────────────────────────────────────────
ALL                        1621   +40.66   +55.77    75.2     3.357    9.30    -57.60
excl Comm/RE (cap)         1517   +40.74   +56.17    75.1     3.375    9.33    -57.80

### bk50d_s16_v2.0

Cohort                        N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────────────
Communication Services       68   +24.27   +49.88    66.2     2.303    5.49    -61.39
Consumer Discretionary      262   +46.59   +61.73    79.8     4.042   12.61    -57.51
Consumer Staples             29   +27.38   +62.09    72.4     6.917   19.57    -31.73
Energy                      245   +34.65   +44.08    75.9     2.814    8.22    -56.47
Financials                  220   +46.35   +52.08    84.5     3.810   12.66    -52.88
Health Care                 364   +26.07   +49.58    62.9     2.266    5.45    -65.47
Industrials                 220   +49.21   +70.16    79.1     6.454   19.58    -40.58
Information Technology      166   +31.35   +71.12    70.5     3.423    8.38    -64.64
Materials                   176   +33.71   +54.58    70.5     3.144    8.02    -54.97
Real Estate                  53   +46.06   +46.43    92.5       n/a   88.38    -12.59
Utilities                    13   +20.43   +12.56    61.5     0.509    1.98    -69.57
─────────────────────────────────────────────────────────────────────────────────────
ALL                        1816   +38.05   +55.70    74.2     3.261    8.92    -58.64
excl Comm/RE (cap)         1695   +38.48   +56.22    74.0     3.281    8.95    -58.90

### bk50d_s12_v2.0

Cohort                        N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────────────
Communication Services       71   +23.89   +50.53    62.0     2.266    5.12    -61.36
Consumer Discretionary      265   +46.64   +61.70    78.9     4.061   12.51    -57.21
Consumer Staples             30   +29.45   +58.91    73.3     6.675   19.23    -31.73
Energy                      263   +32.78   +42.68    73.8     2.447    6.97    -61.26
Financials                  219   +46.27   +51.72    84.5     4.019   13.35    -50.88
Health Care                 391   +25.86   +49.90    63.4     2.165    5.26    -67.68
Industrials                 227   +49.58   +70.87    79.7     6.569   20.00    -40.58
Information Technology      169   +31.29   +68.73    70.4     3.323    8.21    -64.64
Materials                   184   +30.96   +53.05    69.0     2.967    7.39    -55.81
Real Estate                  54   +43.68   +44.42    90.7    16.342   80.92    -12.59
Utilities                    13    +0.28    +4.43    53.8     0.175    1.31    -69.57
─────────────────────────────────────────────────────────────────────────────────────
ALL                        1886   +37.51   +54.98    73.4     3.111    8.42    -60.11
excl Comm/RE (cap)         1761   +37.75   +55.48    73.4     3.130    8.48    -60.46

```
