# ADR Compression of bk50d_s20_v3.0, With Delisted Stocks

Run date: 2027-01-01 12:41:30 Tallinn time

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

Only completed trades count. The prices end on 2026-06-30, so those bought after June 2025 are missing.

The `(kept)` row isn't the version itself: without the rule, a signal it would reject also starts the 30-day cooldown and
can suppress a later one that passes. `all rules` is the version with the rule in place.

v3.0 leaves out companies with unknown figures. Of the v2.0 trades below, that is 16% of 1,523 in stocks
still listed, 25% of 655 in stocks delisted since, and 35% of 319 in the first period.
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
0.5 to 0.7           51   +17.85   +75.17    66.7     3.453    8.30    -70.36
0.7 to 0.8           73    +4.29   +21.34    53.4     0.771    2.31    -76.20
0.8 to 0.9          104   +22.24   +44.39    64.4     2.444    6.07    -58.37
0.9 to 1            104    +7.95   +17.36    53.8     0.873    2.65    -60.26
1 to 1.3            195    +0.94   +11.85    50.8     0.466    1.81    -70.49
>= 1.3               49    +5.98    +5.43    57.1     0.222    1.40    -73.25
─────────────────────────────────────────────────────────────────────────────
ALL                 578    +7.89   +25.05    56.2     1.080    3.01    -67.61
<0.9 (kept)         230   +14.81   +43.91    61.7     1.969    4.85    -67.67
all rules           276   +15.72   +40.53    60.5     1.830    4.54    -67.32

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
< 0.5                 2        —        —       —         —       —         —
0.5 to 0.7           83   +11.63   +57.73    60.2     2.091    5.04    -84.26
0.7 to 0.8          147    -0.03   +15.94    49.7     0.539    1.91    -81.02
0.8 to 0.9          255   +10.64   +37.21    56.1     1.392    3.51    -77.51
0.9 to 1            285    -1.21   +16.70    48.8     0.541    1.94    -83.58
1 to 1.3            492    -8.73    +3.29    43.1     0.101    1.16    -85.37
>= 1.3               99    -5.58    +9.66    47.5     0.313    1.52    -82.09
─────────────────────────────────────────────────────────────────────────────
ALL                1363    -1.78   +17.64    48.9     0.580    1.98    -82.77
<0.9 (kept)         487    +4.89   +34.32    55.0     1.238    3.22    -79.44
all rules           600    +4.23   +29.55    53.5     1.014    2.81    -83.60

```
