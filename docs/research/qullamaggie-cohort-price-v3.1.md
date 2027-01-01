# Entry Price of bk50d_s20_v3.1, With Delisted Stocks

Run date: 2027-01-01 19:00:50 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2010-01-01 – 2025-12-31, one table per period |
| Hold | 366d (calendar); a stock that stops trading is sold at its last close |
| Cohorts | bk50d_s20_v3.1, bk50d_s20_v2.0 (366d) |
| Cohort variable | raw close on the signal date, in dollars |
| Entry | next trading day's split/dividend-adjusted open |
| Filter under study | **$5-$250 — removed; returns as the `$5-$250 (kept)` row** |
| Company checks | v3.1 only: cash flow of 12 months > 0, shares up < 5% over a year, unknown fails |
| Fixed filters | RSI<70, ADR>=3.0%, ADR_change<90%, roc_12m<100%, vol_surge<2.0x (no tight_range) |
| Ranking gate | not applied |
| Market regime | SPY close > 200d SMA |
| Price range | **removed — this is the cohort variable** |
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
< 5                   2        —        —       —         —       —         —
5 to 10              11   +10.61   +30.80    54.5     1.221    3.50    -61.66
10 to 20             14    +1.79    +8.44    57.1     0.320    1.56    -66.30
20 to 50             34    +5.90   +13.15    55.9     0.495    1.93    -93.75
50 to 100             7    -1.44    +2.09    42.9       n/a    1.24    -45.38
100 to 250            1        —        —       —         —       —         —
250 to 700            0        —        —       —         —       —         —
700 to 2000           0        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                  69    +3.34   +12.63    53.6     0.491    1.91    -73.90
$5-$250 (kept)       67    +3.34   +13.44    53.7     0.529    1.99    -73.90
all rules            67    +3.34   +13.44    53.7     0.529    1.99    -73.90

### bk50d_s20_v3.1, 2016-01-01 – 2020-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 5                  12   +29.34   +62.53    66.7       n/a    3.53    -96.59
5 to 10              40   +71.33  +101.64    85.0     6.096   19.14    -60.54
10 to 20            143   +52.34   +70.32    83.2     5.567   18.12    -48.57
20 to 50            192   +47.29   +54.34    86.5     3.870   15.20    -58.82
50 to 100            63   +39.25   +48.55    88.9     6.544   35.70    -25.96
100 to 250           28   +49.66   +41.71    82.1     3.793   10.20    -31.04
250 to 700            8   +71.15  +122.58   100.0       n/a     inf    +18.12
700 to 2000           0        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                 486   +50.54   +62.78    85.2     4.318   15.83    -57.70
$5-$250 (kept)      466   +50.54   +61.76    85.4     4.754   17.34    -51.53
all rules           468   +50.54   +61.49    85.3     4.504   16.52    -54.18

### bk50d_s20_v3.1, 2021-01-01 – 2025-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 5                   6   +12.57   +38.01    83.3       n/a    6.43    -42.00
5 to 10              24    -2.07   +32.70    45.8     1.420    3.41    -59.54
10 to 20             61   +24.15   +33.16    65.6     1.435    4.09    -79.66
20 to 50             94   +24.93   +41.26    67.0     2.082    5.50    -68.93
50 to 100            46   +13.96   +62.30    63.0     3.554    7.88    -46.51
100 to 250           28   +16.00   +72.82    64.3     3.040    6.86    -58.59
250 to 700            8    -1.21    +0.30    50.0       n/a    1.02    -61.79
700 to 2000           0        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                 267   +18.24   +44.27    63.7     2.084    5.24    -67.02
$5-$250 (kept)      253   +19.23   +45.81    63.6     2.174    5.45    -67.45
all rules           253   +19.23   +45.81    63.6     2.174    5.45    -67.45

### bk50d_s20_v2.0, 2010-01-01 – 2015-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 5                  28   -14.36   +16.33    46.4     0.513    1.77    -80.19
5 to 10              54    +8.99   +19.32    55.6     0.762    2.40    -67.71
10 to 20             83    -8.52    +2.07    44.6     0.061    1.09    -77.77
20 to 50            135    +2.82    +7.56    53.3     0.307    1.52    -65.66
50 to 100            41    +6.13   +14.84    58.5     0.608    2.27    -77.61
100 to 250            5   -18.26   +13.27    40.0       n/a    1.60    -48.77
250 to 700            2        —        —       —         —       —         —
700 to 2000           0        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                 348    +1.70    +9.57    51.4     0.342    1.58    -72.91
$5-$250 (kept)      318    +2.49    +9.15    51.9     0.332    1.57    -72.97
all rules           319    +2.46    +9.00    51.7     0.326    1.55    -72.97

### bk50d_s20_v2.0, 2016-01-01 – 2020-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 5                  54   +40.93   +88.05    64.8     2.689    6.62    -97.58
5 to 10             120   +44.43   +65.21    75.8     2.791    7.63    -72.73
10 to 20            272   +40.34   +52.34    72.8     2.466    6.86    -74.29
20 to 50            489   +39.80   +48.12    78.5     2.618    8.13    -66.76
50 to 100           260   +35.59   +38.76    80.4     2.636    8.92    -56.87
100 to 250          111   +31.19   +40.10    78.4     2.593    7.34    -53.50
250 to 700           23   +43.21   +71.71    82.6       n/a   36.71    -25.62
700 to 2000           4        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                1333   +38.97   +49.99    77.0     2.593    7.79    -69.13
$5-$250 (kept)     1252   +38.79   +48.02    77.4     2.573    7.76    -66.58
all rules          1259   +38.86   +47.91    77.3     2.547    7.69    -67.25

### bk50d_s20_v2.0, 2021-01-01 – 2025-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 5                  36    +0.57   +18.76    50.0     0.468    1.76    -86.85
5 to 10              83   +12.62   +46.19    55.4     1.456    3.65    -90.57
10 to 20            148    +3.62   +23.65    53.4     0.765    2.38    -86.64
20 to 50            274    +6.82   +24.92    53.6     0.866    2.54    -80.83
50 to 100           140    +5.11   +33.84    54.3     1.378    3.42    -69.05
100 to 250           84    +2.16   +32.92    53.6     1.236    3.32    -81.46
250 to 700           28   -11.27    +5.53    46.4     0.185    1.30    -77.24
700 to 2000           3        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                 796    +4.58   +28.40    53.6     0.973    2.74    -83.31
$5-$250 (kept)      729    +4.69   +29.72    53.9     1.039    2.87    -82.42
all rules           730    +4.64   +29.61    53.8     1.034    2.86    -82.42

```
