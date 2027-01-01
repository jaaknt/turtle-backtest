# Entry Price of bk50d_s20_v3.4, With Delisted Stocks

Run date: 2027-01-01 22:53:38 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2010-01-01 – 2025-12-31, one table per period |
| Hold | 366d (calendar); a stock that stops trading is sold at its last close |
| Cohorts | bk50d_s20_v3.4, bk50d_s20_v2.0 (366d) |
| Cohort variable | raw close on the signal date, in dollars |
| Entry | next trading day's split/dividend-adjusted open |
| Filter under study | **$5-$250 — removed; returns as the `$5-$250 (kept)` row** |
| Company checks | v3.4 only: cash flow of 12 months > 0, shares up < 5% over a year, unknown fails |
| Fixed filters | RSI<70, ADR>=3.0%, ADR_change<90%, roc_12m<100% (v2.0 only), vol_surge<2.0x (no tight_range) |
| Breakout | close above the highest close of 20 days (v3.4) or 50 days (v2.0) |
| Ranking gate | not applied |
| Market regime | SPY close > 200d SMA |
| Price range | **v2.0 only, removed — this is the cohort variable** |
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

v3.4 itself has no limit on the price, so its `all rules` row equals `ALL`. Only v2.0 has the limit.

```text
### bk50d_s20_v3.4, 2010-01-01 – 2015-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 5                   3        —        —       —         —       —         —
5 to 10              11   +42.41   +62.64    72.7       n/a    9.59    -71.06
10 to 20             14    +1.79   +11.90    57.1     0.687    2.28    -42.74
20 to 50             36   +11.24   +16.81    63.9     0.704    2.49    -93.75
50 to 100            16    +2.34    -0.68    50.0    -0.024    0.96    -75.78
100 to 250            4        —        —       —         —       —         —
250 to 700            0        —        —       —         —       —         —
700 to 2000           0        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                  84   +10.50   +19.20    60.7     0.819    2.68    -75.29
$5-$250 (kept)       81   +10.38   +18.54    60.5     0.797    2.64    -75.29
all rules            84   +10.50   +19.20    60.7     0.819    2.68    -75.29

### bk50d_s20_v3.4, 2016-01-01 – 2020-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 5                   5   +45.33   +87.77   100.0       n/a     inf    +18.15
5 to 10              28   +78.10  +126.60    78.6    18.121   52.19    -27.11
10 to 20            103   +45.00   +70.50    78.6     4.437   12.54    -56.88
20 to 50            199   +43.45   +52.82    83.9     3.964   13.69    -53.04
50 to 100           121   +44.73   +48.91    89.3     6.638   31.78    -26.84
100 to 250           71   +33.65   +42.90    80.3     3.881   11.57    -38.45
250 to 700           26   +35.95   +57.59    73.1     3.641   10.09    -55.31
700 to 2000           4        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                 557   +44.29   +57.80    82.8     4.651   15.45    -48.32
$5-$250 (kept)      522   +44.86   +58.01    83.3     4.747   16.09    -47.37
all rules           557   +44.29   +57.80    82.8     4.651   15.45    -48.32

### bk50d_s20_v3.4, 2021-01-01 – 2025-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 5                   3        —        —       —         —       —         —
5 to 10              21    -6.09   +31.90    42.9     1.557    3.56    -57.31
10 to 20             41   +45.17   +50.08    70.7     2.419    6.35    -70.07
20 to 50            108   +23.90   +45.10    63.0     2.266    5.47    -59.66
50 to 100            95   +16.27   +45.84    61.1     2.069    4.99    -70.34
100 to 250           84    +4.00   +48.16    54.8     2.027    4.64    -60.55
250 to 700           34   +27.98   +30.04    55.9     1.232    3.18    -69.43
700 to 2000           4        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                 390   +16.27   +44.00    60.3     2.029    4.89    -64.31
$5-$250 (kept)      349   +15.17   +45.83    60.2     2.119    5.06    -64.16
all rules           390   +16.27   +44.00    60.3     2.029    4.89    -64.31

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
