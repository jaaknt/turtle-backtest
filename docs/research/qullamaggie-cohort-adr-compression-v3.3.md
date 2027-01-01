# ADR Compression of bk50d_s20_v3.3, With Delisted Stocks

Run date: 2027-01-01 20:27:44 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2010-01-01 – 2025-12-31, one table per period |
| Hold | 366d (calendar); a stock that stops trading is sold at its last close |
| Cohorts | bk50d_s20_v3.3, bk50d_s20_v2.0 (366d) |
| Cohort variable | compression = ADR%(10) / ADR%(50), over the days before the signal date (shift-1) |
| Entry | next trading day's split/dividend-adjusted open |
| Filter under study | **<0.9 — removed; returns as the `<0.9 (kept)` row** |
| Company checks | v3.3 only: cash flow of 12 months > 0, shares up < 5% over a year, unknown fails |
| Fixed filters | RSI<70, ADR>=3.0%, roc_12m<100% (v2.0 only), vol_surge<2.0x (no tight_range) |
| Ranking gate | not applied |
| Market regime | SPY close > 200d SMA |
| Price range | > $5 and < $250 |
| Min avg vol (20d) | v2.0 only: >= 100K |
| Cooldown | 30 calendar days |
| Universe | **US common stocks, listed and delisted, with a 50-day median traded value before the signal date of at least $20M from 2010, $24M from 2016, $30M from 2021 (v3.3), or $10M from 2010, $12M from 2016, $15M from 2021 (v2.0); no sector filter** |
| Sortino | mean / RMS(min(r,0)) over all N x sqrt(365/hold), min 5 losers (turtlex/backtest/metrics.py) |

## Results

Only completed trades count. The prices end on 2026-12-31, so those bought after 2025-12-30 are missing.

The `(kept)` row isn't the version itself: without the rule, a signal it would reject also starts the 30-day cooldown and
can suppress a later one that passes. `all rules` is the version with the rule in place.

v3.3 leaves out companies with an unknown figure. Of the v2.0 trades below, that is 20% of 1,649 in stocks
still listed, 33% of 659 in stocks delisted since, and 55% of 319 in the first period.
The delisted ones without both figures returned +14% on average, those with figures +27%, so part of the lead of
v3.3 over v2.0 can come from figures that are missing rather than bad.

```text
### bk50d_s20_v3.3, 2010-01-01 – 2015-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                 0        —        —       —         —       —         —
0.5 to 0.7            3        —        —       —         —       —         —
0.7 to 0.8           24    +6.88    -0.04    58.3    -0.001    1.00    -93.75
0.8 to 0.9           40   +13.59   +28.02    65.0     1.498    4.01    -52.97
0.9 to 1             38    -1.62    -4.11    50.0    -0.150    0.75    -80.06
1 to 1.3             87    +4.77    +9.66    57.5     0.424    1.83    -74.48
>= 1.3               15    +0.52    -5.98    53.3    -0.210    0.63    -72.78
─────────────────────────────────────────────────────────────────────────────
ALL                 207    +5.08    +8.60    57.5     0.355    1.68    -74.93
<0.9 (kept)          67   +10.38   +17.70    62.7     0.767    2.61    -75.13
all rules            81   +10.38   +18.54    60.5     0.797    2.64    -75.29

### bk50d_s20_v3.3, 2016-01-01 – 2020-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                 8   +35.99   +77.63   100.0       n/a     inf     +7.86
0.5 to 0.7          163   +57.45   +65.01    89.0     8.120   34.43    -32.63
0.7 to 0.8          138   +53.04   +60.74    85.5     4.552   15.91    -55.02
0.8 to 0.9          136   +27.13   +44.75    77.2     2.853    8.52    -57.10
0.9 to 1            104   +26.31   +35.04    69.2     1.968    5.47    -61.36
1 to 1.3            132   +39.25   +49.14    79.5     2.834    8.28    -61.06
>= 1.3               46   +27.65   +65.72    82.6     6.318   18.23    -37.42
─────────────────────────────────────────────────────────────────────────────
ALL                 727   +40.85   +53.43    81.3     3.768   11.88    -53.49
<0.9 (kept)         445   +47.00   +57.72    84.5     4.653   16.22    -48.81
all rules           502   +44.19   +55.02    83.5     4.493   15.35    -47.48

### bk50d_s20_v3.3, 2021-01-01 – 2025-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 0.5                 3        —        —       —         —       —         —
0.5 to 0.7           41   +17.85   +96.10    63.4     5.845   13.22    -51.83
0.7 to 0.8           82    +7.10   +29.62    57.3     1.241    3.20    -64.98
0.8 to 0.9          137   +22.19   +48.12    63.5     2.439    5.87    -59.92
0.9 to 1            152   +16.42   +32.04    58.6     1.413    3.74    -68.85
1 to 1.3            317    +3.50   +25.28    52.4     1.001    2.75    -71.29
>= 1.3               68   +19.04   +30.20    69.1     1.436    4.21    -72.13
─────────────────────────────────────────────────────────────────────────────
ALL                 800   +11.08   +34.98    58.0     1.524    3.86    -66.92
<0.9 (kept)         263   +15.17   +49.62    61.6     2.413    5.68    -60.37
all rules           336   +17.04   +47.51    61.0     2.198    5.28    -64.93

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
