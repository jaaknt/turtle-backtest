# Qullamaggie Tight-Range Cohort Analysis

Run date: 2026-12-25 20:31:46 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2015-01-01 – 2026-06-26 |
| Hold | 366d (calendar) |
| Cohorts | **bk50d_s20_tr10_v2.0, bk50d_s20_tr20_v2.0, bk50d_s15_tr15_v2.0 (366d)** |
| Cohort variable | tight_range_ratio = (max - min) / mean of the previous 10 closes |
| Entry | next trading day's split/dividend-adjusted open |
| Filter under study | **each variant's tight_range cap — removed; returns as its `<=0.10` / `<=0.20` / `<=0.15 (cap)` row** |
| Fixed filters | RSI<70, ADR>=3.0%, ADR_change<90%, roc_12m<100%, vol_surge<2.0x |
| Ranking gate | QullamaggieRanking >= 44 |
| Market regime | SPY close > 200d SMA |
| Price range | > $5 and < $250 |
| Min avg vol (20d) | >= 100K |
| Cooldown | 30 calendar days |
| Universe | US common stocks, market_cap >= 1.5B, excl. Comm/RE |
| Sortino | mean / RMS(min(r,0)) over all N x sqrt(365/hold), min 5 losers (turtlex/backtest/metrics.py) |
| Note | s20_tr10 and s20_tr20 share pct_above_sma50=20%, so with the cap removed they draw from the same candidate pool — only the reference row differs |

## Results

```text
### bk50d_s20_tr10_v2.0  (current tr cap: <=0.10)

Cohort            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
[<0)              0        —        —       —         —       —         —
[0.0-0.1)       712   +27.38   +42.49    70.4     2.484    6.79    -58.44
[0.1-0.15)      377   +36.54   +53.61    74.3     2.940    7.85    -59.71
[0.15-0.2)      233   +56.34   +68.70    80.7     4.723   14.13    -53.66
[0.2-0.25)      110   +64.02   +76.80    81.8     4.673   13.40    -57.38
[0.25-0.3)       53   +97.54  +120.38    98.1       n/a  348.55     -4.22
[>0.3)           32  +128.70  +121.97    87.5       n/a   29.01    -75.02
─────────────────────────────────────────────────────────────────────────
ALL            1517   +40.74   +56.17    75.1     3.375    9.33    -57.80
<=0.10 (cap)    712   +27.38   +42.49    70.4     2.484    6.79    -58.44

### bk50d_s20_tr20_v2.0  (current tr cap: <=0.20)

Cohort            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
[<0)              0        —        —       —         —       —         —
[0.0-0.1)       712   +27.38   +42.49    70.4     2.484    6.79    -58.44
[0.1-0.15)      377   +36.54   +53.61    74.3     2.940    7.85    -59.71
[0.15-0.2)      233   +56.34   +68.70    80.7     4.723   14.13    -53.66
[0.2-0.25)      110   +64.02   +76.80    81.8     4.673   13.40    -57.38
[0.25-0.3)       53   +97.54  +120.38    98.1       n/a  348.55     -4.22
[>0.3)           32  +128.70  +121.97    87.5       n/a   29.01    -75.02
─────────────────────────────────────────────────────────────────────────
ALL            1517   +40.74   +56.17    75.1     3.375    9.33    -57.80
<=0.20 (cap)   1322   +35.19   +50.28    73.3     2.954    8.07    -58.12

### bk50d_s15_tr15_v2.0  (current tr cap: <=0.15)

Cohort            N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
─────────────────────────────────────────────────────────────────────────
[<0)              0        —        —       —         —       —         —
[0.0-0.1)       865   +26.19   +43.27    68.2     2.370    6.32    -60.68
[0.1-0.15)      436   +35.13   +54.45    75.0     3.111    8.41    -58.89
[0.15-0.2)      250   +57.00   +71.79    78.8     4.452   12.70    -58.40
[0.2-0.25)      114   +63.73   +74.60    81.6     4.601   13.20    -57.38
[0.25-0.3)       56   +92.14  +116.90    98.2       n/a  357.61     -4.22
[>0.3)           32  +128.70  +121.97    87.5       n/a   29.01    -75.02
─────────────────────────────────────────────────────────────────────────
ALL            1753   +37.92   +55.94    73.6     3.235    8.77    -59.22
<=0.15 (cap)   1301   +28.78   +47.02    70.5     2.611    6.97    -59.89

```
