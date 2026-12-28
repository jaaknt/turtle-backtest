# Do the ideas beat SPY?

Run date: 2026-12-29 00:19:18 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Rules | [test-rules.md](test-rules.md), fixed before the first run |
| Period | 2010-01-01 – 2025-12-31, one table per period |
| Runs | A and B: **12 start months × 10 random orders**; D: 12 start months × 4 trading days |
| Start | $30,000 in cash; idle cash earns nothing unless in SPY |
| Costs | **0.25% of the amount on every buy and sale**, SPY's included |
| Fills | decided at a close, traded at the next open; a delisted stock is sold at its last close |
| SPY | dividends included, bought once at the open of each run's first day |
| Universe | **US common stocks, listed and delisted, with a 50-day median traded value before the signal date of at least $10M from 2010, $12M from 2016, $15M from 2021; no sector filter** |
| Range | 90% range from 4,000 draws of whole months |

## Results

Medians of the runs, per year. *Lead* is the yearly growth minus SPY's over the same days, *MaxDD* the deepest
fall, *>SPY* the share of the runs that beat SPY.

```text
### The pass mark, 2010-2025

Version        1 lead ≥2       2 periods    3 no best yr     4 runs ≥75%       5 similar     6 vs random  Passes
────────────────────────────────────────────────────────────────────────────────────────────────────────────────
A               -3.6 no          0/3 no         -6.0 no           0% no    -5.9/-5.3 no         +7.4 yes      no
B               -0.6 no          1/3 no         -2.6 no          23% no    -5.4/-1.9 no         +9.7 yes      no
A+SPY           -1.1 no          0/3 no         -2.9 no           7% no    -3.0/-2.3 no         +8.0 yes      no
B+SPY           +1.8 no          1/3 no         +0.1 yes         98% yes   -1.2/+0.8 no         +9.5 yes      no
D               -1.4 no          0/3 no         -2.9 no           0% no    -3.9/-2.4 no         +4.1 yes      no

### 2010-2025, each version and the same with random stocks

Version              CAGR   Lead       90% range  >SPY  MaxDD Sort. in stocks buys/yr
─────────────────────────────────────────────────────────────────────────────────────
A                   +10.8   -3.6  -10.3 to  +4.0    0%  -51.2  0.77       85%      30
  random stocks      +3.4  -11.0  -16.3 to  -4.7    0%  -55.7  0.36       85%      30
B                   +13.6   -0.6   -7.4 to  +6.6   23%  -39.0  0.98       81%      36
  random stocks      +4.1  -10.3  -15.5 to  -4.4    0%  -50.0  0.40       83%      37
A+SPY               +13.1   -1.1   -8.0 to  +6.2    7%  -57.0  0.83       84%      30
  random stocks      +5.2   -9.0  -14.1 to  -2.7    0%  -55.5  0.45       85%      30
B+SPY               +16.1   +1.8   -5.0 to  +8.6   98%  -46.8  1.00       81%      37
  random stocks      +6.8   -7.7  -12.7 to  -2.1    0%  -51.0  0.53       83%      37
D                   +12.9   -1.4   -6.0 to  +3.8    0%  -45.0  0.95      100%     147
  random stocks      +8.9   -5.6   -7.6 to  -3.1    0%  -40.3  0.78      100%     147

### Lead over SPY in each period

Version  │ 2010-2015  >SPY  MaxDD │ 2016-2020  >SPY  MaxDD │ 2021-2025  >SPY  MaxDD
───────────────────────────────────────────────────────────────────────────────────
A        │      -5.3    0%  -35.9 │      -1.6   42%  -41.2 │      -4.2   12%  -33.6
B        │      -5.9    0%  -33.0 │      -1.0   42%  -32.5 │      +2.5   78%  -33.5
A+SPY    │      -0.9   28%  -36.8 │      -1.8   44%  -52.0 │      -1.7   28%  -34.8
B+SPY    │      -1.8    1%  -33.1 │      -0.1   50%  -46.8 │      +5.3   99%  -35.2
D        │      -2.1    4%  -20.7 │      -0.5   46%  -45.0 │      -1.3   23%  -25.0

### Similar settings: A

Version              CAGR   Lead       90% range  >SPY  MaxDD Sort. in stocks buys/yr
─────────────────────────────────────────────────────────────────────────────────────
16% above            +9.5   -4.7  -10.4 to  +1.5    1%  -50.3  0.69       90%      31
24% above            +8.5   -5.9  -13.3 to  +2.6    0%  -56.5  0.65       72%      26

### Similar settings: B

Version              CAGR   Lead       90% range  >SPY  MaxDD Sort. in stocks buys/yr
─────────────────────────────────────────────────────────────────────────────────────
16% above           +12.2   -2.0   -8.0 to  +4.4    7%  -40.5  0.89       88%      38
24% above            +8.8   -5.4  -12.3 to  +2.5    0%  -57.1  0.71       67%      32
stop 20%            +12.1   -2.3   -9.1 to  +5.3    0%  -40.1  0.89       80%      39
stop 30%            +12.9   -1.4   -8.4 to  +5.8    6%  -38.5  0.92       83%      34
stop from +15%      +12.6   -1.8   -8.4 to  +5.4    8%  -40.3  0.92       80%      39
stop from +35%      +12.7   -1.6   -8.3 to  +5.6    2%  -42.6  0.90       83%      35

### Similar settings: A+SPY

Version              CAGR   Lead       90% range  >SPY  MaxDD Sort. in stocks buys/yr
─────────────────────────────────────────────────────────────────────────────────────
16% above           +11.3   -3.0   -8.6 to  +3.4    0%  -50.6  0.75       90%      31
24% above           +12.7   -1.6   -9.2 to  +6.5    2%  -64.8  0.80       72%      26

### Similar settings: B+SPY

Version              CAGR   Lead       90% range  >SPY  MaxDD Sort. in stocks buys/yr
─────────────────────────────────────────────────────────────────────────────────────
16% above           +14.3   +0.1   -5.9 to  +6.4   51%  -40.7  0.93       88%      38
24% above           +13.1   -1.2   -8.1 to  +6.4    4%  -64.1  0.84       67%      32
stop 20%            +14.7   +0.4   -6.5 to  +7.5   68%  -49.7  0.93       80%      39
stop 30%            +15.6   +1.3   -5.4 to  +8.0   92%  -45.9  0.97       83%      34
stop from +15%      +15.7   +1.3   -5.2 to  +8.0   88%  -50.0  0.98       79%      40
stop from +35%      +15.5   +1.2   -5.4 to  +8.1   92%  -44.3  0.96       83%      35

### Similar settings: D

Version              CAGR   Lead       90% range  >SPY  MaxDD Sort. in stocks buys/yr
─────────────────────────────────────────────────────────────────────────────────────
20 stocks           +12.9   -1.5   -6.4 to  +4.2    0%  -47.1  0.94      100%     107
50 stocks           +12.1   -2.1   -6.1 to  +2.2    0%  -41.7  0.92      100%     217
6 months only       +10.4   -3.9   -8.0 to  +1.1    0%  -39.5  0.84      100%     172
12 months only      +13.5   -0.9   -5.0 to  +4.1   10%  -43.5  0.97      100%     123
volatile 20% out    +11.6   -2.8   -7.4 to  +3.7    4%  -47.1  0.81      100%     141
volatile 40% out    +11.6   -2.9   -6.3 to  +1.9    0%  -40.3  0.94      100%     149

### With costs of 0.50%

Version              CAGR   Lead       90% range  >SPY  MaxDD Sort. in stocks buys/yr
─────────────────────────────────────────────────────────────────────────────────────
A                   +10.5   -3.9  -10.5 to  +3.6    0%  -51.5  0.74       85%      29
B                   +13.2   -1.1   -7.8 to  +6.2   13%  -39.3  0.95       81%      36
A+SPY               +12.2   -2.1   -8.9 to  +5.3    0%  -57.5  0.78       85%      30
B+SPY               +15.0   +0.7   -6.0 to  +7.4   74%  -47.4  0.94       81%      36
D                   +10.3   -4.1   -8.5 to  +1.1    0%  -47.0  0.79      100%     147

### Median lead over SPY in each calendar year, in points

Year         A       B   A+SPY   B+SPY       D
──────────────────────────────────────────────
2010      -8.1    -7.9    -1.8    -1.5    +6.2
2011     -21.5   -18.0   -18.0   -16.6    -4.3
2012      +6.2    +4.0    +7.6    +6.5    +0.0
2013     +27.4   +17.7   +36.9   +25.5    -0.6
2014     -16.0   -18.6   -11.3   -11.0   -11.9
2015      -3.8    +0.5    -4.0    -1.6    +1.5
2016      +5.2    +4.9    +5.9    +6.3    -8.9
2017      -8.1    -2.2    -5.9    +0.2    +1.4
2018     -12.6    -1.0   -14.6    -5.9    +4.7
2019     -33.4   -31.7   -28.2   -24.5   -24.6
2020     +40.6   +31.8   +36.1   +28.0   +20.7
2021     -10.0    -7.8    -6.5    -4.3    -8.9
2022     +24.7   +14.0   +27.1   +14.7    +5.1
2023     -12.0    +0.3    -9.2    +4.0   -15.3
2024     -27.4    -9.9   -28.7    -8.3    -1.1
2025     +11.1   +26.2   +17.0   +28.4   +11.3

### Lead over SPY while each momentum ETF existed

ETF      from          ETF      A      B  A+SPY  B+SPY      D
─────────────────────────────────────────────────────────────
MTUM     2013-04-18   +0.3   -2.0   +1.5   -0.2   +3.2   -1.9
PDP      2010-12-31   -2.3   -3.1   -0.1   -1.0   +1.9   -2.0

```
