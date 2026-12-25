# Portfolio Simulation — size sweep + ranking deciles

Run date: 2026-12-25 19:44:14 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2016-01-01 – 2020-12-31 |
| Hold | 366d (calendar) |
| Algorithms | bk50d_s20_v2.0 (%abv_SMA50>20%), bk50d_s16_v2.0 (%abv_SMA50>16%), bk50d_s12_v2.0 (%abv_SMA50>12%) |
| Entry | next trading day's split/dividend-adjusted open |
| Initial equity | $30,000 |
| Position sizing | 3%, 4%, 5% of portfolio per trade |
| Ranking gate | QullamaggieRanking >= 55 and >= 44, reported against an ungated run of the same signals |
| Fixed filters | breakout>50d high, RSI(14)<70, ADR%(20)>=3.0%, ADR_change<90%, vol_surge<2.0x, roc_12m<100% (no tight_range) |
| Market regime | SPY close > 200d SMA |
| Price range | > $5 and < $250 |
| Min avg vol (20d) | >= 100K |
| Cooldown | 30 calendar days |
| Universe | US common stocks, market_cap >= 1.5B, excl. Comm/RE |
| Cash competition | same-day signals funded best-ranked first |

## Buy & Hold Benchmarks

$30,000 bought on the first trading day of the period, sold on the last.

```text
symbol      Final$   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------
SPY         55,797  +13.24   -34.10   0.388    1.030
QQQ         85,956  +23.47   -28.56   0.822    1.492
```

## s20  (bk50d_s20_v2.0 / 366d)

`%abv_SMA50 > 20%` — every other filter is in the Configuration table above.

**Ranking gate:** `R>=55` drops 625 signals (0 with no fillable next-day open); `R>=44` drops 193 signals (0 with no fillable next-day open); `ungated` drops 0 signals (0 with no fillable next-day open). Each sizing is listed strictest gate first, so the rows read across — a gated run alone cannot show whether the signals it removed would have compounded better.

```text
size   gate          Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip  Uninv%
-----------------------------------------------------------------------------------
3%     R>=55        109,466  +29.60   -36.59   0.809    1.726    113    346   42.1%
3%     R>=44        106,742  +28.95   -25.36   1.141    1.704    141    750   25.3%
3%     ungated      116,450  +31.22   -21.18   1.474    1.870    141    943   23.8%
4%     R>=55        125,168  +33.13   -29.52   1.122    1.898     92    367   36.7%
4%     R>=44        144,296  +36.98   -23.05   1.604    2.025    105    786   24.1%
4%     ungated      116,391  +31.20   -22.24   1.403    1.869    108    976   23.2%
5%     R>=55        139,480  +36.05   -24.61   1.465    1.954     79    380   31.1%
5%     R>=44        125,840  +33.27   -27.66   1.203    1.865     84    807   24.2%
5%     ungated      123,648  +32.80   -27.37   1.199    1.877     87    997   21.9%
```

## s16  (bk50d_s16_v2.0 / 366d)

`%abv_SMA50 > 16%` — every other filter is in the Configuration table above.

**Ranking gate:** `R>=55` drops 1191 signals (0 with no fillable next-day open); `R>=44` drops 692 signals (1 with no fillable next-day open); `ungated` drops 0 signals (3 with no fillable next-day open). Each sizing is listed strictest gate first, so the rows read across — a gated run alone cannot show whether the signals it removed would have compounded better.

```text
size   gate          Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip  Uninv%
-----------------------------------------------------------------------------------
3%     R>=55        124,279  +32.94   -39.30   0.838    1.872    111    349   41.6%
3%     R>=44        122,373  +32.53   -25.05   1.298    1.861    139    819   24.2%
3%     ungated      109,851  +29.69   -39.68   0.748    1.630    157   1491   14.4%
4%     R>=55        154,043  +38.78   -33.58   1.155    2.142     94    366   35.9%
4%     R>=44        113,933  +30.64   -25.48   1.203    1.786    106    852   22.7%
4%     ungated      101,426  +27.64   -41.55   0.665    1.450    122   1526   11.8%
5%     R>=55        167,408  +41.11   -26.46   1.554    2.217     79    381   30.8%
5%     R>=44        112,436  +30.30   -30.42   0.996    1.752     85    873   21.9%
5%     ungated       84,799  +23.14   -39.86   0.581    1.262     96   1552   12.1%
```

## s12  (bk50d_s12_v2.0 / 366d)

`%abv_SMA50 > 12%` — every other filter is in the Configuration table above.

**Ranking gate:** `R>=55` drops 1895 signals (0 with no fillable next-day open); `R>=44` drops 1372 signals (1 with no fillable next-day open); `ungated` drops 0 signals (3 with no fillable next-day open). Each sizing is listed strictest gate first, so the rows read across — a gated run alone cannot show whether the signals it removed would have compounded better.

```text
size   gate          Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip  Uninv%
-----------------------------------------------------------------------------------
3%     R>=55        115,811  +31.07   -42.08   0.738    1.761    111    344   41.7%
3%     R>=44        137,970  +35.75   -23.75   1.505    2.035    138    839   23.8%
3%     ungated       89,258  +24.41   -43.05   0.567    1.296    164   2183    9.9%
4%     R>=55        138,352  +35.83   -40.25   0.890    1.943     94    361   35.7%
4%     R>=44        134,061  +34.97   -19.66   1.778    2.061    104    873   23.8%
4%     ungated       80,817  +21.96   -42.66   0.515    1.159    122   2225    9.4%
5%     R>=55        151,633  +38.34   -36.79   1.042    2.033     81    374   29.8%
5%     R>=44        142,046  +36.55   -20.47   1.785    2.081     84    893   22.6%
5%     ungated       90,720  +24.82   -41.47   0.598    1.249     98   2249    9.4%
```

## Top 5 by Final$

```text
 #  algo                size      Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip  Uninv%
------------------------------------------------------------------------------------------------
 1  s16 R>=55             5%     167,408  +41.11   -26.46   1.554    2.217     79    381   30.8%
 2  s16 R>=55             4%     154,043  +38.78   -33.58   1.155    2.142     94    366   35.9%
 3  s12 R>=55             5%     151,633  +38.34   -36.79   1.042    2.033     81    374   29.8%
 4  s20 R>=44             4%     144,296  +36.98   -23.05   1.604    2.025    105    786   24.1%
 5  s12 R>=44             5%     142,046  +36.55   -20.47   1.785    2.081     84    893   22.6%
```

## Top 5 by Sortino

```text
 #  algo                size      Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip  Uninv%
------------------------------------------------------------------------------------------------
 1  s16 R>=55             5%     167,408  +41.11   -26.46   1.554    2.217     79    381   30.8%
 2  s16 R>=55             4%     154,043  +38.78   -33.58   1.155    2.142     94    366   35.9%
 3  s12 R>=44             5%     142,046  +36.55   -20.47   1.785    2.081     84    893   22.6%
 4  s12 R>=44             4%     134,061  +34.97   -19.66   1.778    2.061    104    873   23.8%
 5  s12 R>=44             3%     137,970  +35.75   -23.75   1.505    2.035    138    839   23.8%
```

## Yearly results

Portfolio value at each year end against the previous year end — `Final$` is the equity on the last trading day of that year, `CAGR%` its year-over-year return. `MaxDD%`, `Calmar`, `Sortino` and `Uninv%` are re-derived on that calendar year's daily slice, and `taken`/`skip` count only that year's signals; none is a slice of the whole-period figure.

```text
algo                year      Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip  Uninv%
--------------------------------------------------------------------------------------------
s12 R>=44 3%        2016      44,449  +48.16   -11.05   4.359    2.751     33    149   22.0%
                    2017      49,756  +11.94    -7.40   1.614    1.266     32     12   46.8%
                    2018      65,152  +30.94   -11.25   2.750    1.851      9     17   18.1%
                    2019      86,400  +32.61   -13.41   2.432    2.135     32     47   13.1%
                    2020     137,970  +59.69   -23.75   2.513    2.111     32    614   19.3%
s12 R>=44 4%        2016      43,429  +44.76   -11.54   3.879    2.635     24    158   23.0%
                    2017      48,927  +12.66    -7.38   1.715    1.344     24     20   40.8%
                    2018      54,683  +11.76   -13.01   0.904    0.803      9     17   23.6%
                    2019      73,898  +35.14   -15.35   2.289    2.156     23     56   12.6%
                    2020     134,061  +81.41   -19.66   4.140    2.763     24    622   18.9%
s12 R>=44 5%        2016      42,826  +42.75   -12.41   3.446    2.445     19    163   23.2%
                    2017      49,587  +15.79    -7.00   2.256    1.650     19     25   37.6%
                    2018      55,701  +12.33   -13.82   0.892    0.786      9     17   22.7%
                    2019      75,905  +36.27   -16.59   2.187    2.139     18     61   12.3%
                    2020     142,046  +87.14   -19.67   4.431    2.868     19    627   17.3%
s16 R>=55 5%        2016      46,256  +54.19    -9.52   5.692    2.813     20     78   22.0%
                    2017      51,232  +10.76   -11.41   0.942    1.099     13      3   57.3%
                    2018      67,305  +31.37   -14.91   2.105    1.796      8      0   19.9%
                    2019      78,988  +17.36   -15.37   1.129    1.382     19      5   41.3%
                    2020     167,408 +111.94   -26.46   4.231    3.141     19    295   13.6%
s16 R>=55 4%        2016      44,705  +49.02    -9.62   5.093    2.519     25     73   22.8%
                    2017      48,775   +9.10   -11.69   0.779    0.889     13      3   60.7%
                    2018      61,281  +25.64   -12.50   2.052    1.788      8      0   33.8%
                    2019      71,432  +16.56   -12.40   1.336    1.611     24      0   51.9%
                    2020     154,043 +115.65   -33.58   3.444    3.082     24    290   10.2%
```

## Monthly returns/transactions — s12 R>=44 at each sizing, plus the top 2 by Final$

### s12 R>=44 — size 3%  (Final $137,970)

```text
 Year |       Jan       Feb       Mar       Apr       May       Jun       Jul       Aug       Sep       Oct       Nov       Dec |   Year%  Txns
-----------------------------------------------------------------------------------------------------------------------------------------------
 2016 |    +0.0|0    +0.0|0   +0.2|33   +12.8|0    -3.1|0    +3.1|0   +10.1|0    +3.7|0    +4.8|0    -3.1|0   +15.2|0    -1.7|0 |   +48.2    33
 2017 |    +6.3|0    -1.2|0    -0.3|1    +0.1|0    -0.3|2    +1.7|3    -0.8|3    +0.9|4    -0.5|6    -1.8|8    +3.6|2    +4.2|3 |   +11.9    32
 2018 |    +2.6|0    -5.7|0    +5.8|0    +7.9|2   +12.5|1    -3.5|3    +6.6|0   +10.8|1    -0.5|1    -5.5|0    +4.3|0    -5.6|1 |   +30.9     9
 2019 |    +5.4|0   +2.1|14    +1.0|9    -0.1|1    -8.8|2   +17.8|3    +2.1|0    -6.0|2    -1.7|0    +4.5|0    +4.6|0   +10.2|1 |   +32.6    32
 2020 |    -7.5|0    -3.1|1   -10.0|0    +5.3|0   +0.4|25    +4.2|3    +4.0|0   +14.6|3    -5.8|0    -1.8|0   +39.5|0   +16.8|0 |   +59.7    32
```

### s12 R>=44 — size 4%  (Final $134,061)

```text
 Year |       Jan       Feb       Mar       Apr       May       Jun       Jul       Aug       Sep       Oct       Nov       Dec |   Year%  Txns
-----------------------------------------------------------------------------------------------------------------------------------------------
 2016 |    +0.0|0    +0.0|0   -0.8|24   +12.2|0    -3.3|0    +0.8|0    +9.4|0    +4.2|0    +5.3|0    -3.0|0   +16.5|0    -1.7|0 |   +44.8    24
 2017 |    +6.4|0    -1.5|0    +0.2|1    +0.2|0    -0.4|2    +2.2|3    -1.1|3    +1.1|4    -0.7|6    -2.6|5    +4.0|0    +4.6|0 |   +12.7    24
 2018 |    +0.8|0    -6.6|0    +3.4|0    +4.5|1   +11.8|2    -0.8|3    +6.6|0    +4.5|1    -3.0|1    -2.8|0    -0.4|0    -5.3|1 |   +11.8     9
 2019 |    +6.4|0   +1.7|14    +1.3|1    -0.7|1    -8.9|0   +16.1|3    +2.0|1    -6.3|2    -0.2|1    +4.4|0    +6.4|0   +10.8|0 |   +35.1    23
 2020 |    -7.9|0    +1.6|1    -5.4|0    +6.1|0   +4.2|16    +4.9|3    +7.5|1    +9.5|2    -6.5|1    -4.2|0   +39.8|0   +19.9|0 |   +81.4    24
```

### s12 R>=44 — size 5%  (Final $142,046)

```text
 Year |       Jan       Feb       Mar       Apr       May       Jun       Jul       Aug       Sep       Oct       Nov       Dec |   Year%  Txns
-----------------------------------------------------------------------------------------------------------------------------------------------
 2016 |    +0.0|0    +0.0|0   -0.9|19   +10.3|0    -2.7|0    -0.3|0    +9.8|0    +4.8|0    +5.9|0    -1.7|0   +15.8|0    -3.0|0 |   +42.8    19
 2017 |    +5.9|0    -2.5|0    +1.0|1    +0.2|0    -0.5|2    +2.8|3    -1.3|3    +1.4|4    -0.9|6    -3.2|0    +5.5|0    +6.9|0 |   +15.8    19
 2018 |    +2.0|0    -6.5|0    +4.0|0    +5.7|1   +12.4|2    -2.7|3    +6.0|0    +4.1|1    -2.0|1    -2.6|0    -0.4|0    -6.6|1 |   +12.3     9
 2019 |    +8.1|0   +2.4|10    +0.2|0    -1.1|1    -9.6|0   +18.0|3    +1.3|1    -5.2|2    -1.1|1    +5.0|0    +4.3|0   +11.9|0 |   +36.3    18
 2020 |   -10.0|0    +3.5|1    -6.9|0    +7.8|0   +7.4|11    +4.6|3   +10.4|1    +9.7|2    -7.7|1    -5.7|0   +37.9|0   +22.6|0 |   +87.1    19
```

### s16 R>=55 — size 5%  (Final $167,408)

```text
 Year |       Jan       Feb       Mar       Apr       May       Jun       Jul       Aug       Sep       Oct       Nov       Dec |   Year%  Txns
-----------------------------------------------------------------------------------------------------------------------------------------------
 2016 |    +0.0|0    +0.0|0   -0.6|19   +21.1|1    -5.9|0    +8.1|0   +13.0|0    +1.7|0    +6.7|0    -2.5|0    +9.4|0    -3.7|0 |   +54.2    20
 2017 |    +8.7|0    -3.0|0    -0.9|0    -0.0|0    -0.4|1    +0.9|1    +0.7|3    -1.9|1    -1.2|2    -1.4|2    +5.6|1    +4.0|2 |   +10.8    13
 2018 |    +1.2|4    -4.4|0    +4.1|0    +8.8|0   +13.9|2    -6.4|1    +6.6|0   +15.5|0    +2.7|1    -7.8|0    +7.9|0   -10.6|0 |   +31.4     8
 2019 |    +4.1|0    +1.9|2    -1.7|4    +1.2|0    -2.8|1    +6.5|1    +1.6|4   -10.4|2    -1.4|0    +2.5|3    +4.1|2   +12.0|0 |   +17.4    19
 2020 |    -6.8|0    +4.9|1   -12.5|0   +19.3|0    +1.5|9    +6.1|0   +12.6|3   +12.2|2    -5.6|0    -2.2|1   +35.2|3   +22.4|0 |  +111.9    19
```

### s16 R>=55 — size 4%  (Final $154,043)

```text
 Year |       Jan       Feb       Mar       Apr       May       Jun       Jul       Aug       Sep       Oct       Nov       Dec |   Year%  Txns
-----------------------------------------------------------------------------------------------------------------------------------------------
 2016 |    +0.0|0    +0.0|0   -0.5|19   +23.6|6    -6.3|0   +10.1|0   +13.4|0    -0.6|0    +5.7|0    -3.4|0    +6.8|0    -4.4|0 |   +49.0    25
 2017 |    +9.5|0    -4.8|0    -0.6|0    +0.4|0    -0.3|1    +0.7|1    +0.6|3    -1.6|1    -1.0|2    -1.1|2    +4.4|1    +3.2|2 |    +9.1    13
 2018 |    +1.0|4    -3.6|0    +3.3|0    +7.1|0   +11.4|2    -5.3|1    +5.4|0   +12.9|0    +2.4|1    -6.6|0    +6.6|0    -8.8|0 |   +25.6     8
 2019 |    +3.3|0    +1.5|2    -1.3|4    +1.0|0    -2.3|1    +5.2|1    +1.3|4    -8.4|2    -1.1|0    +2.0|3    +3.3|2   +12.2|5 |   +16.6    24
 2020 |    -6.1|0    +4.9|1   -15.1|0   +25.3|0    +6.7|8    +2.1|0    +9.5|3   +15.1|2    -4.8|0    -1.9|1   +35.0|3   +18.9|6 |  +115.7    24
```

## Ranking Deciles (QullamaggieRanking)

Every taken trade of every config (at 4% sizing, the middle of the 3%/4%/5% sweep) is scored 0-100 with turtlex/strategy/ranking/qullamaggie.py at entry, split into 10 equal-count deciles (D1=lowest score .. D10=highest), and each decile's own signal subset is re-simulated in isolation (same sizing, same universe) to report that decile's standalone portfolio metrics — this tests whether higher-ranked signals produce a better standalone portfolio, not just a higher per-trade return. Each config is decomposed once per gated signal set, strictest gate first as in the size sweep: the deciles split the trades that gate's own run took, so each table spans only that gate..100 and reads against the matching size-sweep row.

### s20 R>=55  (bk50d_s20_v2.0)

Trades scored: 92  |  size: 4%

```text
Decile     Ranking     N   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------------
D1        55-57        9   +2.62    -6.96   0.376    1.065
D2        57-61        9   +2.26    -7.97   0.283    0.818
D3        61-61        9   +4.23    -6.08   0.696    1.283
D4        61-64        9   -0.13    -8.58  -0.015   -0.031
D5        65-65       10   +3.42    -8.87   0.386    0.952
D6        65-68        9   +6.44    -9.99   0.645    1.480
D7        68-75        9   +1.99    -5.75   0.346    0.887
D8        75-89        9   +5.19    -6.12   0.848    1.561
D9        93-100       9   +3.99   -11.01   0.362    0.757
D10      100-100      10   +4.62   -16.62   0.278    0.848
```

### s20 R>=44  (bk50d_s20_v2.0)

Trades scored: 105  |  size: 4%

```text
Decile     Ranking     N   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------------
D1        44-44       10   +2.83    -4.36   0.647    1.312
D2        44-47       11   +1.58    -6.54   0.241    0.647
D3        47-51       10   +2.18    -7.52   0.290    0.771
D4        51-54       11   +1.93    -6.27   0.308    0.747
D5        54-57       10   +2.76    -6.59   0.419    0.982
D6        57-65       11   +5.22    -4.63   1.127    1.735
D7        65-71       10   +6.89    -9.92   0.695    1.738
D8        75-96       11   +4.72    -3.94   1.198    1.372
D9        96-100      10   +4.44   -10.56   0.421    1.011
D10      100-100      11   +5.25   -16.62   0.316    0.928
```

### s16 R>=55  (bk50d_s16_v2.0)

Trades scored: 94  |  size: 4%

```text
Decile     Ranking     N   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------------
D1        55-57        9   +1.91   -10.49   0.182    0.723
D2        57-60        9   +4.39    -7.97   0.551    1.700
D3        61-61       10   +4.23    -5.55   0.762    1.444
D4        61-64        9   +2.08    -8.87   0.234    0.711
D5        64-65       10   +3.76    -7.14   0.527    1.151
D6        65-68        9   +7.96   -10.55   0.755    1.696
D7        68-74        9   +3.06    -6.35   0.482    1.027
D8        75-89       10   +2.89    -3.70   0.779    1.029
D9        89-100       9   +3.51   -10.23   0.343    0.724
D10      100-100      10   +6.80   -11.63   0.585    1.301
```

### s16 R>=44  (bk50d_s16_v2.0)

Trades scored: 106  |  size: 4%

```text
Decile     Ranking     N   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------------
D1        44-44       10   +3.28    -3.93   0.834    1.179
D2        44-46       11   +1.50    -6.94   0.217    0.516
D3        46-47       10   +2.17    -9.62   0.226    0.843
D4        47-51       11   +2.15    -4.84   0.445    0.926
D5        51-54       11   +1.86    -5.49   0.339    0.737
D6        54-57       10   +4.04    -6.35   0.636    1.541
D7        60-65       11   +1.44    -6.27   0.230    0.594
D8        65-75       10   +5.51   -10.69   0.515    1.687
D9        75-100      11   +3.73    -9.62   0.388    1.024
D10      100-100      11   +5.76   -16.62   0.347    1.013
```

### s12 R>=55  (bk50d_s12_v2.0)

Trades scored: 94  |  size: 4%

```text
Decile     Ranking     N   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------------
D1        55-55        9   +1.13   -12.93   0.088    0.424
D2        57-58        9   +4.51    -7.97   0.566    1.743
D3        60-61       10   +2.78    -5.55   0.501    0.985
D4        61-64        9   +2.08    -8.87   0.234    0.711
D5        64-65       10   +3.76    -7.14   0.527    1.151
D6        65-68        9   +7.96   -10.55   0.755    1.696
D7        68-71        9   +2.66   -10.09   0.264    0.849
D8        71-89       10   +2.77    -3.69   0.751    1.205
D9        89-100       9   +2.60   -12.34   0.211    0.558
D10      100-100      10   +7.66   -10.09   0.759    1.472
```

### s12 R>=44  (bk50d_s12_v2.0)

Trades scored: 104  |  size: 4%

```text
Decile     Ranking     N   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------------
D1        44-44       10   +3.05    -4.61   0.661    1.133
D2        44-46       10   +1.60    -5.69   0.281    0.649
D3        46-47       11   +3.52    -6.85   0.514    1.276
D4        47-50       10   +4.29    -6.67   0.644    1.414
D5        51-54       11   +1.68    -4.71   0.357    0.788
D6        54-60       10   +3.77    -8.63   0.436    1.394
D7        61-65       10   +0.66    -7.28   0.091    0.296
D8        65-79       11   +6.92    -7.72   0.896    1.990
D9        89-100      10   +4.31    -9.36   0.461    1.124
D10      100-100      11   +5.76   -16.62   0.347    1.013
```

## Findings (2026-07-30 run, 2016-01-01 – 2020-12-31 — tables above regenerate on re-run)

*The tables above were regenerated on 2026-12-25, on the shared `qm` signal path and on hetzner data that has drifted since the earlier runs. Numbers quoted below come from the run each subsection names, not from those tables.*

> **⚠ These findings predate the tables above.** They were written against the 2026-07-30 run;
> the tables were regenerated 2026-08-01 after `vol_dry_up` was retired from the strategy, which
> added ~45% more signals. Figures quoted below no longer match — e.g. the ranking gate's CAGR
> advantage is now **+7.92pp winning 7 of 9 cells**, not +12.09pp winning 9 of 9. Treat the
> reasoning as still useful and every number as superseded.
>
> **2026-10-24:** the tables now carry three rows per sizing — `R>=55`, `R>=44` and ungated — and
> the gate is `MIN_RANKING >= 44`, not the `>= 40` the text below refers to. The R>=55 comparison
> is summarised in the next subsection; everything after it is the original 2026-07-30 text.

### R>=55 against R>=44 (2026-10-24 run)

Across the 9 config/size cells, R>=55 minus R>=44 CAGR averages **+0.02pp** and wins **3 of 9**
(range −5.01 to +8.21pp); Sortino is better in 3 of 9 and MaxDD in 4 of 9. For the reference
`s12` R>=55 loses at every sizing (−5.01 / −1.88 / −1.52pp at 3/4/5%), and its drawdown roughly
doubles at 3% (−40.77% against −22.66%) — fewer positions means each one weighs more. The wins
are at s16/s20, where the best cell of the window (`s16 R>=55 @5%`, +41.12%, Sortino 2.147) sits
on only 83 trades. Uninvested capital rises from 18.7–24.0% to 26.8–39.2%. **Verdict here: a wash
on average, and worse for the live `s12` config.**

The R>=55 decile tables are equally flat: for `s12` R>=55, D1 (score 55) has the worst
drawdown (−12.93%), and the best CAGR is D6 (score 65-68, +7.37%), not D10 (score 100, +6.80%),
with no order between. In the R>=44 tables
the 44-54 deciles (D1-D5) post +2.3% to +5.2% standalone — no worse than 55-61 — which is why
cutting them costs return here.

**What changed in this run.** Each config is now reported twice — through the `MIN_RANKING >= 40`
gate and with no ranking condition. This is also the first portfolio run on the 40/35/25
`QullamaggieRanking` weights (changed 2026-07-29), so the gated figures moved against the previously
committed tables. The bar load bound added in the same pass has no measurable effect (verified
byte-for-byte on the 2010-2015 window), and the limit-order entry comparison was removed.

1. **The ranking gate wins all nine cells, but modestly** — mean +3.01pp CAGR, range +0.76 to
   +7.92pp. This sits exactly between the two other windows (−4.86pp in 2010-2015, +12.09pp in
   2021-2026), and it is the middle term of a monotone progression: the gate's value tracks how
   recent the window is, not how many signals it has.
2. **Here the gate's real contribution is drawdown, not return.** At s12 it cuts MaxDD from
   −45.23% / −47.10% / −43.71% (ungated, 3/4/5%) to −33.74% / −26.24% / −23.63%. A ~20pp reduction
   at roughly equal CAGR is the strongest single argument for the gate anywhere in this study — and
   it does *not* reproduce in 2021-2026, where gated s12 drawdown is the worse of the two.
3. **s16 is the best config gated** (+35.57% at 5%), s16 also ungated (+33.83% at 4%). The clean
   s12 > s16 > s20 ordering of 2021-2026 does not survive this window under either treatment, so
   "looser is better" remains a property of the recent tape.
4. **Every gated cell beats both benchmarks** (SPY +13.24%, QQQ +23.47%) — the only window where
   that is true of all nine.
5. **23-41% of capital sits uninvested gated**, against 11-26% ungated, alongside skip counts far
   below 2021-2026's: signal supply is still closer to the binding constraint than liquidity.
6. **The deciles are non-monotone at the top**: s12's D9 returns +10.30% standalone with Calmar
   2.131, against D10's +4.44% and 0.322. On 10-11 trades per decile that is not evidence the score
   inverts, only that it does not resolve at this sample size.

**How to read this window:** its absolute figures are the most flattering of the three and the least
trustworthy — the universe is fixed by a 2026 market-cap snapshot, and the 366d holds on 2020 signals
exit into 2021, a year outside the window. Its most useful contribution is the drawdown result in
point 2, which is the one gate benefit that is not a pure bull-market amplifier.
