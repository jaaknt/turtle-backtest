# bk50d_s20_v3.1 and bk50d_s12_v2.0 With Delisted Stocks

Run date: 2027-01-01 19:02:26 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2010-01-01 – 2025-12-31, bars to 2026-12-31 |
| Hold | 366d (calendar); a stock that stops trading is sold at its last close |
| Cohorts | bk50d_s20_v3.1, bk50d_s12_v2.0 (366d) |
| Entry | next trading day's split/dividend-adjusted open |
| Fixed filters | RSI<70, ADR>=3.0%, ADR_change<90%, roc_12m<100%, vol_surge<2.0x (no tight_range) |
| Ranking gate | v2.0 only: QullamaggieRanking >= 44 |
| Company checks | v3.1 only: cash flow of 12 months > 0, shares up < 5% over a year, unknown fails |
| Market regime | SPY close > 200d SMA |
| Price range | > $5 and < $250 |
| Min avg vol (20d) | v3.1: >= 1000K as traded at the time; v2.0: >= 100K |
| Cooldown | 30 calendar days |
| Universe | A (v2.0 only): market_cap >= 1.5B, excl. Comm/RE (2,012 stocks, 60 of them delisted since); B and C: **traded value, no sector filter** |
| Traded value | 50-day median of adj_close x volume before the signal date at least **$10M from 2010, $12M from 2016, $15M from 2021**; also fixed at $10M, $15M, $20M |
| Stocks with bars | 5,414 listed, **4,825 delisted** |
| Sortino | mean / RMS(min(r,0)) over all N x sqrt(365/hold), min 5 losers (turtlex/backtest/metrics.py) |

## Results

Two versions are compared: **`bk50d_s20_v3.1`**, the baseline, and **`bk50d_s12_v2.0`**, the baseline until 2026-12-29.

| | bk50d_s20_v3.1 | bk50d_s12_v2.0 |
|---|---|---|
| Above the 50-day average | at least 20% | at least 12% |
| Ranking | no limit | at least 44 |
| Cash flow of the last 12 months | above 0 | not checked |
| Share count over a year | up less than 5% | not checked |
| Market cap and sector | no limit | run A: at least $1.5B today, without Communication Services and Real Estate; runs B and C: no limit |
| Shares traded a day | at least 1,000,000, as traded at the time | at least 100,000, adjusted for later splits |

A company with an unknown figure gives no v3.1 signal. That is more common among delisted stocks, and both checks
and the share limit were chosen after seeing the results from 2016 on, so the lead of v3.1 is no proof.

The runs of a version differ only in which stocks they may buy; its other rules are the same. v3.1 has no run A, because
it has no market cap or sector filter.

- **A, today's universe (v2.0 only):** stocks whose market cap is at least $1.5B **today**, outside Communication
  Services and Real Estate. The first studies used it. It looks ahead: a 2012 signal counts
  only if the company is large now, so most companies that shrank or failed since are missing. Delisted
  stocks are in it only if the database still has a market cap for them.
- **B, listed:** stocks that are **still listed today** and reached a minimum traded value a day **at the
  time of the signal**: $10M from 2010, $12M from 2016, $15M from 2021, following inflation. They can be in
  any sector and have any market cap today. The size no longer looks ahead, but companies that were
  delisted since are still missing.
- **C, with delisted:** the stocks of B **plus those delisted since**, by the same traded value limits. Neither
  the size nor the survival of a company is known in advance, so this is the most realistic run.
  Run C of v3.1 is the baseline itself.

B minus A shows the effect of choosing by size at the time instead of today (and of including all
sectors), C minus B the effect of the missing delisted stocks.

The rows below the line of a table are parts of a run, not further runs:

- **B, not in today's universe (v2.0 only):** the trades of B in stocks that A leaves out.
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
2010-01-01 – 2015-12-31   bk50d_s20_v3.1  B listed                40   +8.17  +12.35   -4.18       37.5
2010-01-01 – 2015-12-31   bk50d_s20_v3.1  C with delisted         67  +13.44  +11.29   +2.16       40.3
2010-01-01 – 2015-12-31   bk50d_s12_v2.0  A today's universe     286  +19.91  +11.39   +8.51       50.3
2010-01-01 – 2015-12-31   bk50d_s12_v2.0  B listed               167   +9.01  +10.90   -1.89       41.9
2010-01-01 – 2015-12-31   bk50d_s12_v2.0  C with delisted        351   +5.09  +10.87   -5.78       36.8
2016-01-01 – 2020-12-31   bk50d_s20_v3.1  B listed               346  +65.19  +30.98  +34.22       65.0
2016-01-01 – 2020-12-31   bk50d_s20_v3.1  C with delisted        468  +61.49  +30.13  +31.36       64.7
2016-01-01 – 2020-12-31   bk50d_s12_v2.0  A today's universe     978  +58.67  +28.33  +30.33       66.0
2016-01-01 – 2020-12-31   bk50d_s12_v2.0  B listed               730  +57.19  +29.64  +27.55       64.4
2016-01-01 – 2020-12-31   bk50d_s12_v2.0  C with delisted       1124  +49.44  +27.62  +21.82       59.1
2021-01-01 – 2025-12-31   bk50d_s20_v3.1  B listed               222  +48.57  +19.42  +29.15       47.3
2021-01-01 – 2025-12-31   bk50d_s20_v3.1  C with delisted        253  +45.81  +19.19  +26.63       48.2
2021-01-01 – 2025-12-31   bk50d_s12_v2.0  A today's universe     755  +56.12  +18.25  +37.87       53.4
2021-01-01 – 2025-12-31   bk50d_s12_v2.0  B listed               558  +27.84  +17.71  +10.13       40.0
2021-01-01 – 2025-12-31   bk50d_s12_v2.0  C with delisted        668  +23.13  +16.89   +6.24       39.1

### Portfolio: 3% per trade from $30,000

Left: one run from the first day of the period that buys the best-ranked signals of a day first.
Right: median of 60 runs, 5 in random buying order from each of the first 12 months.

Period                    Version         Run                     Final$   CAGR%  MaxDD%  Sortino  taken   skip │   CAGR%         5 to 95%  MaxDD%
──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
2010-01-01 – 2015-12-31   bk50d_s20_v3.1  B listed                32,646   +1.42  -12.31    0.377     40      0 │   +1.52     +1.4 to +1.8  -12.31
2010-01-01 – 2015-12-31   bk50d_s20_v3.1  C with delisted         35,444   +2.82  -14.05    0.515     67      0 │   +3.04     +2.8 to +3.5  -14.05
2010-01-01 – 2015-12-31   bk50d_s12_v2.0  A today's universe      65,241  +13.85  -27.83    0.953    162    124 │  +15.95   +13.7 to +20.0  -28.43
2010-01-01 – 2015-12-31   bk50d_s12_v2.0  B listed                40,923   +5.32  -28.66    0.510    122     45 │   +4.57     +4.0 to +5.7  -28.66
2010-01-01 – 2015-12-31   bk50d_s12_v2.0  C with delisted         35,707   +2.95  -35.42    0.331    184    167 │   +2.85     +0.6 to +5.3  -38.54
2010-01-01 – 2015-12-31   SPY                                     61,485  +12.57  -18.61    1.170               │  +13.45   +12.2 to +15.3  -18.61
2016-01-01 – 2020-12-31   bk50d_s20_v3.1  B listed                50,687  +11.08  -32.91    0.855     96    250 │   +9.66    +6.7 to +12.0  -30.00
2016-01-01 – 2020-12-31   bk50d_s20_v3.1  C with delisted         53,211  +12.16  -47.72    0.861    118    349 │   +8.52    +5.1 to +11.5  -47.65
2016-01-01 – 2020-12-31   bk50d_s12_v2.0  A today's universe     130,878  +34.32  -23.16    1.986    140    837 │  +30.15   +22.8 to +36.0  -24.04
2016-01-01 – 2020-12-31   bk50d_s12_v2.0  B listed                50,781  +11.12  -49.71    0.775    138    591 │   +7.24    +2.7 to +10.7  -49.71
2016-01-01 – 2020-12-31   bk50d_s12_v2.0  C with delisted         58,606  +14.36  -54.21    0.944    154    967 │   +1.52    -3.0 to +13.6  -55.70
2016-01-01 – 2020-12-31   SPY                                     61,617  +15.45  -33.72    1.178               │  +15.78   +15.4 to +16.8  -33.72
2021-01-01 – 2025-12-31   bk50d_s20_v3.1  B listed                91,707  +25.18  -31.80    1.555    137     85 │  +16.60   +14.8 to +24.6  -31.79
2021-01-01 – 2025-12-31   bk50d_s20_v3.1  C with delisted         84,808  +23.22  -31.01    1.440    145    108 │  +13.83   +11.6 to +22.0  -31.01
2021-01-01 – 2025-12-31   bk50d_s12_v2.0  A today's universe     253,794  +53.59  -28.52    2.289    163    592 │  +37.23   +33.1 to +55.7  -26.80
2021-01-01 – 2025-12-31   bk50d_s12_v2.0  B listed               103,176  +28.18  -33.82    1.336    161    397 │  +16.28   +10.3 to +24.3  -33.94
2021-01-01 – 2025-12-31   bk50d_s12_v2.0  C with delisted        100,137  +27.41  -32.93    1.297    166    502 │   +9.49    +5.0 to +28.7  -33.56
2021-01-01 – 2025-12-31   SPY                                     58,394  +14.72  -24.50    1.291               │  +12.74   +11.6 to +14.6  -24.50

### bk50d_s20_v3.1, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed                           40    +1.79    +8.17    52.5     0.302    1.52    -63.98
C with delisted                    67    +3.34   +13.44    53.7     0.529    1.99    -73.90
───────────────────────────────────────────────────────────────────────────────────────────
C, delisted only                   27    +5.93   +21.25    55.6     0.933    3.07    -93.75

### bk50d_s12_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                286   +10.49   +19.91    61.5     0.870    2.67    -67.35
B listed                          167    +3.34    +9.01    52.1     0.331    1.55    -70.15
C with delisted                   351    -3.70    +5.09    48.1     0.168    1.28    -79.02
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe         43   -13.73    +1.66    37.2     0.053    1.08    -75.00
C, delisted only                  184    -6.31    +1.53    44.6     0.046    1.07    -84.30

### bk50d_s20_v3.1, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed                          346   +51.98   +65.19    86.4     5.377   20.55    -48.93
C with delisted                   468   +50.54   +61.49    85.3     4.504   16.52    -54.18
───────────────────────────────────────────────────────────────────────────────────────────
C, delisted only                  122   +46.62   +50.98    82.0     2.953    9.89    -67.66

### bk50d_s12_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                978   +46.81   +58.67    81.2     4.213   13.34    -52.48
B listed                          730   +46.81   +57.19    80.3     3.545   11.16    -60.32
C with delisted                  1124   +39.97   +49.44    74.2     2.348    6.76    -72.88
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        175   +33.00   +44.01    70.3     1.755    4.91    -80.81
C, delisted only                  394   +24.00   +35.09    62.9     1.255    3.50    -84.96

### bk50d_s20_v3.1, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed                          222   +18.05   +48.57    63.5     2.234    5.58    -68.49
C with delisted                   253   +19.23   +45.81    63.6     2.174    5.45    -67.45
───────────────────────────────────────────────────────────────────────────────────────────
C, delisted only                   31   +24.64   +26.08    64.5     1.683    4.21    -39.81

### bk50d_s12_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                755   +25.01   +56.12    65.0     2.759    6.63    -62.88
B listed                          558    +3.15   +27.84    51.6     0.954    2.64    -77.99
C with delisted                   668    +1.87   +23.13    50.7     0.744    2.29    -85.06
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        152   -27.95   -10.95    28.9    -0.249    0.66    -87.74
C, delisted only                  110    -4.24    -0.76    46.4    -0.019    0.97    -99.22

### Fixed traded value limits: bk50d_s20_v3.1, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                  40    +1.79    +8.17    52.5     0.302    1.52    -63.98
C with delisted, >= $10M           67    +3.34   +13.44    53.7     0.529    1.99    -73.90
B listed, >= $15M                  38    +3.14   +11.80    55.3     0.492    1.88    -61.66
C with delisted, >= $15M           61    +3.34   +13.54    54.1     0.559    2.06    -71.99
B listed, >= $20M                  34    +4.73   +16.52    58.8     0.800    2.50    -60.57
C with delisted, >= $20M           56    +5.90   +17.49    57.1     0.800    2.63    -77.16

### Fixed traded value limits: bk50d_s12_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 167    +3.34    +9.01    52.1     0.331    1.55    -70.15
C with delisted, >= $10M          351    -3.70    +5.09    48.1     0.168    1.28    -79.02
B listed, >= $15M                 136    +1.61    +9.49    51.5     0.350    1.59    -70.99
C with delisted, >= $15M          276    -3.62    +5.57    47.8     0.186    1.31    -79.61
B listed, >= $20M                 110    +3.14    +9.37    52.7     0.340    1.58    -72.86
C with delisted, >= $20M          226    -1.16    +6.32    49.6     0.210    1.35    -79.09

### Fixed traded value limits: bk50d_s20_v3.1, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 352   +51.87   +64.55    85.8     5.303   19.85    -48.93
C with delisted, >= $10M          484   +50.08   +61.81    84.7     4.521   16.28    -53.71
B listed, >= $15M                 324   +52.19   +66.42    87.3     6.017   24.25    -44.48
C with delisted, >= $15M          436   +50.54   +61.90    86.0     4.704   17.87    -52.74
B listed, >= $20M                 296   +51.76   +63.98    87.2     6.569   25.93    -40.75
C with delisted, >= $20M          395   +47.35   +59.28    85.6     5.000   18.46    -47.56

### Fixed traded value limits: bk50d_s12_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 799   +45.68   +56.11    79.2     3.498   10.75    -59.41
C with delisted, >= $10M         1256   +39.37   +49.70    73.5     2.391    6.77    -71.57
B listed, >= $15M                 663   +47.73   +58.43    80.7     3.751   11.98    -58.60
C with delisted, >= $15M         1005   +40.35   +49.90    74.7     2.412    7.01    -72.18
B listed, >= $20M                 542   +47.37   +57.22    82.3     4.096   14.05    -54.14
C with delisted, >= $20M          810   +38.97   +47.52    75.3     2.380    7.02    -70.14

### Fixed traded value limits: bk50d_s20_v3.1, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 237   +17.85   +47.50    63.7     2.196    5.52    -68.49
C with delisted, >= $10M          273   +17.85   +44.12    63.7     2.059    5.21    -67.29
B listed, >= $15M                 222   +18.05   +48.57    63.5     2.234    5.58    -68.49
C with delisted, >= $15M          253   +19.23   +45.81    63.6     2.174    5.45    -67.45
B listed, >= $20M                 199   +19.23   +52.75    64.3     2.553    6.27    -65.20
C with delisted, >= $20M          228   +23.58   +49.85    64.5     2.485    6.12    -62.45

### Fixed traded value limits: bk50d_s12_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 720    +2.93   +28.46    51.2     0.974    2.67    -78.27
C with delisted, >= $10M          870    +2.86   +24.61    51.3     0.794    2.38    -85.04
B listed, >= $15M                 558    +3.15   +27.84    51.6     0.954    2.64    -77.99
C with delisted, >= $15M          667    +1.76   +23.12    50.7     0.743    2.29    -85.06
B listed, >= $20M                 454    +3.92   +29.93    52.2     1.060    2.84    -76.28
C with delisted, >= $20M          540    +2.08   +24.97    50.9     0.811    2.41    -85.55

### Stress test: bk50d_s20_v3.1, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                      67    +3.34   +13.44    53.7     0.529    1.99    -73.90
C, collapses worth 0               67    +3.34   +13.44    53.7     0.529    1.99    -73.90
C, all stopped losers worth 0      67    +3.34   +13.44    53.7     0.529    1.99    -73.90
C, without 5-fold changes          67    +3.34   +13.44    53.7     0.529    1.99    -73.90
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

### Stress test: bk50d_s20_v3.1, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                     468   +50.54   +61.49    85.3     4.504   16.52    -54.18
C, collapses worth 0              468   +50.54   +61.49    85.3     4.504   16.52    -54.18
C, all stopped losers worth 0     468   +50.54   +61.06    85.3     3.913   14.91    -62.86
C, without 5-fold changes         468   +50.54   +61.49    85.3     4.504   16.52    -54.18
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                19   +28.66   +32.94    84.2       n/a    7.27    -35.25

### Stress test: bk50d_s12_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                    1124   +39.97   +49.44    74.2     2.348    6.76    -72.88
C, collapses worth 0             1124   +39.97   +49.41    74.2     2.333    6.74    -73.45
C, all stopped losers worth 0    1124   +39.97   +48.57    74.2     2.073    6.13    -82.62
C, without 5-fold changes        1122   +40.19   +49.68    74.3     2.391    6.88    -71.91
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                52   +19.26   +36.24    71.2     1.465    4.66    -91.41

### Stress test: bk50d_s20_v3.1, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                     253   +19.23   +45.81    63.6     2.174    5.45    -67.45
C, collapses worth 0              253   +19.23   +45.81    63.6     2.174    5.45    -67.45
C, all stopped losers worth 0     253   +19.23   +45.16    63.6     1.979    5.13    -74.68
C, without 5-fold changes         253   +19.23   +45.81    63.6     2.174    5.45    -67.45
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                 9   +33.60   +33.94    77.8       n/a    9.50    -24.86

### Stress test: bk50d_s12_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                     668    +1.87   +23.13    50.7     0.744    2.29    -85.06
C, collapses worth 0              668    +1.87   +23.11    50.7     0.742    2.29    -85.35
C, all stopped losers worth 0     668    +1.87   +22.30    50.7     0.685    2.19    -89.87
C, without 5-fold changes         663    +2.19   +23.74    51.0     0.777    2.35    -83.05
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                35    +9.27   +14.87    68.6     0.397    1.96   -100.00

### Collapses: bk50d_s20_v3.1 trades of run C that stopped below half their entry price

none

### Price changed 5-fold in a day, during the hold or the year before: bk50d_s20_v3.1 trades of run C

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
