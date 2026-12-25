# Qullamaggie pct_above_sma50 Cohort Analysis

Run date: 2026-12-25 20:33:58 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2015-01-01 – 2026-06-26 |
| Hold | 366d (calendar) |
| Cohorts | **`bk50d_s<X>_v2.0` (366d) — one shared pool; reference rows for X = 12% / 15% / 17% / 20%** |
| Cohort variable | pct_vs_sma50 = close / mean(close[-51:-1]) - 1 |
| Entry | next trading day's split/dividend-adjusted open |
| Filter under study | **pct_vs_sma50 >= X — removed; returns as one reference row per X** |
| Fixed filters | RSI<70, ADR>=3.0%, ADR_change<90%, roc_12m<100%, vol_surge<2.0x (no tight_range) |
| Ranking gate | **not applied — %abv_sma50 is the score's 35-point dimension and the cohort variable (ungated)** |
| Market regime | SPY close > 200d SMA |
| Price range | > $5 and < $250 |
| Min avg vol (20d) | >= 100K |
| Cooldown | 30 calendar days |
| Universe | US common stocks, market_cap >= 1.5B, excl. Comm/RE |
| Sortino | mean / RMS(min(r,0)) over all N x sqrt(365/hold), min 5 losers (turtlex/backtest/metrics.py) |

## Results

```text
### bk50d_<X>_v2.0 (pct_vs_sma50 threshold removed)

Cohort          N     Med%    Mean%    Win%   Sortino      PF   CVaR95%
───────────────────────────────────────────────────────────────────────
(<10)        1134   +11.55   +18.38    63.1     0.908    2.85    -63.75
[10-12)       819   +12.58   +21.33    63.6     1.146    3.42    -61.49
[12-15)      1199   +18.79   +28.60    66.9     1.596    4.45    -58.40
[15-17)       652   +23.82   +37.30    69.0     2.089    5.68    -58.14
[17-20)       682   +23.94   +35.22    69.8     2.077    5.71    -56.79
[20-30)      1137   +33.64   +48.64    74.6     3.073    8.57    -55.53
(>30)         438   +54.68   +69.28    78.1     4.298   12.48    -58.67
───────────────────────────────────────────────────────────────────────
ALL          6061   +22.06   +34.08    68.6     1.907    5.24    -59.12
>=12% (s12)   4108   +27.00   +40.96    71.0     2.409    6.58    -57.25
>=15% (s15)   2909   +30.71   +46.06    72.7     2.773    7.62    -56.85
>=17% (s17)   2257   +33.88   +48.59    73.8     2.993    8.29    -56.46
>=20% (s20)   1575   +37.95   +54.38    75.6     3.418    9.61    -56.31

```
