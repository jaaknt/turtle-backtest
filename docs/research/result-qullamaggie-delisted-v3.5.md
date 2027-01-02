# bk50d_s20_v3.5 and bk50d_s12_v2.0 With Delisted Stocks

Run date: 2027-01-02 02:54:14 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2010-01-01 – 2025-12-31, bars to 2026-12-31 |
| Hold | 366d (calendar); a stock that stops trading is sold at its last close |
| Cohorts | bk50d_s20_v3.5, bk50d_s12_v2.0 (366d) |
| Entry | next trading day's split/dividend-adjusted open |
| Fixed filters | RSI<70, ADR>=3.0%, ADR_change<90%, vol_surge<2.0x (no tight_range); roc_12m<200% (v3.5) or <100% (v2.0) |
| Ranking gate | v2.0 only: QullamaggieRanking >= 44 |
| Company checks | v3.5 only: cash flow of 12 months > 0, shares up < 5% over a year, unknown fails |
| Market regime | SPY close > 200d SMA |
| Price range | v2.0 only: > $5 and < $250 |
| Min avg vol (20d) | v2.0 only: >= 100K |
| Cooldown | 30 calendar days |
| Universe | A (v2.0 only): market_cap >= 1.5B, excl. Comm/RE (2,012 stocks, 60 of them delisted since); B and C: **traded value, no sector filter** |
| Traded value | 50-day median of adj_close x volume before the signal date at least **$20M from 2010, $24M from 2016, $30M from 2021 (v3.5), or $10M from 2010, $12M from 2016, $15M from 2021 (v2.0)**; also fixed at $10M, $15M, $20M, $30M |
| Stocks with bars | 5,414 listed, **4,825 delisted** |
| Sortino | mean / RMS(min(r,0)) over all N x sqrt(365/hold), min 5 losers (turtlex/backtest/metrics.py) |

## Results

Two versions are compared: **`bk50d_s20_v3.5`**, the baseline, and **`bk50d_s12_v2.0`**, the baseline until 2026-12-29.

| | bk50d_s20_v3.5 | bk50d_s12_v2.0 |
|---|---|---|
| Above the 50-day average | at least 20% | at least 12% |
| Ranking | no limit | at least 44 |
| Cash flow of the last 12 months | above 0 | not checked |
| Share count over a year | up less than 5% | not checked |
| Market cap and sector | no limit | run A: at least $1.5B today, without Communication Services and Real Estate; runs B and C: no limit |
| Traded value a day at the time | at least $20M from 2010, $24M from 2016, $30M from 2021 | at least $10M from 2010, $12M from 2016, $15M from 2021 |
| Shares traded a day | no limit | at least 100,000, adjusted for later splits |
| 12-month return | below 200% | below 100% |
| Price | no limit | above $5 and below $250 |
| Close above the highest close of | 20 days | 50 days |

A company with an unknown figure gives no v3.5 signal. That is more common among delisted stocks, and both checks,
the traded value limits, the 20-day high and the limit on the 12-month return were chosen, and the price limit dropped, after
seeing the results from 2016 on, so the lead of v3.5 is no proof.

The runs of a version differ only in which stocks they may buy; its other rules are the same. v3.5 has no run A, because
it has no market cap or sector filter.

- **A, today's universe (v2.0 only):** stocks whose market cap is at least $1.5B **today**, outside Communication
  Services and Real Estate. The first studies used it. It looks ahead: a 2012 signal counts
  only if the company is large now, so most companies that shrank or failed since are missing. Delisted
  stocks are in it only if the database still has a market cap for them.
- **B, listed:** stocks that are **still listed today** and reached a minimum traded value a day **at the
  time of the signal**: $20M from 2010, $24M from 2016, $30M from 2021 (v3.5), or $10M from 2010, $12M from 2016, $15M from 2021 (v2.0), following inflation. They can be in
  any sector and have any market cap today. The size no longer looks ahead, but companies that were
  delisted since are still missing.
- **C, with delisted:** the stocks of B **plus those delisted since**, by the same traded value limits. Neither
  the size nor the survival of a company is known in advance, so this is the most realistic run.
  Run C of v3.5 is the baseline itself.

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
2010-01-01 – 2015-12-31   bk50d_s20_v3.5  B listed                41  +15.64  +12.69   +2.96       43.9
2010-01-01 – 2015-12-31   bk50d_s20_v3.5  C with delisted         79  +16.31  +11.70   +4.61       44.3
2010-01-01 – 2015-12-31   bk50d_s12_v2.0  A today's universe     286  +19.91  +11.39   +8.51       50.3
2010-01-01 – 2015-12-31   bk50d_s12_v2.0  B listed               167   +9.01  +10.90   -1.89       41.9
2010-01-01 – 2015-12-31   bk50d_s12_v2.0  C with delisted        351   +5.09  +10.87   -5.78       36.8
2016-01-01 – 2020-12-31   bk50d_s20_v3.5  B listed               427  +64.13  +30.58  +33.55       64.2
2016-01-01 – 2020-12-31   bk50d_s20_v3.5  C with delisted        541  +59.98  +29.90  +30.09       62.5
2016-01-01 – 2020-12-31   bk50d_s12_v2.0  A today's universe     978  +58.67  +28.33  +30.33       66.0
2016-01-01 – 2020-12-31   bk50d_s12_v2.0  B listed               730  +57.19  +29.64  +27.55       64.4
2016-01-01 – 2020-12-31   bk50d_s12_v2.0  C with delisted       1124  +49.44  +27.62  +21.82       59.1
2021-01-01 – 2025-12-31   bk50d_s20_v3.5  B listed               292  +49.90  +17.68  +32.22       49.3
2021-01-01 – 2025-12-31   bk50d_s20_v3.5  C with delisted        327  +46.86  +17.46  +29.40       50.2
2021-01-01 – 2025-12-31   bk50d_s12_v2.0  A today's universe     755  +56.12  +18.25  +37.87       53.4
2021-01-01 – 2025-12-31   bk50d_s12_v2.0  B listed               558  +27.84  +17.71  +10.13       40.0
2021-01-01 – 2025-12-31   bk50d_s12_v2.0  C with delisted        668  +23.13  +16.89   +6.24       39.1

### Portfolio: 3% per trade from $30,000

Left: one run from the first day of the period that buys the best-ranked signals of a day first.
Right: median of 60 runs, 5 in random buying order from each of the first 12 months.

Period                    Version         Run                     Final$   CAGR%  MaxDD%  Sortino  taken   skip │   CAGR%         5 to 95%  MaxDD%
──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
2010-01-01 – 2015-12-31   bk50d_s20_v3.5  B listed                35,761   +2.98  -10.47    0.739     41      0 │   +3.20     +3.0 to +3.7  -10.47
2010-01-01 – 2015-12-31   bk50d_s20_v3.5  C with delisted         40,791   +5.27  -14.07    0.823     79      0 │   +5.69     +5.3 to +6.4  -14.07
2010-01-01 – 2015-12-31   bk50d_s12_v2.0  A today's universe      65,241  +13.85  -27.83    0.953    162    124 │  +15.95   +13.7 to +20.0  -28.43
2010-01-01 – 2015-12-31   bk50d_s12_v2.0  B listed                40,923   +5.32  -28.66    0.510    122     45 │   +4.57     +4.0 to +5.7  -28.66
2010-01-01 – 2015-12-31   bk50d_s12_v2.0  C with delisted         35,707   +2.95  -35.42    0.331    184    167 │   +2.85     +0.6 to +5.3  -38.54
2010-01-01 – 2015-12-31   SPY                                     61,485  +12.57  -18.61    1.170               │  +13.45   +12.2 to +15.3  -18.61
2016-01-01 – 2020-12-31   bk50d_s20_v3.5  B listed                69,650  +18.38  -31.65    1.229    113    314 │  +14.76   +13.4 to +17.1  -31.63
2016-01-01 – 2020-12-31   bk50d_s20_v3.5  C with delisted         78,443  +21.23  -36.90    1.295    129    410 │  +15.50   +14.4 to +19.7  -36.87
2016-01-01 – 2020-12-31   bk50d_s12_v2.0  A today's universe     130,878  +34.32  -23.16    1.986    140    837 │  +30.15   +22.8 to +36.0  -24.04
2016-01-01 – 2020-12-31   bk50d_s12_v2.0  B listed                50,781  +11.12  -49.71    0.775    138    591 │   +7.24    +2.7 to +10.7  -49.71
2016-01-01 – 2020-12-31   bk50d_s12_v2.0  C with delisted         58,606  +14.36  -54.21    0.944    154    967 │   +1.52    -3.0 to +13.6  -55.70
2016-01-01 – 2020-12-31   SPY                                     61,617  +15.45  -33.72    1.178               │  +15.78   +15.4 to +16.8  -33.72
2021-01-01 – 2025-12-31   bk50d_s20_v3.5  B listed                61,228  +15.42  -26.61    1.047    146    146 │  +12.02    +9.7 to +15.3  -26.61
2021-01-01 – 2025-12-31   bk50d_s20_v3.5  C with delisted         78,995  +21.48  -24.87    1.326    160    167 │  +15.96   +13.8 to +20.6  -23.75
2021-01-01 – 2025-12-31   bk50d_s12_v2.0  A today's universe     253,794  +53.59  -28.52    2.289    163    592 │  +37.23   +33.1 to +55.7  -26.80
2021-01-01 – 2025-12-31   bk50d_s12_v2.0  B listed               103,176  +28.18  -33.82    1.336    161    397 │  +16.28   +10.3 to +24.3  -33.94
2021-01-01 – 2025-12-31   bk50d_s12_v2.0  C with delisted        100,137  +27.41  -32.93    1.297    166    502 │   +9.49    +5.0 to +28.7  -33.56
2021-01-01 – 2025-12-31   SPY                                     58,394  +14.72  -24.50    1.291               │  +12.74   +11.6 to +14.6  -24.50

### bk50d_s20_v3.5, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed                           41   +10.38   +15.64    61.0     0.766    2.46    -54.66
C with delisted                    79    +8.61   +16.31    59.5     0.685    2.39    -80.20
───────────────────────────────────────────────────────────────────────────────────────────
C, delisted only                   38    +8.12   +17.03    57.9     0.632    2.33    -93.75

### bk50d_s12_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                286   +10.49   +19.91    61.5     0.870    2.67    -67.35
B listed                          167    +3.34    +9.01    52.1     0.331    1.55    -70.15
C with delisted                   351    -3.70    +5.09    48.1     0.168    1.28    -79.02
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe         43   -13.73    +1.66    37.2     0.053    1.08    -75.00
C, delisted only                  184    -6.31    +1.53    44.6     0.046    1.07    -84.30

### bk50d_s20_v3.5, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed                          427   +48.84   +64.13    85.7     6.305   22.97    -40.99
C with delisted                   541   +45.26   +59.98    84.3     5.300   18.46    -43.89
───────────────────────────────────────────────────────────────────────────────────────────
C, delisted only                  114   +36.59   +44.44    78.9     2.995    9.28    -56.39

### bk50d_s12_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                978   +46.81   +58.67    81.2     4.213   13.34    -52.48
B listed                          730   +46.81   +57.19    80.3     3.545   11.16    -60.32
C with delisted                  1124   +39.97   +49.44    74.2     2.348    6.76    -72.88
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        175   +33.00   +44.01    70.3     1.755    4.91    -80.81
C, delisted only                  394   +24.00   +35.09    62.9     1.255    3.50    -84.96

### bk50d_s20_v3.5, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed                          292   +17.83   +49.90    61.3     2.297    5.46    -65.47
C with delisted                   327   +17.80   +46.86    60.9     2.207    5.28    -63.76
───────────────────────────────────────────────────────────────────────────────────────────
C, delisted only                   35   +15.37   +21.51    57.1     1.296    3.37    -43.22

### bk50d_s12_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
A today's universe                755   +25.01   +56.12    65.0     2.759    6.63    -62.88
B listed                          558    +3.15   +27.84    51.6     0.954    2.64    -77.99
C with delisted                   668    +1.87   +23.13    50.7     0.744    2.29    -85.06
───────────────────────────────────────────────────────────────────────────────────────────
B, not in today's universe        152   -27.95   -10.95    28.9    -0.249    0.66    -87.74
C, delisted only                  110    -4.24    -0.76    46.4    -0.019    0.97    -99.22

### Fixed traded value limits: bk50d_s20_v3.5, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                  56    +3.79    +7.60    55.4     0.310    1.56    -63.98
C with delisted, >= $10M          107    +5.93   +11.34    56.1     0.433    1.83    -76.50
B listed, >= $15M                  47    +3.34   +10.23    55.3     0.436    1.77    -61.12
C with delisted, >= $15M           91    +6.13   +12.38    56.0     0.501    1.96    -75.56
B listed, >= $20M                  41   +10.38   +15.64    61.0     0.766    2.46    -54.66
C with delisted, >= $20M           79    +8.61   +16.31    59.5     0.685    2.39    -80.20
B listed, >= $30M                  34   +12.02   +18.25    58.8     0.877    2.61    -60.57
C with delisted, >= $30M           65   +10.38   +22.04    58.5     1.179    3.28    -54.89

### Fixed traded value limits: bk50d_s12_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 167    +3.34    +9.01    52.1     0.331    1.55    -70.15
C with delisted, >= $10M          351    -3.70    +5.09    48.1     0.168    1.28    -79.02
B listed, >= $15M                 136    +1.61    +9.49    51.5     0.350    1.59    -70.99
C with delisted, >= $15M          276    -3.62    +5.57    47.8     0.186    1.31    -79.61
B listed, >= $20M                 110    +3.14    +9.37    52.7     0.340    1.58    -72.86
C with delisted, >= $20M          226    -1.16    +6.32    49.6     0.210    1.35    -79.09
B listed, >= $30M                  80    +4.17   +14.24    55.0     0.529    1.89    -65.15
C with delisted, >= $30M          153    -1.00    +7.90    49.7     0.275    1.45    -70.01

### Fixed traded value limits: bk50d_s20_v3.5, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 659   +47.73   +61.48    85.1     4.837   17.00    -50.02
C with delisted, >= $10M          882   +45.71   +59.00    83.6     4.085   13.78    -55.25
B listed, >= $15M                 553   +49.46   +64.80    86.1     5.551   20.30    -46.66
C with delisted, >= $15M          718   +47.84   +60.25    84.5     4.388   15.56    -53.99
B listed, >= $20M                 475   +49.42   +64.35    86.3     6.262   23.16    -41.92
C with delisted, >= $20M          608   +46.34   +59.47    84.7     4.893   17.37    -47.89
B listed, >= $30M                 370   +49.41   +61.49    86.5     6.189   22.97    -40.07
C with delisted, >= $30M          467   +45.17   +57.24    84.4     4.983   17.25    -44.31

### Fixed traded value limits: bk50d_s12_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 799   +45.68   +56.11    79.2     3.498   10.75    -59.41
C with delisted, >= $10M         1256   +39.37   +49.70    73.5     2.391    6.77    -71.57
B listed, >= $15M                 663   +47.73   +58.43    80.7     3.751   11.98    -58.60
C with delisted, >= $15M         1005   +40.35   +49.90    74.7     2.412    7.01    -72.18
B listed, >= $20M                 542   +47.37   +57.22    82.3     4.096   14.05    -54.14
C with delisted, >= $20M          810   +38.97   +47.52    75.3     2.380    7.02    -70.14
B listed, >= $30M                 408   +48.28   +56.79    82.8     4.317   15.07    -50.95
C with delisted, >= $30M          585   +40.35   +46.91    76.1     2.524    7.47    -65.37

### Fixed traded value limits: bk50d_s20_v3.5, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 483   +15.17   +39.17    60.0     1.628    4.11    -70.75
C with delisted, >= $10M          545   +15.68   +37.33    60.2     1.588    4.06    -69.75
B listed, >= $15M                 409   +16.27   +42.96    60.1     1.815    4.49    -70.66
C with delisted, >= $15M          461   +16.27   +40.31    59.9     1.754    4.38    -68.99
B listed, >= $20M                 359   +17.69   +46.89    61.6     2.094    5.12    -68.03
C with delisted, >= $20M          404   +17.26   +43.89    61.1     2.004    4.94    -66.23
B listed, >= $30M                 293   +17.80   +49.74    61.4     2.294    5.47    -65.47
C with delisted, >= $30M          328   +17.75   +46.73    61.0     2.205    5.28    -63.76

### Fixed traded value limits: bk50d_s12_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
B listed, >= $10M                 720    +2.93   +28.46    51.2     0.974    2.67    -78.27
C with delisted, >= $10M          870    +2.86   +24.61    51.3     0.794    2.38    -85.04
B listed, >= $15M                 558    +3.15   +27.84    51.6     0.954    2.64    -77.99
C with delisted, >= $15M          667    +1.76   +23.12    50.7     0.743    2.29    -85.06
B listed, >= $20M                 454    +3.92   +29.93    52.2     1.060    2.84    -76.28
C with delisted, >= $20M          540    +2.08   +24.97    50.9     0.811    2.41    -85.55
B listed, >= $30M                 343    +3.85   +30.88    51.6     1.117    2.92    -75.16
C with delisted, >= $30M          407    +1.76   +25.96    50.6     0.857    2.49    -85.99

### Stress test: bk50d_s20_v3.5, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                      79    +8.61   +16.31    59.5     0.685    2.39    -80.20
C, collapses worth 0               79    +8.61   +16.31    59.5     0.685    2.39    -80.20
C, all stopped losers worth 0      79    +8.61   +15.31    59.5     0.584    2.21    -89.84
C, without 5-fold changes          79    +8.61   +16.31    59.5     0.685    2.39    -80.20
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                 7    +8.61   +25.89    85.7       n/a    9.57    -21.15

### Stress test: bk50d_s12_v2.0, 2010-01-01 – 2015-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                     351    -3.70    +5.09    48.1     0.168    1.28    -79.02
C, collapses worth 0              351    -3.70    +5.08    48.1     0.167    1.27    -79.18
C, all stopped losers worth 0     351    -3.70    +4.55    48.1     0.145    1.24    -82.98
C, without 5-fold changes         351    -3.70    +5.09    48.1     0.168    1.28    -79.02
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                12   +12.22   +25.82    75.0       n/a    3.78    -97.39

### Stress test: bk50d_s20_v3.5, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                     541   +45.26   +59.98    84.3     5.300   18.46    -43.89
C, collapses worth 0              541   +45.26   +59.98    84.3     5.300   18.46    -43.89
C, all stopped losers worth 0     541   +45.26   +59.61    84.3     4.474   16.67    -51.30
C, without 5-fold changes         541   +45.26   +59.98    84.3     5.300   18.46    -43.89
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                18   +33.96   +42.51    83.3       n/a    8.66    -35.25

### Stress test: bk50d_s12_v2.0, 2016-01-01 – 2020-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                    1124   +39.97   +49.44    74.2     2.348    6.76    -72.88
C, collapses worth 0             1124   +39.97   +49.41    74.2     2.333    6.74    -73.45
C, all stopped losers worth 0    1124   +39.97   +48.57    74.2     2.073    6.13    -82.62
C, without 5-fold changes        1122   +40.19   +49.68    74.3     2.391    6.88    -71.91
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                52   +19.26   +36.24    71.2     1.465    4.66    -91.41

### Stress test: bk50d_s20_v3.5, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                     327   +17.80   +46.86    60.9     2.207    5.28    -63.76
C, collapses worth 0              327   +17.80   +46.86    60.9     2.207    5.28    -63.76
C, all stopped losers worth 0     327   +17.80   +46.33    60.9     2.050    5.04    -69.78
C, without 5-fold changes         327   +17.80   +46.86    60.9     2.207    5.28    -63.76
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                10   +35.29   +34.98    80.0       n/a   13.26    -14.97

### Stress test: bk50d_s12_v2.0, 2021-01-01 – 2025-12-31

Run                                 N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────────────────────────
C, last close                     668    +1.87   +23.13    50.7     0.744    2.29    -85.06
C, collapses worth 0              668    +1.87   +23.11    50.7     0.742    2.29    -85.35
C, all stopped losers worth 0     668    +1.87   +22.30    50.7     0.685    2.19    -89.87
C, without 5-fold changes         663    +2.19   +23.74    51.0     0.777    2.35    -83.05
───────────────────────────────────────────────────────────────────────────────────────────
stopped stocks only                35    +9.27   +14.87    68.6     0.397    1.96   -100.00

### Collapses: bk50d_s20_v3.5 trades of run C that stopped below half their entry price

none

### Price changed 5-fold in a day, during the hold or the year before: bk50d_s20_v3.5 trades of run C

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
