# Qullamaggie Limit-Order Fill Sensitivity — 366d Cohorts

Run date: 2026-12-25 20:54:17 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Period | 2015-01-01 – 2026-06-26 |
| Hold | 366d (calendar) |
| Cohorts | bk50d_s20_v2.0, bk50d_s16_v2.0, bk50d_s12_v2.0 (366d) |
| Cohort variable | **entry convention — next-open vs EOD vs a resting limit order** |
| Entry | **three conventions reported side by side; see Baselines and Limit sweep below** |
| Filter under study | none — the entry convention is the variable, so the full production chain applies |
| Limit sweep | X% = 0%, 1%, 2%, 3%, 4%, 5% |
| Limit order rule | resting limit at signal_day_close x (1 - X%), good for 30 calendar days; fills on the first day in that window whose low <= limit price, else expires unfilled |
| Baselines | next-open — buy at the next trading day's adjusted open (canonical v2.0); EOD — buy at signal-day close (pre-v2.0, retained for continuity) |
| Fixed filters | RSI<70, ADR>=3.0%, ADR_change<90%, roc_12m<100%, vol_surge<2.0x (no tight_range) |
| Ranking gate | QullamaggieRanking >= 44 |
| Market regime | SPY close > 200d SMA |
| Price range | > $5 and < $250 |
| Min avg vol (20d) | >= 100K |
| Cooldown | 30 calendar days |
| Universe | US common stocks, market_cap >= 1.5B, excl. Comm/RE |
| Sortino | mean / RMS(min(r,0)) over all N x sqrt(365/hold), min **10** losers (turtlex/backtest/metrics.py) |

## Results

### bk50d_s20_v2.0 — 366d

```text
Cohort             Fill%     N     Med%    Mean%    Win%  Sortino      PF  CVaR95%
----------------------------------------------------------------------------------
next-open (v2.0)   96.3%  1517   +40.7%   +56.2%   75.1%    3.375    9.33   -57.80
EOD (legacy)       96.3%  1517   +40.4%   +56.5%   75.1%    3.407    9.42   -57.66
----------------------------------------------------------------------------------
0%                 97.9%  1487   +40.5%   +55.8%   75.1%    3.333    9.18   -57.82
1%                 94.8%  1441   +42.2%   +57.2%   75.4%    3.444    9.53   -57.66
2%                 89.5%  1363   +43.0%   +58.6%   75.9%    3.535    9.81   -57.77
3%                 84.7%  1294   +44.2%   +60.0%   75.9%    3.609   10.04   -58.40
4%                 79.5%  1211   +45.2%   +61.1%   76.1%    3.670   10.21   -58.18
5%                 74.2%  1129   +46.7%   +63.1%   76.6%    3.730   10.39   -58.73
```

### bk50d_s16_v2.0 — 366d

```text
Cohort             Fill%     N     Med%    Mean%    Win%  Sortino      PF  CVaR95%
----------------------------------------------------------------------------------
next-open (v2.0)   95.8%  1695   +38.5%   +56.2%   74.0%    3.281    8.95   -58.90
EOD (legacy)       95.8%  1695   +38.6%   +56.7%   74.0%    3.317    9.05   -58.73
----------------------------------------------------------------------------------
0%                 97.7%  1659   +38.3%   +55.2%   73.9%    3.206    8.74   -59.03
1%                 95.0%  1615   +40.1%   +57.1%   74.7%    3.357    9.23   -58.67
2%                 89.6%  1529   +41.6%   +58.8%   75.3%    3.467    9.59   -58.83
3%                 84.8%  1449   +42.3%   +59.7%   75.5%    3.501    9.68   -59.28
4%                 79.4%  1355   +43.4%   +59.9%   75.7%    3.489    9.62   -59.31
5%                 74.3%  1266   +45.0%   +60.7%   75.9%    3.484    9.58   -59.76
```

### bk50d_s12_v2.0 — 366d

```text
Cohort             Fill%     N     Med%    Mean%    Win%  Sortino      PF  CVaR95%
----------------------------------------------------------------------------------
next-open (v2.0)   95.8%  1761   +37.7%   +55.5%   73.4%    3.130    8.48   -60.46
EOD (legacy)       95.8%  1761   +37.9%   +56.0%   73.5%    3.169    8.61   -60.44
----------------------------------------------------------------------------------
0%                 97.6%  1721   +38.0%   +54.6%   73.4%    3.054    8.28   -60.83
1%                 95.1%  1680   +39.6%   +56.5%   74.0%    3.191    8.71   -60.54
2%                 89.8%  1591   +40.9%   +58.1%   74.8%    3.284    9.01   -60.95
3%                 84.4%  1495   +41.7%   +58.5%   74.9%    3.291    9.06   -61.72
4%                 78.9%  1395   +43.1%   +59.1%   75.3%    3.296    9.06   -61.76
5%                 73.7%  1304   +44.5%   +59.2%   75.4%    3.238    8.89   -62.48
```

## Monthly Seasonality (EOD baseline)

Each cell is `Mean%|N` for trades entered in that calendar month (entry = signal day), using the EOD baseline (buy at signal-day close, hold 366 calendar days). `·` = no trades that month. The Mean%/N columns on the right are the year's aggregate across all its months.

### bk50d_s20_v2.0 — Monthly Mean% / N (EOD, entry month/year)

```text
 Year |     Jan     Feb     Mar     Apr     May     Jun     Jul     Aug     Sep     Oct     Nov     Dec |   Mean%     N
-----------------------------------------------------------------------------------------------------------------------
 2015 | -38.7|5 -18.8|5 -20.6|4  +8.1|4 +80.6|1       · -81.6|1       ·       ·       · +11.9|4 +47.2|2 |   -7.6%   26
 2016 |       ·       ·+48.5|33+29.9|49+11.0|10 -3.3|15 +0.9|11+40.0|12 +77.5|9  -1.0|4       ·+29.8|11 |  +30.1%  154
 2017 |  +0.3|4 +54.8|2 +54.1|1       · +17.9|2 +12.4|2 +24.8|3 +20.8|4 +50.0|2 +18.9|6+139.2|3 +60.9|4 |  +38.1%   33
 2018 | +21.1|7       · +17.8|2 +30.0|1 -26.0|8  -3.4|2 +41.9|1 +41.3|1 -31.4|1       ·       ·       · |   +2.2%   23
 2019 |       ·+14.7|15 +8.2|11  -4.8|3 +65.1|2  +7.4|4 -19.2|9 +46.5|2       · +45.3|6 +79.6|5+86.7|12 |  +30.2%   69
 2020 | +17.7|6+284.5|5       ·       ·+94.0|216+68.8|163+62.1|42+84.2|34+203.8|5 +77.9|6+46.0|43+33.0|92 |  +73.6%  612
 2021 |+56.5|66+44.5|22  -2.3|2  +1.2|1       ·+88.8|10 -40.2|2 +28.6|2 +18.7|1  +0.9|3 +36.1|1       · |  +51.2%  110
 2022 | -50.7|1 +24.2|2+10.5|15 -13.3|6       ·       ·       ·       ·       ·       · +5.1|19+15.1|18 |   +7.3%   61
 2023 |+13.5|17+32.2|20 +11.9|9 +10.0|4+48.6|11+39.4|18+25.1|25 -12.9|2 +94.8|3       · +67.0|8+33.7|32 |  +32.0%  149
 2024 |+43.0|23+41.3|13  -4.5|6 -17.9|3 +30.0|9 +59.9|7+123.6|6+42.1|11 +68.9|7+92.3|11 +19.5|7  +6.5|8 |  +45.3%  111
 2025 | +43.5|5 +76.2|4+1222.2|1       ·+89.9|10+135.9|59+112.5|19+166.0|8+61.9|20+50.4|21 +17.4|5+30.4|17 | +100.8%  169
```

### bk50d_s16_v2.0 — Monthly Mean% / N (EOD, entry month/year)

```text
 Year |     Jan     Feb     Mar     Apr     May     Jun     Jul     Aug     Sep     Oct     Nov     Dec |   Mean%     N
-----------------------------------------------------------------------------------------------------------------------
 2015 | -40.8|6 -15.3|7  -0.3|4  +8.1|4 +35.7|2 +68.7|1 -74.9|2       ·       · -34.5|1  +4.6|5 +49.3|1 |   -8.9%   33
 2016 |       ·       ·+47.9|40+31.4|57+11.7|11 -2.2|15+53.5|13+41.5|13 +96.6|8 -16.9|3  -3.3|1+27.8|12 |  +35.2%  173
 2017 |  -6.4|5 +33.5|5 +48.5|1       · +11.9|3 +26.1|2 +24.8|3 +20.8|4 +72.4|5 +20.2|7+208.9|2 +31.8|5 |  +35.9%   42
 2018 | +20.9|7       · +17.8|2+116.1|2 -26.2|8 -10.7|3 +41.9|1+107.2|1 -31.4|1       ·       ·       · |  +11.6%   25
 2019 |       ·+15.1|17+12.4|10 -29.9|4 +64.8|3  -6.6|5  -4.0|7 +69.4|4 +80.9|1 +39.3|8 +81.3|5+95.2|11 |  +33.6%   75
 2020 | +31.2|8+302.0|5       ·       ·+95.8|228+66.6|171+63.9|38+85.4|30+158.5|11+87.5|11+42.3|45+31.6|97 |  +74.0%  644
 2021 |+56.9|66+40.8|27  -2.3|2  +7.4|3       ·+86.5|11 -40.2|2 +28.6|2 +18.7|1  -8.5|5 -25.0|3       · |  +46.7%  122
 2022 | +11.6|2 +21.6|4 +6.8|18  -1.6|9       ·       ·       ·       ·       ·       · +9.5|22+14.7|23 |   +9.8%   78
 2023 |+13.4|25+27.4|24+12.9|10  +1.0|5+38.3|13+34.0|21+10.7|33  +2.4|3 +94.8|3       ·+72.3|12+37.9|38 |  +28.3%  187
 2024 |+66.2|26+31.5|13-12.0|10  +0.3|2 +38.5|8 +54.7|8+104.4|9+25.9|17 +56.3|9+81.9|13  +7.4|9 +13.7|7 |  +44.8%  131
 2025 | +66.0|6 +50.1|5+1222.2|1       ·+94.2|14+164.6|56+127.1|23+145.9|11+75.7|24+57.6|21 +22.0|6+30.0|18 | +111.5%  185
```

### bk50d_s12_v2.0 — Monthly Mean% / N (EOD, entry month/year)

```text
 Year |     Jan     Feb     Mar     Apr     May     Jun     Jul     Aug     Sep     Oct     Nov     Dec |   Mean%     N
-----------------------------------------------------------------------------------------------------------------------
 2015 | -40.8|6-16.7|10  +0.6|3  +8.1|4 +36.8|2 +52.3|1 -62.3|4       ·       · +13.5|1  +5.7|5 -10.3|3 |  -12.6%   39
 2016 |       ·       ·+49.0|41+32.3|57+26.7|13 -0.5|18+57.0|12+34.8|14+101.2|9 -16.9|3  -9.9|3+27.3|12 |  +35.8%  182
 2017 |  -9.4|6 +42.3|4 +48.5|1       · +11.9|3 +26.1|2 +24.8|3 +20.6|5 +72.4|5 +13.9|8+208.9|2 +28.7|5 |  +33.2%   44
 2018 | +17.9|7       · +17.8|2+116.1|2 -19.7|8  -4.0|3 +41.9|1+107.2|1 -31.4|1       ·       · -34.6|1 |  +11.8%   26
 2019 |       ·+26.2|16-17.8|10  -7.7|5 +64.8|3  +8.5|4-16.6|10 +69.4|4 +86.6|1+23.4|10 +78.0|5+62.4|11 |  +24.6%   79
 2020 | +31.2|8+353.5|4       ·       ·+95.3|233+65.9|165+57.9|43+92.9|31+179.0|7+75.4|15+42.3|45+32.5|96 |  +73.4%  647
 2021 |+55.8|67+41.6|29  -2.3|2  +8.3|3 +52.3|1+65.5|17 -40.2|2 +28.6|2 -22.5|2  -8.5|5 -25.0|3       · |  +44.7%  133
 2022 | +13.1|2 +77.2|5+14.1|20+14.2|10       ·       ·       ·       ·       ·       · +9.5|22+16.0|24 |  +17.2%   83
 2023 |+13.0|27+33.2|21+12.9|10  +1.0|5+69.0|15+35.9|22+10.7|35  +2.4|3 +94.8|3       ·+53.2|13+44.0|37 |  +31.4%  191
 2024 |+65.2|27+31.5|13 -17.6|9  +0.3|2 +40.5|8 +49.6|9+96.8|10+26.8|18 +66.5|9+83.7|14 +3.2|10 +13.7|7 |  +45.1%  136
 2025 | +66.0|6 +44.1|9+1222.2|1       ·+88.7|15+159.7|58+138.1|26+145.1|14+70.5|25+54.7|21 +22.0|6+28.0|20 | +108.6%  201
```

## Findings & Caveats

- **30-day resting window**: unlike a single next-day-only attempt, the order stays live for 30 calendar days and fills on the *first* day the low touches the limit price. This raises fill rates substantially versus a next-day-only rule, but it also means higher-X% fills are increasingly dominated by trades that took most of the window to retrace that far — those signals have effectively already spent part of their 366d hold going nowhere (or down) before the position even opens, which the raw per-trade return doesn't capture (it's measured from the fill day, not the signal day).

- **Selection effect**: a limit fill at a deep discount means the stock pulled back after triggering the breakout signal — this is not a neutral resampling of the same trade population as the EOD baseline; it systematically selects for breakouts that gave back some of the signal-day gain before continuing (or failing), which can bias mean/median returns in either direction depending on regime.

- **Fill% still drops with X%, just more slowly than a next-day-only rule**: rows with N well under 30 are not statistically reliable, even if the ratios look attractive.

- **Fill/exit price convention**: consistent with qullamaggie-backtest-v4.py, all prices are split/dividend-adjusted close/high/low; entry is exactly the limit price (no slippage beyond the modeled discount), and hold length is measured in calendar days from the fill day, not the original signal day.

- **No execution costs**: no commissions, spread, or partial fills are modeled; a real resting limit order also carries queue-priority and gap risk not captured here (e.g. a gap-down open below the limit price would fill better than modeled).
