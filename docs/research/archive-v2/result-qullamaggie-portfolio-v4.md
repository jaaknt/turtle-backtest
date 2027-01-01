# Portfolio Simulation — size sweep + ranking deciles

Run date: 2026-12-25 19:45:38 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2021-01-01 – 2026-06-26 |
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
SPY         59,301  +13.30   -25.36   0.525    1.192
QQQ         68,525  +16.34   -35.62   0.459    1.131
```

## s20  (bk50d_s20_v2.0 / 366d)

`%abv_SMA50 > 20%` — every other filter is in the Configuration table above.

**Ranking gate:** `R>=55` drops 460 signals (0 with no fillable next-day open); `R>=44` drops 172 signals (0 with no fillable next-day open); `ungated` drops 0 signals (0 with no fillable next-day open). Each sizing is listed strictest gate first, so the rows read across — a gated run alone cannot show whether the signals it removed would have compounded better.

```text
size   gate          Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip  Uninv%
-----------------------------------------------------------------------------------
3%     R>=55        236,243  +45.97   -25.44   1.807    2.150    159    212   19.6%
3%     R>=44        195,516  +40.99   -32.61   1.257    1.859    179    480   11.4%
3%     ungated      187,368  +39.90   -31.13   1.282    1.861    185    646   10.7%
4%     R>=55        242,827  +46.70   -28.40   1.644    2.056    128    243   17.5%
4%     R>=44        298,562  +52.37   -32.12   1.631    2.134    138    521    9.9%
4%     ungated      205,907  +42.34   -28.34   1.494    1.782    141    690    9.0%
5%     R>=55        247,522  +47.22   -34.14   1.383    1.876    104    267   14.1%
5%     R>=44        247,575  +47.23   -30.90   1.529    1.937    116    543   10.2%
5%     ungated      214,731  +43.44   -30.75   1.413    1.854    115    716   10.0%
```

## s16  (bk50d_s16_v2.0 / 366d)

`%abv_SMA50 > 16%` — every other filter is in the Configuration table above.

**Ranking gate:** `R>=55` drops 1033 signals (0 with no fillable next-day open); `R>=44` drops 640 signals (0 with no fillable next-day open); `ungated` drops 0 signals (2 with no fillable next-day open). Each sizing is listed strictest gate first, so the rows read across — a gated run alone cannot show whether the signals it removed would have compounded better.

```text
size   gate          Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip  Uninv%
-----------------------------------------------------------------------------------
3%     R>=55        273,392  +49.93   -27.55   1.812    2.237    166    218   16.8%
3%     R>=44        295,376  +52.07   -32.03   1.626    2.161    184    593    8.6%
3%     ungated      165,718  +36.78   -26.12   1.408    1.751    193   1222    8.0%
4%     R>=55        319,077  +54.23   -34.70   1.563    2.166    133    251   13.3%
4%     R>=44        268,511  +49.43   -29.33   1.685    2.033    145    632    9.0%
4%     ungated      191,770  +40.49   -24.17   1.675    1.833    144   1271    7.2%
5%     R>=55        327,013  +54.93   -33.87   1.622    2.040    107    277   11.2%
5%     R>=44        222,070  +44.32   -28.71   1.544    1.835    115    662    8.7%
5%     ungated      214,419  +43.40   -26.59   1.632    1.885    115   1300    7.6%
```

## s12  (bk50d_s12_v2.0 / 366d)

`%abv_SMA50 > 12%` — every other filter is in the Configuration table above.

**Ranking gate:** `R>=55` drops 1874 signals (0 with no fillable next-day open); `R>=44` drops 1437 signals (0 with no fillable next-day open); `ungated` drops 0 signals (3 with no fillable next-day open). Each sizing is listed strictest gate first, so the rows read across — a gated run alone cannot show whether the signals it removed would have compounded better.

```text
size   gate          Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip  Uninv%
-----------------------------------------------------------------------------------
3%     R>=55        329,762  +55.17   -31.88   1.731    2.325    170    215   15.1%
3%     R>=44        347,077  +56.63   -31.14   1.819    2.306    187    635    8.6%
3%     ungated      167,161  +37.00   -22.64   1.634    1.908    194   2062    6.6%
4%     R>=55        319,716  +54.29   -34.28   1.584    2.076    131    254   12.0%
4%     R>=44        312,627  +53.66   -27.98   1.918    2.165    146    676    8.0%
4%     ungated      199,866  +41.56   -21.45   1.937    2.047    146   2110    6.1%
5%     R>=55        494,199  +67.11   -33.59   1.998    2.370    109    276   10.3%
5%     R>=44        259,733  +48.53   -27.08   1.792    1.998    115    707    8.4%
5%     ungated      201,323  +41.75   -25.13   1.662    2.024    116   2140    5.9%
```

## Top 5 by Final$

```text
 #  algo                size      Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip  Uninv%
------------------------------------------------------------------------------------------------
 1  s12 R>=55             5%     494,199  +67.11   -33.59   1.998    2.370    109    276   10.3%
 2  s12 R>=44             3%     347,077  +56.63   -31.14   1.819    2.306    187    635    8.6%
 3  s12 R>=55             3%     329,762  +55.17   -31.88   1.731    2.325    170    215   15.1%
 4  s16 R>=55             5%     327,013  +54.93   -33.87   1.622    2.040    107    277   11.2%
 5  s12 R>=55             4%     319,716  +54.29   -34.28   1.584    2.076    131    254   12.0%
```

## Top 5 by Sortino

```text
 #  algo                size      Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip  Uninv%
------------------------------------------------------------------------------------------------
 1  s12 R>=55             5%     494,199  +67.11   -33.59   1.998    2.370    109    276   10.3%
 2  s12 R>=55             3%     329,762  +55.17   -31.88   1.731    2.325    170    215   15.1%
 3  s12 R>=44             3%     347,077  +56.63   -31.14   1.819    2.306    187    635    8.6%
 4  s16 R>=55             3%     273,392  +49.93   -27.55   1.812    2.237    166    218   16.8%
 5  s16 R>=55             4%     319,077  +54.23   -34.70   1.563    2.166    133    251   13.3%
```

## Yearly results

Portfolio value at each year end against the previous year end — `Final$` is the equity on the last trading day of that year, `CAGR%` its year-over-year return. `MaxDD%`, `Calmar`, `Sortino` and `Uninv%` are re-derived on that calendar year's daily slice, and `taken`/`skip` count only that year's signals; none is a slice of the whole-period figure.

```text
algo                year      Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip  Uninv%
--------------------------------------------------------------------------------------------
s12 R>=44 3%        2021      43,300  +44.33   -22.73   1.951    1.718     32    101    3.2%
                    2022      57,390  +32.54   -24.50   1.328    1.297     32     51   20.5%
                    2023      81,836  +42.60   -24.21   1.760    2.442     33    158    6.7%
                    2024     123,135  +50.46   -13.67   3.691    2.637     33    103    7.9%
                    2025     276,463 +124.52   -31.14   3.999    3.913     33    177    5.4%
                    2026     347,077  +25.54   -16.03   1.594    2.005     24     45    7.1%
s12 R>=44 4%        2021      46,552  +55.17   -24.84   2.221    1.898     24    109    3.1%
                    2022      61,091  +31.23   -24.90   1.255    1.208     24     59   18.9%
                    2023      79,667  +30.41   -27.13   1.121    1.867     25    166    4.5%
                    2024     108,052  +35.63   -12.55   2.840    1.987     25    111    6.1%
                    2025     261,280 +141.81   -27.98   5.068    4.505     25    185    7.3%
                    2026     312,627  +19.65   -21.10   0.931    1.565     23     46    8.6%
s12 R>=44 5%        2021      45,343  +51.14   -26.51   1.929    1.744     19    114    4.0%
                    2022      59,519  +31.27   -23.76   1.316    1.170     19     64   18.3%
                    2023      78,800  +32.39   -27.08   1.196    1.902     20    171    3.6%
                    2024      98,759  +25.33   -14.60   1.735    1.447     19    117    4.5%
                    2025     244,492 +147.57   -25.99   5.678    5.038     19    191   10.6%
                    2026     259,733   +6.23   -17.31   0.360    0.613     19     50   10.4%
s12 R>=55 5%        2021      51,733  +72.44   -23.68   3.059    2.255     19     40    3.9%
                    2022      62,234  +20.30   -28.43   0.714    0.845     19     23   25.1%
                    2023      91,306  +46.71   -32.05   1.458    2.369     19     71    9.2%
                    2024     125,229  +37.15   -16.07   2.312    1.771     20     49    8.5%
                    2025     347,580 +177.56   -33.59   5.285    4.372     19     78    4.2%
                    2026     494,199  +42.18   -18.79   2.245    2.800     13     15   11.7%
s12 R>=55 3%        2021      50,145  +67.15   -20.79   3.230    2.275     32     27    3.7%
                    2022      57,438  +14.54   -17.25   0.843    0.796     31     11   51.6%
                    2023      84,897  +47.81   -25.69   1.861    2.496     32     58    5.6%
                    2024     110,781  +30.49   -15.24   2.000    1.654     24     45    6.9%
                    2025     251,017 +126.59   -31.88   3.971    3.947     33     64    9.4%
                    2026     329,762  +31.37   -18.07   1.736    2.451     18     10   11.7%
```

## Monthly returns/transactions — s12 R>=44 at each sizing, plus the top 2 by Final$

### s12 R>=44 — size 3%  (Final $347,077)

```text
 Year |       Jan       Feb       Mar       Apr       May       Jun       Jul       Aug       Sep       Oct       Nov       Dec |   Year%  Txns
-----------------------------------------------------------------------------------------------------------------------------------------------
 2021 |   -5.0|32   +21.6|0    +0.8|0    +3.3|0    +9.2|0    +5.3|0   -10.4|0    +0.3|0    +9.7|0    +8.2|0    -5.5|0    +3.4|0 |   +44.3    32
 2022 |    +6.7|1    +2.5|5   -0.3|18   -12.4|8    +7.4|0    -6.8|0   +13.6|0    +6.3|0    -9.1|0   +13.4|0    +7.8|0    +3.5|0 |   +32.5    32
 2023 |    +6.1|1    +2.2|6    -3.8|4    -2.4|7   +8.5|15   +13.4|0   +12.1|0    -7.2|0    -7.8|0    -9.6|0   +15.9|0   +13.4|0 |   +42.6    33
 2024 |    -6.2|0    +9.5|6    +1.6|1    -3.5|4    +4.3|7   -2.0|10    +7.5|5    +5.4|0    +5.7|0    +5.6|0   +16.7|0    -1.1|0 |   +50.5    33
 2025 |    +6.4|0    -3.8|3   -10.0|1    +5.3|0   +2.6|12   +19.1|7  +29.9|10   +12.4|0   +16.3|0   +11.3|0    +3.2|0    -2.8|0 |  +124.5    33
 2026 |    +5.5|0    +3.0|0    -6.9|2    +9.7|6    +8.1|8    +4.6|8         ·         ·         ·         ·         ·         · |   +25.5    24
```

### s12 R>=44 — size 4%  (Final $312,627)

```text
 Year |       Jan       Feb       Mar       Apr       May       Jun       Jul       Aug       Sep       Oct       Nov       Dec |   Year%  Txns
-----------------------------------------------------------------------------------------------------------------------------------------------
 2021 |   -4.4|24   +22.7|0    +0.2|0    +2.6|0   +12.0|0    +8.0|0   -12.1|0    +1.0|0   +12.2|0   +10.8|0    -7.2|0    +3.8|0 |   +55.2    24
 2022 |    +8.2|1    +3.3|5   -0.5|18   -12.3|0    +9.1|0    -7.8|0   +14.4|0    +4.0|0   -12.3|0   +14.0|0    +7.4|0    +4.8|0 |   +31.2    24
 2023 |    +8.0|1    +1.2|6    -6.4|4    -3.4|7    +7.9|7   +13.1|0    +8.8|0    -9.6|0    -8.4|0   -10.3|0   +19.1|0   +12.4|0 |   +30.4    25
 2024 |    -7.7|0   +10.6|6    -0.1|2    -6.1|4    +3.9|7    -3.4|6    +7.6|0    +9.0|0    +4.2|0    +5.5|0    +8.3|0    +1.0|0 |   +35.6    25
 2025 |    +5.3|0    -4.8|3    -7.7|1    +3.6|0   +3.4|14   +18.3|6   +35.6|1   +11.8|0   +16.9|0   +13.5|0    +1.7|0    +0.9|0 |  +141.8    25
 2026 |    +3.1|0    +1.1|0   -10.4|2   +11.0|5   +10.9|9    +4.1|7         ·         ·         ·         ·         ·         · |   +19.7    23
```

### s12 R>=44 — size 5%  (Final $259,733)

```text
 Year |       Jan       Feb       Mar       Apr       May       Jun       Jul       Aug       Sep       Oct       Nov       Dec |   Year%  Txns
-----------------------------------------------------------------------------------------------------------------------------------------------
 2021 |   -3.6|19   +21.7|0    +0.6|0    +2.1|0   +12.9|0    +8.1|0   -13.2|0    +0.2|0   +13.8|0    +9.5|0    -8.1|0    +3.2|0 |   +51.1    19
 2022 |    +9.3|1    +4.1|5   -0.4|13   -12.0|0   +12.3|0    -8.2|0   +16.4|0    +2.5|0   -12.4|0   +14.9|0    +9.2|0    -2.6|0 |   +31.3    19
 2023 |    +8.4|1    +1.2|6    -4.6|4    -4.3|7    +7.2|2   +14.0|0    +9.5|0    -8.9|0    -9.2|0   -10.3|0   +17.8|0   +13.0|0 |   +32.4    20
 2024 |   -10.1|1    +9.9|6    -1.6|2    -7.6|4    +2.4|6    -2.9|0    +8.6|0   +11.5|0    +7.2|0    +3.1|0    +4.9|0    -0.2|0 |   +25.3    19
 2025 |    +5.1|1    -4.6|3    -5.1|1    +3.4|0   +0.9|14   +15.1|0   +42.5|0   +11.9|0   +16.2|0   +12.6|0    +3.3|0    +0.4|0 |  +147.6    19
 2026 |    +1.9|1    +1.4|0    -8.7|2    +6.6|6    +2.2|9    +3.4|1         ·         ·         ·         ·         ·         · |    +6.2    19
```

### s12 R>=55 — size 5%  (Final $494,199)

```text
 Year |       Jan       Feb       Mar       Apr       May       Jun       Jul       Aug       Sep       Oct       Nov       Dec |   Year%  Txns
-----------------------------------------------------------------------------------------------------------------------------------------------
 2021 |   -4.9|19   +27.8|0    +1.0|0    +4.7|0   +11.1|0    +9.3|0   -11.7|0    +1.7|0   +13.6|0   +12.0|0    -6.7|0    +3.8|0 |   +72.4    19
 2022 |    +7.5|1    +3.5|1   -0.2|10   -15.7|6    +5.6|0    -7.7|0   +18.3|0    +7.8|0   -11.9|0   +11.4|0    +8.6|0    -3.1|1 |   +20.3    19
 2023 |    +9.8|1    +0.5|1    -2.0|1    -1.1|4    +8.8|9   +12.6|2   +12.0|0   -11.6|0   -10.1|0   -12.5|0   +19.9|0   +19.8|1 |   +46.7    19
 2024 |   -10.7|0    +7.0|2    +0.8|0    -9.2|2    +6.8|5    -1.7|6    +6.8|4    +5.0|0    +4.5|0    +4.9|0   +25.8|0    -3.3|1 |   +37.2    20
 2025 |   +11.4|0    -4.4|1   -12.1|1    +6.6|0    +3.6|5   +22.5|5   +40.3|7   +13.5|0   +19.4|0   +13.0|0    +3.4|0    -1.1|0 |  +177.6    19
 2026 |    +7.6|0    +2.3|0    -7.3|0   +13.0|5   +13.4|4    +8.8|4         ·         ·         ·         ·         ·         · |   +42.2    13
```

### s12 R>=55 — size 3%  (Final $329,762)

```text
 Year |       Jan       Feb       Mar       Apr       May       Jun       Jul       Aug       Sep       Oct       Nov       Dec |   Year%  Txns
-----------------------------------------------------------------------------------------------------------------------------------------------
 2021 |   -5.2|32   +23.6|0    -0.1|0    +4.1|0    +9.3|0    +8.7|0    -9.5|0    +3.0|0   +14.3|0   +10.3|0    -7.9|0    +6.7|0 |   +67.2    32
 2022 |    +8.3|1    +2.1|1   -0.1|10    -9.4|6    +3.1|0    -4.4|0   +10.1|0    +4.6|0    -7.3|0    +6.6|0    +5.2|0   -3.0|13 |   +14.5    31
 2023 |   +14.0|2    -2.1|1    -3.7|1    -2.8|4    +5.7|9   +12.3|3   +11.3|0    -8.2|0    -5.9|0   -12.5|0   +19.8|0  +18.2|12 |   +47.8    32
 2024 |    -8.1|2   +11.9|1    -2.5|0    -9.6|3    +3.5|5    -0.4|6    +9.5|4    +7.3|0    +2.9|0    -1.5|0   +19.6|0    -1.8|3 |   +30.5    24
 2025 |    +6.6|2    -6.9|4   -12.1|1    +4.0|0    +6.9|5  +16.7|11   +24.5|8   +19.1|0   +16.5|0   +13.1|0    +2.8|0    -0.3|2 |  +126.6    33
 2026 |    +6.5|1    +1.1|0    -7.5|0    +9.5|5   +11.2|7    +8.3|5         ·         ·         ·         ·         ·         · |   +31.4    18
```

## Ranking Deciles (QullamaggieRanking)

Every taken trade of every config (at 4% sizing, the middle of the 3%/4%/5% sweep) is scored 0-100 with turtlex/strategy/ranking/qullamaggie.py at entry, split into 10 equal-count deciles (D1=lowest score .. D10=highest), and each decile's own signal subset is re-simulated in isolation (same sizing, same universe) to report that decile's standalone portfolio metrics — this tests whether higher-ranked signals produce a better standalone portfolio, not just a higher per-trade return. Each config is decomposed once per gated signal set, strictest gate first as in the size sweep: the deciles split the trades that gate's own run took, so each table spans only that gate..100 and reads against the matching size-sweep row.

### s20 R>=55  (bk50d_s20_v2.0)

Trades scored: 128  |  size: 4%

```text
Decile     Ranking     N   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------------
D1        55-58       12   +0.75    -7.47   0.100    0.331
D2        58-61       13   +3.24    -6.16   0.526    0.811
D3        61-61       13   +1.17    -6.98   0.168    0.373
D4        61-64       13   +1.86    -7.52   0.247    0.541
D5        65-65       13  +12.39   -14.23   0.870    1.785
D6        65-75       12   +2.76    -6.46   0.427    0.820
D7        75-75       13   +7.66    -7.32   1.047    1.529
D8        77-79       13   +5.70    -7.49   0.762    1.409
D9        79-89       13   +4.80    -7.88   0.609    1.085
D10       89-100      13  +10.06    -8.26   1.219    1.708
```

### s20 R>=44  (bk50d_s20_v2.0)

Trades scored: 138  |  size: 4%

```text
Decile     Ranking     N   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------------
D1        44-49       13   +2.11    -5.45   0.387    0.774
D2        49-51       14   +1.54    -6.67   0.231    0.500
D3        51-54       14   +2.16    -6.16   0.351    0.689
D4        54-58       14   +2.38    -6.65   0.357    0.891
D5        58-61       14   +1.63    -8.63   0.189    0.421
D6        61-65       13   +2.84   -10.94   0.259    0.585
D7        65-68       14  +17.34   -16.29   1.064    2.377
D8        68-75       14   +9.18    -9.67   0.950    1.598
D9        77-89       14   +5.26   -11.44   0.459    1.175
D10       89-100      14  +10.89    -7.42   1.469    1.782
```

### s16 R>=55  (bk50d_s16_v2.0)

Trades scored: 133  |  size: 4%

```text
Decile     Ranking     N   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------------
D1        55-57       13   +3.47    -5.93   0.585    1.038
D2        57-61       13   +5.66    -5.98   0.946    1.442
D3        61-61       13   +0.78    -7.48   0.104    0.267
D4        61-65       14   +1.09    -8.57   0.127    0.321
D5        65-65       13  +12.62   -18.30   0.690    1.802
D6        65-71       13   +3.66   -11.97   0.306    0.892
D7        75-79       14   +7.29   -11.83   0.616    1.162
D8        79-82       13   +8.38    -6.37   1.315    1.966
D9        82-93       13   +6.14    -7.58   0.810    1.255
D10       93-100      14  +10.62    -7.63   1.392    1.841
```

### s16 R>=44  (bk50d_s16_v2.0)

Trades scored: 145  |  size: 4%

```text
Decile     Ranking     N   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------------
D1        44-47       14   +1.55    -3.24   0.479    0.623
D2        47-50       15   +3.17   -10.56   0.300    0.802
D3        50-53       14   +1.49    -9.60   0.155    0.610
D4        53-54       15   +1.88    -7.61   0.246    0.626
D5        55-61       14   +5.75    -5.59   1.029    1.294
D6        61-65       15   +0.73   -10.23   0.072    0.228
D7        65-68       14  +12.18   -13.83   0.881    1.795
D8        68-77       15  +10.45    -9.09   1.151    1.773
D9        77-89       14   +6.01    -8.52   0.705    1.424
D10       89-100      15  +10.08    -8.26   1.221    1.689
```

### s12 R>=55  (bk50d_s12_v2.0)

Trades scored: 131  |  size: 4%

```text
Decile     Ranking     N   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------------
D1        55-57       13   +8.42    -9.52   0.885    1.836
D2        57-59       13   +5.17    -6.59   0.784    1.316
D3        61-61       13   +1.01    -6.34   0.160    0.312
D4        61-65       13   +0.96   -11.74   0.082    0.256
D5        65-65       13   +6.32   -18.79   0.336    0.850
D6        67-75       13   +5.10   -11.97   0.426    1.146
D7        75-77       13   +6.22    -9.54   0.652    1.159
D8        79-82       13   +6.51    -7.49   0.870    1.537
D9        82-93       13   +6.75   -11.65   0.579    1.314
D10       96-100      14  +10.32    -7.42   1.392    1.759
```

### s12 R>=44  (bk50d_s12_v2.0)

Trades scored: 146  |  size: 4%

```text
Decile     Ranking     N   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------------
D1        44-47       14   +1.17    -3.93   0.296    0.493
D2        47-50       15   +2.61    -9.95   0.262    0.817
D3        50-51       14   +4.55    -8.47   0.537    1.145
D4        51-54       15   +2.35    -6.50   0.362    0.792
D5        54-58       15   +5.50    -6.24   0.882    1.398
D6        61-64       14   +1.30    -6.21   0.210    0.364
D7        64-68       15  +13.92   -13.71   1.016    2.059
D8        68-75       14   +8.66   -13.27   0.653    1.435
D9        77-86       15   +6.09    -9.86   0.618    1.345
D10       89-100      15   +9.38    -8.26   1.136    1.535
```

## Findings (2026-07-30 run, 2021-01-01 – 2026-06-26 — tables above regenerate on re-run)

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

Across the 9 config/size cells, R>=55 minus R>=44 CAGR averages **+6.38pp** and wins **6 of 9**
(range −3.07 to +16.95pp); Sortino is better in 7 of 9 but MaxDD in only 3 of 9. For the reference
`s12` the deltas at 3/4/5% sizing are −3.07 / **+14.32 / +16.95pp** — R>=55 leads the Final$
leaderboard (`s12 @5%`, $440,427, +63.32%) while the best Sortino is still `s12 R>=44 @3%`
(2.345). Uninvested capital still rises — 8.1–11.2% at R>=44 to 9.8–19.0% at R>=55, nearly
doubling at 3% sizing (`s20` 11.2% → 19.0%, `s12` 8.2% → 14.4%) — but far less than the 27–50% of
the earlier windows, because this one has signals to spare. The gain is sizing-dependent (it reverses at 3%), which points at which trades happen to
get funded rather than a robust edge.

**Across the three windows** the R>=55 delta runs −3.99pp → +0.02pp → +6.38pp: the same
bull-regime amplification the R>=44 gate shows in the section below, one step stronger. It wins
only where signals are plentiful, and the 2021–2026 leaderboards it now tops are the in-sample
window. **Keep `MIN_RANKING >= 44` as the reference gate**; R>=55 is a comparison row, not a
candidate replacement.

**R>=55 deciles.** Within 55..100 the score does not order the deciles: for `s12`, D5 (score
65) returns +17.65% standalone and D10 (96-100) +11.11%, but D1 (score 55) is +9.08% while D4
(61-65) is +1.45%. The same score-65 spike is D7 in the R>=44 table (+15.03%), so R>=55's
2021-2026 edge comes from funding more of that band. The 44-54 trades it drops are not a uniformly
weak tail either: the R>=44 deciles lying wholly inside 44-54 (D1-D4) return +0.98% to +5.54%,
overlapping R>=55's own 55-61 deciles (D1-D3, +2.62% to +9.08%) rather than sitting below them.

**What changed in this run.** Each config is now reported twice — through the `MIN_RANKING >= 40`
gate and with no ranking condition — so the gate's value can be read in portfolio terms rather than
inferred. This is also the first portfolio run on the 40/35/25 `QullamaggieRanking` weights
(changed 2026-07-29); the previously committed tables predated them, which is why the gated figures
moved. Two other changes moved nothing: the bar load is now bounded at the eval-window end (a
control run with the bound removed reproduces this report byte-for-byte), and the limit-order entry
comparison was removed.

1. **The ranking gate is worth +12.09pp of CAGR on average here, and it wins all nine cells.** The
   effect grows as the entry threshold loosens: +3.91 to +6.46pp at s20, +4.14 to +8.69pp at s16,
   and **+18.72 to +28.45pp at s12**. The mechanism is visible in the `skip` column — ungated s12
   generates 1,141-1,220 skipped signals against 356-420 gated. Without the gate the portfolio
   spends its cash on whatever arrives first; with it, the same cash buys a better-scoring subset.
2. **Without the gate, the SMA threshold barely matters.** Ungated at 3% sizing: s20 +31.80%,
   s16 +31.31%, s12 +30.34% — flat within noise. Gated at 3%: +35.71%, +40.00%, +49.06% — strongly
   increasing. The "looser thresholds win" conclusion is *entirely* a gate effect. A looser
   threshold is only better because it gives the ranking more candidates to choose from; on its own
   it just adds mediocre trades.
3. **Best cell is gated `s12 @4%`** — $338,569, +55.66% CAGR, Calmar 1.679, Sortino 1.485. Best
   risk-adjusted is gated `s12 @3%` (Calmar 1.808, Sortino 1.508). All nine gated cells beat buy &
   hold comfortably (SPY +13.30%, QQQ +16.34%), though s12's −27% to −34% drawdown is worse than
   SPY's −25.36%.
4. **The gate does not buy safety here, only return.** Gated drawdowns are similar to or worse than
   ungated at s12 (−33.16% vs −25.36% at 4%). It concentrates capital into higher-scoring names,
   which is a return-seeking move, not a defensive one. Contrast 2016-2020, where the same gate cut
   s12's drawdown by ~20pp.
5. **The ranking separates on return but not on risk** within the gated set. D10 is the top decile
   by CAGR in all three configs (+14.18% standalone for s12), yet s12's *D1* carries the best Calmar
   of any decile (2.059 against D10's 1.080) on the same 13-14 trades. The middle is unordered —
   D2 +1.58, D5 +2.52, D9 +3.55 against D7 +6.81 and D8 +9.02.

**How to improve performance:** prefer gated `s12` at 3-4%, keep the next-day-open entry, and keep
the plain 366d time cap.

### The ranking gate across all three windows

Gated minus ungated CAGR, all 9 config/size cells per window:

```text
window       mean delta   gate wins   range
2010-2015      -4.86pp       0 / 9    -8.72 .. -1.27
2016-2020      +3.01pp       9 / 9    +0.76 .. +7.92
2021-2026     +12.09pp       9 / 9    +3.91 .. +28.45
```

**The gate's value is regime-dependent and reverses sign.** In 2010-2015 it loses in every single
cell — it removes signals from a window that already has too few, leaving 32-64% of capital idle.
By 2016-2020 it wins every cell but modestly, and its main contribution there is drawdown: it cuts
s12's from ~−45% to ~−28%. In 2021-2026 it dominates.

Note this is *not* explained by which era the weights were fitted on: the 40/35/25 split was derived
from 2010-2020 signals (see `docs/research/archive-v2/result-qullamaggie-ranking-weights.md`), and 2010-2015 is
the window where the gate performs worst. The fit was on year-demeaned cross-sectional returns,
which strips exactly the time effect the portfolio sim is exposed to — so the two are not in
contradiction, but the gate should be treated as a bull-regime amplifier rather than a universally
positive filter.

### Exit variations, across all three windows

Mean CAGR delta against the plain 366d time cap, 9 config/size cells per window. Carried over from
`docs/research/archive-v2/result-qullamaggie-exit-sweep.md`; **these figures predate the re-weighting** and have
not been regenerated.

```text
variation      2010-2015   2016-2020   2021-2026   cells won (CAGR, of 27)
sma200x5        -2.13       -9.20       -1.91             6
dead120         -2.59       -9.70       -0.76             4
```

Neither wins a majority of cells and both change magnitude sharply between periods. The 366d time
cap remains the rule to beat.

**Entry variations are no longer measured here.** The limit-order comparison this doc used to carry
was removed from the script on 2026-07-30; that dimension belongs to
`docs/research/archive-v2/result-qullamaggie-cohorts-limit-order.md` and
`docs/research/archive-v2/result-qullamaggie-limit-fill-rate.md`, both of which need a re-run on the current
weights before their numbers can be quoted against this table.
