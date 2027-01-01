# Portfolio of bk50d_s20_v3.1 and bk50d_s12_v2.0, With Delisted Stocks

Run date: 2027-01-01 19:03:06 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Algorithm | bk50d_s20_v3.1 and bk50d_s12_v2.0, 366d calendar hold unless the exit is under study |
| Period | 2010-01-01 – 2025-12-31, one table per period |
| Runs | **120 per version and period: 12 start months in the first year, 10 random orders each** |
| Start | $30,000 in cash; idle cash earns nothing |
| Size | 3% of the portfolio's value per trade unless under study; a signal without enough cash is skipped |
| Fills | entry at the next open, exit at the close that triggers it; no costs |
| SPY | dividends included, over the same days as each run |
| Universe | **US common stocks, listed and delisted, with a 50-day median traded value before the signal date of at least $10M from 2010, $12M from 2016, $15M from 2021; no sector filter** |
| Range | 90% range from 4,000 draws of whole months |

## Results

Two versions are compared: **`bk50d_s20_v3.1`**, the baseline, and **`bk50d_s12_v2.0`**, the baseline until 2026-12-29. They
differ in these rules; all others are the same:

| | bk50d_s20_v3.1 | bk50d_s12_v2.0 |
|---|---|---|
| Above the 50-day average | at least 20% | at least 12% |
| Ranking | no limit | at least 44 |
| Cash flow of the last 12 months | above 0 | not checked |
| Share count over a year | up less than 5% | not checked |
| Market cap and sector | no limit | no limit here; its own were at least $1.5B today, without Communication Services and Real Estate |
| Shares traded a day | at least 1,000,000, as traded at the time | at least 100,000, adjusted for later splits |
| Which signals of a day are bought first | random order | best ranking first |

Both buy from the same stocks: listed and delisted ones that traded enough at the time. A company with an unknown figure
gives no v3.1 signal, which is more common among delisted stocks, and both checks and the share limit were chosen after
seeing the results from 2016 on. So the lead of v3.1 is no proof.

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
s20_v3.1 score   │   +3.0  -10.4  -14.1  0.53 │   +9.9   -5.8  -47.7  0.73 │  +14.4   +1.7  -31.0  1.10 │    3/3   +2.3   -4.1 to  +8.2
s20_v3.1 random  │   +3.0  -10.4  -14.1  0.53 │   +8.5   -7.2  -47.7  0.69 │  +13.9   +1.1  -31.0  1.06 │    3/3   +1.6   -4.9 to  +7.5

### Luck: CAGR of the worst and best tenth of the runs, share of runs that beat SPY, cash and trades

                 │            2010-2015            │            2016-2020            │            2021-2025           
Version          │    10%    90%  >SPY  cash  buys │    10%    90%  >SPY  cash  buys │    10%    90%  >SPY  cash  buys
──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
s12_v2.0 score   │   +0.2   +3.2    0%   18%   166 │   +0.4  +14.6    0%   17%   147 │   +5.0  +18.9   33%   15%   143
s12_v2.0 random  │   +0.7   +4.9    0%   18%   166 │   -1.7  +13.1    0%   17%   146 │   +6.1  +20.6   40%   15%   143
s20_v3.1 score   │   +2.9   +3.3    0%   68%    66 │   +7.3  +12.4    0%   43%   112 │  +12.7  +17.8  100%   32%   115
s20_v3.1 random  │   +2.9   +3.3    0%   68%    66 │   +5.4  +11.1    0%   43%   112 │  +11.7  +17.0   81%   32%   115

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

### Size per trade: bk50d_s20_v3.1 (random order)

                 │         2010-2015          │         2016-2020          │         2021-2025          │
Version          │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │ Better   Diff           Range
───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
3%               │   +3.0  -10.4  -14.1  0.53 │   +8.5   -7.2  -47.7  0.69 │  +13.9   +1.1  -31.0  1.06 │
2%               │   +2.1  -11.3   -9.5  0.54 │   +9.3   -6.6  -33.2  0.82 │  +12.5   -0.2  -29.9  1.03 │    1/2   -0.9   -3.2 to  +1.2
4%               │   +3.3  -10.1  -18.5  0.48 │   +9.5   -6.2  -52.5  0.69 │  +11.9   -0.8  -27.0  0.92 │    2/1   -0.2   -1.8 to  +1.6
5%               │   +3.1  -10.4  -21.3  0.41 │   +9.1   -6.5  -52.8  0.67 │  +12.5   +0.1  -32.0  0.90 │    2/0   +0.2   -2.1 to  +2.7
7%               │   +4.7   -8.8  -27.3  0.50 │  +12.5   -2.9  -50.7  0.83 │  +11.0   -1.8  -39.6  0.76 │    2/1   +1.9   -1.9 to  +6.1
10%              │   +8.1   -5.4  -24.8  0.72 │  +15.8   -0.1  -58.9  0.93 │   +7.6   -5.6  -43.9  0.56 │    2/2   +1.9   -2.3 to  +6.6

### New trades per month: bk50d_s20_v3.1 (random order)

                 │         2010-2015          │         2016-2020          │         2021-2025          │
Version          │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │ Better   Diff           Range
───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
no limit         │   +3.0  -10.4  -14.1  0.53 │   +8.5   -7.2  -47.7  0.69 │  +13.9   +1.1  -31.0  1.06 │
2 a month        │   +3.4  -10.1   -8.8  0.79 │   +5.9  -10.0  -36.8  0.71 │   +6.1   -6.7  -24.6  0.76 │    1/2   -4.2   -8.5 to  -0.6
3 a month        │   +3.5   -9.9  -10.1  0.75 │   +7.0   -8.7  -43.3  0.71 │   +6.3   -6.4  -30.3  0.64 │    1/2   -3.7   -6.7 to  -1.1
5 a month        │   +3.1  -10.4  -13.0  0.57 │   +8.7   -6.8  -46.7  0.76 │  +11.3   -1.3  -37.4  0.90 │    2/2   -1.4   -3.5 to  +0.4
10 a month       │   +3.0  -10.4  -14.1  0.53 │   +8.0   -7.9  -47.7  0.66 │  +13.7   +1.4  -38.2  1.01 │    0/0   -0.3   -1.7 to  +1.1

### Exit: bk50d_s20_v3.1 (random order)

                 │         2010-2015          │         2016-2020          │         2021-2025          │
Version          │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │ Better   Diff           Range
───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
hold 366 days    │   +3.0  -10.4  -14.1  0.53 │   +8.5   -7.2  -47.7  0.69 │  +13.9   +1.1  -31.0  1.06 │
hold 183 days    │   +0.4  -13.0  -11.5  0.15 │   +7.0   -8.6  -37.5  0.67 │   +5.3   -7.3  -28.6  0.56 │    0/0   -4.0   -7.3 to  -1.2
hold 274 days    │   +0.9  -12.5  -13.9  0.21 │  +10.1   -5.6  -35.9  0.87 │   +9.6   -3.0  -36.8  0.78 │    1/1   -1.4   -3.6 to  +0.5
hold 548 days    │   +5.9   -7.7  -18.2  0.80 │   +9.6   -6.4  -57.8  0.66 │  +15.2   +2.6  -38.5  1.09 │    3/2   +1.7   -1.0 to  +5.0
stop -20%        │   +2.9  -10.6  -11.6  0.67 │   +6.8   -8.9  -30.7  0.70 │   +9.4   -3.1  -27.7  0.85 │    0/2   -2.1   -6.1 to  +1.6
stop -30%        │   +3.4  -10.1  -13.1  0.66 │   +6.5   -9.1  -33.8  0.63 │  +14.1   +1.7  -31.4  1.13 │    2/2   -0.4   -3.7 to  +2.6
trail 25%        │   +0.7  -12.8  -10.8  0.21 │   +8.0   -8.0  -22.6  0.81 │  +10.1   -2.5  -19.1  0.99 │    0/1   -2.5   -7.4 to  +2.1
trail 35%        │   +3.1  -10.4  -12.5  0.63 │   +5.9  -10.0  -30.8  0.60 │  +10.7   -1.9  -28.5  0.92 │    1/1   -1.9   -5.9 to  +1.8
+25%, trail 25%  │   +1.1  -12.4  -13.1  0.25 │   +8.1   -7.6  -40.1  0.72 │  +15.5   +2.9  -26.6  1.24 │    1/2   -0.5   -2.4 to  +1.5
SPY weak 10d     │   +2.8  -10.7  -13.0  0.58 │   +0.7  -15.0  -51.1  0.18 │  +11.4   -1.1  -27.0  1.00 │    0/1   -3.2   -6.6 to  +0.1
own 200d avg 5d  │   +2.8  -10.8   -9.1  0.89 │   +9.1   -6.7  -21.7  1.00 │   +7.6   -4.9  -22.0  0.77 │    1/2   -2.2   -7.2 to  +2.3
<+5% after 90d   │   +0.8  -12.7  -12.3  0.23 │   +5.0  -10.5  -32.5  0.54 │   +6.5   -6.1  -29.2  0.64 │    0/0   -4.0   -7.4 to  -0.8

### One portfolio from 2010 to 2025: median return of each year

Year                SPY   s12_v2.0 score  s20_v3.1 random
─────────────────────────────────────────────────────────
2010              +13.1            +15.4             +1.3
2011               +1.9            -19.6             -4.2
2012              +16.0            +11.0             +0.6
2013              +32.3            +38.1            +23.0
2014              +13.5             -3.9             +9.1
2015               +1.2            -12.9             -9.8
2016              +12.0            +20.2            +31.9
2017              +21.7            +10.6             +4.1
2018               -4.6            -21.0             -4.8
2019              +31.2            -12.6             +0.9
2020              +18.3            +36.9            +24.8
2021              +28.7            +38.9            +48.7
2022              -18.2             +0.8            +10.4
2023              +26.2             +6.7            +18.2
2024              +24.9             -4.0            +27.1
2025              +17.7            +37.1            +16.3
─────────────────────────────────────────────────────────
per year          +13.9             +7.0            +11.4
  without 2020    +13.6             +5.3            +10.5
deepest fall      -33.7            -61.4            -47.7
runs > SPY                            0%               0%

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

### Similar exits, CAGR minus SPY: bk50d_s20_v3.1 (random order)

Trail   from      sold │ 2010-2015 2016-2020 2021-2025 │ 2010-2025  >SPY  MaxDD
───────────────────────────────────────────────────────────────────────────────
none                   │     -10.4      -7.2      +1.1 │      -2.5    0%  -47.7
20%     +15%  same day │     -12.5      -9.0      -0.3 │      -5.2    0%  -31.3
20%     +25%  same day │     -12.1      -9.5      +2.1 │      -4.6    0%  -38.3
20%     +40%  same day │     -12.3      -8.2      +1.9 │      -3.7    0%  -38.9
20%     +50%  same day │     -12.1      -8.1      +2.5 │      -3.5    0%  -41.8
25%     +15%  same day │     -12.6      -8.1      +0.4 │      -4.4    0%  -34.6
25%     +25%  same day │     -12.4      -7.6      +2.9 │      -3.4    0%  -40.2
25%     +40%  same day │     -12.2      -6.3      +3.7 │      -3.0    0%  -40.9
25%     +50%  same day │     -12.0      -6.4      +3.8 │      -2.7    0%  -43.1
30%     +15%  same day │     -12.1      -8.5      -0.8 │      -4.1    0%  -35.6
30%     +25%  same day │     -12.0      -7.5      +2.6 │      -3.1    0%  -40.2
30%     +40%  same day │     -11.7      -7.1      +2.0 │      -3.0    0%  -42.8
30%     +50%  same day │     -11.4      -7.3      +2.6 │      -3.0    0%  -44.5
25%     +25% day after │     -12.4      -6.8      +3.9 │      -2.9    0%  -40.1

```
