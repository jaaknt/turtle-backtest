# Entry Price of bk50d_s20_v3.5, With Delisted Stocks

Run date: 2027-01-02 02:55:22 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2010-01-01 – 2025-12-31, one table per period |
| Hold | 366d (calendar); a stock that stops trading is sold at its last close |
| Cohorts | bk50d_s20_v3.5, bk50d_s20_v2.0 (366d) |
| Cohort variable | raw close on the signal date, in dollars |
| Entry | next trading day's split/dividend-adjusted open |
| Filter under study | **$5-$250 — removed; returns as the `(kept)` row** |
| Company checks | v3.5 only: cash flow of 12 months > 0, shares up < 5% over a year, unknown fails |
| Fixed filters | RSI<70, ADR>=3.0%, ADR_change<90%, roc_12m<200% (v3.5) or <100% (v2.0), vol_surge<2.0x (no tight_range) |
| Breakout | close above the highest close of 20 days (v3.5) or 50 days (v2.0) |
| Ranking gate | not applied |
| Market regime | SPY close > 200d SMA |
| Price range | **v2.0 only, removed — this is the cohort variable** |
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

v3.5 itself has no limit on the price, so its `all rules` row equals `ALL`. Only v2.0 has the limit.

```text
### bk50d_s20_v3.5, 2010-01-01 – 2015-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 5                   3        —        —       —         —       —         —
5 to 10               9   +13.75   +43.81    66.7       n/a    5.92    -71.06
10 to 20             14    +1.79   +11.90    57.1     0.687    2.28    -42.74
20 to 50             36   +11.24   +16.81    63.9     0.704    2.49    -93.75
50 to 100            13    -1.44    -3.11    46.2    -0.102    0.82    -75.78
100 to 250            4        —        —       —         —       —         —
250 to 700            0        —        —       —         —       —         —
700 to 2000           0        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                  79    +8.61   +16.31    59.5     0.685    2.39    -80.20
$5-$250 (kept)       76    +8.12   +15.49    59.2     0.656    2.34    -80.20
all rules            79    +8.61   +16.31    59.5     0.685    2.39    -80.20

### bk50d_s20_v3.5, 2016-01-01 – 2020-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 5                   5   +45.33   +87.77   100.0       n/a     inf    +18.15
5 to 10              27   +78.92  +131.48    81.5    18.668   56.45    -27.11
10 to 20            102   +46.17   +71.69    79.4     4.732   13.65    -55.37
20 to 50            194   +45.79   +54.55    85.1     4.338   15.71    -50.68
50 to 100           120   +44.79   +49.30    89.2     6.663   31.77    -26.84
100 to 250           67   +44.29   +45.73    83.6     5.366   16.11    -30.07
250 to 700           23   +43.21   +70.26    82.6       n/a   35.98    -25.62
700 to 2000           3        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                 541   +45.26   +59.98    84.3     5.300   18.46    -43.89
$5-$250 (kept)      510   +46.70   +59.66    84.5     5.210   18.32    -45.11
all rules           541   +45.26   +59.98    84.3     5.300   18.46    -43.89

### bk50d_s20_v3.5, 2021-01-01 – 2025-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 5                   2        —        —       —         —       —         —
5 to 10              17    -6.09   +31.07    41.2     1.379    3.18    -57.31
10 to 20             35   +37.01   +46.77    68.6     2.272    5.94    -87.79
20 to 50             93   +26.13   +48.44    65.6     2.573    6.35    -60.91
50 to 100            81   +16.27   +45.97    61.7     2.245    5.32    -60.36
100 to 250           67    +4.02   +59.93    55.2     2.555    5.75    -60.49
250 to 700           29   +10.90   +27.45    51.7     1.042    2.73    -69.43
700 to 2000           3        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                 327   +17.80   +46.86    60.9     2.207    5.28    -63.76
$5-$250 (kept)      293   +17.80   +49.18    61.1     2.360    5.62    -63.50
all rules           327   +17.80   +46.86    60.9     2.207    5.28    -63.76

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
