# Qullamaggie Portfolio Pacing — does a monthly intake cap help?

Run date: 2026-12-25 21:36:40 Tallinn time

| Parameter | Value |
|---|---|
| Algorithm | bk50d_s12_v2.0, 366d calendar hold |
| Ranking gate | QullamaggieRanking >= 44 (held fixed) |
| Window | 2015-01-01 – 2024-12-31 (holdout excluded) |
| Gated signals | 1560 |
| Sizing | 4% of portfolio value, $30,000 fresh at each start |
| Starts | quarterly, every horizon replayed from each |
| Cap | **the variable under study** — new positions per calendar month |

`sd`, `p10` and `min` are taken across start dates, not across trades: vintage concentration is a claim about start-date dependence, so the spread is the point. Quarterly starts overlap heavily, so treat those columns as ruling out a large effect rather than resolving a small one.

## Horizon 18 months — 35 start dates

```text
 cap/mo    mean  median     sd     p10     min  meanDD  Sortino  taken  vintages  top-mo%
-----------------------------------------------------------------------------------------
   none  +24.43  +21.39  21.35   +4.30   -7.36  -23.30    1.323     42       7.2    38.2%
      5  +24.48  +18.41  21.18   +0.92   -3.30  -22.63    1.418     38      10.7    13.6%
      4  +23.92  +17.22  22.24   +2.72   -5.74  -22.27    1.407     36      11.5    11.4%
      3  +21.89  +15.04  18.06   +4.64   -8.01  -21.12    1.382     34      13.1     9.1%
      2  +18.60  +14.43  17.34   +2.54   -8.51  -19.50    1.342     28      14.8     7.3%
```

## Horizon 3 years — 28 start dates

```text
 cap/mo    mean  median     sd     p10     min  meanDD  Sortino  taken  vintages  top-mo%
-----------------------------------------------------------------------------------------
   none  +27.19  +23.93  13.20  +13.08   +5.77  -27.25    1.442     71      14.5    23.6%
      5  +25.72  +23.03  12.47  +10.51   +4.37  -27.39    1.447     68      20.2     7.4%
      4  +27.30  +24.30  14.57   +9.37   +3.63  -27.59    1.511     66      22.1     6.1%
      3  +26.78  +23.39  14.48  +10.50   +0.65  -27.39    1.514     63      25.2     4.8%
      2  +24.43  +20.90  12.39  +10.72   +3.45  -28.39    1.505     55      29.0     3.6%
```

## Horizon 5 years — 21 start dates

```text
 cap/mo    mean  median     sd     p10     min  meanDD  Sortino  taken  vintages  top-mo%
-----------------------------------------------------------------------------------------
   none  +32.22  +34.80   9.85  +16.55  +13.71  -29.87    1.651    112      24.5    16.8%
      5  +28.19  +31.46   8.38  +12.79  +11.03  -32.43    1.535    108      33.0     4.6%
      4  +32.02  +34.87  10.61  +13.53   +7.55  -34.77    1.675    106      36.1     3.8%
      3  +31.96  +35.38   9.79  +14.24   +9.45  -34.89    1.709    103      41.1     2.9%
      2  +28.83  +31.09   6.68  +18.04  +11.16  -37.67    1.654     91      47.7     2.2%
```

## Reading

The cap works mechanically — `top-mo%` and `vintages` move sharply in the intended direction at every horizon — and buys nothing. At 18 months the tightest cap cuts dispersion and the mean by similar proportions, which is what holding less exposure does rather than what managing risk does; the worst start date gets better at 4 or 5 a month and slightly worse at 2 or 3. At 3 years no cap adds more than about 0.1pp to the mean, and 2 a month costs 2.8pp. At 5 years every cap lowers the mean and deepens the mean drawdown, and only 2 a month lifts the p10. The small Sortino edge of some caps is inside what overlapping start dates can produce by chance.

So an intake cap is a preference, not an edge. It is a reasonable thing to want if committing a year of capacity on one month's signals is uncomfortable to hold — it just should not be adopted expecting better returns.
