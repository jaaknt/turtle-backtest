# Ranking Weights — recalibrated 40/35/25 bands vs the two weightings they replaced

Period 2021-01-01 .. 2026-06-26, $30,000 initial equity, 4% positions, 366d calendar hold, next-day-open entries.

`production` is the shipped QullamaggieRanking — 40/35/25 with bands re-derived on 2026-08-07 from the bk50d_s12_v2.0 cohort tables, each dimension's floor anchored outside its entry filter so no qualifying cohort scores 0. `prev-bands` is the same 40/35/25 split with the superseded bands it replaces (fitted to an s15_v1.3_roc100 run; ADR < 4.5% scored 0, which was 49.6% of the s12 pool). `legacy` is the six-dimension weighting dropped on 2026-07-29 (SMA50 50, price 13, ADR 12, compression 12, ROC252 10, RSI 3). Ties are broken at random over 20 redraws; `null` is 30 random subsets of the same size.

## s20 (%abv_SMA50 > 20%) — 831 fillable signals (831 raised, 0 with no entry bar inside the period)

Score distribution — the same gate keeps different fractions under each scheme:

```text
scheme       min  p25  p50  p75  max   mean  >=44 kept%
-------------------------------------------------------
legacy        45   56   63   70   97   63.7      100.0%
prev-bands    31   39   56   66  100   55.1       63.5%
production    34   44   54   65  100   57.0       79.3%
```

Matched selectivity — top K% by each scheme, so both arms choose from an identical number of candidates. The `taken` columns still differ: cash runs out on different days under each ordering, so the executed counts are an outcome, not a control.

```text
 keep scheme         CAGR%    sd   MaxDD%  Sortino  taken |  null CAGR%    sd   beats
-------------------------------------------------------------------------------------
  35% legacy        +54.81  0.79   -26.82    2.412    119 |      +40.27  6.02   30/30
  35% prev-bands    +52.78  1.84   -25.35    2.288    118 |      +35.01  4.41   30/30
  35% production    +53.90  2.11   -26.06    2.276    119 |      +36.11  6.10   30/30
  25% legacy        +51.58  1.38   -27.71    2.347    110 |      +37.04  6.52   30/30
  25% prev-bands    +55.39  2.79   -22.53    2.406    111 |      +35.65  5.31   30/30
  25% production    +54.06  3.37   -23.91    2.286    111 |      +36.65  6.11   30/30
  15% legacy        +51.78  3.00   -33.86    2.398     99 |      +35.08  5.40   30/30
  15% prev-bands    +60.27  0.48   -32.32    2.721     95 |      +31.90  6.21   30/30
  15% production    +51.57  2.32   -30.78    2.261     96 |      +32.93  5.43   30/30
```

Sub-period split — an edge that only exists in one half is not an edge:

```text
 keep scheme          2021-01..2023-07     2023-07..2026-06
-----------------------------------------------------------
  35% legacy          +47.57 (sd  0.4)     +77.74 (sd  3.8)
  35% prev-bands      +33.62 (sd  1.6)     +82.62 (sd  5.3)
  35% production      +41.07 (sd  0.5)     +86.56 (sd  6.6)
  25% legacy          +49.54 (sd  2.0)     +80.85 (sd  1.0)
  25% prev-bands      +39.05 (sd  1.7)     +91.78 (sd  7.6)
  25% production      +39.87 (sd  2.0)     +67.04 (sd  7.0)
  15% legacy          +41.16 (sd  0.9)     +62.86 (sd  2.0)
  15% prev-bands      +37.33 (sd  1.5)     +86.90 (sd  1.1)
  15% production      +46.38 (sd  2.6)     +71.53 (sd  1.8)
```

MIN_RANKING gate sweep — each gate against a random gate keeping the same count:

```text
scheme       gate   kept  keep%    CAGR%   MaxDD%  Sortino  taken |  null CAGR%    sd   beats
---------------------------------------------------------------------------------------------
legacy          0    831 100.0%   +40.60   -28.34    1.752    141 |           —     —     n/a
legacy         20    831 100.0%   +40.60   -28.34    1.752    141 |           —     —     n/a
legacy         30    831 100.0%   +40.60   -28.34    1.752    141 |           —     —     n/a
legacy         40    831 100.0%   +40.60   -28.34    1.752    141 |           —     —     n/a
legacy         42    831 100.0%   +40.60   -28.34    1.752    141 |           —     —     n/a
legacy         44    831 100.0%   +40.60   -28.34    1.752    141 |           —     —     n/a
legacy         46    827  99.5%   +40.60   -28.34    1.752    141 |      +42.27  1.95    3/30
legacy         50    804  96.8%   +40.45   -28.36    1.745    141 |      +41.94  2.95   10/30
legacy         60    516  62.1%   +36.99   -34.51    1.656    134 |      +37.56  6.60   14/30
prev-bands      0    831 100.0%   +43.53   -27.16    1.898    144 |           —     —     n/a
prev-bands     20    831 100.0%   +43.53   -27.16    1.898    144 |           —     —     n/a
prev-bands     30    831 100.0%   +43.53   -27.16    1.898    144 |           —     —     n/a
prev-bands     40    604  72.7%   +54.88   -31.46    2.194    136 |      +38.54  6.22   30/30
prev-bands     42    589  70.9%   +54.88   -31.46    2.196    136 |      +38.51  6.26   29/30
prev-bands     44    528  63.5%   +44.85   -33.42    1.860    133 |      +37.57  7.36   26/30
prev-bands     46    518  62.3%   +44.85   -33.42    1.860    133 |      +35.44  5.80   29/30
prev-bands     50    454  54.6%   +54.20   -33.65    2.171    134 |      +39.26  6.85   30/30
prev-bands     60    404  48.6%   +49.55   -34.32    1.997    131 |      +36.59  6.84   29/30
production      0    831 100.0%   +42.34   -28.34    1.782    141 |           —     —     n/a
production     20    831 100.0%   +42.34   -28.34    1.782    141 |           —     —     n/a
production     30    831 100.0%   +42.34   -28.34    1.782    141 |           —     —     n/a
production     40    729  87.7%   +48.39   -32.06    2.031    140 |      +43.85  4.11   26/30
production     42    699  84.1%   +51.33   -32.12    2.100    138 |      +42.69  4.83   28/30
production     44    659  79.3%   +52.37   -32.12    2.134    138 |      +40.10  4.92   30/30
production     46    605  72.8%   +51.78   -31.78    2.112    138 |      +37.95  5.34   30/30
production     50    531  63.9%   +46.16   -33.28    1.924    134 |      +39.60  6.10   25/30
production     60    328  39.5%   +49.36   -26.77    2.106    120 |      +36.28  6.83   30/30
```

## s16 (%abv_SMA50 > 16%) — 1415 fillable signals (1415 raised, 0 with no entry bar inside the period)

Score distribution — the same gate keeps different fractions under each scheme:

```text
scheme       min  p25  p50  p75  max   mean  >=44 kept%
-------------------------------------------------------
legacy        17   37   52   64   97   51.0       61.8%
prev-bands    12   24   39   60  100   43.0       42.0%
production    24   36   46   57  100   48.4       54.9%
```

Matched selectivity — top K% by each scheme, so both arms choose from an identical number of candidates. The `taken` columns still differ: cash runs out on different days under each ordering, so the executed counts are an outcome, not a control.

```text
 keep scheme         CAGR%    sd   MaxDD%  Sortino  taken |  null CAGR%    sd   beats
-------------------------------------------------------------------------------------
  35% legacy        +40.89  2.06   -35.91    1.773    132 |      +34.37  7.18   26/30
  35% prev-bands    +56.72  0.60   -33.47    2.153    136 |      +33.38  6.18   30/30
  35% production    +53.30  2.07   -32.92    2.098    137 |      +34.40  6.34   30/30
  25% legacy        +53.93  1.10   -27.58    2.360    128 |      +35.37  6.35   30/30
  25% prev-bands    +54.66  3.85   -29.38    2.249    130 |      +34.33  5.56   30/30
  25% production    +50.12  1.62   -29.20    2.119    129 |      +34.48  5.58   30/30
  15% legacy        +52.62  1.05   -27.41    2.412    111 |      +33.28  5.68   30/30
  15% prev-bands    +56.63  1.57   -22.25    2.444    114 |      +31.96  5.47   30/30
  15% production    +54.90  3.81   -23.38    2.286    112 |      +34.24  7.09   30/30
```

Sub-period split — an edge that only exists in one half is not an edge:

```text
 keep scheme          2021-01..2023-07     2023-07..2026-06
-----------------------------------------------------------
  35% legacy          +32.57 (sd  0.7)     +63.16 (sd  0.4)
  35% prev-bands      +38.40 (sd  1.1)     +71.67 (sd  2.3)
  35% production      +36.82 (sd  0.8)     +70.69 (sd  2.5)
  25% legacy          +38.04 (sd  1.1)     +64.02 (sd  4.9)
  25% prev-bands      +38.23 (sd  2.9)     +80.05 (sd  4.5)
  25% production      +35.20 (sd  0.7)     +78.17 (sd  3.1)
  15% legacy          +49.57 (sd  1.8)     +62.93 (sd  1.5)
  15% prev-bands      +39.57 (sd  2.2)     +89.22 (sd  2.4)
  15% production      +39.37 (sd  2.7)     +63.36 (sd  7.0)
```

MIN_RANKING gate sweep — each gate against a random gate keeping the same count:

```text
scheme       gate   kept  keep%    CAGR%   MaxDD%  Sortino  taken |  null CAGR%    sd   beats
---------------------------------------------------------------------------------------------
legacy          0   1415 100.0%   +40.77   -25.22    1.835    145 |           —     —     n/a
legacy         20   1402  99.1%   +40.30   -25.22    1.820    145 |      +40.47  0.76    9/30
legacy         30   1239  87.6%   +44.07   -25.57    1.914    145 |      +38.63  3.17   30/30
legacy         40    995  70.3%   +42.42   -25.13    1.874    146 |      +36.48  4.08   27/30
legacy         42    935  66.1%   +43.22   -24.93    1.912    147 |      +35.19  5.53   28/30
legacy         44    874  61.8%   +45.12   -27.56    1.934    146 |      +36.42  4.06   30/30
legacy         46    828  58.5%   +44.42   -28.59    1.943    146 |      +34.97  4.88   30/30
legacy         50    775  54.8%   +45.13   -27.38    1.966    145 |      +36.62  5.49   28/30
legacy         60    492  34.8%   +39.98   -36.53    1.740    132 |      +34.80  5.33   24/30
prev-bands      0   1415 100.0%   +40.63   -23.42    1.838    144 |           —     —     n/a
prev-bands     20   1254  88.6%   +43.58   -23.85    1.909    144 |      +37.76  2.53   30/30
prev-bands     30   1005  71.0%   +45.25   -25.23    1.954    145 |      +35.77  4.29   29/30
prev-bands     40    707  50.0%   +44.81   -29.11    1.898    144 |      +37.47  5.12   28/30
prev-bands     42    646  45.7%   +48.11   -31.68    1.963    142 |      +35.08  6.45   30/30
prev-bands     44    595  42.0%   +47.24   -31.08    1.967    141 |      +32.98  4.96   30/30
prev-bands     46    586  41.4%   +47.24   -31.08    1.967    141 |      +35.20  5.51   29/30
prev-bands     50    489  34.6%   +57.90   -33.47    2.166    136 |      +33.82  5.51   30/30
prev-bands     60    405  28.6%   +58.24   -33.31    2.254    134 |      +33.11  5.86   30/30
production      0   1415 100.0%   +40.49   -24.17    1.833    144 |           —     —     n/a
production     20   1415 100.0%   +40.49   -24.17    1.833    144 |           —     —     n/a
production     30   1278  90.3%   +40.17   -24.62    1.807    143 |      +38.00  2.19   25/30
production     40    910  64.3%   +44.15   -27.71    1.906    144 |      +37.57  5.41   25/30
production     42    858  60.6%   +47.09   -25.96    1.970    144 |      +37.38  5.15   30/30
production     44    777  54.9%   +49.43   -29.33    2.033    145 |      +36.48  5.36   30/30
production     46    711  50.2%   +51.99   -31.09    2.097    142 |      +35.98  6.33   30/30
production     50    569  40.2%   +55.18   -32.35    2.171    138 |      +35.58  6.59   30/30
production     60    326  23.0%   +50.54   -26.77    2.182    123 |      +33.58  5.13   30/30
```

## s12 (%abv_SMA50 > 12%) — 2256 fillable signals (2256 raised, 0 with no entry bar inside the period)

Score distribution — the same gate keeps different fractions under each scheme:

```text
scheme       min  p25  p50  p75  max   mean  >=44 kept%
-------------------------------------------------------
legacy        17   32   41   57   97   45.3       44.6%
prev-bands    12   17   31   49  100   36.5       30.7%
production    20   29   38   50  100   41.4       36.4%
```

Matched selectivity — top K% by each scheme, so both arms choose from an identical number of candidates. The `taken` columns still differ: cash runs out on different days under each ordering, so the executed counts are an outcome, not a control.

```text
 keep scheme         CAGR%    sd   MaxDD%  Sortino  taken |  null CAGR%    sd   beats
-------------------------------------------------------------------------------------
  35% legacy        +50.38  1.05   -27.83    2.128    144 |      +36.12  7.33   28/30
  35% prev-bands    +48.76  0.91   -26.54    2.030    144 |      +35.97  7.08   30/30
  35% production    +52.31  1.28   -27.66    2.135    146 |      +33.83  6.87   30/30
  25% legacy        +53.10  1.33   -32.79    2.161    133 |      +34.93  5.74   30/30
  25% prev-bands    +54.87  1.15   -27.84    2.151    141 |      +35.80  5.64   30/30
  25% production    +57.65  1.17   -30.68    2.277    141 |      +35.31  7.39   30/30
  15% legacy        +51.69  1.90   -26.77    2.313    126 |      +32.45  5.70   30/30
  15% prev-bands    +59.42  1.28   -31.31    2.391    131 |      +31.98  6.42   30/30
  15% production    +52.42  1.90   -32.18    2.166    128 |      +31.49  5.41   30/30
```

Sub-period split — an edge that only exists in one half is not an edge:

```text
 keep scheme          2021-01..2023-07     2023-07..2026-06
-----------------------------------------------------------
  35% legacy          +42.02 (sd  2.3)     +60.81 (sd  1.1)
  35% prev-bands      +41.10 (sd  0.3)     +54.36 (sd  2.1)
  35% production      +43.55 (sd  0.1)     +54.47 (sd  1.2)
  25% legacy          +38.96 (sd  0.9)     +69.29 (sd  0.6)
  25% prev-bands      +47.20 (sd  0.9)     +75.82 (sd  0.5)
  25% production      +50.99 (sd  1.2)     +74.19 (sd  0.5)
  15% legacy          +39.84 (sd  1.5)     +67.43 (sd  2.9)
  15% prev-bands      +46.39 (sd  1.7)     +80.03 (sd  5.1)
  15% production      +35.52 (sd  1.1)     +65.38 (sd  0.6)
```

MIN_RANKING gate sweep — each gate against a random gate keeping the same count:

```text
scheme       gate   kept  keep%    CAGR%   MaxDD%  Sortino  taken |  null CAGR%    sd   beats
---------------------------------------------------------------------------------------------
legacy          0   2256 100.0%   +35.86   -23.21    1.855    145 |           —     —     n/a
legacy         20   2245  99.5%   +35.63   -23.21    1.847    145 |      +36.18  0.93    3/30
legacy         30   1944  86.2%   +40.94   -23.21    2.055    144 |      +38.21  3.08   24/30
legacy         40   1244  55.1%   +42.91   -23.51    1.947    144 |      +32.64  5.34   29/30
legacy         42   1120  49.6%   +40.16   -24.96    1.827    145 |      +32.68  5.62   27/30
legacy         44   1007  44.6%   +43.19   -24.39    1.909    147 |      +33.17  4.89   29/30
legacy         46    918  40.7%   +51.49   -26.50    2.192    147 |      +33.22  6.38   30/30
legacy         50    800  35.5%   +51.48   -27.82    2.164    145 |      +34.64  5.67   30/30
legacy         60    492  21.8%   +44.11   -37.01    1.903    134 |      +32.11  8.06   27/30
prev-bands      0   2256 100.0%   +40.80   -21.45    2.023    146 |           —     —     n/a
prev-bands     20   1679  74.4%   +36.81   -21.74    1.805    146 |      +34.33  4.38   22/30
prev-bands     30   1216  53.9%   +41.25   -25.23    1.857    145 |      +32.47  6.02   27/30
prev-bands     40    860  38.1%   +44.33   -25.70    1.922    143 |      +33.72  6.18   29/30
prev-bands     42    750  33.2%   +48.35   -26.85    2.012    144 |      +33.65  8.61   28/30
prev-bands     44    693  30.7%   +49.70   -26.07    2.063    144 |      +34.68  6.64   30/30
prev-bands     46    647  28.7%   +53.60   -27.82    2.159    144 |      +35.84  7.54   29/30
prev-bands     50    554  24.6%   +57.76   -27.23    2.230    141 |      +35.35  5.10   30/30
prev-bands     60    418  18.5%   +56.39   -32.69    2.103    133 |      +31.40  6.43   30/30
production      0   2256 100.0%   +41.56   -21.45    2.047    146 |           —     —     n/a
production     20   2256 100.0%   +41.56   -21.45    2.047    146 |           —     —     n/a
production     30   1667  73.9%   +38.49   -26.45    1.839    146 |      +36.07  4.25   20/30
production     40   1041  46.1%   +42.41   -28.25    1.863    146 |      +32.00  5.52   30/30
production     42    905  40.1%   +52.50   -27.11    2.137    146 |      +33.65  6.19   30/30
production     44    822  36.4%   +53.66   -27.98    2.165    146 |      +34.72  5.66   30/30
production     46    735  32.6%   +52.53   -27.48    2.151    145 |      +34.18  6.35   30/30
production     50    580  25.7%   +57.44   -30.37    2.272    141 |      +34.77  5.33   30/30
production     60    326  14.5%   +52.27   -26.77    2.199    125 |      +32.71  7.34   30/30
```
