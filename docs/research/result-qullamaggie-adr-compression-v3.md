# ADR Compression of bk50d_s20_v3.0, With Delisted Stocks

Run date: 2027-01-01 13:06:28 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2010-01-01 – 2025-12-31, one table per period |
| Hold | 366d (calendar); a stock that stops trading is sold at its last close |
| Cohorts | bk50d_s20_v3.0, bk50d_s20_v2.0 (366d) |
| Cohort variable | compression = ADR%(10) / ADR%(50), over the days before the signal date (shift-1) |
| Entry | next trading day's split/dividend-adjusted open |
| Filter under study | **<0.9 — removed; returns as the `<0.9 (kept)` row** |
| Company checks | v3.0 only: cash flow of 12 months > 0, shares up < 5% over a year, unknown fails |
| Fixed filters | RSI<70, ADR>=3.0%, roc_12m<100%, vol_surge<2.0x (no tight_range) |
| Ranking gate | not applied |
| Market regime | SPY close > 200d SMA |
| Price range | > $5 and < $250 |
| Min avg vol (20d) | v2.0 only: >= 100K |
| Cooldown | 30 calendar days |
| Universe | **US common stocks, listed and delisted, with a 50-day median traded value before the signal date of at least $10M from 2010, $12M from 2016, $15M from 2021; no sector filter** |
| Sortino | mean / RMS(min(r,0)) over all N x sqrt(365/hold), min 5 losers (turtlex/backtest/metrics.py) |

## Results

Only completed trades count. The prices end on 2026-12-31, so those bought after 2025-12-30 are missing.

The `(kept)` row isn't the version itself: without the rule, a signal it would reject also starts the 30-day cooldown and
can suppress a later one that passes. `all rules` is the version with the rule in place.

v3.0 leaves out companies with unknown figures. Of the v2.0 trades below, that is 16% of 1,649 in stocks
still listed, 25% of 659 in stocks delisted since, and 35% of 319 in the first period.
The delisted ones without figures returned +13% on average, those with figures +26%, so part of the lead of
v3.0 over v2.0 can come from figures that are missing rather than bad.

```text
### bk50d_s20_v3.0, 2010-01-01 – 2015-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                 0        —        —       —         —       —         —
0.5 to 0.7            4        —        —       —         —       —         —
0.7 to 0.8           24    -4.45    -6.54    45.8    -0.215    0.61    -93.75
0.8 to 0.9           44    +6.81   +15.54    59.1     0.694    2.31    -61.12
0.9 to 1             35    +2.90    -0.56    60.0    -0.019    0.96    -87.21
1 to 1.3             75    +8.53   +10.12    56.0     0.426    1.81    -73.87
>= 1.3               14    -0.07    -1.64    50.0    -0.069    0.86    -72.78
─────────────────────────────────────────────────────────────────────────────
ALL                 196    +3.79    +6.76    56.1     0.263    1.50    -77.86
<0.9 (kept)          72    +4.71    +8.45    55.6     0.322    1.61    -77.40
all rules            83    +5.18    +9.71    55.4     0.374    1.72    -77.00

### bk50d_s20_v3.0, 2016-01-01 – 2020-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                13   +36.82   +62.32   100.0       n/a     inf     +0.36
0.5 to 0.7          229   +60.88   +68.59    90.8     9.282   41.73    -30.18
0.7 to 0.8          197   +52.64   +62.87    85.8     4.866   16.42    -50.01
0.8 to 0.9          161   +32.87   +44.17    76.4     2.234    6.89    -69.75
0.9 to 1            119   +33.07   +48.47    76.5     3.340    9.97    -56.68
1 to 1.3            192   +33.42   +46.98    81.8     3.051    9.69    -57.21
>= 1.3               62   +27.65   +36.84    77.4     1.698    5.32    -76.26
─────────────────────────────────────────────────────────────────────────────
ALL                 973   +44.08   +54.56    83.1     3.731   12.52    -56.74
<0.9 (kept)         600   +50.08   +60.03    85.5     4.467   16.02    -52.53
all rules           684   +45.78   +57.57    85.2     4.416   15.85    -50.85

### bk50d_s20_v3.0, 2021-01-01 – 2025-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                 2        —        —       —         —       —         —
0.5 to 0.7           53   +17.85   +71.43    66.0     3.007    7.30    -75.44
0.7 to 0.8           81    +4.22   +18.41    53.1     0.647    2.11    -79.28
0.8 to 0.9          136   +20.60   +45.47    61.8     2.448    5.95    -59.83
0.9 to 1            144   +14.24   +23.70    60.4     1.286    3.59    -58.57
1 to 1.3            260    +7.27   +21.52    56.2     0.894    2.64    -68.95
>= 1.3               67   +15.91   +12.74    64.2     0.590    2.18    -67.23
─────────────────────────────────────────────────────────────────────────────
ALL                 743   +12.63   +28.82    59.2     1.286    3.48    -67.47
<0.9 (kept)         272   +13.59   +42.47    60.3     1.856    4.62    -70.63
all rules           332   +15.72   +39.58    59.9     1.752    4.42    -69.93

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
