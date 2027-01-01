# Entry Price of bk50d_s20_v3.2, With Delisted Stocks

Run date: 2027-01-01 19:41:50 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2010-01-01 – 2025-12-31, one table per period |
| Hold | 366d (calendar); a stock that stops trading is sold at its last close |
| Cohorts | bk50d_s20_v3.2, bk50d_s20_v2.0 (366d) |
| Cohort variable | raw close on the signal date, in dollars |
| Entry | next trading day's split/dividend-adjusted open |
| Filter under study | **$5-$250 — removed; returns as the `$5-$250 (kept)` row** |
| Company checks | v3.2 only: cash flow of 12 months > 0, shares up < 5% over a year, unknown fails |
| Fixed filters | RSI<70, ADR>=3.0%, ADR_change<90%, roc_12m<100% (v2.0 only), vol_surge<2.0x (no tight_range) |
| Ranking gate | not applied |
| Market regime | SPY close > 200d SMA |
| Price range | **removed — this is the cohort variable** |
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
< 5                   3        —        —       —         —       —         —
5 to 10              14   +12.18   +40.18    57.1     1.369    3.72    -71.06
10 to 20             19    +2.93   +15.64    57.9     0.674    2.25    -66.30
20 to 50             40    +7.20   +12.26    57.5     0.481    1.91    -77.16
50 to 100            14    +6.88    +8.58    57.1     0.477    1.93    -45.38
100 to 250            2        —        —       —         —       —         —
250 to 700            0        —        —       —         —       —         —
700 to 2000           0        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                  92    +6.88   +16.81    56.5     0.683    2.29    -73.19
$5-$250 (kept)       89    +6.13   +16.13    56.2     0.658    2.25    -73.19
all rules            89    +6.13   +16.13    56.2     0.658    2.25    -73.19

### bk50d_s20_v3.2, 2016-01-01 – 2020-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 5                  13   +18.15   +54.52    61.5     1.224    3.10    -96.59
5 to 10              43   +60.88   +94.64    81.4     5.815   17.61    -60.54
10 to 20            152   +52.26   +69.50    82.2     4.989   15.58    -54.18
20 to 50            215   +43.45   +50.10    83.7     3.258   11.26    -60.43
50 to 100            68   +41.68   +49.15    89.7     6.883   38.92    -25.96
100 to 250           34   +47.92   +40.69    79.4     3.593    9.70    -31.15
250 to 700           12   +71.15   +97.93    83.3       n/a   19.58    -48.66
700 to 2000           1        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                 538   +47.39   +59.52    83.1     3.859   13.00    -59.97
$5-$250 (kept)      512   +47.51   +58.85    83.6     4.220   14.30    -54.51
all rules           514   +47.51   +58.61    83.5     4.041   13.77    -56.80

### bk50d_s20_v3.2, 2021-01-01 – 2025-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 5                   8    +2.12   +18.60    62.5       n/a    2.23    -72.44
5 to 10              32    +4.13   +42.59    53.1     2.127    5.03    -59.54
10 to 20             74   +28.59   +41.03    70.3     1.879    5.30    -79.66
20 to 50            129   +18.24   +38.91    62.0     1.737    4.40    -67.60
50 to 100            66   +13.96   +52.51    60.6     2.557    5.93    -59.07
100 to 250           45    +7.81   +76.03    64.4     3.149    7.09    -60.86
250 to 700           16   +40.57   +41.58    68.8     1.801    4.54    -61.79
700 to 2000           1        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                 371   +18.75   +46.24    63.3     2.085    5.19    -67.97
$5-$250 (kept)      346   +18.18   +47.13    63.0     2.146    5.31    -67.37
all rules           346   +18.18   +47.13    63.0     2.146    5.31    -67.37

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
