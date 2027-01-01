# Portfolio of bk50d_s20_v3.3 and bk50d_s12_v2.0, With Delisted Stocks

Run date: 2027-01-01 20:17:30 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Algorithm | bk50d_s20_v3.3 and bk50d_s12_v2.0, 366d calendar hold unless the exit is under study |
| Period | 2010-01-01 – 2025-12-31, one table per period |
| Runs | **120 per version and period: 12 start months in the first year, 10 random orders each** |
| Start | $30,000 in cash; idle cash earns nothing |
| Size | 3% of the portfolio's value per trade unless under study; a signal without enough cash is skipped |
| Fills | entry at the next open, exit at the close that triggers it; no costs |
| SPY | dividends included, over the same days as each run |
| Universe | **US common stocks, listed and delisted, with a 50-day median traded value before the signal date of at least $20M from 2010, $24M from 2016, $30M from 2021 (v3.3), or $10M from 2010, $12M from 2016, $15M from 2021 (v2.0); no sector filter** |
| Range | 90% range from 4,000 draws of whole months |

## Results

Two versions are compared: **`bk50d_s20_v3.3`**, the baseline, and **`bk50d_s12_v2.0`**, the baseline until 2026-12-29. They
differ in these rules; all others are the same:

| | bk50d_s20_v3.3 | bk50d_s12_v2.0 |
|---|---|---|
| Above the 50-day average | at least 20% | at least 12% |
| Ranking | no limit | at least 44 |
| Cash flow of the last 12 months | above 0 | not checked |
| Share count over a year | up less than 5% | not checked |
| Market cap and sector | no limit | no limit here; its own were at least $1.5B today, without Communication Services and Real Estate |
| Traded value a day at the time | at least $20M from 2010, $24M from 2016, $30M from 2021 | at least $10M from 2010, $12M from 2016, $15M from 2021 |
| Shares traded a day | no limit | at least 100,000, adjusted for later splits |
| 12-month return | no limit | below 100% |
| Which signals of a day are bought first | random order | best ranking first |

Both buy listed and delisted stocks. A company with an unknown figure gives no v3.3 signal, which is more common
among delisted stocks, and both checks and the traded value limits were chosen, and the limit on the 12-month return
dropped, after seeing the results from 2016 on. So the lead of v3.3 is no proof.

For each period, medians of the runs: *CAGR* is the yearly growth, *-SPY* that minus SPY's over the same days,
*MaxDD* the deepest fall.

- **Better:** in how many of the three periods the version beats the first row by CAGR / by Sortino.
- **Diff:** the difference in yearly growth to the first row, averaged over the three periods, in points.
- **Range:** the 90% range of that difference. If it includes 0, the difference may be luck.

```text
### Both versions, by buying order

                 │         2010-2015          │         2016-2020          │         2021-2025          │
Version          │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │ Better   Diff           Range
───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
s12_v2.0 score   │   +1.7  -11.6  -38.2  0.27 │   +3.2  -12.3  -55.2  0.36 │   +8.9   -4.0  -33.6  0.64 │
s12_v2.0 random  │   +2.8  -10.6  -38.9  0.33 │   +1.7  -13.9  -55.7  0.27 │   +9.0   -3.6  -33.9  0.65 │    2/2   -0.1   -2.0 to  +1.2
s20_v3.3 score   │   +6.8   -6.7  -14.1  0.97 │  +14.4   -1.3  -32.2  1.01 │  +15.6   +3.7  -33.1  1.01 │    3/3   +6.0   -0.1 to +11.4
s20_v3.3 random  │   +6.8   -6.7  -14.1  0.97 │  +11.7   -4.1  -32.2  0.91 │  +16.4   +3.4  -33.0  1.04 │    3/3   +5.0   -1.3 to +10.4

### Luck: CAGR of the worst and best tenth of the runs, share of runs that beat SPY, cash and trades

                 │            2010-2015            │            2016-2020            │            2021-2025           
Version          │    10%    90%  >SPY  cash  buys │    10%    90%  >SPY  cash  buys │    10%    90%  >SPY  cash  buys
──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
s12_v2.0 score   │   +0.2   +3.2    0%   18%   166 │   +0.4  +14.6    0%   17%   147 │   +5.0  +18.9   33%   15%   143
s12_v2.0 random  │   +0.7   +4.9    0%   18%   166 │   -1.7  +13.1    0%   17%   146 │   +6.1  +20.6   40%   15%   143
s20_v3.3 score   │   +6.4   +7.3    0%   61%    80 │  +13.8  +18.7   25%   34%   121 │  +14.5  +30.4  100%   22%   132
s20_v3.3 random  │   +6.4   +7.3    0%   61%    80 │  +10.6  +16.0    9%   34%   121 │  +12.6  +30.8   94%   22%   132

### Size per trade: bk50d_s12_v2.0 (best score first)

                 │         2010-2015          │         2016-2020          │         2021-2025          │
Version          │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │ Better   Diff           Range
───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
3%               │   +1.7  -11.6  -38.2  0.27 │   +3.2  -12.3  -55.2  0.36 │   +8.9   -4.0  -33.6  0.64 │
2%               │   +0.2  -12.9  -36.7  0.17 │   +3.5  -12.1  -59.5  0.37 │  +12.0   +0.0  -33.1  0.76 │    2/2   -0.9   -2.5 to  +0.7
4%               │   +0.9  -12.6  -41.1  0.23 │   +6.4   -9.1  -55.6  0.52 │  +10.2   -2.6  -34.5  0.71 │    2/2   -0.1   -1.4 to  +1.3
5%               │   +1.5  -11.7  -41.4  0.26 │   +5.8   -9.7  -56.0  0.49 │  +12.6   -0.3  -34.6  0.79 │    2/2   -0.3   -2.5 to  +1.9
7%               │   +0.7  -12.4  -45.5  0.24 │   +5.1  -10.7  -67.6  0.45 │   +9.3   -3.8  -37.6  0.63 │    2/1   -0.3   -3.6 to  +3.3
10%              │   -0.4  -13.4  -48.5  0.19 │   +6.7   -9.2  -70.7  0.52 │  +12.0   -0.7  -37.8  0.74 │    2/2   +0.4   -4.0 to  +4.9

### New trades per month: bk50d_s12_v2.0 (best score first)

                 │         2010-2015          │         2016-2020          │         2021-2025          │
Version          │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │ Better   Diff           Range
───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
no limit         │   +1.7  -11.6  -38.2  0.27 │   +3.2  -12.3  -55.2  0.36 │   +8.9   -4.0  -33.6  0.64 │
2 a month        │   +1.7  -11.7  -23.8  0.26 │   +6.7   -9.1  -42.5  0.62 │   +4.2   -8.9  -30.0  0.46 │    2/1   -3.7  -10.2 to  +1.5
3 a month        │   +1.4  -11.8  -33.7  0.24 │   +9.2   -6.6  -56.3  0.66 │   +9.6   -3.1  -35.0  0.72 │    2/2   -1.0   -6.5 to  +4.4
5 a month        │   +4.1   -9.4  -33.1  0.39 │  +10.7   -5.6  -57.8  0.75 │   +9.7   -3.3  -31.8  0.68 │    3/3   +0.2   -3.8 to  +4.0
10 a month       │   +2.8  -11.1  -38.9  0.32 │   +4.2  -11.6  -57.6  0.40 │  +10.6   -2.6  -30.0  0.74 │    3/3   -0.6   -2.8 to  +1.4

### Exit: bk50d_s12_v2.0 (best score first)

                 │         2010-2015          │         2016-2020          │         2021-2025          │
Version          │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │ Better   Diff           Range
───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
hold 366 days    │   +1.7  -11.6  -38.2  0.27 │   +3.2  -12.3  -55.2  0.36 │   +8.9   -4.0  -33.6  0.64 │
hold 183 days    │   +3.5  -10.3  -26.5  0.41 │   +1.7  -13.8  -62.4  0.28 │   +9.0   -3.2  -40.9  0.66 │    2/2   -1.7   -6.5 to  +2.8
hold 274 days    │   +2.8  -11.4  -27.3  0.33 │   +7.5   -8.3  -67.1  0.54 │   +1.2  -11.2  -42.1  0.26 │    2/2   -1.9   -7.8 to  +3.9
hold 548 days    │   -0.7  -13.3  -43.4  0.14 │   +9.0   -7.3  -71.5  0.60 │  +13.3   +0.7  -35.2  0.79 │    2/2   +0.8   -4.2 to  +6.5
stop -20%        │   +2.6  -10.4  -35.0  0.31 │   +3.9  -11.6  -55.1  0.38 │   +8.3   -4.4  -32.4  0.63 │    2/2   -1.3   -5.6 to  +2.6
stop -30%        │   +2.5  -10.6  -37.0  0.31 │   +1.3  -14.4  -54.5  0.24 │  +11.0   -1.8  -30.0  0.78 │    2/2   -0.6   -3.7 to  +2.0
trail 25%        │   +5.4   -7.9  -29.5  0.54 │   +4.7  -10.7  -45.8  0.43 │  +14.6   +2.2  -27.4  1.11 │    3/3   +1.3   -4.9 to  +6.8
trail 35%        │   +2.1  -11.1  -36.8  0.28 │   +1.9  -13.6  -50.3  0.28 │   +3.1   -9.4  -37.6  0.34 │    1/1   -3.1   -8.1 to  +1.3
+25%, trail 25%  │   +0.8  -12.9  -32.0  0.20 │   +5.2  -10.4  -54.4  0.45 │  +11.9   -1.3  -34.0  0.81 │    2/2   +0.4   -3.1 to  +3.9
SPY weak 10d     │   -0.9  -14.6  -41.9  0.10 │   +4.1  -11.7  -54.6  0.41 │   +1.3  -11.8  -44.3  0.24 │    1/1   -4.0   -9.2 to  +0.9
own 200d avg 5d  │   +7.6   -5.9  -27.9  0.67 │   +4.6  -10.9  -50.5  0.43 │   +7.9   -5.0  -32.3  0.61 │    2/2   +0.3   -5.8 to  +5.6
<+5% after 90d   │   +5.4   -8.2  -31.7  0.50 │   +3.8  -11.7  -59.3  0.37 │  +13.6   +0.8  -37.7  0.82 │    3/3   +1.5   -3.3 to  +6.2

### Size per trade: bk50d_s20_v3.3 (random order)

                 │         2010-2015          │         2016-2020          │         2021-2025          │
Version          │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │ Better   Diff           Range
───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
3%               │   +6.8   -6.7  -14.1  0.97 │  +11.7   -4.1  -32.2  0.91 │  +16.4   +3.4  -33.0  1.04 │
2%               │   +4.7   -8.8   -9.5  0.97 │  +10.8   -4.9  -22.4  1.01 │  +24.0  +11.5  -32.4  1.51 │    1/3   +0.2   -2.1 to  +2.4
4%               │   +8.2   -5.3  -17.5  0.94 │  +13.6   -2.2  -37.7  0.94 │  +13.8   +1.8  -33.7  0.91 │    2/1   +0.7   -1.0 to  +2.6
5%               │   +9.5   -3.9  -20.3  0.93 │  +13.9   -2.2  -42.5  0.91 │  +16.7   +4.3  -33.8  0.99 │    3/0   +1.3   -1.1 to  +4.1
7%               │  +12.7   -0.8  -25.5  1.05 │  +14.6   -1.2  -45.0  0.94 │  +17.2   +4.8  -34.1  0.97 │    3/2   +2.8   -0.2 to  +6.4
10%              │  +14.8   +1.3  -24.5  1.08 │  +15.0   -0.9  -51.8  0.95 │  +20.7   +7.4  -36.5  1.12 │    3/3   +3.7   -0.2 to  +8.4

### New trades per month: bk50d_s20_v3.3 (random order)

                 │         2010-2015          │         2016-2020          │         2021-2025          │
Version          │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │ Better   Diff           Range
───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
no limit         │   +6.8   -6.7  -14.1  0.97 │  +11.7   -4.1  -32.2  0.91 │  +16.4   +3.4  -33.0  1.04 │
2 a month        │   +6.0   -7.5   -9.0  1.14 │   +6.2   -9.8  -31.5  0.73 │   +6.1   -6.6  -23.2  0.64 │    0/1   -6.8  -11.1 to  -3.4
3 a month        │   +7.1   -6.3  -10.6  1.15 │   +9.7   -6.3  -31.4  0.92 │  +11.9   -1.1  -28.7  0.90 │    1/2   -3.7   -6.8 to  -1.1
5 a month        │   +6.9   -6.4  -12.1  1.03 │  +11.3   -4.5  -32.9  0.96 │  +26.3  +13.6  -33.5  1.57 │    2/3   +1.3   -1.6 to  +4.2
10 a month       │   +6.8   -6.7  -14.1  0.97 │  +11.7   -4.1  -32.2  0.93 │  +27.9  +15.5  -30.9  1.63 │    1/2   +2.3   +0.1 to  +4.7

### Exit: bk50d_s20_v3.3 (random order)

                 │         2010-2015          │         2016-2020          │         2021-2025          │
Version          │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │ Better   Diff           Range
───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
hold 366 days    │   +6.8   -6.7  -14.1  0.97 │  +11.7   -4.1  -32.2  0.91 │  +16.4   +3.4  -33.0  1.04 │
hold 183 days    │   +2.1  -11.3  -10.5  0.53 │   +9.5   -6.2  -24.0  0.95 │  +15.5   +2.9  -25.4  1.13 │    0/2   -3.6   -7.2 to  -0.2
hold 274 days    │   +3.7   -9.7  -12.8  0.65 │   +9.7   -6.0  -25.6  0.86 │  +21.7   +9.1  -37.2  1.26 │    1/1   -0.7   -3.4 to  +2.1
hold 548 days    │   +8.5   -5.2  -16.8  0.96 │  +14.9   -1.1  -29.8  1.01 │  +20.4   +6.6  -34.7  1.17 │    3/2   +1.5   -1.0 to  +4.3
stop -20%        │   +3.0  -10.5  -12.8  0.62 │   +4.3  -11.8  -27.6  0.49 │  +20.3   +7.6  -28.0  1.35 │    1/1   -3.1   -6.9 to  +0.5
stop -30%        │   +5.6   -7.9  -12.9  0.92 │   +7.5   -8.3  -23.9  0.69 │  +24.9  +12.6  -29.6  1.52 │    1/1   +0.2   -2.5 to  +2.9
trail 25%        │   +0.4  -13.1  -13.0  0.13 │   +3.5  -12.3  -24.0  0.45 │  +19.2   +6.8  -19.8  1.44 │    1/1   -4.9   -9.7 to  -0.4
trail 35%        │   +4.2   -9.3  -12.1  0.72 │   +5.1  -10.8  -24.2  0.55 │  +21.6   +9.0  -26.3  1.45 │    1/1   -2.0   -5.9 to  +2.0
+25%, trail 25%  │   +4.1   -9.4  -13.5  0.69 │   +8.7   -6.9  -26.3  0.81 │  +16.0   +3.5  -22.3  1.14 │    0/1   -2.7   -5.3 to  -0.4
SPY weak 10d     │   +5.8   -7.8  -13.6  0.94 │   +4.1  -11.6  -38.6  0.43 │  +25.5  +12.5  -25.8  1.70 │    1/1   -0.8   -5.5 to  +3.9
own 200d avg 5d  │   +5.2   -8.4   -9.9  1.12 │   +7.4   -8.4  -18.1  0.82 │  +25.5  +12.7  -28.4  1.53 │    1/2   -0.6   -5.1 to  +3.9
<+5% after 90d   │   +2.9  -10.7  -13.8  0.61 │   +5.8  -10.2  -26.6  0.61 │  +25.3  +13.1  -30.2  1.57 │    1/1   -1.1   -4.9 to  +2.7

### One portfolio from 2010 to 2025: median return of each year

Year                SPY   s12_v2.0 score  s20_v3.3 random
─────────────────────────────────────────────────────────
2010              +13.1            +15.4             +1.1
2011               +1.9            -19.6             -4.5
2012              +16.0            +11.0             -0.1
2013              +32.3            +38.1            +24.4
2014              +13.5             -3.9            +22.0
2015               +1.2            -12.9             -1.5
2016              +12.0            +20.2            +31.0
2017              +21.7            +10.6             +3.8
2018               -4.6            -21.0             -7.1
2019              +31.2            -12.6            +18.7
2020              +18.3            +36.9            +36.9
2021              +28.7            +38.9            +31.7
2022              -18.2             +0.8            +32.4
2023              +26.2             +6.7            +24.3
2024              +24.9             -4.0            +63.1
2025              +17.7            +37.1            +25.5
─────────────────────────────────────────────────────────
per year          +13.9             +7.0            +17.5
  without 2020    +13.6             +5.3            +16.3
deepest fall      -33.7            -61.4            -33.0
runs > SPY                            0%             100%

### Similar exits, CAGR minus SPY: bk50d_s12_v2.0 (best score first)

Trail   from      sold │ 2010-2015 2016-2020 2021-2025 │ 2010-2025  >SPY  MaxDD
───────────────────────────────────────────────────────────────────────────────
none                   │     -11.6     -12.3      -4.0 │      -6.9    0%  -61.4
20%     +15%  same day │     -10.8     -11.6      +1.2 │      -6.5    0%  -51.6
20%     +25%  same day │     -12.7     -12.2      +4.0 │      -5.9    0%  -55.2
20%     +40%  same day │     -13.0     -10.2      +3.6 │      -4.5    0%  -52.8
20%     +50%  same day │     -13.2      -5.5      +0.3 │      -3.9    0%  -51.8
25%     +15%  same day │     -10.6     -10.7      +1.7 │      -7.8    0%  -52.5
25%     +25%  same day │     -12.9     -10.4      -1.3 │      -5.1    0%  -52.0
25%     +40%  same day │     -13.3      -9.1      +2.4 │      -4.7    0%  -52.3
25%     +50%  same day │     -13.1      -7.4      +4.6 │      -4.6    0%  -50.6
30%     +15%  same day │     -10.7     -14.3      -2.8 │      -8.3    0%  -59.1
30%     +25%  same day │     -11.9     -12.5      -0.7 │      -4.4    0%  -56.0
30%     +40%  same day │     -11.9     -12.4      -0.8 │      -4.6    0%  -56.5
30%     +50%  same day │     -11.5     -10.8      -0.9 │      -3.8    0%  -54.2
25%     +25% day after │     -12.5      -9.9      +1.2 │      -5.6    0%  -54.0

### Similar exits, CAGR minus SPY: bk50d_s20_v3.3 (random order)

Trail   from      sold │ 2010-2015 2016-2020 2021-2025 │ 2010-2025  >SPY  MaxDD
───────────────────────────────────────────────────────────────────────────────
none                   │      -6.7      -4.1      +3.4 │      +3.7  100%  -33.0
20%     +15%  same day │     -12.0      -7.2      +3.9 │      -3.6    0%  -21.7
20%     +25%  same day │     -10.0      -6.4      +0.3 │      -3.4    0%  -23.7
20%     +40%  same day │      -9.5      -5.0      +2.7 │      -2.0    0%  -25.8
20%     +50%  same day │      -9.4      -3.9      +3.3 │      -1.6    0%  -28.3
25%     +15%  same day │     -11.5      -8.8      +4.5 │      -2.9    0%  -24.6
25%     +25%  same day │      -9.4      -6.9      +3.5 │      -1.9    0%  -26.3
25%     +40%  same day │      -8.9      -5.8      +7.3 │      -0.7    3%  -29.1
25%     +50%  same day │      -8.8      -5.3      +6.8 │      -1.3    1%  -30.8
30%     +15%  same day │     -10.0      -7.5      +4.5 │      -1.5    0%  -24.0
30%     +25%  same day │      -8.2      -5.5      +2.5 │      +0.2   70%  -24.6
30%     +40%  same day │      -7.6      -5.2      +6.0 │      +0.3   82%  -28.6
30%     +50%  same day │      -7.7      -5.1      +5.0 │      +0.1   58%  -30.3
25%     +25% day after │      -9.4      -6.3      +2.2 │      -2.2    0%  -25.7

```
