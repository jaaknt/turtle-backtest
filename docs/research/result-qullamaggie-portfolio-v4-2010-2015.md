# Portfolio Simulation — size sweep + ranking deciles

Run date: 2026-12-25 19:43:07 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2010-01-01 – 2015-12-31 |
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
SPY         53,967  +10.30   -19.42   0.530    0.981
QQQ         72,292  +15.82   -16.09   0.983    1.327
```

## s20  (bk50d_s20_v2.0 / 366d)

`%abv_SMA50 > 20%` — every other filter is in the Configuration table above.

**Ranking gate:** `R>=55` drops 140 signals (0 with no fillable next-day open); `R>=44` drops 35 signals (0 with no fillable next-day open); `ungated` drops 0 signals (0 with no fillable next-day open). Each sizing is listed strictest gate first, so the rows read across — a gated run alone cannot show whether the signals it removed would have compounded better.

```text
size   gate          Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip  Uninv%
-----------------------------------------------------------------------------------
3%     R>=55         48,622   +8.40   -17.10   0.491    0.901     92      0   55.3%
3%     R>=44         71,767  +15.68   -25.76   0.609    1.186    140     57   32.6%
3%     ungated       69,628  +15.10   -27.53   0.548    1.164    148     84   29.5%
4%     R>=55         54,441  +10.46   -19.91   0.526    0.931     85      7   45.4%
4%     R>=44         69,770  +15.14   -29.91   0.506    1.135    115     82   27.2%
4%     ungated       70,759  +15.41   -24.49   0.629    1.119    122    110   24.0%
5%     R>=55         57,876  +11.60   -24.16   0.480    0.902     80     12   36.6%
5%     R>=44         74,253  +16.34   -27.74   0.589    1.139    100     97   22.4%
5%     ungated       70,287  +15.28   -23.57   0.648    1.047    102    130   21.8%
```

## s16  (bk50d_s16_v2.0 / 366d)

`%abv_SMA50 > 16%` — every other filter is in the Configuration table above.

**Ranking gate:** `R>=55` drops 418 signals (0 with no fillable next-day open); `R>=44` drops 264 signals (0 with no fillable next-day open); `ungated` drops 0 signals (0 with no fillable next-day open). Each sizing is listed strictest gate first, so the rows read across — a gated run alone cannot show whether the signals it removed would have compounded better.

```text
size   gate          Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip  Uninv%
-----------------------------------------------------------------------------------
3%     R>=55         45,664   +7.27   -19.92   0.365    0.767     95      1   54.0%
3%     R>=44         76,801  +17.00   -27.89   0.609    1.197    153     97   26.0%
3%     ungated       96,241  +21.49   -23.00   0.934    1.387    180    334   14.8%
4%     R>=55         50,764   +9.18   -21.58   0.425    0.812     88      8   43.6%
4%     R>=44         69,515  +15.07   -27.77   0.543    1.046    123    127   22.1%
4%     ungated       69,837  +15.15   -27.72   0.547    0.995    142    372   12.3%
5%     R>=55         54,626  +10.53   -25.81   0.408    0.807     83     13   34.0%
5%     R>=44         61,591  +12.76   -33.59   0.380    0.869    102    148   19.9%
5%     ungated       75,522  +16.67   -31.05   0.537    1.028    116    398   11.1%
```

## s12  (bk50d_s12_v2.0 / 366d)

`%abv_SMA50 > 12%` — every other filter is in the Configuration table above.

**Ranking gate:** `R>=55` drops 896 signals (0 with no fillable next-day open); `R>=44` drops 712 signals (0 with no fillable next-day open); `ungated` drops 0 signals (0 with no fillable next-day open). Each sizing is listed strictest gate first, so the rows read across — a gated run alone cannot show whether the signals it removed would have compounded better.

```text
size   gate          Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip  Uninv%
-----------------------------------------------------------------------------------
3%     R>=55         47,246   +7.88   -19.92   0.396    0.831     94      0   54.2%
3%     R>=44         65,681  +13.98   -28.13   0.497    0.989    162    116   23.3%
3%     ungated       63,740  +13.41   -35.37   0.379    0.889    196    794    6.3%
4%     R>=55         52,645   +9.85   -22.35   0.441    0.867     87      7   43.9%
4%     R>=44         65,266  +13.86   -33.38   0.415    0.954    127    151   19.4%
4%     ungated       74,810  +16.49   -34.30   0.481    1.013    149    841    4.7%
5%     R>=55         56,683  +11.21   -25.89   0.433    0.855     83     11   33.9%
5%     R>=44         68,550  +14.80   -28.57   0.518    0.991    102    176   18.5%
5%     ungated       73,183  +16.06   -35.17   0.457    0.983    119    871    3.7%
```

## Top 5 by Final$

```text
 #  algo                size      Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip  Uninv%
------------------------------------------------------------------------------------------------
 1  s16 ungated           3%      96,241  +21.49   -23.00   0.934    1.387    180    334   14.8%
 2  s16 R>=44             3%      76,801  +17.00   -27.89   0.609    1.197    153     97   26.0%
 3  s16 ungated           5%      75,522  +16.67   -31.05   0.537    1.028    116    398   11.1%
 4  s12 ungated           4%      74,810  +16.49   -34.30   0.481    1.013    149    841    4.7%
 5  s20 R>=44             5%      74,253  +16.34   -27.74   0.589    1.139    100     97   22.4%
```

## Top 5 by Sortino

```text
 #  algo                size      Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip  Uninv%
------------------------------------------------------------------------------------------------
 1  s16 ungated           3%      96,241  +21.49   -23.00   0.934    1.387    180    334   14.8%
 2  s16 R>=44             3%      76,801  +17.00   -27.89   0.609    1.197    153     97   26.0%
 3  s20 R>=44             3%      71,767  +15.68   -25.76   0.609    1.186    140     57   32.6%
 4  s20 ungated           3%      69,628  +15.10   -27.53   0.548    1.164    148     84   29.5%
 5  s20 R>=44             5%      74,253  +16.34   -27.74   0.589    1.139    100     97   22.4%
```

## Yearly results

Portfolio value at each year end against the previous year end — `Final$` is the equity on the last trading day of that year, `CAGR%` its year-over-year return. `MaxDD%`, `Calmar`, `Sortino` and `Uninv%` are re-derived on that calendar year's daily slice, and `taken`/`skip` count only that year's signals; none is a slice of the whole-period figure.

```text
algo                year      Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip  Uninv%
--------------------------------------------------------------------------------------------
s12 R>=44 3%        2010      34,443  +14.81   -15.21   0.974    1.353     33     22   45.5%
                    2011      33,046   -4.06   -28.13  -0.144   -0.140     33     21   26.6%
                    2012      37,862  +14.57   -18.84   0.774    1.008     11     61   15.8%
                    2013      57,213  +51.11    -8.93   5.722    3.624     22      0   31.2%
                    2014      70,834  +23.81   -16.75   1.421    1.449     32      4   10.1%
                    2015      65,681   -7.27   -27.17  -0.268   -0.197     31      8   10.7%
s12 R>=44 4%        2010      33,648  +12.16   -20.00   0.608    0.975     25     30   34.7%
                    2011      31,616   -6.04   -28.81  -0.210   -0.289     24     30   34.6%
                    2012      36,854  +16.57   -19.52   0.849    1.083     12     60   15.0%
                    2013      60,813  +65.01   -10.24   6.347    3.736     18      4   18.0%
                    2014      79,326  +30.44   -16.76   1.816    1.695     24     12    7.2%
                    2015      65,266  -17.72   -33.38  -0.531   -0.723     24     15    6.8%
s12 R>=44 5%        2010      31,235   +4.12   -24.31   0.169    0.412     20     35   25.4%
                    2011      27,904  -10.67   -28.52  -0.374   -0.666     19     35   44.2%
                    2012      33,344  +19.50   -20.21   0.964    1.231     12     60   14.8%
                    2013      56,854  +70.51   -11.31   6.233    3.668     14      8   14.7%
                    2014      70,682  +24.32   -16.93   1.437    1.342     19     17    4.4%
                    2015      68,550   -3.02   -28.57  -0.106    0.088     18     21    7.7%
s16 ungated 3%      2010      37,960  +26.53   -18.96   1.400    1.477     31     89   16.4%
                    2011      36,499   -3.85   -23.00  -0.167   -0.204     34     59   35.2%
                    2012      44,217  +21.14   -15.70   1.347    1.480     26     94   15.5%
                    2013      76,274  +72.50    -7.50   9.671    4.059     25     14    8.3%
                    2014      91,893  +20.48   -16.79   1.220    1.351     31     23    8.4%
                    2015      96,241   +4.73   -21.24   0.223    0.430     33     55    5.2%
s16 R>=44 3%        2010      34,787  +15.96   -13.63   1.171    1.400     33     19   44.9%
                    2011      33,825   -2.77   -27.89  -0.099   -0.089     33     13   26.4%
                    2012      40,922  +20.98   -17.87   1.174    1.422     10     56   14.7%
                    2013      59,516  +45.44    -7.65   5.938    3.731     20      0   38.3%
                    2014      72,202  +21.31   -12.45   1.712    1.443     32      1   19.7%
                    2015      76,801   +6.37   -20.49   0.311    0.577     25      8   12.1%
```

## Monthly returns/transactions — s12 R>=44 at each sizing, plus the top 2 by Final$

### s12 R>=44 — size 3%  (Final $65,681)

```text
 Year |       Jan       Feb       Mar       Apr       May       Jun       Jul       Aug       Sep       Oct       Nov       Dec |   Year%  Txns
-----------------------------------------------------------------------------------------------------------------------------------------------
 2010 |    -3.0|7    +3.4|3    +1.6|0    +0.1|4    -3.1|0    -4.3|0    +2.6|1    -7.9|6   +10.4|7    +5.5|5    +0.8|0    +9.5|0 |   +14.8    33
 2011 |    +2.8|1    +7.4|1    +4.4|1    +2.7|0    +0.1|0    -0.8|1    -2.6|1    -9.5|0    -6.9|0   +3.1|28    -3.1|0    -0.4|0 |    -4.1    33
 2012 |    +9.4|1    +2.9|0    +1.7|0    -3.0|0   -11.4|0    +6.1|2    +0.1|2    +3.6|0    +4.0|0    -1.0|0    +1.7|2    +1.1|4 |   +14.6    11
 2013 |    +3.0|0    -0.1|3    +2.4|3    +3.9|2   +10.3|5    +5.0|2    +5.1|1    +3.2|2    +4.3|1    -3.0|1    +6.5|1    +2.0|1 |   +51.1    22
 2014 |    +2.2|5    +2.9|5    -2.3|6    +0.9|2    +0.5|1    +9.0|3    +1.1|2    +5.4|2    -2.4|1    -3.0|1    +0.8|3    +7.1|1 |   +23.8    32
 2015 |    +1.5|3    +8.9|5    +2.4|3    -2.0|4    +8.2|2    -2.3|1    -5.2|4    -8.0|0   -10.7|0    +7.5|1    +0.5|4    -6.0|4 |    -7.3    31
```

### s12 R>=44 — size 4%  (Final $65,266)

```text
 Year |       Jan       Feb       Mar       Apr       May       Jun       Jul       Aug       Sep       Oct       Nov       Dec |   Year%  Txns
-----------------------------------------------------------------------------------------------------------------------------------------------
 2010 |    -4.0|7    +4.6|3    +2.1|0    +0.1|4    -4.2|0    -5.8|0    +3.6|1   -10.7|6   +13.8|4    +4.5|0    +0.3|0    +9.7|0 |   +12.2    25
 2011 |    +3.6|1    +8.5|1    +3.1|1    +2.8|0    -1.2|0    -1.9|1    -3.4|1    -8.0|0    -3.9|0   +0.4|19    -4.5|0    -0.6|0 |    -6.0    24
 2012 |   +10.7|1    +2.7|0    +0.9|1    -1.6|0   -12.9|0    +6.7|2    +0.5|2    +4.0|0    +3.9|0    -2.1|0    +2.5|2    +2.0|4 |   +16.6    12
 2013 |    +4.2|0    +0.4|3    +3.5|3    +4.6|2   +13.4|5    +6.0|0    +6.8|1    +2.4|2    +5.3|1    -4.2|0    +7.1|0    +2.6|1 |   +65.0    18
 2014 |    +3.7|5    +3.9|4    -3.7|4    -0.3|1    +1.7|1    +8.3|3    -0.6|2    +9.2|1    -1.6|1    -1.2|1    +0.1|0    +8.4|1 |   +30.4    24
 2015 |    -0.5|3   +10.8|4    -1.3|3    -0.5|3    +7.8|1    -3.6|1    -7.8|4   -10.0|0   -10.8|0    +5.4|1    -0.1|4    -6.2|0 |   -17.7    24
```

### s12 R>=44 — size 5%  (Final $68,550)

```text
 Year |       Jan       Feb       Mar       Apr       May       Jun       Jul       Aug       Sep       Oct       Nov       Dec |   Year%  Txns
-----------------------------------------------------------------------------------------------------------------------------------------------
 2010 |    -5.0|7    +5.8|3    +2.6|0    +0.1|4    -5.2|0    -7.2|0    +4.5|1   -13.2|5   +15.1|0    +2.6|0    -2.6|0    +9.9|0 |    +4.1    20
 2011 |    +3.9|1    +4.6|1    +2.6|1    +1.4|0    -2.1|0    -2.0|1    -1.1|1    -7.0|0    -4.7|0   +1.4|14    -6.1|0    -1.3|0 |   -10.7    19
 2012 |   +10.3|1    +2.1|0    +0.4|1    -0.9|0   -13.4|0    +6.6|2    +0.4|2    +4.6|0    +5.5|0    -1.2|0    +3.0|2    +2.4|4 |   +19.5    12
 2013 |    +5.6|0    -0.1|3    +3.8|3    +6.2|2   +16.1|0    +6.8|0    +3.9|1    +2.1|2    +5.3|1    -4.5|0    +7.8|1    +3.0|1 |   +70.5    14
 2014 |    +6.1|4    +3.0|4    -3.3|4    -2.0|1    +0.0|1   +10.0|0    +0.4|1    +8.1|1    -4.8|1    -2.4|1    +1.2|0    +6.9|1 |   +24.3    19
 2015 |    +0.3|3    +9.2|3    +4.7|4    -0.1|3   +13.0|0    -2.2|0    -4.1|1    -9.0|0   -10.5|0    +4.5|1    +0.8|3    -6.8|0 |    -3.0    18
```

### s16 ungated — size 3%  (Final $96,241)

```text
 Year |       Jan       Feb       Mar       Apr       May       Jun       Jul       Aug       Sep       Oct       Nov       Dec |   Year%  Txns
-----------------------------------------------------------------------------------------------------------------------------------------------
 2010 |   -4.7|13    +6.0|5    +5.5|2   +2.8|11    -4.5|0    -7.9|0    +7.8|0    -7.5|0   +13.6|0    +3.9|0    +2.9|0    +8.5|0 |   +26.5    31
 2011 |    +2.5|7    +3.6|1    +3.3|3    +0.4|3    -1.1|3    -2.9|1    -0.3|1    -4.3|0    -7.5|0   +7.1|15    -4.0|0    +0.1|0 |    -3.8    34
 2012 |    +9.3|7    +3.5|0    -0.0|0    -1.9|0   -10.2|0    +5.5|1   +1.5|10    +1.9|0    +4.3|0    -1.4|0    +4.0|3    +4.1|5 |   +21.1    26
 2013 |    +4.1|6    +0.9|4    +5.9|3    +4.5|0   +15.4|0    +2.5|1    +6.4|3    +3.8|3    +5.9|2    -2.1|1    +7.8|1    +1.7|1 |   +72.5    25
 2014 |    +3.4|6    +5.6|3    -3.2|7    -0.1|3    -1.0|2   +10.1|0    -0.2|3    +5.5|2    -4.9|1    -1.5|1    +1.5|3    +4.4|0 |   +20.5    31
 2015 |    +3.2|6    +4.7|4    +1.1|6    -2.0|6    +9.9|0    -0.7|1    -1.2|1    -7.2|1    -7.8|0    +7.8|3    +3.9|5    -5.3|0 |    +4.7    33
```

### s16 R>=44 — size 3%  (Final $76,801)

```text
 Year |       Jan       Feb       Mar       Apr       May       Jun       Jul       Aug       Sep       Oct       Nov       Dec |   Year%  Txns
-----------------------------------------------------------------------------------------------------------------------------------------------
 2010 |    -2.4|6    +3.3|3    +1.5|0    +0.7|6    -3.1|0    -4.5|0    +3.1|0    -6.9|5    +9.2|8    +5.0|5    +0.8|0    +9.6|0 |   +16.0    33
 2011 |    +2.8|1    +7.8|1    +4.2|1    +3.0|0    +0.0|0    +0.0|1    -1.6|1    -9.4|0    -7.7|0   +3.1|25    -2.0|3    -1.7|0 |    -2.8    33
 2012 |    +8.7|1    +4.1|0    +2.8|1    -1.1|0   -11.8|0    +5.9|1    -1.4|2    +5.4|0    +3.8|0    +1.2|0    +1.6|2    +1.4|3 |   +21.0    10
 2013 |    +3.3|1    -0.0|3    +2.9|1    +3.8|2    +7.5|4    +4.6|2    +4.4|1    +2.0|2    +4.4|1    -2.0|1    +5.6|1    +2.1|1 |   +45.4    20
 2014 |    +2.1|4    +4.5|3    -2.8|5    +0.6|3    +0.2|1    +7.7|3    +0.2|2    +4.6|2    -2.1|1    -2.0|1    +1.9|4    +5.2|3 |   +21.3    32
 2015 |    +2.7|3    +9.7|3    +1.6|3    +0.9|4    +5.1|2    -0.2|1    -1.5|2    -6.7|0    -8.1|0    +9.0|1    -0.2|4    -4.5|2 |    +6.4    25
```

## Ranking Deciles (QullamaggieRanking)

Every taken trade of every config (at 4% sizing, the middle of the 3%/4%/5% sweep) is scored 0-100 with turtlex/strategy/ranking/qullamaggie.py at entry, split into 10 equal-count deciles (D1=lowest score .. D10=highest), and each decile's own signal subset is re-simulated in isolation (same sizing, same universe) to report that decile's standalone portfolio metrics — this tests whether higher-ranked signals produce a better standalone portfolio, not just a higher per-trade return. Each config is decomposed once per gated signal set, strictest gate first as in the size sweep: the deciles split the trades that gate's own run took, so each table spans only that gate..100 and reads against the matching size-sweep row.

### s20 R>=55  (bk50d_s20_v2.0)

Trades scored: 85  |  size: 4%

```text
Decile     Ranking     N   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------------
D1        55-55        8   +2.48    -5.64   0.440    1.095
D2        55-58        9   +1.17    -4.93   0.236    0.644
D3        58-58        8   +0.29    -4.79   0.060    0.171
D4        58-61        9   +0.18    -6.96   0.025    0.101
D5        61-61        8   +3.92    -5.34   0.734    1.338
D6        61-65        9   -0.35    -7.99  -0.043   -0.162
D7        65-65        8   +0.26    -6.50   0.039    0.136
D8        65-75        9   -0.37    -7.45  -0.050   -0.170
D9        75-82        8   +1.02    -6.05   0.168    0.479
D10       86-100       9   +2.49    -4.24   0.587    0.922
```

### s20 R>=44  (bk50d_s20_v2.0)

Trades scored: 115  |  size: 4%

```text
Decile     Ranking     N   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------------
D1        44-46       11   +1.13    -6.22   0.182    0.552
D2        46-47       12   +0.53    -9.68   0.055    0.219
D3        47-50       11   +2.44    -5.29   0.461    1.030
D4        50-51       12   +7.10    -5.46   1.299    2.514
D5        54-55       11   +2.20    -4.80   0.459    0.977
D6        55-58       12   +1.18    -4.94   0.239    0.541
D7        58-61       11   +1.11    -6.38   0.173    0.552
D8        61-65       12   -0.70    -7.95  -0.088   -0.246
D9        65-75       11   -0.23    -7.63  -0.030   -0.091
D10       79-100      12   +1.48    -6.52   0.228    0.509
```

### s16 R>=55  (bk50d_s16_v2.0)

Trades scored: 88  |  size: 4%

```text
Decile     Ranking     N   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------------
D1        55-55        8   +1.99    -5.98   0.333    0.880
D2        55-57        9   +1.26    -5.41   0.234    0.601
D3        57-58        9   -0.43    -5.95  -0.072   -0.182
D4        58-61        9   +0.26    -4.79   0.054    0.162
D5        61-61        9   +3.71    -6.20   0.599    1.212
D6        61-61        8   +0.25    -7.97   0.031    0.150
D7        65-65        9   +0.73    -4.41   0.167    0.355
D8        65-75        9   -1.44   -10.71  -0.134   -0.723
D9        75-82        9   +0.96    -6.05   0.159    0.427
D10       86-100       9   +2.49    -4.24   0.587    0.922
```

### s16 R>=44  (bk50d_s16_v2.0)

Trades scored: 123  |  size: 4%

```text
Decile     Ranking     N   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------------
D1        44-45       12   +1.62    -5.51   0.295    0.695
D2        46-46       12   +1.23    -7.13   0.172    0.435
D3        47-47       12   +3.76    -5.66   0.665    1.361
D4        48-50       13   +2.92    -7.98   0.366    1.047
D5        50-51       12   +3.24    -7.17   0.452    1.271
D6        53-57       12   +0.82    -6.33   0.130    0.327
D7        57-61       13   +0.53    -5.73   0.092    0.241
D8        61-65       12   +0.62    -6.70   0.093    0.302
D9        65-75       12   -0.30    -6.68  -0.045   -0.096
D10       75-100      13   +2.15    -5.13   0.418    0.690
```

### s12 R>=55  (bk50d_s12_v2.0)

Trades scored: 87  |  size: 4%

```text
Decile     Ranking     N   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------------
D1        55-55        8   +3.61    -5.68   0.636    1.506
D2        55-57        9   +1.26    -5.41   0.234    0.601
D3        57-58        9   -0.43    -5.95  -0.072   -0.182
D4        58-61        8   +0.08    -3.48   0.022    0.067
D5        61-61        9   +2.46    -6.10   0.404    0.858
D6        61-65        9   +0.44    -7.20   0.062    0.243
D7        65-65        8   +0.98    -4.41   0.222    0.479
D8        65-75        9   -1.44   -10.71  -0.134   -0.723
D9        75-82        9   +0.96    -6.05   0.159    0.427
D10       86-100       9   +2.49    -4.24   0.587    0.922
```

### s12 R>=44  (bk50d_s12_v2.0)

Trades scored: 127  |  size: 4%

```text
Decile     Ranking     N   CAGR%   MaxDD%  Calmar  Sortino
----------------------------------------------------------
D1        44-44       12   +2.12    -7.43   0.285    0.770
D2        44-46       13   +0.65    -7.13   0.092    0.277
D3        46-47       13   +1.72    -6.97   0.247    0.592
D4        47-50       12   +3.58    -7.24   0.495    1.448
D5        50-51       13   +4.90    -5.48   0.896    1.777
D6        51-54       13   -0.75   -12.19  -0.061   -0.243
D7        55-58       12   +2.03    -5.23   0.389    0.799
D8        58-65       13   +0.47    -6.88   0.068    0.219
D9        65-75       13   -0.16    -6.25  -0.026   -0.034
D10       75-100      13   +1.65    -6.91   0.239    0.534
```

## Findings (2026-07-30 run, 2010-01-01 – 2015-12-31 — tables above regenerate on re-run)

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

Across the 9 config/size cells, R>=55 minus R>=44 CAGR averages **−3.99pp** and wins **1 of 9**
(range −7.23 to +0.74pp); Sortino is better in only 2 of 9. For the reference `s12` the deltas at
3/4/5% sizing are −3.63 / −1.87 / +0.74pp. The stricter gate removes signals from a window that
already has too few, so uninvested capital rises from 18.6–29.9% at R>=44 to 28.4–50.3%. Its
MaxDD is shallower in all 9 cells, but that is cash, not better trades — the same artifact as
point 5 below. **Verdict here: R>=55 costs return and buys only idle-cash safety.**

The R>=55 decile tables (9-10 trades per decile) show no ordering inside 55..100: for `s12`, D1 (score
55-57, +3.47%) and D10 (86-100, +3.65%) lead while D4 (58-61, −0.22%) and D8 (68-75, −1.08%) are
negative. Nothing in 55..100
separates better than the 44..54 deciles of the R>=44 tables do, so dropping 44-54 removes
trades of similar quality rather than the weak tail.

**What changed in this run.** Each config is now reported twice — through the `MIN_RANKING >= 40`
gate and with no ranking condition. This is also the first portfolio run on the 40/35/25
`QullamaggieRanking` weights (changed 2026-07-29), so the gated figures moved against the previously
committed tables. The bar load is now bounded at the eval-window end, which for this window excludes
585 symbols that previously satisfied the 300-bar `MIN_HISTORY` check on bars printed *after* 2015;
that bound changes nothing measurable, verified by a control run reproducing the report
byte-for-byte. The limit-order entry comparison was removed from the script.

1. **The ranking gate loses in all nine cells here** — mean −4.86pp CAGR, worst −8.72pp
   (s16 @4%: +7.55% gated against +16.27% ungated). This is the exact opposite of 2021-2026, where
   the same gate wins all nine by +12.09pp on average. Whatever the score is picking up, it is not
   present in this tape.
2. **The reason is signal scarcity, not signal quality.** Gated runs leave 32-64% of capital
   uninvested with near-zero skip counts (0-35 across the nine cells) — the portfolio is idle because
   nothing qualifies, not because cash ran out. Removing the gate roughly doubles the trade count
   (s12: 107 → 182 at 3%) and puts that idle cash to work. In a window this thin, any additional
   filter costs more in foregone compounding than it saves in trade quality.
3. **Even ungated, this is the weakest of the three windows.** The best cell is ungated `s16 @4%` at
   +16.27% CAGR, marginally above QQQ buy & hold (+15.82%); every gated cell trails both QQQ and,
   at 3% sizing, SPY (+10.30%) as well. Sortino never exceeds 0.797.
4. **Ungated, looser thresholds do win** — at 3% sizing s12 +12.53% > s16 +11.80% > s20 +8.48%. That
   ordering inverts under the gate (s20 +6.45% > s16 +7.48%... s12 +5.28% worst), another sign the
   gate is mis-selecting in this period rather than merely being redundant.
5. **The gate's milder drawdowns are a cash artifact.** Gated s20 shows −14.97% against ungated
   −24.26%, but that is a portfolio half in cash, not better exits.
6. **The ranking deciles are unreadable at this sample size**: 7-10 trades each, four of s12's ten
   deciles negative, and D10 (+1.78%) barely above D2 (+1.51%).

**How to read this window:** it is the control that stops 2021-2026 being mistaken for the general
case — and it now also contradicts the gate. The strategy's edge and the ranking's edge are both
regime-dependent; in a flat tape with the regime filter on, the strategy mostly does not trade, and
filtering the little it does find makes matters worse.
