# ADR Compression of bk50d_s20_v3.4, With Delisted Stocks

Run date: 2027-01-01 22:53:38 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2010-01-01 – 2025-12-31, one table per period |
| Hold | 366d (calendar); a stock that stops trading is sold at its last close |
| Cohorts | bk50d_s20_v3.4, bk50d_s20_v2.0 (366d) |
| Cohort variable | compression = ADR%(10) / ADR%(50), over the days before the signal date (shift-1) |
| Entry | next trading day's split/dividend-adjusted open |
| Filter under study | **<0.9 — removed; returns as the `<0.9 (kept)` row** |
| Company checks | v3.4 only: cash flow of 12 months > 0, shares up < 5% over a year, unknown fails |
| Fixed filters | RSI<70, ADR>=3.0%, roc_12m<100% (v2.0 only), vol_surge<2.0x (no tight_range) |
| Breakout | close above the highest close of 20 days (v3.4) or 50 days (v2.0) |
| Ranking gate | not applied |
| Market regime | SPY close > 200d SMA |
| Price range | v2.0 only: > $5 and < $250 |
| Min avg vol (20d) | v2.0 only: >= 100K |
| Cooldown | 30 calendar days |
| Universe | **US common stocks, listed and delisted, with a 50-day median traded value before the signal date of at least $20M from 2010, $24M from 2016, $30M from 2021 (v3.4), or $10M from 2010, $12M from 2016, $15M from 2021 (v2.0); no sector filter** |
| Sortino | mean / RMS(min(r,0)) over all N x sqrt(365/hold), min 5 losers (turtlex/backtest/metrics.py) |

## Results

Only completed trades count. The prices end on 2026-12-31, so those bought after 2025-12-30 are missing.

The `(kept)` row isn't the version itself: without the rule, a signal it would reject also starts the 30-day cooldown and
can suppress a later one that passes. `all rules` is the version with the rule in place.

v3.4 leaves out companies with an unknown figure. Of the v2.0 trades below, that is 20% of 1,649 in stocks
still listed, 33% of 659 in stocks delisted since, and 55% of 319 in the first period.
The delisted ones without both figures returned +14% on average, those with figures +27%, so part of the lead of
v3.4 over v2.0 can come from figures that are missing rather than bad.

```text
### bk50d_s20_v3.4, 2010-01-01 – 2015-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                 0        —        —       —         —       —         —
0.5 to 0.7            3        —        —       —         —       —         —
0.7 to 0.8           24    +6.88    -0.04    58.3    -0.001    1.00    -93.75
0.8 to 0.9           42   +13.59   +25.99    64.3     1.317    3.60    -54.46
0.9 to 1             41    -4.37    -0.59    48.8    -0.022    0.96    -76.60
1 to 1.3             92    +3.59    +8.68    56.5     0.360    1.69    -76.46
>= 1.3               15    +0.52    -5.98    53.3    -0.210    0.63    -72.78
─────────────────────────────────────────────────────────────────────────────
ALL                 217    +4.77    +8.49    56.7     0.342    1.64    -76.47
<0.9 (kept)          69   +10.38   +16.76    62.3     0.714    2.47    -75.13
all rules            84   +10.50   +19.20    60.7     0.819    2.68    -75.29

### bk50d_s20_v3.4, 2016-01-01 – 2020-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                10   +28.98   +54.16    80.0       n/a    7.82    -53.84
0.5 to 0.7          183   +58.09   +67.73    89.1     8.996   40.33    -30.30
0.7 to 0.8          152   +53.27   +60.11    85.5     4.918   17.30    -48.28
0.8 to 0.9          150   +26.70   +53.81    75.3     3.284    9.17    -56.84
0.9 to 1            109   +29.84   +38.16    71.6     2.184    6.13    -61.36
1 to 1.3            146   +36.64   +48.70    79.5     2.875    8.40    -58.68
>= 1.3               50   +27.65   +62.62    82.0     5.357   15.33    -42.82
─────────────────────────────────────────────────────────────────────────────
ALL                 800   +41.13   +55.68    81.1     3.951   12.33    -52.77
<0.9 (kept)         495   +47.73   +60.90    83.6     4.886   16.52    -48.91
all rules           557   +44.29   +57.80    82.8     4.651   15.45    -48.32

### bk50d_s20_v3.4, 2021-01-01 – 2025-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                 4        —        —       —         —       —         —
0.5 to 0.7           43   +27.76   +97.10    67.4     6.166   14.50    -51.83
0.7 to 0.8           97    +5.60   +26.50    54.6     1.116    2.92    -64.98
0.8 to 0.9          160   +20.47   +45.34    63.1     2.364    5.67    -57.90
0.9 to 1            168   +14.73   +30.83    60.1     1.323    3.62    -70.78
1 to 1.3            365    +1.34   +22.96    51.0     0.890    2.52    -69.99
>= 1.3               85   +15.91   +25.98    64.7     1.180    3.43    -69.20
─────────────────────────────────────────────────────────────────────────────
ALL                 922    +9.94   +32.37    57.2     1.390    3.57    -66.77
<0.9 (kept)         304   +14.32   +46.29    60.9     2.288    5.37    -59.23
all rules           390   +16.27   +44.00    60.3     2.029    4.89    -64.31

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
