# Qullamaggie Exit-Strategy Sweep

Run date: 2026-12-25 20:01:30 Tallinn time

Config: `bk50d_s12_v2.0` | 2021-01-01 – 2026-06-26 | initial $30,000 | sizing 3% of portfolio value | ranking >= 44 | time-cap backstop 366d

822 signals entered the simulation (1434 dropped below the ranking gate, 0 with no entry bar in the window). Exits fill at the day's adjusted close.

## Baseline reconciliation

Signals here and in `qullamaggie-portfolio-sim.py` both come from `turtlex.research.qullamaggie`, and both fund same-day signals best-ranked first, so on the same day's data the two baselines should agree. A divergence means either the harness no longer reproduces portfolio-sim, which would invalidate every comparison below, or the data has moved since the REF_* run: re-run portfolio-sim on the same data before reading it as the former.

```text
source                         Final$   CAGR%   MaxDD%  Sortino
---------------------------------------------------------------
portfolio-sim (2026-12-25)    347,077  +56.63   -31.14    2.306
this harness                  347,077  +56.63   -31.14    2.306
```

CAGR divergence: 0.00pp (within the 1.0pp tolerance).

Pass bar: CAGR > +56.63%, Sortino > 2.306, MaxDD > -36.14%.

## 1. regime — SPY below its 200d SMA

```text
variant                        Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip      
-------------------------------------------------------------------------------------------
regime 1d                     115,433  +28.01   -25.86   1.083    1.607    320    502  fail
regime 1d (losers only)       158,549  +35.68   -24.37   1.464    1.817    286    536  fail
regime 3d                     115,269  +27.98   -25.35   1.104    1.590    304    518  fail
regime 3d (losers only)       151,458  +34.55   -24.87   1.389    1.752    257    565  fail
regime 5d                     122,320  +29.38   -24.08   1.220    1.643    289    533  fail
regime 5d (losers only)       167,242  +37.01   -22.73   1.629    1.887    252    570  fail
regime 10d                    168,034  +37.13   -23.52   1.579    1.931    243    579  fail
regime 10d (losers only)      168,176  +37.15   -22.73   1.635    1.905    225    597  fail
-------------------------------------------------------------------------------------------
baseline (366d only)          347,077  +56.63   -31.14   1.819    2.306    187    635  fail
```

## 2. trail — profit-armed trailing stop

```text
variant                        Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip      
-------------------------------------------------------------------------------------------
arm +15% / trail 15%          168,091  +37.14   -27.59   1.346    2.246    370    452  fail
arm +15% / trail 20%          166,550  +36.91   -28.54   1.293    2.115    318    504  fail
arm +15% / trail 25%          165,473  +36.75   -23.06   1.593    2.002    272    550  fail
arm +15% / trail 30%          163,200  +36.40   -26.01   1.399    1.890    243    579  fail
arm +25% / trail 15%          151,047  +34.48   -25.68   1.343    1.939    312    510  fail
arm +25% / trail 20%          135,661  +31.86   -29.87   1.067    1.773    274    548  fail
arm +25% / trail 25%          180,335  +38.92   -25.91   1.502    2.041    247    575  fail
arm +25% / trail 30%          190,673  +40.35   -27.33   1.476    2.024    222    600  fail
arm +40% / trail 15%          150,573  +34.40   -26.18   1.314    1.866    258    564  fail
arm +40% / trail 20%          152,078  +34.65   -29.15   1.189    1.837    241    581  fail
arm +40% / trail 25%          172,992  +37.86   -27.32   1.386    1.927    228    594  fail
arm +40% / trail 30%          189,458  +40.18   -25.21   1.594    2.001    211    611  fail
-------------------------------------------------------------------------------------------
baseline (366d only)          347,077  +56.63   -31.14   1.819    2.306    187    635  fail
```

## 3. dead — dead-money time stop

```text
variant                        Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip      
-------------------------------------------------------------------------------------------
<+0% after 20 bars            169,837  +37.40   -23.94   1.562    1.952    388    434  fail
<+5% after 20 bars            125,756  +30.04   -21.92   1.370    1.681    483    339  fail
<+10% after 20 bars           115,838  +28.09   -21.01   1.337    1.660    522    300  fail
<+0% after 40 bars            188,210  +40.01   -33.26   1.203    1.896    302    520  fail
<+5% after 40 bars            216,690  +43.67   -33.31   1.311    2.092    333    489  fail
<+10% after 40 bars           220,887  +44.18   -31.90   1.385    2.149    358    464  fail
<+0% after 60 bars            152,350  +34.69   -36.63   0.947    1.657    284    538  fail
<+5% after 60 bars            170,095  +37.44   -34.01   1.101    1.779    297    525  fail
<+10% after 60 bars           147,315  +33.86   -35.06   0.966    1.626    314    508  fail
<+0% after 90 bars            193,757  +40.76   -35.90   1.135    1.876    244    578  fail
<+5% after 90 bars            194,752  +40.89   -38.04   1.075    1.841    255    567  fail
<+10% after 90 bars           223,044  +44.44   -35.98   1.235    1.965    262    560  fail
<+0% after 120 bars           209,051  +42.73   -31.90   1.340    1.999    225    597  fail
<+5% after 120 bars           237,299  +46.09   -32.57   1.415    2.083    230    592  fail
<+10% after 120 bars          183,738  +39.40   -36.13   1.090    1.834    239    583  fail
<+0% after 150 bars           191,392  +40.44   -31.61   1.279    1.856    206    616  fail
<+5% after 150 bars           158,525  +35.68   -29.88   1.194    1.657    209    613  fail
<+10% after 150 bars          164,124  +36.54   -30.42   1.201    1.724    215    607  fail
<+0% after 180 bars           180,439  +38.93   -36.06   1.080    1.797    203    619  fail
<+5% after 180 bars           155,642  +35.22   -34.10   1.033    1.636    203    619  fail
<+10% after 180 bars          213,213  +43.25   -32.46   1.333    1.897    202    620  fail
<+0% after 240 bars           292,104  +51.76   -29.21   1.772    2.169    189    633  fail
<+5% after 240 bars           289,122  +51.47   -28.55   1.803    2.166    189    633  fail
<+10% after 240 bars          308,109  +53.25   -28.42   1.874    2.227    189    633  fail
-------------------------------------------------------------------------------------------
baseline (366d only)          347,077  +56.63   -31.14   1.819    2.306    187    635  fail
```

## 4. trend — closes below own MA

```text
variant                        Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip      
-------------------------------------------------------------------------------------------
ema20 x 1d                     55,008  +11.75   -20.63   0.570    1.370    730     92  fail
ema20 x 3d                     72,492  +17.55   -19.09   0.919    1.664    644    178  fail
ema20 x 5d                     98,938  +24.45   -21.63   1.130    1.927    578    244  fail
sma50 x 1d                     79,902  +19.67   -25.06   0.785    1.552    576    246  fail
sma50 x 3d                     80,783  +19.91   -24.25   0.821    1.492    525    297  fail
sma50 x 5d                     87,684  +21.72   -21.71   1.001    1.535    480    342  fail
sma200 x 1d                   141,852  +32.94   -26.11   1.261    1.764    359    463  fail
sma200 x 3d                   128,032  +30.47   -26.29   1.159    1.606    315    507  fail
sma200 x 5d                   101,005  +24.92   -25.80   0.966    1.387    304    518  fail
-------------------------------------------------------------------------------------------
baseline (366d only)          347,077  +56.63   -31.14   1.819    2.306    187    635  fail
```

## 5. atr — volatility-normalised stop

```text
variant                        Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip      
-------------------------------------------------------------------------------------------
entry - 3x ATR14              156,909  +35.42   -24.17   1.466    1.778    289    533  fail
entry - 4x ATR14              156,773  +35.40   -29.21   1.212    1.726    243    579  fail
entry - 5x ATR14              150,380  +34.37   -30.58   1.124    1.661    229    593  fail
entry - 6x ATR14              169,292  +37.32   -26.42   1.412    1.738    212    610  fail
entry - 8x ATR14              197,352  +41.23   -31.51   1.309    1.876    201    621  fail
-------------------------------------------------------------------------------------------
baseline (366d only)          347,077  +56.63   -31.14   1.819    2.306    187    635  fail
```

## Controls

The four exit modes `qullamaggie-portfolio-sim.py` carried but never selected (`stop30`, `trail25`, `sma200x5`, `dead120`), at the constants it used for them. They were removed from it on 2026-11-15 and are measured only here.

```text
variant                        Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip      
-------------------------------------------------------------------------------------------
stop30 — fixed -30% stop      164,632  +36.62   -30.68   1.194    1.762    211    611  fail
trail25 — 25% from day one     87,239  +21.61   -26.02   0.830    1.412    346    476  fail
sma200 x 5d                   101,005  +24.92   -25.80   0.966    1.387    304    518  fail
dead120 — <+5% after 120 c    150,704  +34.42   -35.51   0.969    1.622    264    558  fail
-------------------------------------------------------------------------------------------
baseline (366d only)          347,077  +56.63   -31.14   1.819    2.306    187    635  fail
```

## Composed rule

The two best-scoring ideas with non-overlapping mechanisms, run together.

Rule: `arm +15% / trail 15% + <+10% after 240 bars` (name truncated in the table below).

```text
variant                        Final$   CAGR%   MaxDD%  Calmar  Sortino  taken   skip      
-------------------------------------------------------------------------------------------
arm +15% / trail 15% + <+1    149,706  +34.26   -28.61   1.198    2.078    377    445  fail
-------------------------------------------------------------------------------------------
baseline (366d only)          347,077  +56.63   -31.14   1.819    2.306    187    635  fail
```

## Verdict by idea

Deltas are the idea's best-by-Sortino variant against the baseline.

```text
idea                                    cells  pass best variant               dCAGR  dSortino   dMaxDD
-------------------------------------------------------------------------------------------------------
1. regime — SPY below its 200d SMA          8     0 regime 10d                -19.50    -0.375    +7.62
2. trail — profit-armed trailing stop      12     0 arm +15% / trail 15%      -19.49    -0.060    +3.55
3. dead — dead-money time stop             24     0 <+10% after 240 bars       -3.38    -0.079    +2.72
4. trend — closes below own MA              9     0 ema20 x 5d                -32.18    -0.378    +9.51
5. atr — volatility-normalised stop         5     0 entry - 8x ATR14          -15.40    -0.430    -0.37
```

## Finalists — trade metrics and exit attribution

**No variant cleared the bar.** Showing the best variant of each idea instead, for diagnosis.

```text
variant                       N   Win%    Mean%     Med%     PF  CVaR95%  tSortino  exits by rule
-------------------------------------------------------------------------------------------------
baseline (366d only)        187   70.6   +60.13   +22.69   8.29   -60.00     3.507  time=152
arm +15% / trail 15%        370   69.2   +19.52    +8.34   4.26   -62.66     1.852  time=51, trail=283
<+10% after 240 bars        189   68.3   +55.59   +19.32   7.47   -60.42     3.225  dead=73, time=84
regime 10d                  243   53.9   +30.92    +2.32   4.48   -55.40     2.404  regime=118, time=93
ema20 x 5d                  578   42.9    +8.20    -2.98   2.27   -27.89     2.196  trend=551
entry - 8x ATR14            201   63.2   +41.98   +13.57   4.71   -52.89     2.324  stop=43, time=126
```

## Finalists — per-year decomposition

An edge concentrated in one year is regime-contingent, not a general improvement.

```text
variant                        2021     2022     2023     2024     2025     2026
--------------------------------------------------------------------------------
baseline (366d only)          +44.3    +32.5    +42.6    +50.5   +124.5    +25.5
arm +15% / trail 15%          +16.1     -0.6    +23.2    +18.8   +162.1    +26.6
<+10% after 240 bars          +42.2    +29.4    +41.5    +41.3   +122.4    +25.5
regime 10d                    +44.3     -7.3    +31.9    +43.6    +78.5    +23.9
ema20 x 5d                     +9.2    -11.9    +26.2     +0.1   +130.7    +17.6
entry - 8x ATR14              +47.2    +20.0    +22.0    +15.7   +118.1    +21.0
```

## Finalists — bootstrap win rate vs baseline

Stationary block bootstrap, 1,000 resamples of 21-day blocks, paired on day indices. The figure is the fraction of resampled paths on which the variant beats the baseline — near 50% means the difference is indistinguishable from noise.

```text
variant                     CAGR win%  Sortino win%
---------------------------------------------------
arm +15% / trail 15%              4.8          46.5
<+10% after 240 bars             14.8          23.4
regime 10d                        3.4          16.6
ema20 x 5d                        1.1          25.5
entry - 8x ATR14                  0.0           0.4
```

## Robustness matrix — `<+5% after 90 bars` across configs and periods

The winning rule's parameters were chosen on **s12 / 2021-01-01–2026-06-26**. Every other cell below varies the entry threshold, the period, or both, and none of them informed that choice. Each cell re-runs the baseline and the rule on identical signals, so the difference is the exit and nothing else.

```text
period       cfg     N | base CAGR rule CAGR       d | base Srt rule Srt       d |  base DD  rule DD |      
------------------------------------------------------------------------------------------------------------
2010-2015    s20   140 |    +15.68    +12.53   -3.15 |    1.186    1.106  -0.080 |   -25.76   -22.52 |  fail
2010-2015    s16   153 |    +17.00    +13.55   -3.45 |    1.197    1.043  -0.154 |   -27.89   -28.50 |  fail
2010-2015    s12   162 |    +13.98    +14.09   +0.11 |    0.989    1.044  +0.055 |   -28.13   -27.09 |  PASS
2016-2020    s20   141 |    +28.95    +18.36  -10.59 |    1.704    1.168  -0.536 |   -25.36   -31.66 |  fail
2016-2020    s16   139 |    +32.53    +31.49   -1.03 |    1.861    1.797  -0.064 |   -25.05   -27.32 |  fail
2016-2020    s12   138 |    +35.75    +31.20   -4.55 |    2.035    1.812  -0.223 |   -23.75   -26.83 |  fail
2021-2026    s20   179 |    +40.99    +36.94   -4.05 |    1.859    1.781  -0.078 |   -32.61   -36.43 |  fail
2021-2026    s16   184 |    +52.07    +36.84  -15.23 |    2.161    1.710  -0.451 |   -32.03   -40.54 |  fail
2021-2026    s12   187 |    +56.63    +40.89  -15.74 |    2.306    1.841  -0.465 |   -31.14   -38.04 |  fail
```

**1 of 9 cells pass**, on the same bar used for the sweep.

`N` is the baseline trade count, which doubles as a read on how capital-constrained each cell is: the rule's second mechanism is recycling capital into signals that would otherwise go unfunded, so it has less to work with where cash was already idle.

## Audit sample — first 10 rule-driven exits of the top finalist

Every field below is checkable against `turtle.daily_bars`: `exit $` is that symbol's split/dividend-adjusted close on `exit date`, and the rule that fired is named.
Rule: arm +15% / trail 15%

```text
symbol     entry date   exit date      entry $    exit $     ret%  calD  rule
-----------------------------------------------------------------------------
SM.US      2021-01-06   2021-01-15        6.82      7.57   +11.04     9  trail
OII.US     2021-01-06   2021-01-25        9.67      9.72    +0.52    19  trail
FTI.US     2021-01-06   2021-01-25        7.82      7.68    -1.77    19  trail
RYTM.US    2021-01-07   2021-01-27       33.67     31.11    -7.60    20  trail
HCC.US     2021-01-05   2021-02-25       19.45     17.35   -10.79    51  trail
KRYS.US    2021-01-06   2021-03-04       61.37     71.65   +16.75    57  trail
WHD.US     2021-01-06   2021-03-09       28.10     30.63    +9.00    62  trail
AMR.US     2021-01-15   2021-03-15       13.09     12.53    -4.28    59  trail
PARR.US    2021-01-06   2021-03-16       14.50     16.64   +14.76    69  trail
PTEN.US    2021-01-06   2021-03-18        5.22      6.57   +25.82    71  trail
```

## Limitations

- Single evaluation window; parameters are scored on the same data they were chosen on. The full metric surface, the per-year decomposition and the bootstrap bound that risk but do not remove it.
- The universe filter uses **current** `company.market_cap >= $1.5B`, so the backtest only ever sees companies that are large today. This survivorship bias inflates every absolute figure here, baseline included; relative comparisons are unaffected.
- Exits fill at the day's adjusted close, so stop-based rules are measured optimistically.
