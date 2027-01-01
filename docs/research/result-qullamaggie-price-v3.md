# Entry Price of bk50d_s20_v3.0, With Delisted Stocks

Run date: 2027-01-01 12:41:29 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2010-01-01 – 2025-12-31, one table per period |
| Hold | 366d (calendar); a stock that stops trading is sold at its last close |
| Cohorts | bk50d_s20_v3.0, bk50d_s20_v2.0 (366d) |
| Cohort variable | raw close on the signal date, in dollars |
| Entry | next trading day's split/dividend-adjusted open |
| Filter under study | **$5-$250 — removed; returns as the `$5-$250 (kept)` row** |
| Company checks | v3.0 only: cash flow of 12 months > 0, shares up < 5% over a year, unknown fails |
| Fixed filters | RSI<70, ADR>=3.0%, ADR_change<90%, roc_12m<100%, vol_surge<2.0x (no tight_range) |
| Ranking gate | not applied |
| Market regime | SPY close > 200d SMA |
| Price range | **removed — this is the cohort variable** |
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
< 5                   2        —        —       —         —       —         —
5 to 10               9   +10.61   +23.54    55.6       n/a    2.68    -61.66
10 to 20             14    +1.79    +8.44    57.1     0.320    1.56    -66.30
20 to 50             46    +6.84   +13.02    60.9     0.586    2.20    -77.16
50 to 100            12    -4.70   -12.80    33.3    -0.348    0.42    -75.78
100 to 250            2        —        —       —         —       —         —
250 to 700            0        —        —       —         —       —         —
700 to 2000           0        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                  85    +5.18    +9.14    55.3     0.349    1.66    -77.00
$5-$250 (kept)       83    +5.18    +9.71    55.4     0.374    1.72    -77.00
all rules            83    +5.18    +9.71    55.4     0.374    1.72    -77.00

### bk50d_s20_v3.0, 2016-01-01 – 2020-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 5                  12   +29.34   +62.53    66.7       n/a    3.53    -96.59
5 to 10              40   +71.33  +101.64    85.0     6.096   19.14    -60.54
10 to 20            147   +52.34   +69.53    83.0     5.377   17.24    -49.86
20 to 50            261   +46.40   +54.50    84.7     3.824   13.47    -54.79
50 to 100           160   +43.82   +47.20    89.4     5.919   27.87    -30.10
100 to 250           74   +33.53   +44.79    83.8     4.124   12.70    -39.44
250 to 700           22   +46.31   +67.76    81.8       n/a   33.27    -25.62
700 to 2000           2        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                 718   +45.32   +57.96    84.8     4.253   15.20    -53.40
$5-$250 (kept)      682   +45.78   +57.74    85.3     4.596   16.39    -49.04
all rules           684   +45.78   +57.57    85.2     4.416   15.85    -50.85

### bk50d_s20_v3.0, 2021-01-01 – 2025-12-31

Cohort                N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────────
< 5                   5   +22.14   +54.02   100.0       n/a     inf     +1.24
5 to 10              18    -5.90   +29.06    44.4     1.261    3.13    -59.54
10 to 20             47   +25.92   +37.20    68.1     1.659    4.66    -81.63
20 to 50             98   +23.90   +40.28    65.3     1.856    4.87    -71.50
50 to 100            71   +10.81   +37.18    56.3     1.741    4.05    -53.48
100 to 250           42    +2.40   +55.41    54.8     2.331    5.23    -58.07
250 to 700           14   -11.27    +6.14    42.9     0.209    1.32    -69.43
700 to 2000           3        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                 298   +16.55   +39.04    60.7     1.755    4.40    -67.47
$5-$250 (kept)      276   +15.72   +40.53    60.5     1.830    4.54    -67.32
all rules           276   +15.72   +40.53    60.5     1.830    4.54    -67.32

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
< 5                  30    -0.20   +22.54    46.7     0.525    1.82    -86.85
5 to 10              68   +12.93   +51.17    55.9     1.590    3.92    -95.38
10 to 20            121    +6.05   +24.35    54.5     0.758    2.35    -88.46
20 to 50            227    +5.41   +23.45    52.0     0.804    2.41    -81.91
50 to 100           113    +4.57   +30.48    54.0     1.219    3.14    -72.30
100 to 250           70    +2.16   +36.91    54.3     1.406    3.64    -79.11
250 to 700           21   -13.49    -0.76    42.9    -0.024    0.96    -77.24
700 to 2000           3        —        —       —         —       —         —
>= 2000               0        —        —       —         —       —         —
─────────────────────────────────────────────────────────────────────────────
ALL                 653    +4.02   +28.41    53.1     0.951    2.69    -84.66
$5-$250 (kept)      599    +4.24   +29.68    53.6     1.020    2.82    -84.03
all rules           600    +4.23   +29.55    53.5     1.014    2.81    -83.60

```
