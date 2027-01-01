# ADR Compression of bk50d_s20_v3.1, With Delisted Stocks

Run date: 2027-01-01 19:00:50 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2010-01-01 – 2025-12-31, one table per period |
| Hold | 366d (calendar); a stock that stops trading is sold at its last close |
| Cohorts | bk50d_s20_v3.1, bk50d_s20_v2.0 (366d) |
| Cohort variable | compression = ADR%(10) / ADR%(50), over the days before the signal date (shift-1) |
| Entry | next trading day's split/dividend-adjusted open |
| Filter under study | **<0.9 — removed; returns as the `<0.9 (kept)` row** |
| Company checks | v3.1 only: cash flow of 12 months > 0, shares up < 5% over a year, unknown fails |
| Fixed filters | RSI<70, ADR>=3.0%, roc_12m<100%, vol_surge<2.0x (no tight_range) |
| Ranking gate | not applied |
| Market regime | SPY close > 200d SMA |
| Price range | > $5 and < $250 |
| Min avg vol (20d) | v3.1: >= 1000K as traded at the time; v2.0: >= 100K |
| Cooldown | 30 calendar days |
| Universe | **US common stocks, listed and delisted, with a 50-day median traded value before the signal date of at least $10M from 2010, $12M from 2016, $15M from 2021; no sector filter** |
| Sortino | mean / RMS(min(r,0)) over all N x sqrt(365/hold), min 5 losers (turtlex/backtest/metrics.py) |

## Results

Only completed trades count. The prices end on 2026-12-31, so those bought after 2025-12-30 are missing.

The `(kept)` row isn't the version itself: without the rule, a signal it would reject also starts the 30-day cooldown and
can suppress a later one that passes. `all rules` is the version with the rule in place.

v3.1 leaves out companies with an unknown figure. Of the v2.0 trades below, that is 20% of 1,649 in stocks
still listed, 33% of 659 in stocks delisted since, and 55% of 319 in the first period.
The delisted ones without both figures returned +14% on average, those with figures +27%, so part of the lead of
v3.1 over v2.0 can come from figures that are missing rather than bad.

```text
### bk50d_s20_v3.1, 2010-01-01 – 2015-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                 0        —        —       —         —       —         —
0.5 to 0.7            3        —        —       —         —       —         —
0.7 to 0.8           18    -4.45    -7.33    44.4    -0.227    0.60    -93.75
0.8 to 0.9           37    +2.93   +16.77    54.1     0.662    2.16    -61.66
0.9 to 1             28    +6.18    +1.89    57.1     0.071    1.13    -80.06
1 to 1.3             63    +8.53    +8.83    57.1     0.420    1.82    -64.98
>= 1.3               10    -0.07    +1.90    50.0     0.100    1.17    -42.69
─────────────────────────────────────────────────────────────────────────────
ALL                 159    +3.34    +7.99    55.3     0.329    1.62    -73.97
<0.9 (kept)          58    +3.14   +11.07    53.4     0.409    1.74    -80.02
all rules            67    +3.34   +13.44    53.7     0.529    1.99    -73.90

### bk50d_s20_v3.1, 2016-01-01 – 2020-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                10   +44.23   +71.07   100.0       n/a     inf     +0.36
0.5 to 0.7          164   +63.81   +72.49    89.6     9.915   40.80    -30.49
0.7 to 0.8          128   +58.75   +66.84    86.7     5.076   17.44    -50.90
0.8 to 0.9          114   +33.80   +47.52    76.3     2.219    6.93    -76.96
0.9 to 1             87   +30.35   +49.29    75.9     3.152    9.17    -57.81
1 to 1.3            132   +39.25   +49.52    81.1     3.173    9.52    -56.28
>= 1.3               44   +28.07   +40.08    81.8     2.203    7.88    -75.67
─────────────────────────────────────────────────────────────────────────────
ALL                 679   +46.46   +57.67    83.1     3.864   12.94    -58.26
<0.9 (kept)         416   +53.57   +63.87    85.3     4.515   16.34    -56.59
all rules           468   +50.54   +61.49    85.3     4.504   16.52    -54.18

### bk50d_s20_v3.1, 2021-01-01 – 2025-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                 2        —        —       —         —       —         —
0.5 to 0.7           38   +21.19   +76.39    68.4     3.625    9.11    -75.72
0.7 to 0.8           62    +3.31   +18.56    53.2     0.692    2.19    -75.52
0.8 to 0.9          101   +25.70   +56.47    66.3     3.140    7.70    -57.55
0.9 to 1            105   +15.85   +25.30    61.9     1.363    3.78    -60.48
1 to 1.3            208   +10.11   +26.18    56.2     1.067    2.95    -70.67
>= 1.3               55   +13.97   +12.75    63.6     0.622    2.24    -62.97
─────────────────────────────────────────────────────────────────────────────
ALL                 571   +13.25   +32.66    60.4     1.479    3.87    -66.96
<0.9 (kept)         203   +15.17   +48.51    63.1     2.252    5.52    -68.00
all rules           253   +19.23   +45.81    63.6     2.174    5.45    -67.45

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
