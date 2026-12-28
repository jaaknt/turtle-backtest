# Qullamaggie Baseline With Delisted Stocks

Run date: 2026-12-28 23:59:54 Tallinn time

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
| Universe | A: market_cap >= 1.5B, excl. Comm/RE (2,006 stocks, 61 of them delisted since); B and C: **traded value, no sector filter** |
| Traded value | 50-day median of adj_close x volume before the signal date at least **$10M from 2010, $12M from 2016, $15M from 2021**; also fixed at $10M, $15M, $20M |
| Stocks with bars | 5,401 listed, **3,230 delisted** |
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
- `DYN_old.US`: bankrupt; the old shares end there and the new ones count as another stock
- `WOLF.US`: bankrupt; the old shares end there and the new ones count as another stock
- `SI_old1.US`: Siemens until May 2014, Silvergate Capital afterwards; they count as two stocks

A check of all stocks on 2026-12-28 found false prices or volumes in 713 more. They are listed
in `turtlex/research/price_corrections.csv` and corrected too.

```text
### bk50d_s12_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                278   +11.21   +20.33    62.6     0.896    2.76    -68.00
B listed                          167    +3.34    +9.01    52.1     0.331    1.55    -70.15
C with delisted                   351    -3.70    +5.09    48.1     0.168    1.28    -79.02
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe         48   -18.92    -1.96    33.3    -0.061    0.91    -75.00
C, delisted only                  184    -6.31    +1.53    44.6     0.046    1.07    -84.30

### bk50d_s12_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                978   +46.80   +58.90    81.2     4.319   13.70    -51.41
B listed                          730   +46.81   +57.19    80.3     3.545   11.16    -60.32
C with delisted                  1124   +39.97   +49.44    74.2     2.348    6.76    -72.88
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        176   +32.49   +41.73    69.3     1.613    4.51    -80.93
C, delisted only                  394   +24.00   +35.09    62.9     1.255    3.50    -84.96

### bk50d_s12_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                631   +21.75   +49.74    64.2     2.309    5.65    -65.78
B listed                          448    +4.23   +29.50    52.2     0.992    2.71    -78.89
C with delisted                   549    +1.13   +23.01    50.5     0.716    2.23    -87.18
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        114   -29.45   -13.03    28.1    -0.288    0.62    -89.74
C, delisted only                  101    -7.38    -5.78    42.6    -0.141    0.77    -99.22

### bk50d_s16_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                250   +13.51   +22.47    64.8     1.030    3.08    -66.35
B listed                          156    +0.04    +7.78    50.0     0.285    1.47    -68.36
C with delisted                   323    -2.85    +4.89    48.0     0.161    1.26    -79.13
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe         46   -22.46    -5.34    28.3    -0.162    0.78    -75.00
C, delisted only                  167    -5.37    +2.20    46.1     0.066    1.11    -86.52

### bk50d_s16_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                959   +47.64   +60.46    82.0     4.687   15.14    -49.07
B listed                          719   +48.41   +58.60    81.5     3.786   12.23    -59.21
C with delisted                  1102   +41.35   +50.91    75.5     2.476    7.26    -72.70
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        170   +33.12   +43.93    71.2     1.763    4.95    -79.69
C, delisted only                  383   +25.21   +36.47    64.2     1.317    3.68    -85.30

### bk50d_s16_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                599   +20.13   +48.95    63.6     2.296    5.59    -65.08
B listed                          428    +4.30   +29.69    52.6     1.014    2.75    -77.72
C with delisted                   526    +1.04   +23.29    50.8     0.738    2.27    -86.29
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        102   -27.84   -13.70    29.4    -0.306    0.59    -88.70
C, delisted only                   98    -7.09    -4.64    42.9    -0.116    0.81    -99.60

### bk50d_s20_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                197   +12.00   +21.29    64.5     0.923    2.80    -65.39
B listed                          133    +0.65    +8.22    50.4     0.285    1.46    -69.48
C with delisted                   263    -1.32    +8.04    49.8     0.274    1.45    -74.20
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe         31   -18.91    -0.44    22.6    -0.013    0.98    -81.02
C, delisted only                  130    -1.38    +7.85    49.2     0.264    1.44    -77.60

### bk50d_s20_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                891   +47.54   +59.36    82.3     4.615   14.87    -48.77
B listed                          687   +48.39   +58.36    82.0     3.828   12.35    -57.53
C with delisted                  1020   +43.08   +52.27    77.5     2.702    8.02    -68.29
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        162   +33.98   +44.00    72.2     1.825    5.11    -76.27
C, delisted only                  333   +28.91   +39.70    68.5     1.537    4.25    -80.41

### bk50d_s20_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                509   +24.75   +51.24    65.0     2.484    6.09    -64.56
B listed                          379    +5.60   +33.10    54.1     1.143    3.00    -79.25
C with delisted                   470    +3.81   +26.19    51.9     0.833    2.45    -86.60
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe         97   -26.71   -11.95    30.9    -0.272    0.63    -89.79
C, delisted only                   91    -7.38    -2.56    42.9    -0.064    0.89    -99.10

### Against SPY over the same days, with dividends: bk50d_s12_v2.0

Period                    Run                                N   Mean%    SPY%    Diff  Beat SPY%
─────────────────────────────────────────────────────────────────────────────────────────────────
2010-01-01 – 2015-12-31   A today's universe               278  +20.33  +11.63   +8.70       51.1
2010-01-01 – 2015-12-31   B listed                         167   +9.01  +10.90   -1.89       41.9
2010-01-01 – 2015-12-31   C with delisted                  351   +5.09  +10.87   -5.78       36.8
2016-01-01 – 2020-12-31   A today's universe               978  +58.90  +28.37  +30.53       66.1
2016-01-01 – 2020-12-31   B listed                         730  +57.19  +29.64  +27.55       64.4
2016-01-01 – 2020-12-31   C with delisted                 1124  +49.44  +27.62  +21.82       59.1
2021-01-01 – 2025-12-31   A today's universe               631  +49.74  +18.72  +31.02       50.9
2021-01-01 – 2025-12-31   B listed                         448  +29.50  +18.11  +11.38       40.0
2021-01-01 – 2025-12-31   C with delisted                  549  +23.01  +17.08   +5.93       38.1

### Fixed traded value limits: bk50d_s12_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 167    +3.34    +9.01    52.1     0.331    1.55    -70.15
C with delisted, >= $10M          351    -3.70    +5.09    48.1     0.168    1.28    -79.02
B listed, >= $15M                 136    +1.61    +9.49    51.5     0.350    1.59    -70.99
C with delisted, >= $15M          276    -3.62    +5.57    47.8     0.186    1.31    -79.61
B listed, >= $20M                 110    +3.14    +9.37    52.7     0.340    1.58    -72.86
C with delisted, >= $20M          226    -1.16    +6.32    49.6     0.210    1.35    -79.09

### Fixed traded value limits: bk50d_s12_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 800   +45.98   +56.11    79.2     3.500   10.76    -59.00
C with delisted, >= $10M         1257   +39.59   +49.71    73.5     2.392    6.78    -71.57
B listed, >= $15M                 663   +47.73   +58.43    80.7     3.751   11.98    -58.60
C with delisted, >= $15M         1005   +40.35   +49.90    74.7     2.412    7.01    -72.18
B listed, >= $20M                 542   +47.37   +57.22    82.3     4.096   14.05    -54.14
C with delisted, >= $20M          810   +38.97   +47.52    75.3     2.380    7.02    -70.14

### Fixed traded value limits: bk50d_s12_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 577    +3.76   +28.52    51.5     0.977    2.67    -78.25
C with delisted, >= $10M          715    +1.76   +23.05    50.8     0.731    2.26    -86.24
B listed, >= $15M                 448    +4.23   +29.50    52.2     0.992    2.71    -78.89
C with delisted, >= $15M          548    +0.95   +23.00    50.4     0.716    2.23    -87.18
B listed, >= $20M                 363    +4.89   +33.03    53.4     1.157    3.01    -76.83
C with delisted, >= $20M          442    +2.31   +25.93    51.1     0.816    2.41    -87.85

### Stress test: bk50d_s12_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                     351    -3.70    +5.09    48.1     0.168    1.28    -79.02
C, collapses worth 0              351    -3.70    +5.08    48.1     0.167    1.27    -79.18
C, all stopped losers worth 0     351    -3.70    +4.55    48.1     0.145    1.24    -82.98
C, without 5-fold changes         351    -3.70    +5.09    48.1     0.168    1.28    -79.02
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                12   +12.22   +25.82    75.0       n/a    3.78    -97.39

### Stress test: bk50d_s12_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                    1124   +39.97   +49.44    74.2     2.348    6.76    -72.88
C, collapses worth 0             1124   +39.97   +49.41    74.2     2.333    6.74    -73.45
C, all stopped losers worth 0    1124   +39.97   +48.57    74.2     2.073    6.13    -82.62
C, without 5-fold changes        1122   +40.19   +49.68    74.3     2.391    6.88    -71.91
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                52   +19.26   +36.24    71.2     1.465    4.66    -91.41

### Stress test: bk50d_s12_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                     549    +1.13   +23.01    50.5     0.716    2.23    -87.18
C, collapses worth 0              549    +1.13   +22.99    50.5     0.714    2.23    -87.54
C, all stopped losers worth 0     549    +1.13   +22.16    50.5     0.661    2.13    -91.81
C, without 5-fold changes         544    +1.60   +23.75    50.7     0.755    2.30    -84.83
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                26    +4.05    +4.06    61.5     0.094    1.20   -100.00

### Portfolio: bk50d_s12_v2.0, 3% per trade from $30,000

Period                    Run                               Final$   CAGR%  MaxDD%  Sortino  taken   skip
─────────────────────────────────────────────────────────────────────────────────────────────────────────
2010-01-01 – 2015-12-31   A today's universe                65,681  +13.98  -28.13    0.989    162    116
2010-01-01 – 2015-12-31   B listed                          40,923   +5.32  -28.66    0.510    122     45
2010-01-01 – 2015-12-31   C with delisted                   35,707   +2.95  -35.42    0.331    184    167
2016-01-01 – 2020-12-31   A today's universe               137,970  +35.75  -23.75    2.035    138    839
2016-01-01 – 2020-12-31   B listed                          50,781  +11.12  -49.71    0.775    138    591
2016-01-01 – 2020-12-31   C with delisted                   58,606  +14.36  -54.21    0.944    154    967
2021-01-01 – 2025-12-31   A today's universe               276,463  +56.25  -31.14    2.318    163    590
2021-01-01 – 2025-12-31   B listed                         103,176  +28.18  -33.82    1.336    161    397
2021-01-01 – 2025-12-31   C with delisted                  100,137  +27.41  -32.93    1.297    166    502

### Collapses: s12 trades of run C that stopped below half their entry price

WLT.US         2014-08-06     -97.4%  Walter Energy Inc
MDR.US         2019-07-25     -93.5%  McDermott International Inc
DO_old.US      2019-12-20     -85.7%  Diamond Offshore Drilling Inc
CRC_old.US     2020-01-06     -89.3%  California Resources Corporation
ENDP.US        2021-11-03     -97.3%  Endo International PLC
FSR.US         2023-05-25     -99.7%  Fisker Inc
FTCHF.US       2023-06-29    -100.0%  Farfetch Limited
SAVE.US        2023-12-26     -93.4%  Spirit Airlines Inc
NOVA.US        2024-08-26    -100.0%  Sunnova Energy International Inc.

### Price changed 5-fold in a day, during the hold or the year before: s12 trades of run C

NVAX.US        2016-04-07     -84.1%  Novavax Inc
NVAX.US        2016-06-24     -81.8%  Novavax Inc
FTCHF.US       2023-06-29    -100.0%  Farfetch Limited
FLNA.US        2023-12-11     -88.4%  Filana Therapeutics, Inc.
NOVA.US        2024-08-26    -100.0%  Sunnova Energy International Inc.
QXO.US         2024-10-15     +19.0%  QXO, Inc.
QXO.US         2025-06-10     -18.5%  QXO, Inc.

```
