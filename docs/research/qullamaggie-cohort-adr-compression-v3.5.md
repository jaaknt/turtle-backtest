# ADR Compression of bk50d_s20_v3.5, With Delisted Stocks

Run date: 2027-01-02 02:55:22 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2010-01-01 – 2025-12-31, one table per period |
| Hold | 366d (calendar); a stock that stops trading is sold at its last close |
| Cohorts | bk50d_s20_v3.5, bk50d_s20_v2.0 (366d) |
| Cohort variable | compression = ADR%(10) / ADR%(50), over the days before the signal date (shift-1) |
| Entry | next trading day's split/dividend-adjusted open |
| Filter under study | **<0.9 — removed; returns as the `(kept)` row** |
| Company checks | v3.5 only: cash flow of 12 months > 0, shares up < 5% over a year, unknown fails |
| Fixed filters | RSI<70, ADR>=3.0%, roc_12m<200% (v3.5) or <100% (v2.0), vol_surge<2.0x (no tight_range) |
| Breakout | close above the highest close of 20 days (v3.5) or 50 days (v2.0) |
| Ranking gate | not applied |
| Market regime | SPY close > 200d SMA |
| Price range | v2.0 only: > $5 and < $250 |
| Min avg vol (20d) | v2.0 only: >= 100K |
| Cooldown | 30 calendar days |
| Universe | **US common stocks, listed and delisted, with a 50-day median traded value before the signal date of at least $20M from 2010, $24M from 2016, $30M from 2021 (v3.5), or $10M from 2010, $12M from 2016, $15M from 2021 (v2.0); no sector filter** |
| Sortino | mean / RMS(min(r,0)) over all N x sqrt(365/hold), min 5 losers (turtlex/backtest/metrics.py) |

## Results

Only completed trades count. The prices end on 2026-12-31, so those bought after 2025-12-30 are missing.

The `(kept)` row isn't the version itself: without the rule, a signal it would reject also starts the 30-day cooldown and
can suppress a later one that passes. `all rules` is the version with the rule in place.

v3.5 leaves out companies with an unknown figure. Of the v2.0 trades below, that is 20% of 1,649 in stocks
still listed, 33% of 659 in stocks delisted since, and 55% of 319 in the first period.
The delisted ones without both figures returned +14% on average, those with figures +27%, so part of the lead of
v3.5 over v2.0 can come from figures that are missing rather than bad.

```text
### bk50d_s20_v3.5, 2010-01-01 – 2015-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                 0        —        —       —         —       —         —
0.5 to 0.7            3        —        —       —         —       —         —
0.7 to 0.8           21    +5.93    -3.88    52.4    -0.124    0.76    -93.75
0.8 to 0.9           41   +13.43   +22.81    63.4     1.142    3.22    -54.46
0.9 to 1             37    +1.39    +2.46    54.1     0.093    1.16    -80.06
1 to 1.3             89    +7.58    +9.89    58.4     0.415    1.81    -76.46
>= 1.3               15    +0.52    -5.98    53.3    -0.210    0.63    -72.78
─────────────────────────────────────────────────────────────────────────────
ALL                 206    +5.12    +8.74    57.8     0.353    1.68    -76.47
<0.9 (kept)          65    +7.64   +14.15    60.0     0.585    2.17    -75.13
all rules            79    +8.61   +16.31    59.5     0.685    2.39    -80.20

### bk50d_s20_v3.5, 2016-01-01 – 2020-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                10   +28.98   +54.16    80.0       n/a    7.82    -53.84
0.5 to 0.7          182   +58.15   +68.42    89.6    10.984   49.32    -24.95
0.7 to 0.8          147   +58.32   +62.65    87.8     5.505   20.88    -44.56
0.8 to 0.9          144   +29.06   +56.85    76.4     3.720   10.63    -54.76
0.9 to 1            102   +30.94   +41.64    73.5     2.732    7.80    -54.74
1 to 1.3            134   +40.16   +47.05    80.6     2.911    8.76    -57.47
>= 1.3               49   +28.05   +64.24    83.7     5.556   16.60    -42.82
─────────────────────────────────────────────────────────────────────────────
ALL                 768   +44.10   +57.41    82.6     4.437   14.40    -49.39
<0.9 (kept)         483   +50.28   +62.92    84.9     5.496   19.41    -44.73
all rules           541   +45.26   +59.98    84.3     5.300   18.46    -43.89

### bk50d_s20_v3.5, 2021-01-01 – 2025-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                 3        —        —       —         —       —         —
0.5 to 0.7           42   +26.15   +97.97    66.7     6.149   14.30    -51.83
0.7 to 0.8           79    +6.17   +25.32    55.7     1.044    2.81    -67.90
0.8 to 0.9          139   +22.81   +46.81    63.3     2.578    6.16    -57.61
0.9 to 1            131   +13.27   +27.40    58.0     1.261    3.42    -64.00
1 to 1.3            292    +2.87   +24.88    51.7     1.025    2.76    -66.06
>= 1.3               75   +14.64   +22.42    62.7     0.957    2.86    -72.13
─────────────────────────────────────────────────────────────────────────────
ALL                 761    +9.64   +33.16    57.3     1.487    3.74    -63.96
<0.9 (kept)         263   +15.17   +48.28    61.6     2.437    5.71    -59.26
all rules           327   +17.80   +46.86    60.9     2.207    5.28    -63.76

### bk50d_s20_v2.0, 2010-01-01 – 2015-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                 3        —        —       —         —       —         —
0.5 to 0.7           28    +9.34   +12.18    60.7     0.422    1.78    -68.97
0.7 to 0.8           76    -4.45    +0.04    47.4     0.001    1.00    -78.95
0.8 to 0.9          156    +1.85   +13.51    51.9     0.513    1.87    -69.56
0.9 to 1            158    -8.14    -4.70    41.8    -0.136    0.78    -89.20
1 to 1.3            245    -3.48    +5.58    48.2     0.195    1.32    -73.66
>= 1.3               50   -14.74    -4.85    36.0    -0.176    0.74    -77.29
─────────────────────────────────────────────────────────────────────────────
ALL                 716    -3.73    +3.91    47.2     0.132    1.22    -78.08
<0.9 (kept)         263    +2.46    +9.18    51.7     0.335    1.57    -71.87
all rules           319    +2.46    +9.00    51.7     0.326    1.55    -72.97

### bk50d_s20_v2.0, 2016-01-01 – 2020-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                23   +40.05   +58.73    91.3       n/a   37.06    -29.36
0.5 to 0.7          370   +57.63   +62.72    87.6     4.448   16.74    -57.00
0.7 to 0.8          340   +43.82   +50.46    77.6     2.805    8.32    -64.05
0.8 to 0.9          344   +24.02   +35.80    68.6     1.503    4.30    -76.83
0.9 to 1            281   +20.94   +36.52    68.0     1.549    4.40    -74.21
1 to 1.3            437   +25.12   +40.05    71.2     2.088    5.78    -64.19
>= 1.3              106   +25.87   +35.57    69.8     1.623    4.52    -72.84
─────────────────────────────────────────────────────────────────────────────
ALL                1901   +34.09   +45.01    74.8     2.270    6.58    -68.48
<0.9 (kept)        1077   +41.26   +50.17    78.5     2.672    8.12    -67.60
all rules          1259   +38.86   +47.91    77.3     2.547    7.69    -67.25

### bk50d_s20_v2.0, 2021-01-01 – 2025-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                 3        —        —       —         —       —         —
0.5 to 0.7           89   +11.63   +55.64    60.7     1.926    4.71    -84.39
0.7 to 0.8          171    +0.77   +16.19    50.3     0.553    1.94    -81.96
0.8 to 0.9          323    +6.89   +36.59    55.4     1.379    3.49    -75.88
0.9 to 1            368    +2.25   +19.82    52.4     0.687    2.24    -80.56
1 to 1.3            624    -2.83   +11.70    48.2     0.383    1.64    -83.26
>= 1.3              132    +1.02   +15.31    52.3     0.522    1.92    -80.51
─────────────────────────────────────────────────────────────────────────────
ALL                1710    +2.26   +21.29    51.8     0.731    2.28    -81.22
<0.9 (kept)         586    +5.28   +33.78    54.9     1.221    3.19    -79.22
all rules           730    +4.64   +29.61    53.8     1.034    2.86    -82.42

```
