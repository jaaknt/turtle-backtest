# bk50d_s20_v3.0 and bk50d_s12_v2.0 With Delisted Stocks

Run date: 2027-01-01 16:46:48 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2010-01-01 – 2025-12-31, bars to 2026-12-31 |
| Hold | 366d (calendar); a stock that stops trading is sold at its last close |
| Cohorts | bk50d_s20_v3.0, bk50d_s12_v2.0 (366d) |
| Entry | next trading day's split/dividend-adjusted open |
| Fixed filters | RSI<70, ADR>=3.0%, ADR_change<90%, roc_12m<100%, vol_surge<2.0x (no tight_range) |
| Ranking gate | v2.0 only: QullamaggieRanking >= 44 |
| Company checks | v3.0 only: cash flow of 12 months > 0, shares up < 5% over a year, unknown fails |
| Market regime | SPY close > 200d SMA |
| Price range | > $5 and < $250 |
| Min avg vol (20d) | v2.0 only: >= 100K |
| Cooldown | 30 calendar days |
| Universe | A: market_cap >= 1.5B, excl. Comm/RE (2,012 stocks, 60 of them delisted since); B and C: **traded value, no sector filter** |
| Traded value | 50-day median of adj_close x volume before the signal date at least **$10M from 2010, $12M from 2016, $15M from 2021**; also fixed at $10M, $15M, $20M |
| Stocks with bars | 5,414 listed, **4,825 delisted** |
| Sortino | mean / RMS(min(r,0)) over all N x sqrt(365/hold), min 5 losers (turtlex/backtest/metrics.py) |

## Results

Two versions are compared: **`bk50d_s20_v3.0`**, the baseline, and **`bk50d_s12_v2.0`**, the baseline until 2026-12-29.

| | bk50d_s20_v3.0 | bk50d_s12_v2.0 |
|---|---|---|
| Above the 50-day average | at least 20% | at least 12% |
| Ranking | no limit | at least 44 |
| Cash flow of the last 12 months | above 0 | not checked |
| Share count over a year | up less than 5% | not checked |
| Shares traded a day | no limit | at least 100,000 |

A company with an unknown figure gives no v3.0 signal. That is more common among delisted stocks, and both checks were
chosen after seeing the results from 2016 on, so the lead of v3.0 is no proof.

Each version has three runs, which differ only in which stocks they may buy. The other rules are the same.

- **A, today's universe:** stocks whose market cap is at least $1.5B **today**, outside Communication
  Services and Real Estate. The first studies used it. It looks ahead: a 2012 signal counts
  only if the company is large now, so most companies that shrank or failed since are missing. Delisted
  stocks are in it only if the database still has a market cap for them.
- **B, listed:** stocks that are **still listed today** and reached a minimum traded value a day **at the
  time of the signal**: $10M from 2010, $12M from 2016, $15M from 2021, following inflation. They can be in
  any sector and have any market cap today. The size no longer looks ahead, but companies that were
  delisted since are still missing.
- **C, with delisted:** the stocks of B **plus those delisted since**, by the same traded value limits. Neither
  the size nor the survival of a company is known in advance, so this is the most realistic run. Run C of v3.0 is the baseline itself.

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
### Against SPY over the same days, with dividends

Period                    Version         Run                      N   Mean%    SPY%    Diff  Beat SPY%
───────────────────────────────────────────────────────────────────────────────────────────────────────
2010-01-01 – 2015-12-31   bk50d_s20_v3.0  A today's universe      67  +17.95  +12.01   +5.94       49.3
2010-01-01 – 2015-12-31   bk50d_s20_v3.0  B listed                51   +7.88  +10.78   -2.91       41.2
2010-01-01 – 2015-12-31   bk50d_s20_v3.0  C with delisted         87   +9.92  +10.43   -0.51       41.4
2010-01-01 – 2015-12-31   bk50d_s12_v2.0  A today's universe     286  +19.91  +11.39   +8.51       50.3
2010-01-01 – 2015-12-31   bk50d_s12_v2.0  B listed               167   +9.01  +10.90   -1.89       41.9
2010-01-01 – 2015-12-31   bk50d_s12_v2.0  C with delisted        351   +5.09  +10.87   -5.78       36.8
2016-01-01 – 2020-12-31   bk50d_s20_v3.0  A today's universe     626  +62.46  +30.93  +31.53       67.7
2016-01-01 – 2020-12-31   bk50d_s20_v3.0  B listed               531  +60.11  +31.18  +28.93       64.4
2016-01-01 – 2020-12-31   bk50d_s20_v3.0  C with delisted        696  +57.36  +30.30  +27.06       63.6
2016-01-01 – 2020-12-31   bk50d_s12_v2.0  A today's universe     978  +58.67  +28.33  +30.33       66.0
2016-01-01 – 2020-12-31   bk50d_s12_v2.0  B listed               730  +57.19  +29.64  +27.55       64.4
2016-01-01 – 2020-12-31   bk50d_s12_v2.0  C with delisted       1124  +49.44  +27.62  +21.82       59.1
2021-01-01 – 2025-12-31   bk50d_s20_v3.0  A today's universe     328  +56.45  +19.73  +36.72       53.4
2021-01-01 – 2025-12-31   bk50d_s20_v3.0  B listed               296  +41.59  +19.54  +22.04       45.3
2021-01-01 – 2025-12-31   bk50d_s20_v3.0  C with delisted        335  +39.79  +19.25  +20.54       46.3
2021-01-01 – 2025-12-31   bk50d_s12_v2.0  A today's universe     755  +56.12  +18.25  +37.87       53.4
2021-01-01 – 2025-12-31   bk50d_s12_v2.0  B listed               558  +27.84  +17.71  +10.13       40.0
2021-01-01 – 2025-12-31   bk50d_s12_v2.0  C with delisted        668  +23.13  +16.89   +6.24       39.1

### Portfolio: 3% per trade from $30,000

Left: one run from the first day of the period that buys the best-ranked signals of a day first.
Right: median of 60 runs, 5 in random buying order from each of the first 12 months.

Period                    Version         Run                     Final$   CAGR%  MaxDD%  Sortino  taken   skip │   CAGR%         5 to 95%  MaxDD%
──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
2010-01-01 – 2015-12-31   bk50d_s20_v3.0  A today's universe      40,112   +4.97  -13.66    0.846     67      0 │   +5.37     +5.0 to +6.0  -13.66
2010-01-01 – 2015-12-31   bk50d_s20_v3.0  B listed                33,506   +1.86  -14.06    0.403     51      0 │   +2.00     +1.9 to +2.3  -14.06
2010-01-01 – 2015-12-31   bk50d_s20_v3.0  C with delisted         35,356   +2.78  -17.96    0.437     83      4 │   +2.99     +2.8 to +3.4  -17.96
2010-01-01 – 2015-12-31   bk50d_s12_v2.0  A today's universe      65,241  +13.85  -27.83    0.953    162    124 │  +15.95   +13.7 to +20.0  -28.43
2010-01-01 – 2015-12-31   bk50d_s12_v2.0  B listed                40,923   +5.32  -28.66    0.510    122     45 │   +4.57     +4.0 to +5.7  -28.66
2010-01-01 – 2015-12-31   bk50d_s12_v2.0  C with delisted         35,707   +2.95  -35.42    0.331    184    167 │   +2.85     +0.6 to +5.3  -38.54
2010-01-01 – 2015-12-31   SPY                                     61,485  +12.57  -18.61    1.170               │  +13.45   +12.2 to +15.3  -18.61
2016-01-01 – 2020-12-31   bk50d_s20_v3.0  A today's universe      65,737  +17.02  -35.26    1.148    121    505 │  +14.26   +11.1 to +16.1  -35.03
2016-01-01 – 2020-12-31   bk50d_s20_v3.0  B listed                58,998  +14.51  -37.38    1.019    114    417 │  +11.30    +8.0 to +14.0  -37.32
2016-01-01 – 2020-12-31   bk50d_s20_v3.0  C with delisted         63,340  +16.15  -46.57    1.040    139    556 │  +14.51    +9.3 to +16.2  -46.57
2016-01-01 – 2020-12-31   bk50d_s12_v2.0  A today's universe     130,878  +34.32  -23.16    1.986    140    837 │  +30.15   +22.8 to +36.0  -24.04
2016-01-01 – 2020-12-31   bk50d_s12_v2.0  B listed                50,781  +11.12  -49.71    0.775    138    591 │   +7.24    +2.7 to +10.7  -49.71
2016-01-01 – 2020-12-31   bk50d_s12_v2.0  C with delisted         58,606  +14.36  -54.21    0.944    154    967 │   +1.52    -3.0 to +13.6  -55.70
2016-01-01 – 2020-12-31   SPY                                     61,617  +15.45  -33.72    1.178               │  +15.78   +15.4 to +16.8  -33.72
2021-01-01 – 2025-12-31   bk50d_s20_v3.0  A today's universe     113,727  +30.71  -23.59    1.832    139    189 │  +24.02   +21.8 to +30.6  -23.59
2021-01-01 – 2025-12-31   bk50d_s20_v3.0  B listed                70,178  +18.62  -23.17    1.243    139    157 │  +10.74    +8.1 to +18.5  -24.07
2021-01-01 – 2025-12-31   bk50d_s20_v3.0  C with delisted         68,346  +17.99  -25.21    1.178    149    186 │   +9.46    +5.8 to +16.6  -25.21
2021-01-01 – 2025-12-31   bk50d_s12_v2.0  A today's universe     253,794  +53.59  -28.52    2.289    163    592 │  +37.23   +33.1 to +55.7  -26.80
2021-01-01 – 2025-12-31   bk50d_s12_v2.0  B listed               103,176  +28.18  -33.82    1.336    161    397 │  +16.28   +10.3 to +24.3  -33.94
2021-01-01 – 2025-12-31   bk50d_s12_v2.0  C with delisted        100,137  +27.41  -32.93    1.297    166    502 │   +9.49    +5.0 to +28.7  -33.56
2021-01-01 – 2025-12-31   SPY                                     58,394  +14.72  -24.50    1.291               │  +12.74   +11.6 to +14.6  -24.50

### bk50d_s20_v3.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                 67   +13.43   +17.95    62.7     0.764    2.47    -62.84
B listed                           51    +3.34    +7.88    54.9     0.319    1.57    -63.98
C with delisted                    87    +4.24    +9.92    54.0     0.380    1.72    -77.00
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe         11   -13.73    -5.10    27.3    -0.220    0.69    -42.74
C, delisted only                   36    +5.90   +12.82    52.8     0.457    1.92    -93.75

### bk50d_s12_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                286   +10.49   +19.91    61.5     0.870    2.67    -67.35
B listed                          167    +3.34    +9.01    52.1     0.331    1.55    -70.15
C with delisted                   351    -3.70    +5.09    48.1     0.168    1.28    -79.02
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe         43   -13.73    +1.66    37.2     0.053    1.08    -75.00
C, delisted only                  184    -6.31    +1.53    44.6     0.046    1.07    -84.30

### bk50d_s20_v3.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                626   +50.36   +62.46    88.8     7.194   28.67    -35.21
B listed                          531   +47.73   +60.11    87.0     5.186   19.60    -46.86
C with delisted                   696   +46.09   +57.36    85.3     4.434   15.97    -50.85
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        100   +34.98   +45.72    81.0     2.320    7.20    -66.60
C, delisted only                  165   +42.98   +48.51    80.0     2.933    9.41    -62.60

### bk50d_s12_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                978   +46.81   +58.67    81.2     4.213   13.34    -52.48
B listed                          730   +46.81   +57.19    80.3     3.545   11.16    -60.32
C with delisted                  1124   +39.97   +49.44    74.2     2.348    6.76    -72.88
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        175   +33.00   +44.01    70.3     1.755    4.91    -80.81
C, delisted only                  394   +24.00   +35.09    62.9     1.255    3.50    -84.96

### bk50d_s20_v3.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                328   +25.52   +56.45    68.0     3.587    8.81    -50.94
B listed                          296   +14.19   +41.59    59.8     1.784    4.47    -71.62
C with delisted                   335   +16.27   +39.79    60.3     1.769    4.47    -69.93
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe         63   -16.23    -9.24    39.7    -0.243    0.64    -84.01
C, delisted only                   39   +24.64   +26.18    64.1     1.762    4.48    -39.81

### bk50d_s12_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                755   +25.01   +56.12    65.0     2.759    6.63    -62.88
B listed                          558    +3.15   +27.84    51.6     0.954    2.64    -77.99
C with delisted                   668    +1.87   +23.13    50.7     0.744    2.29    -85.06
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        152   -27.95   -10.95    28.9    -0.249    0.66    -87.74
C, delisted only                  110    -4.24    -0.76    46.4    -0.019    0.97    -99.22

### Fixed traded value limits: bk50d_s20_v3.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                  51    +3.34    +7.88    54.9     0.319    1.57    -63.98
C with delisted, >= $10M           87    +4.24    +9.92    54.0     0.380    1.72    -77.00
B listed, >= $15M                  42    +3.14   +10.88    54.8     0.462    1.82    -61.12
C with delisted, >= $15M           73    +3.34   +10.89    53.4     0.432    1.81    -77.06
B listed, >= $20M                  36    +8.25   +17.15    61.1     0.854    2.65    -60.57
C with delisted, >= $20M           62    +6.03   +15.57    58.1     0.650    2.32    -76.70

### Fixed traded value limits: bk50d_s12_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 167    +3.34    +9.01    52.1     0.331    1.55    -70.15
C with delisted, >= $10M          351    -3.70    +5.09    48.1     0.168    1.28    -79.02
B listed, >= $15M                 136    +1.61    +9.49    51.5     0.350    1.59    -70.99
C with delisted, >= $15M          276    -3.62    +5.57    47.8     0.186    1.31    -79.61
B listed, >= $20M                 110    +3.14    +9.37    52.7     0.340    1.58    -72.86
C with delisted, >= $20M          226    -1.16    +6.32    49.6     0.210    1.35    -79.09

### Fixed traded value limits: bk50d_s20_v3.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 563   +47.59   +59.72    86.7     5.149   19.14    -46.28
C with delisted, >= $10M          753   +45.67   +57.83    85.3     4.451   15.77    -50.68
B listed, >= $15M                 477   +48.84   +61.73    87.0     5.522   21.05    -45.47
C with delisted, >= $15M          617   +47.35   +58.49    85.9     4.656   17.27    -49.79
B listed, >= $20M                 407   +48.73   +60.59    87.2     6.114   23.65    -40.87
C with delisted, >= $20M          523   +45.67   +56.95    85.9     4.980   18.37    -45.37

### Fixed traded value limits: bk50d_s12_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 799   +45.68   +56.11    79.2     3.498   10.75    -59.41
C with delisted, >= $10M         1256   +39.37   +49.70    73.5     2.391    6.77    -71.57
B listed, >= $15M                 663   +47.73   +58.43    80.7     3.751   11.98    -58.60
C with delisted, >= $15M         1005   +40.35   +49.90    74.7     2.412    7.01    -72.18
B listed, >= $20M                 542   +47.37   +57.22    82.3     4.096   14.05    -54.14
C with delisted, >= $20M          810   +38.97   +47.52    75.3     2.380    7.02    -70.14

### Fixed traded value limits: bk50d_s20_v3.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 350   +12.19   +37.50    59.1     1.589    4.05    -71.28
C with delisted, >= $10M          398   +14.19   +36.49    60.1     1.585    4.08    -70.30
B listed, >= $15M                 296   +14.19   +41.59    59.8     1.784    4.47    -71.62
C with delisted, >= $15M          335   +16.27   +39.79    60.3     1.769    4.47    -69.93
B listed, >= $20M                 258   +15.74   +45.61    60.9     2.097    5.15    -66.83
C with delisted, >= $20M          291   +16.83   +43.71    61.5     2.068    5.11    -64.93

### Fixed traded value limits: bk50d_s12_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 720    +2.93   +28.46    51.2     0.974    2.67    -78.27
C with delisted, >= $10M          870    +2.86   +24.61    51.3     0.794    2.38    -85.04
B listed, >= $15M                 558    +3.15   +27.84    51.6     0.954    2.64    -77.99
C with delisted, >= $15M          667    +1.76   +23.12    50.7     0.743    2.29    -85.06
B listed, >= $20M                 454    +3.92   +29.93    52.2     1.060    2.84    -76.28
C with delisted, >= $20M          540    +2.08   +24.97    50.9     0.811    2.41    -85.55

### Stress test: bk50d_s20_v3.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                      87    +4.24    +9.92    54.0     0.380    1.72    -77.00
C, collapses worth 0               87    +4.24    +9.92    54.0     0.380    1.72    -77.00
C, all stopped losers worth 0      87    +4.24    +9.92    54.0     0.380    1.72    -77.00
C, without 5-fold changes          87    +4.24    +9.92    54.0     0.380    1.72    -77.00
───────────────────────────────────────────────────────────────────────────────────────────

### Stress test: bk50d_s12_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                     351    -3.70    +5.09    48.1     0.168    1.28    -79.02
C, collapses worth 0              351    -3.70    +5.08    48.1     0.167    1.27    -79.18
C, all stopped losers worth 0     351    -3.70    +4.55    48.1     0.145    1.24    -82.98
C, without 5-fold changes         351    -3.70    +5.09    48.1     0.168    1.28    -79.02
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                12   +12.22   +25.82    75.0       n/a    3.78    -97.39

### Stress test: bk50d_s20_v3.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                     696   +46.09   +57.36    85.3     4.434   15.97    -50.85
C, collapses worth 0              696   +46.09   +57.36    85.3     4.434   15.97    -50.85
C, all stopped losers worth 0     696   +46.09   +56.81    85.3     3.710   13.95    -60.69
C, without 5-fold changes         696   +46.09   +57.36    85.3     4.434   15.97    -50.85
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                30   +30.30   +42.74    83.3     3.985   12.32    -35.25

### Stress test: bk50d_s12_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                    1124   +39.97   +49.44    74.2     2.348    6.76    -72.88
C, collapses worth 0             1124   +39.97   +49.41    74.2     2.333    6.74    -73.45
C, all stopped losers worth 0    1124   +39.97   +48.57    74.2     2.073    6.13    -82.62
C, without 5-fold changes        1122   +40.19   +49.68    74.3     2.391    6.88    -71.91
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                52   +19.26   +36.24    71.2     1.465    4.66    -91.41

### Stress test: bk50d_s20_v3.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                     335   +16.27   +39.79    60.3     1.769    4.47    -69.93
C, collapses worth 0              335   +16.27   +39.79    60.3     1.769    4.47    -69.93
C, all stopped losers worth 0     335   +16.27   +39.01    60.3     1.601    4.19    -77.70
C, without 5-fold changes         335   +16.27   +39.79    60.3     1.769    4.47    -69.93
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                13   +28.32   +30.98    76.9       n/a   11.68    -24.86

### Stress test: bk50d_s12_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                     668    +1.87   +23.13    50.7     0.744    2.29    -85.06
C, collapses worth 0              668    +1.87   +23.11    50.7     0.742    2.29    -85.35
C, all stopped losers worth 0     668    +1.87   +22.30    50.7     0.685    2.19    -89.87
C, without 5-fold changes         663    +2.19   +23.74    51.0     0.777    2.35    -83.05
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                35    +9.27   +14.87    68.6     0.397    1.96   -100.00

### Collapses: bk50d_s20_v3.0 trades of run C that stopped below half their entry price

none

### Price changed 5-fold in a day, during the hold or the year before: bk50d_s20_v3.0 trades of run C

none

### Collapses: bk50d_s12_v2.0 trades of run C that stopped below half their entry price

WLT.US         2014-08-06     -97.4%  Walter Energy Inc
MDR.US         2019-07-25     -93.5%  McDermott International Inc
DO_old.US      2019-12-20     -85.7%  Diamond Offshore Drilling Inc
CRC_old.US     2020-01-06     -89.3%  California Resources Corporation
ENDP.US        2021-11-03     -97.3%  Endo International PLC
FSR.US         2023-05-25     -99.7%  Fisker Inc
FTCHF.US       2023-06-29    -100.0%  Farfetch Limited
SAVE.US        2023-12-26     -93.4%  Spirit Airlines Inc
NOVA.US        2024-08-26    -100.0%  Sunnova Energy International Inc.

### Price changed 5-fold in a day, during the hold or the year before: bk50d_s12_v2.0 trades of run C

NVAX.US        2016-04-07     -84.1%  Novavax Inc
NVAX.US        2016-06-24     -81.8%  Novavax Inc
FTCHF.US       2023-06-29    -100.0%  Farfetch Limited
FLNA.US        2023-12-11     -88.4%  Filana Therapeutics, Inc.
NOVA.US        2024-08-26    -100.0%  Sunnova Energy International Inc.
QXO.US         2024-10-15     +19.0%  QXO, Inc.
QXO.US         2025-06-10     -18.5%  QXO, Inc.

```
