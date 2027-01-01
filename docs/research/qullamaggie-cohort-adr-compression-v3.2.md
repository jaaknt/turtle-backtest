# ADR Compression of bk50d_s20_v3.2, With Delisted Stocks

Run date: 2027-01-01 19:41:50 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2010-01-01 – 2025-12-31, one table per period |
| Hold | 366d (calendar); a stock that stops trading is sold at its last close |
| Cohorts | bk50d_s20_v3.2, bk50d_s20_v2.0 (366d) |
| Cohort variable | compression = ADR%(10) / ADR%(50), over the days before the signal date (shift-1) |
| Entry | next trading day's split/dividend-adjusted open |
| Filter under study | **<0.9 — removed; returns as the `<0.9 (kept)` row** |
| Company checks | v3.2 only: cash flow of 12 months > 0, shares up < 5% over a year, unknown fails |
| Fixed filters | RSI<70, ADR>=3.0%, roc_12m<100% (v2.0 only), vol_surge<2.0x (no tight_range) |
| Ranking gate | not applied |
| Market regime | SPY close > 200d SMA |
| Price range | > $5 and < $250 |
| Min avg vol (20d) | v3.2: >= 1000K as traded at the time; v2.0: >= 100K |
| Cooldown | 30 calendar days |
| Universe | **US common stocks, listed and delisted, with a 50-day median traded value before the signal date of at least $10M from 2010, $12M from 2016, $15M from 2021; no sector filter** |
| Sortino | mean / RMS(min(r,0)) over all N x sqrt(365/hold), min 5 losers (turtlex/backtest/metrics.py) |

## Results

Only completed trades count. The prices end on 2026-12-31, so those bought after 2025-12-30 are missing.

The `(kept)` row isn't the version itself: without the rule, a signal it would reject also starts the 30-day cooldown and
can suppress a later one that passes. `all rules` is the version with the rule in place.

v3.2 leaves out companies with an unknown figure. Of the v2.0 trades below, that is 20% of 1,649 in stocks
still listed, 33% of 659 in stocks delisted since, and 55% of 319 in the first period.
The delisted ones without both figures returned +14% on average, those with figures +27%, so part of the lead of
v3.2 over v2.0 can come from figures that are missing rather than bad.

```text
### bk50d_s20_v3.2, 2010-01-01 – 2015-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                 0        —        —       —         —       —         —
0.5 to 0.7            4        —        —       —         —       —         —
0.7 to 0.8           24    +1.44    -4.92    50.0    -0.156    0.71    -93.75
0.8 to 0.9           47   +10.61   +23.46    59.6     1.006    2.86    -61.12
0.9 to 1             41    -5.78    -4.24    46.3    -0.147    0.76    -78.46
1 to 1.3             88    +8.52   +13.04    61.4     0.683    2.40    -61.12
>= 1.3               14    +2.83    +2.62    57.1     0.118    1.22    -57.50
─────────────────────────────────────────────────────────────────────────────
ALL                 218    +5.90    +9.71    56.9     0.408    1.77    -72.63
<0.9 (kept)          75    +6.13   +14.76    57.3     0.569    2.08    -77.03
all rules            89    +6.13   +16.13    56.2     0.658    2.25    -73.19

### bk50d_s20_v3.2, 2016-01-01 – 2020-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                10   +44.23   +71.07   100.0       n/a     inf     +0.36
0.5 to 0.7          167   +60.88   +70.55    88.6     7.453   29.75    -39.71
0.7 to 0.8          140   +52.82   +63.51    85.7     4.585   15.10    -51.71
0.8 to 0.9          133   +30.57   +45.42    74.4     2.182    6.52    -73.87
0.9 to 1            106   +27.45   +42.57    72.6     2.308    6.44    -64.50
1 to 1.3            159   +35.41   +48.67    78.0     2.847    7.92    -57.85
>= 1.3               46   +28.07   +63.89    80.4     3.541   11.64    -75.67
─────────────────────────────────────────────────────────────────────────────
ALL                 761   +43.86   +56.00    80.8     3.481   10.78    -59.58
<0.9 (kept)         450   +51.75   +60.94    83.8     4.100   13.85    -58.02
all rules           514   +47.51   +58.61    83.5     4.041   13.77    -56.80

### bk50d_s20_v3.2, 2021-01-01 – 2025-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                 3        —        —       —         —       —         —
0.5 to 0.7           43   +16.83   +71.15    62.8     3.483    8.37    -70.63
0.7 to 0.8           84    +7.10   +33.45    58.3     1.379    3.49    -71.29
0.8 to 0.9          142   +24.11   +49.77    65.5     2.451    5.99    -60.64
0.9 to 1            159   +13.18   +28.30    58.5     1.239    3.39    -70.12
1 to 1.3            324    +8.27   +30.14    57.1     1.218    3.25    -71.91
>= 1.3               73   +17.50   +27.88    65.8     1.382    3.93    -65.28
─────────────────────────────────────────────────────────────────────────────
ALL                 828   +12.83   +35.42    60.0     1.542    3.97    -68.58
<0.9 (kept)         272   +16.55   +47.88    62.9     2.225    5.40    -65.98
all rules           346   +18.18   +47.13    63.0     2.146    5.31    -67.37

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
