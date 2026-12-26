# Qullamaggie Baseline With Delisted Stocks

Run date: 2026-12-26 15:44:29 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2010-01-01 – 2025-12-31, bars to 2026-06-30 |
| Hold | 366d (calendar); a stock that stops trading is sold at its last close |
| Cohorts | bk50d_s20_v2.0, bk50d_s16_v2.0, bk50d_s12_v2.0 (366d) |
| Entry | next trading day's split/dividend-adjusted open |
| Fixed filters | RSI<70, ADR>=3.0%, ADR_change<90%, roc_12m<100%, vol_surge<2.0x (no tight_range) |
| Ranking gate | QullamaggieRanking >= 44 |
| Market regime | SPY close > 200d SMA |
| Price range | > $5 and < $250 |
| Min avg vol (20d) | >= 100K |
| Cooldown | 30 calendar days |
| Universe | A: market_cap >= 1.5B, excl. Comm/RE (2,003 stocks, 58 of them delisted since); B and C: **traded value, no sector filter** |
| Traded value | 50-day median of adj_close x volume before the signal date at least **$10M from 2010, $12M from 2016, $15M from 2021**; also fixed at $10M, $15M, $20M |
| Stocks with bars | 5,401 listed, **3,273 delisted** |
| Sortino | mean / RMS(min(r,0)) over all N x sqrt(365/hold), min 5 losers (turtlex/backtest/metrics.py) |

## Results

The runs differ only in which stocks they may buy. Signals, ranking gate, entry, hold and exit are the same.

- **A, today's universe:** stocks whose market cap is at least $1.5B **today**, outside Communication
  Services and Real Estate. The baseline studies use it. It looks ahead: a 2012 signal counts
  only if the company is large now, so most companies that shrank or failed since are missing. Delisted
  stocks are in it only if the database still has a market cap for them.
- **B, listed:** stocks that are **still listed today** and reached a minimum traded value a day **at the
  time of the signal**: $10M from 2010, $12M from 2016, $15M from 2021, following inflation. They can be in
  any sector and have any market cap today. The size no longer looks ahead, but companies that were
  delisted since are still missing.
- **C, with delisted:** the stocks of B **plus those delisted since**, by the same traded value limits. Neither
  the size nor the survival of a company is known in advance, so this is the most realistic run.

B minus A shows the effect of choosing by size at the time instead of today (and of including all
sectors), C minus B the effect of the missing delisted stocks.

The rows below the line of a table are parts of a run, not further runs:

- **B, not in today's universe:** the trades of B in stocks that A leaves out.
- **C, delisted only:** the trades that C has and B doesn't.

These prices were checked by hand, found false and corrected in every run:

- `TRLA.US`: taken over by Zillow in February 2015; stray bars from September 2017 dropped
- `ECA.US`: became Ovintiv in January 2020; stray bars after that dropped, and those before 2016, which show about 1,000 shares a day at a wrong price
- `CZZ.US`: stopped trading in March 2021; stray bars after that dropped
- `BPY.US`: taken over in July 2021; stray bars after that dropped
- `PTX.US`: the reverse split of October 2016 was applied twice; the unadjusted close, which already contains it, used instead
- `BAS.US`: two price scales around the bankruptcy of December 2016; all bars put on the scale of the new shares, which keeps the real 85% loss

```text
### bk50d_s12_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                278   +11.21   +20.33    62.6     0.896    2.76    -68.00
B listed                          171    +2.46    +8.31    51.5     0.301    1.50    -70.65
C with delisted                   376    -4.07    +5.38    47.9     0.178    1.29    -78.74
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe         49   -18.93    -2.31    32.7    -0.073    0.90    -75.00
C, delisted only                  205    -6.32    +2.94    44.9     0.091    1.15    -83.26

### bk50d_s12_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                978   +46.80   +58.90    81.2     4.319   13.70    -51.41
B listed                          742   +46.52   +56.80    79.9     3.427   10.72    -61.52
C with delisted                  1162   +38.06   +47.85    73.1     2.177    6.19    -74.61
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        180   +32.49   +43.54    70.0     1.702    4.75    -80.18
C, delisted only                  420   +20.84   +32.05    61.0     1.098    3.11    -85.71

### bk50d_s12_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                631   +21.75   +49.74    64.2     2.309    5.65    -65.78
B listed                          452    +3.92   +28.45    51.8     0.941    2.61    -79.59
C with delisted                   555    +0.00   +21.89    49.9     0.669    2.14    -88.29
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        117   -30.65   -15.02    27.4    -0.330    0.57    -89.74
C, delisted only                  103    -7.56    -6.87    41.7    -0.164    0.73    -99.22

### bk50d_s16_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                250   +13.51   +22.47    64.8     1.030    3.08    -66.35
B listed                          159    -0.56    +7.41    49.7     0.269    1.44    -68.93
C with delisted                   346    -3.84    +5.23    47.7     0.172    1.28    -78.83
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe         47   -19.14    -5.63    27.7    -0.172    0.77    -75.00
C, delisted only                  187    -5.44    +3.37    46.0     0.104    1.17    -85.13

### bk50d_s16_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                959   +47.64   +60.46    82.0     4.687   15.14    -49.07
B listed                          729   +48.33   +58.29    81.1     3.647   11.67    -60.60
C with delisted                  1133   +40.57   +49.73    74.6     2.332    6.76    -74.52
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        172   +33.98   +46.08    71.5     1.860    5.19    -79.69
C, delisted only                  404   +23.24   +34.30    62.9     1.202    3.39    -86.60

### bk50d_s16_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                599   +20.13   +48.95    63.6     2.296    5.59    -65.08
B listed                          432    +4.11   +28.59    52.1     0.959    2.64    -78.58
C with delisted                   530    +0.65   +22.55    50.4     0.710    2.22    -86.29
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        105   -28.97   -15.91    28.6    -0.352    0.54    -88.70
C, delisted only                   98    -7.09    -4.05    42.9    -0.103    0.83    -99.60

### bk50d_s20_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                197   +12.00   +21.29    64.5     0.923    2.80    -65.39
B listed                          135    +0.65    +8.33    50.4     0.291    1.47    -69.48
C with delisted                   280    -1.44    +8.08    49.3     0.275    1.45    -74.18
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe         32   -18.92    -1.03    21.9    -0.032    0.96    -81.02
C, delisted only                  145    -1.54    +7.85    48.3     0.262    1.44    -77.08

### bk50d_s20_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                891   +47.54   +59.36    82.3     4.615   14.87    -48.77
B listed                          695   +48.33   +58.39    81.7     3.795   12.14    -58.08
C with delisted                  1050   +42.49   +51.14    76.6     2.555    7.48    -69.86
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        164   +34.98   +46.26    72.6     1.930    5.37    -76.27
C, delisted only                  355   +27.98   +36.97    66.5     1.376    3.83    -82.87

### bk50d_s20_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                509   +24.75   +51.24    65.0     2.484    6.09    -64.56
B listed                          382    +5.28   +32.39    53.7     1.104    2.92    -79.53
C with delisted                   473    +3.24   +25.79    51.6     0.819    2.42    -86.60
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe         99   -26.73   -12.59    30.3    -0.286    0.62    -89.79
C, delisted only                   91    -7.38    -1.93    42.9    -0.049    0.92    -99.10

### Against SPY over the same days, with dividends: bk50d_s12_v2.0

Period                    Run                                N   Mean%    SPY%    Diff  Beat SPY%
─────────────────────────────────────────────────────────────────────────────────────────────────
2010-01-01 – 2015-12-31   A today's universe               278  +20.33  +11.63   +8.70       51.1
2010-01-01 – 2015-12-31   B listed                         171   +8.31  +10.70   -2.39       41.5
2010-01-01 – 2015-12-31   C with delisted                  376   +5.38  +11.01   -5.62       36.4
2016-01-01 – 2020-12-31   A today's universe               978  +58.90  +28.37  +30.53       66.1
2016-01-01 – 2020-12-31   B listed                         742  +56.80  +29.41  +27.39       64.2
2016-01-01 – 2020-12-31   C with delisted                 1162  +47.85  +27.45  +20.41       58.1
2021-01-01 – 2025-12-31   A today's universe               631  +49.74  +18.72  +31.02       50.9
2021-01-01 – 2025-12-31   B listed                         452  +28.45  +18.17  +10.28       39.4
2021-01-01 – 2025-12-31   C with delisted                  555  +21.89  +17.05   +4.84       37.5

### Fixed traded value limits: bk50d_s12_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 171    +2.46    +8.31    51.5     0.301    1.50    -70.65
C with delisted, >= $10M          376    -4.07    +5.38    47.9     0.178    1.29    -78.74
B listed, >= $15M                 140    +0.71    +8.62    50.7     0.312    1.52    -70.23
C with delisted, >= $15M          302    -3.84    +5.60    47.7     0.186    1.31    -78.36
B listed, >= $20M                 114    +1.85    +8.30    51.8     0.295    1.49    -73.58
C with delisted, >= $20M          251    -1.32    +6.35    49.4     0.210    1.35    -78.73

### Fixed traded value limits: bk50d_s12_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 812   +45.17   +55.77    78.9     3.392   10.38    -60.55
C with delisted, >= $10M         1295   +37.75   +48.28    72.5     2.233    6.26    -73.24
B listed, >= $15M                 675   +46.96   +57.99    80.3     3.604   11.42    -60.69
C with delisted, >= $15M         1042   +38.36   +48.17    73.4     2.220    6.33    -73.89
B listed, >= $20M                 554   +46.53   +56.70    81.8     3.858   13.06    -57.07
C with delisted, >= $20M          847   +37.21   +45.45    73.6     2.133    6.14    -72.47

### Fixed traded value limits: bk50d_s12_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 581    +3.05   +27.71    51.1     0.937    2.60    -78.47
C with delisted, >= $10M          722    +0.95   +22.11    50.3     0.691    2.18    -86.79
B listed, >= $15M                 452    +3.92   +28.45    51.8     0.941    2.61    -79.59
C with delisted, >= $15M          554    -0.53   +21.88    49.8     0.669    2.14    -88.29
B listed, >= $20M                 366    +4.47   +31.77    52.7     1.086    2.87    -77.84
C with delisted, >= $20M          447    +1.13   +24.55    50.3     0.754    2.29    -89.05

### Stress test: bk50d_s12_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                     376    -4.07    +5.38    47.9     0.178    1.29    -78.74
C, collapses worth 0              376    -4.07    +5.38    47.9     0.177    1.29    -78.89
C, all stopped losers worth 0     376    -4.07    +4.88    47.9     0.157    1.26    -82.48
C, without 5-fold changes         375    -3.99    +5.59    48.0     0.186    1.30    -78.32
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                12   +12.22   +25.82    75.0       n/a    3.78    -97.39

### Stress test: bk50d_s12_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                    1162   +38.06   +47.85    73.1     2.177    6.19    -74.61
C, collapses worth 0             1162   +38.06   +47.83    73.1     2.167    6.17    -75.04
C, all stopped losers worth 0    1162   +38.06   +46.87    73.1     1.912    5.59    -84.87
C, without 5-fold changes        1152   +38.85   +48.14    73.4     2.223    6.33    -73.98
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                56   +23.26   +37.87    71.4     1.838    5.65    -87.51

### Stress test: bk50d_s12_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                     555    +0.00   +21.89    49.9     0.669    2.14    -88.29
C, collapses worth 0              555    +0.00   +21.87    49.9     0.668    2.14    -88.64
C, all stopped losers worth 0     555    +0.00   +21.06    49.9     0.618    2.05    -92.66
C, without 5-fold changes         548    +0.95   +22.86    50.4     0.714    2.22    -85.99
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                24    +4.05    +3.91    62.5     0.097    1.22    -99.99

### Portfolio: bk50d_s12_v2.0, 3% per trade from $30,000

Period                    Run                               Final$   CAGR%  MaxDD%  Sortino  taken   skip
─────────────────────────────────────────────────────────────────────────────────────────────────────────
2010-01-01 – 2015-12-31   A today's universe                65,681  +13.98  -28.13    0.989    162    116
2010-01-01 – 2015-12-31   B listed                          40,577   +5.17  -28.38    0.499    124     47
2010-01-01 – 2015-12-31   C with delisted                   36,465   +3.31  -43.13    0.356    185    191
2016-01-01 – 2020-12-31   A today's universe               137,970  +35.75  -23.75    2.035    138    839
2016-01-01 – 2020-12-31   B listed                          52,102  +11.69  -47.32    0.808    137    604
2016-01-01 – 2020-12-31   C with delisted                   57,288  +13.84  -53.39    0.923    154   1005
2021-01-01 – 2025-12-31   A today's universe               276,463  +56.25  -31.14    2.318    163    590
2021-01-01 – 2025-12-31   B listed                         103,357  +28.22  -34.77    1.335    162    400
2021-01-01 – 2025-12-31   C with delisted                  101,318  +27.71  -33.79    1.307    166    508

### Collapses: s12 trades of run C that stopped below half their entry price

WLT.US         2014-08-06     -97.4%  Walter Energy Inc
DO_old.US      2019-12-20     -85.7%  Diamond Offshore Drilling Inc
CRC_old.US     2020-01-06     -89.3%  California Resources Corporation
ENDP.US        2021-11-03     -97.3%  Endo International PLC
FSR.US         2023-05-25     -99.7%  Fisker Inc
SAVE.US        2023-12-26     -93.4%  Spirit Airlines Inc
NOVA.US        2024-08-26    -100.0%  Sunnova Energy International Inc.

### Price changed 5-fold in a day, during the hold or the year before: s12 trades of run C

OREX.US        2010-08-04     -74.0%  Orexigen Therapeutics Inc
NVAX.US        2016-04-07     -84.1%  Novavax Inc
EMWP.US        2016-04-21     -19.6%  Eros STX Global Corp
ADMP.US        2016-05-09     -57.7%  Adamis Pharma
NVAX.US        2016-06-24     -81.8%  Novavax Inc
EMWP.US        2016-08-08     -52.9%  Eros STX Global Corp
REN.US         2016-09-07      +5.8%  Resolute Energy Corporation
REN.US         2016-12-16     -27.4%  Resolute Energy Corporation
ACH.US         2019-02-20      +8.7%  Accendra Health Inc
ACH.US         2019-09-04    +192.8%  Accendra Health Inc
ACH.US         2019-12-10    +265.1%  Accendra Health Inc
FTCHF.US       2023-06-29    -100.0%  Farfetch Limited
ACH.US         2023-12-01     -29.0%  Accendra Health Inc
FLNA.US        2023-12-11     -88.4%  Filana Therapeutics, Inc.
NOVA.US        2024-08-26    -100.0%  Sunnova Energy International Inc.
QXO.US         2024-10-15     +19.0%  QXO, Inc.
QXO.US         2025-06-10     -18.5%  QXO, Inc.
ACH.US         2025-06-27     -58.9%  Accendra Health Inc

```
