# Portfolio of bk50d_s20_v3.5 and bk50d_s12_v2.0, With Delisted Stocks

Run date: 2027-01-02 02:52:33 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Algorithm | bk50d_s20_v3.5 and bk50d_s12_v2.0, 366d calendar hold unless the exit is under study |
| Period | 2010-01-01 – 2025-12-31, one table per period |
| Runs | **120 per version and period: 12 start months in the first year, 10 random orders each** |
| Start | $30,000 in cash; idle cash earns nothing |
| Size | 3% of the portfolio's value per trade unless under study; a signal without enough cash is skipped |
| Fills | entry at the next open, exit at the close that triggers it; no costs |
| SPY | dividends included, over the same days as each run |
| Universe | **US common stocks, listed and delisted, with a 50-day median traded value before the signal date of at least $20M from 2010, $24M from 2016, $30M from 2021 (v3.5), or $10M from 2010, $12M from 2016, $15M from 2021 (v2.0); no sector filter** |
| Range | 90% range from 4,000 draws of whole months |

## Results

Two versions are compared: **`bk50d_s20_v3.5`**, the baseline, and **`bk50d_s12_v2.0`**, the baseline until 2026-12-29. They
differ in these rules; all others are the same:

| | bk50d_s20_v3.5 | bk50d_s12_v2.0 |
|---|---|---|
| Above the 50-day average | at least 20% | at least 12% |
| Ranking | no limit | at least 44 |
| Cash flow of the last 12 months | above 0 | not checked |
| Share count over a year | up less than 5% | not checked |
| Market cap and sector | no limit | no limit here; its own were at least $1.5B today, without Communication Services and Real Estate |
| Traded value a day at the time | at least $20M from 2010, $24M from 2016, $30M from 2021 | at least $10M from 2010, $12M from 2016, $15M from 2021 |
| Shares traded a day | no limit | at least 100,000, adjusted for later splits |
| 12-month return | below 200% | below 100% |
| Price | no limit | above $5 and below $250 |
| Close above the highest close of | 20 days | 50 days |
| Which signals of a day are bought first | random order | best ranking first |

Both buy listed and delisted stocks. A company with an unknown figure gives no v3.5 signal, which is more common
among delisted stocks, and both checks, the traded value limits, the 20-day high and the limit on the 12-month
return were chosen, and the price limit dropped, after seeing the results from 2016 on. So the lead of v3.5 is no proof.

For each period, medians of the runs: *CAGR* is the yearly growth, *-SPY* that minus SPY's over the same days,
*MaxDD* the deepest fall.

- **Better:** in how many of the three periods the version beats the first row by CAGR / by Sortino.
- **Diff:** the difference in yearly growth to the first row, averaged over the three periods, in points.
- **Range:** the 90% range of that difference. If it includes 0, the difference may be luck.

In the year-by-year table, each median is taken on its own, so the values don't exactly follow from the returns beside them.

```text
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

### Size per trade: bk50d_s20_v3.5 (random order)

                 │         2010-2015          │         2016-2020          │         2021-2025          │
Version          │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │ Better   Diff           Range
───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
3%               │   +5.7   -7.8  -14.1  0.86 │  +15.5   -0.3  -36.9  1.07 │  +16.6   +4.0  -23.9  1.15 │
2%               │   +3.9   -9.6   -9.5  0.86 │  +13.2   -2.7  -25.7  1.13 │  +23.4  +10.7  -29.6  1.58 │    1/3   +0.4   -2.6 to  +3.2
4%               │   +6.8   -6.7  -17.5  0.82 │  +19.1   +3.3  -41.4  1.14 │  +17.7   +5.1  -29.8  1.12 │    3/1   +1.9   +0.3 to  +3.8
5%               │   +7.7   -5.8  -21.5  0.81 │  +21.0   +4.5  -39.7  1.21 │  +17.2   +4.1  -30.8  1.08 │    3/1   +2.8   +0.7 to  +5.3
7%               │  +11.0   -2.5  -28.5  0.94 │  +22.9   +6.9  -41.2  1.27 │  +18.4   +5.6  -31.0  1.10 │    3/2   +5.3   +2.1 to  +9.2
10%              │  +13.9   +0.4  -22.5  1.04 │  +26.9  +11.2  -45.2  1.43 │  +17.4   +5.2  -34.3  1.00 │    3/2   +6.1   +2.5 to +10.7

### New trades per month: bk50d_s20_v3.5 (random order)

                 │         2010-2015          │         2016-2020          │         2021-2025          │
Version          │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │ Better   Diff           Range
───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
no limit         │   +5.7   -7.8  -14.1  0.86 │  +15.5   -0.3  -36.9  1.07 │  +16.6   +4.0  -23.9  1.15 │
2 a month        │   +6.1   -7.5   -9.3  1.19 │  +12.1   -3.9  -24.6  1.19 │   +3.4   -9.4  -22.2  0.43 │    1/2   -5.8  -10.3 to  -2.0
3 a month        │   +6.0   -7.5  -11.9  1.04 │  +14.4   -1.7  -32.8  1.15 │  +12.4   -0.7  -27.3  1.01 │    1/2   -2.5   -5.7 to  +0.3
5 a month        │   +5.8   -7.6  -13.3  0.91 │  +16.0   +0.1  -35.8  1.15 │  +23.2   +9.8  -30.6  1.48 │    3/3   +1.1   -1.6 to  +3.8
10 a month       │   +5.7   -7.8  -14.1  0.86 │  +15.4   -0.4  -36.9  1.07 │  +20.6   +7.4  -28.8  1.30 │    1/1   +0.7   -0.8 to  +2.2

### Exit: bk50d_s20_v3.5 (random order)

                 │         2010-2015          │         2016-2020          │         2021-2025          │
Version          │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │   CAGR   -SPY  MaxDD Sort. │ Better   Diff           Range
───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
hold 366 days    │   +5.7   -7.8  -14.1  0.86 │  +15.5   -0.3  -36.9  1.07 │  +16.6   +4.0  -23.9  1.15 │
hold 183 days    │   +2.1  -11.3  -10.5  0.55 │  +10.4   -5.5  -27.1  0.95 │  +12.2   -0.5  -26.4  0.96 │    0/0   -4.2   -8.7 to  -0.3
hold 274 days    │   +3.2  -10.2  -13.4  0.59 │  +13.2   -2.9  -28.5  1.07 │  +14.9   +2.2  -35.2  0.97 │    0/1   -1.8   -5.1 to  +1.3
hold 548 days    │   +7.5   -6.0  -17.9  0.90 │  +21.5   +5.4  -34.9  1.32 │  +18.8   +5.9  -31.1  1.17 │    3/3   +2.8   +0.0 to  +5.7
stop -20%        │   +4.1   -9.4  -12.8  0.84 │   +7.4   -8.6  -27.4  0.72 │  +18.1   +4.8  -23.0  1.28 │    1/1   -2.4   -6.6 to  +1.4
stop -30%        │   +5.6   -8.0  -12.9  0.93 │  +10.7   -5.2  -25.7  0.89 │  +12.0   -0.8  -24.1  0.90 │    0/1   -2.5   -5.5 to  +0.3
trail 25%        │   +1.6  -11.9  -13.0  0.40 │   +4.6  -11.4  -23.1  0.54 │  +12.9   -0.5  -18.0  1.06 │    0/0   -6.1  -12.1 to  -0.8
trail 35%        │   +4.8   -8.7  -12.1  0.85 │   +5.2  -10.8  -26.0  0.55 │  +19.3   +6.8  -24.0  1.38 │    1/1   -2.4   -7.4 to  +2.3
+25%, trail 25%  │   +3.3  -10.2  -13.5  0.60 │  +10.4   -5.4  -27.6  0.89 │  +16.0   +3.2  -21.2  1.16 │    0/1   -2.6   -5.6 to  -0.0
SPY weak 10d     │   +4.9   -8.6  -13.6  0.86 │   +3.1  -12.6  -43.6  0.34 │  +23.1  +10.2  -25.0  1.67 │    1/2   -2.0   -7.6 to  +3.5
own 200d avg 5d  │   +4.5   -9.0   -9.9  1.14 │  +10.8   -5.1  -15.9  1.06 │  +21.9   +8.9  -25.9  1.51 │    1/2   -0.7   -5.8 to  +4.3
<+5% after 90d   │   +2.3  -11.2  -13.8  0.54 │   +9.1   -7.0  -29.9  0.83 │  +22.2   +9.7  -25.4  1.51 │    1/1   -1.4   -5.5 to  +2.6

### One portfolio from 2010 to 2025: median return of each year, and median value at its end from $30,000

Year                SPY   s12_v2.0 score  s20_v3.5 random │      SPY $  s12_v2.0 score $ s20_v3.5 random $
──────────────────────────────────────────────────────────────────────────────────────────────────────────
2010              +13.1            +15.4             +1.1 │     33,941            34,624            30,327
2011               +1.9            -19.6             -4.5 │     34,585            27,825            28,950
2012              +16.0            +11.0             -0.1 │     40,115            30,897            28,915
2013              +32.3            +38.1            +23.9 │     53,075            42,663            35,834
2014              +13.5             -3.9            +16.1 │     60,221            40,987            41,602
2015               +1.2            -12.9             -2.0 │     60,964            35,707            40,791
2016              +12.0            +20.2            +31.5 │     68,279            42,925            53,651
2017              +21.7            +10.6             +3.8 │     83,099            47,455            55,637
2018               -4.6            -21.0             -4.6 │     79,302            37,490            53,055
2019              +31.2            -12.6            +19.7 │    104,063            32,779            63,530
2020              +18.3            +36.9            +51.1 │    123,139            44,881            95,912
2021              +28.7            +38.9            +72.6 │    158,516            62,419           165,825
2022              -18.2             +0.8            +11.1 │    129,706            62,784           184,015
2023              +26.2             +6.7            +21.4 │    163,657            67,107           220,956
2024              +24.9             -4.0            +28.1 │    204,386            64,933           284,735
2025              +17.7            +37.1            +29.3 │    240,601            89,034           366,770
──────────────────────────────────────────────────────────────────────────────────────────────────────────
per year          +13.9             +7.0            +16.9
  without 2020    +13.6             +5.3            +14.9
deepest fall      -33.7            -61.4            -36.9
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

### Similar exits, CAGR minus SPY: bk50d_s20_v3.5 (random order)

Trail   from      sold │ 2010-2015 2016-2020 2021-2025 │ 2010-2025  >SPY  MaxDD
───────────────────────────────────────────────────────────────────────────────
none                   │      -7.8      -0.3      +4.0 │      +3.0  100%  -36.9
20%     +15%  same day │     -11.7      -5.5      +3.8 │      -3.3    0%  -21.4
20%     +25%  same day │     -10.2      -4.9      +0.4 │      -3.0    0%  -25.0
20%     +40%  same day │      -9.7      -3.6      +0.8 │      -1.9    1%  -28.3
20%     +50%  same day │      -9.6      -2.1      -1.1 │      -2.3    1%  -31.6
25%     +15%  same day │     -11.4      -7.0      -0.1 │      -2.2    0%  -25.0
25%     +25%  same day │     -10.2      -5.4      +3.2 │      -1.6   21%  -27.6
25%     +40%  same day │      -9.7      -3.9      +5.6 │      -0.6   17%  -28.9
25%     +50%  same day │      -9.6      -3.4      +2.2 │      -0.9   44%  -31.8
30%     +15%  same day │     -10.2      -6.4      +2.1 │      -2.0    7%  -25.1
30%     +25%  same day │      -9.3      -4.4      +0.6 │      -1.8    8%  -27.1
30%     +40%  same day │      -8.7      -3.4      +5.5 │      +0.0   52%  -30.3
30%     +50%  same day │      -8.7      -3.4      +2.3 │      +0.4   56%  -32.5
25%     +25% day after │     -10.2      -4.5      +2.7 │      +0.8   56%  -26.6

```
