# Qullamaggie Baseline With Delisted Stocks

Run date: 2026-12-26 16:35:54 Tallinn time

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
| Universe | A: market_cap >= 1.5B, excl. Comm/RE (2,005 stocks, 60 of them delisted since); B and C: **traded value, no sector filter** |
| Traded value | 50-day median of adj_close x volume before the signal date at least **$10M from 2010, $12M from 2016, $15M from 2021**; also fixed at $10M, $15M, $20M |
| Stocks with bars | 5,401 listed, **3,227 delisted** |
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

- **Foreign companies under the ticker of a former US one, dropped:** `AKSO.US`, `ANG_old.US`, `ASMI.US`, `BDO.US`, `BEC_old.US`, `BOOZT.US`, `CCBL.US`, `CGS.US`, `CK.US`, `CMIG3.US`, `CRG.US`, `EOAN.US`, `FEES.US`, `FNOX.US`, `HAI.US`, `HMB.US`, `ICCM_old.US`, `ICT.US`, `IGL.US`, `KAHOT.US`, `KBL.US`, `KNEBV.US`, `LACO.US`, `LDG.US`, `LUNE.US`, `MFEC.US`, `MFRI.US`, `MVL.US`, `NIND.US`, `NLMK.US`, `NVTK.US`, `PLZL.US`, `PNB.US`, `SBER.US`, `SBMO.US`, `SDRL_old.US`, `SGP_old1.US`, `SPM.US`, `STCK_old.US`, `STEC_old1.US`, `TCR.US`, `TNT.US`, `TPE.US`, `TPP.US`, `UCG.US`, `VACN.US`, `VIP_old.US`, `VNA.US`, `VPI.US`
- `ACL.US`: a foreign company uses the ticker afterwards; its prices dropped
- `AGII_old1.US`: a foreign company uses the ticker afterwards; its prices dropped
- `NDN.US`: a foreign company uses the ticker afterwards; its prices dropped
- `NHP_old.US`: a foreign company uses the ticker afterwards; its prices dropped
- `RLOG.US`: a foreign company uses the ticker afterwards; its prices dropped
- `SKS.US`: a foreign company uses the ticker afterwards; its prices dropped
- `SPF.US`: a foreign company uses the ticker afterwards; its prices dropped
- `TRMR_old.US`: a foreign company uses the ticker afterwards; its prices dropped
- `VEI_old.US`: a foreign company had the ticker before the listing of April 2021; its prices dropped
- `BPY.US`: taken over in July 2021; stray bars after that dropped
- `CEO.US`: delisted in March 2021; stray bars after that dropped
- `CPN.US`: taken over in March 2018; stray bars after that dropped
- `CZZ.US`: stopped trading in March 2021; stray bars after that dropped
- `ECA.US`: became Ovintiv in January 2020; stray bars after that dropped, and those before 2016, which show about 1,000 shares a day at a wrong price
- `GOV.US`: merged at the end of 2018; stray bars after that dropped
- `LFT_old.US`: the collapse of 2011 is real; the bars of another company from 2020 on dropped
- `MDR.US`: delisted in January 2020; stray bars after that dropped
- `RNA.US`: taken over by Novartis in February 2026; the bars of the company that has the ticker now dropped
- `TRLA.US`: taken over by Zillow in February 2015; stray bars from September 2017 dropped
- `ALR.US`: three companies under one ticker; only the bars of 2016 and 2017 kept
- `HK.US`: prices of other shares before 2016 and after July 2019 dropped
- `KEG.US`: several price scales; only the bars between the bankruptcy of 2016 and October 2019 kept
- `LK.US`: bars of another company before the listing of May 2019 and after June 2020 dropped
- `PKD.US`: bankrupt in December 2018; the bars after that, on several scales, dropped
- `SIR.US`: bars of another company between December 2014 and December 2015, and after the end of 2018, dropped
- `BAS.US`: two price scales around the bankruptcy of December 2016; all bars put on the scale of the new shares, which keeps the real 85% loss
- `CAA.US`: bars of another company before August 2008 dropped; a split applied twice, or only on some days; put on one scale
- `PTX.US`: the reverse split of October 2016 was applied twice; the unadjusted close, which already contains it, used instead
- `ACH.US`: a split applied twice, or only on some days; put on one scale
- `CBI.US`: a split applied twice, or only on some days; put on one scale
- `CEMP.US`: a split applied twice, or only on some days; put on one scale
- `FVE.US`: a split applied twice, or only on some days; put on one scale
- `GNVC.US`: a split applied twice, or only on some days; put on one scale
- `IMBI.US`: a split applied twice, or only on some days; put on one scale
- `LSTA.US`: a split applied twice, or only on some days; put on one scale
- `MAG.US`: a split applied twice, or only on some days; put on one scale
- `MCEP.US`: a split applied twice, or only on some days; put on one scale
- `NEW.US`: a split applied twice, or only on some days; put on one scale; three stray bars of 2022 dropped
- `OCAT.US`: a split applied twice, or only on some days; put on one scale
- `ORIG.US`: a split applied twice, or only on some days; put on one scale
- `REXX.US`: a split applied twice, or only on some days; put on one scale
- `SNDE.US`: a split applied twice, or only on some days; put on one scale
- `ZEV.US`: a split applied twice, or only on some days; put on one scale
- `MIC_old.US`: the distribution of $37.39 per unit in October 2021 is missing from the adjusted prices; added
- `OREX.US`: one false bar on 2010-12-07 dropped
- `VSEE.US`: one false bar on 2026-02-11 dropped
- `CHRD.US`: bankrupt; the old shares end there and the new ones count as another stock
- `WFRD.US`: bankrupt; the old shares end there and the new ones count as another stock
- `WLL.US`: bankrupt; the old shares end there and the new ones count as another stock

```text
### bk50d_s12_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                278   +11.21   +20.33    62.6     0.896    2.76    -68.00
B listed                          169    +3.34    +9.09    52.1     0.336    1.56    -70.15
C with delisted                   372    -4.07    +5.34    47.8     0.175    1.29    -79.53
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe         49   -18.93    -2.31    32.7    -0.073    0.90    -75.00
C, delisted only                  203    -6.83    +2.22    44.3     0.067    1.11    -84.14

### bk50d_s12_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                978   +46.80   +58.90    81.2     4.319   13.70    -51.41
B listed                          733   +46.67   +57.11    80.4     3.548   11.19    -60.32
C with delisted                  1154   +38.06   +47.67    73.1     2.164    6.15    -74.88
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        177   +32.11   +41.64    69.5     1.615    4.53    -80.93
C, delisted only                  421   +19.76   +31.24    60.3     1.054    3.00    -86.39

### bk50d_s12_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                631   +21.75   +49.74    64.2     2.309    5.65    -65.78
B listed                          450    +4.23   +29.16    52.2     0.973    2.67    -79.59
C with delisted                   553    +0.77   +22.45    50.3     0.690    2.18    -88.29
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        115   -28.25   -12.98    28.7    -0.288    0.62    -89.74
C, delisted only                  103    -7.56    -6.87    41.7    -0.164    0.73    -99.22

### bk50d_s16_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                250   +13.51   +22.47    64.8     1.030    3.08    -66.35
B listed                          158    +0.04    +7.88    50.0     0.290    1.47    -68.36
C with delisted                   342    -3.84    +5.18    47.7     0.169    1.28    -79.66
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe         47   -19.14    -5.63    27.7    -0.172    0.77    -75.00
C, delisted only                  184    -5.87    +2.86    45.7     0.086    1.14    -85.87

### bk50d_s16_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                959   +47.64   +60.46    82.0     4.687   15.14    -49.07
B listed                          721   +48.41   +58.56    81.6     3.789   12.26    -58.67
C with delisted                  1126   +40.46   +49.53    74.6     2.318    6.72    -74.48
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        170   +33.12   +43.93    71.2     1.763    4.95    -79.69
C, delisted only                  405   +21.38   +33.45    62.2     1.151    3.26    -87.25

### bk50d_s16_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                599   +20.13   +48.95    63.6     2.296    5.59    -65.08
B listed                          430    +4.30   +29.34    52.6     0.993    2.71    -78.58
C with delisted                   528    +1.04   +23.14    50.8     0.733    2.26    -86.29
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        103   -27.43   -13.64    30.1    -0.305    0.59    -88.70
C, delisted only                   98    -7.09    -4.05    42.9    -0.103    0.83    -99.60

### bk50d_s20_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                197   +12.00   +21.29    64.5     0.923    2.80    -65.39
B listed                          135    +0.65    +8.33    50.4     0.291    1.47    -69.48
C with delisted                   276    -1.44    +8.06    49.3     0.271    1.45    -75.88
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe         32   -18.92    -1.03    21.9    -0.032    0.96    -81.02
C, delisted only                  141    -1.54    +7.80    48.2     0.254    1.42    -78.35

### bk50d_s20_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                891   +47.54   +59.36    82.3     4.615   14.87    -48.77
B listed                          689   +48.39   +58.32    82.0     3.831   12.38    -57.53
C with delisted                  1042   +42.49   +51.00    76.7     2.543    7.46    -69.80
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        162   +33.98   +44.00    72.2     1.825    5.11    -76.27
C, delisted only                  353   +27.98   +36.71    66.3     1.354    3.76    -82.71

### bk50d_s20_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                509   +24.75   +51.24    65.0     2.484    6.09    -64.56
B listed                          381    +5.41   +32.55    53.8     1.109    2.93    -79.53
C with delisted                   472    +3.43   +25.90    51.7     0.822    2.42    -86.60
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe         98   -26.72   -12.42    30.6    -0.281    0.62    -89.79
C, delisted only                   91    -7.38    -1.93    42.9    -0.049    0.92    -99.10

### Against SPY over the same days, with dividends: bk50d_s12_v2.0

Period                    Run                                N   Mean%    SPY%    Diff  Beat SPY%
─────────────────────────────────────────────────────────────────────────────────────────────────
2010-01-01 – 2015-12-31   A today's universe               278  +20.33  +11.63   +8.70       51.1
2010-01-01 – 2015-12-31   B listed                         169   +9.09  +10.86   -1.78       42.0
2010-01-01 – 2015-12-31   C with delisted                  372   +5.34  +10.96   -5.62       36.6
2016-01-01 – 2020-12-31   A today's universe               978  +58.90  +28.37  +30.53       66.1
2016-01-01 – 2020-12-31   B listed                         733  +57.11  +29.60  +27.51       64.5
2016-01-01 – 2020-12-31   C with delisted                 1154  +47.67  +27.44  +20.23       58.1
2021-01-01 – 2025-12-31   A today's universe               631  +49.74  +18.72  +31.02       50.9
2021-01-01 – 2025-12-31   B listed                         450  +29.16  +18.12  +11.04       39.8
2021-01-01 – 2025-12-31   C with delisted                  553  +22.45  +17.01   +5.44       37.8

### Fixed traded value limits: bk50d_s12_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 169    +3.34    +9.09    52.1     0.336    1.56    -70.15
C with delisted, >= $10M          372    -4.07    +5.34    47.8     0.175    1.29    -79.53
B listed, >= $15M                 138    +1.61    +9.58    51.4     0.356    1.60    -70.99
C with delisted, >= $15M          299    -3.70    +5.58    47.8     0.184    1.31    -80.31
B listed, >= $20M                 112    +3.14    +9.48    52.7     0.347    1.59    -72.86
C with delisted, >= $20M          248    -1.16    +6.33    49.6     0.207    1.35    -79.94

### Fixed traded value limits: bk50d_s12_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 803   +45.68   +56.04    79.3     3.502   10.78    -59.00
C with delisted, >= $10M         1286   +37.79   +48.17    72.6     2.223    6.24    -73.20
B listed, >= $15M                 666   +47.37   +58.34    80.8     3.754   12.02    -58.60
C with delisted, >= $15M         1034   +38.36   +47.97    73.4     2.205    6.29    -74.18
B listed, >= $20M                 545   +47.00   +57.12    82.4     4.100   14.10    -54.14
C with delisted, >= $20M          840   +37.23   +45.18    73.6     2.115    6.10    -72.41

### Fixed traded value limits: bk50d_s12_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 579    +3.76   +28.26    51.5     0.962    2.65    -78.83
C with delisted, >= $10M          720    +1.58   +22.54    50.6     0.707    2.22    -86.79
B listed, >= $15M                 450    +4.23   +29.16    52.2     0.973    2.67    -79.59
C with delisted, >= $15M          552    +0.58   +22.44    50.2     0.690    2.18    -88.29
B listed, >= $20M                 364    +4.74   +32.67    53.3     1.130    2.96    -77.84
C with delisted, >= $20M          445    +1.76   +25.25    50.8     0.782    2.35    -89.05

### Stress test: bk50d_s12_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                     372    -4.07    +5.34    47.8     0.175    1.29    -79.53
C, collapses worth 0              372    -4.07    +5.33    47.8     0.174    1.29    -79.68
C, all stopped losers worth 0     372    -4.07    +4.83    47.8     0.154    1.25    -83.12
C, without 5-fold changes         372    -4.07    +5.34    47.8     0.175    1.29    -79.53
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                12   +12.22   +25.82    75.0       n/a    3.78    -97.39

### Stress test: bk50d_s12_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                    1154   +38.06   +47.67    73.1     2.164    6.15    -74.88
C, collapses worth 0             1154   +38.06   +47.65    73.1     2.151    6.13    -75.43
C, all stopped losers worth 0    1154   +38.06   +46.82    73.1     1.931    5.63    -84.03
C, without 5-fold changes        1147   +38.86   +48.24    73.4     2.225    6.34    -73.93
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                53   +21.60   +36.74    71.7     1.500    4.78    -91.41

### Stress test: bk50d_s12_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                     553    +0.77   +22.45    50.3     0.690    2.18    -88.29
C, collapses worth 0              553    +0.77   +22.43    50.3     0.689    2.18    -88.64
C, all stopped losers worth 0     553    +0.77   +21.61    50.3     0.637    2.09    -92.66
C, without 5-fold changes         548    +1.28   +23.18    50.5     0.727    2.25    -85.99
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                25    +4.48    +8.23    64.0     0.208    1.47    -99.99

### Portfolio: bk50d_s12_v2.0, 3% per trade from $30,000

Period                    Run                               Final$   CAGR%  MaxDD%  Sortino  taken   skip
─────────────────────────────────────────────────────────────────────────────────────────────────────────
2010-01-01 – 2015-12-31   A today's universe                65,681  +13.98  -28.13    0.989    162    116
2010-01-01 – 2015-12-31   B listed                          40,874   +5.30  -28.66    0.508    123     46
2010-01-01 – 2015-12-31   C with delisted                   35,872   +3.03  -38.94    0.336    184    188
2016-01-01 – 2020-12-31   A today's universe               137,970  +35.75  -23.75    2.035    138    839
2016-01-01 – 2020-12-31   B listed                          57,667  +13.99  -43.61    0.931    137    595
2016-01-01 – 2020-12-31   C with delisted                   56,636  +13.58  -54.07    0.909    154    997
2021-01-01 – 2025-12-31   A today's universe               276,463  +56.25  -31.14    2.318    163    590
2021-01-01 – 2025-12-31   B listed                         105,897  +28.85  -34.77    1.359    162    398
2021-01-01 – 2025-12-31   C with delisted                  103,719  +28.31  -33.79    1.329    166    506

### Collapses: s12 trades of run C that stopped below half their entry price

WLT.US         2014-08-06     -97.4%  Walter Energy Inc
MDR.US         2019-07-25     -93.5%  McDermott International Inc
DO_old.US      2019-12-20     -85.7%  Diamond Offshore Drilling Inc
CRC_old.US     2020-01-06     -89.3%  California Resources Corporation
ENDP.US        2021-11-03     -97.3%  Endo International PLC
FSR.US         2023-05-25     -99.7%  Fisker Inc
SAVE.US        2023-12-26     -93.4%  Spirit Airlines Inc
NOVA.US        2024-08-26    -100.0%  Sunnova Energy International Inc.

### Price changed 5-fold in a day, during the hold or the year before: s12 trades of run C

NVAX.US        2016-04-07     -84.1%  Novavax Inc
EMWP.US        2016-04-21     -19.6%  Eros STX Global Corp
ADMP.US        2016-05-09     -57.7%  Adamis Pharma
NVAX.US        2016-06-24     -81.8%  Novavax Inc
EMWP.US        2016-08-08     -52.9%  Eros STX Global Corp
REN.US         2016-09-07      +5.8%  Resolute Energy Corporation
REN.US         2016-12-16     -27.4%  Resolute Energy Corporation
FTCHF.US       2023-06-29    -100.0%  Farfetch Limited
FLNA.US        2023-12-11     -88.4%  Filana Therapeutics, Inc.
NOVA.US        2024-08-26    -100.0%  Sunnova Energy International Inc.
QXO.US         2024-10-15     +19.0%  QXO, Inc.
QXO.US         2025-06-10     -18.5%  QXO, Inc.

```
