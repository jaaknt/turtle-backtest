# Qullamaggie Relax Sweep — bk50d_s20_v2.0 / 366d

Run date: 2026-12-25 21:00:05 Tallinn time

## Configuration

| Parameter | Value |
|---|---|
| Eval period | 2015-01-01 – 2026-06-26 |
| Hold | 366d (calendar); entries without 366d of forward data skipped |
| Baseline | bk50d_s20_v2.0: 50d-high breakout, close >20% above SMA50, next-day adjusted-open entry |
| Baseline fixed filters | roc_12m<100%, vol_surge<2.0x, RSI<70, ADR>=3.0%, ADR_change<90%, SPY>200d SMA, close>$5&<$250, avg_vol>=100K, cooldown 30d, mcap>=1.5B excl Comm/RE |
| Ranking gate | QullamaggieRanking >= 44, applied to every variant including baseline |
| Signal layer | turtlex/research/qullamaggie.py (parity-tested against QullamaggieStrategy) |
| Universe note | companies with a NULL sector are excluded from every variant, matching the production universe; the pre-migration run of this study admitted them, so the baseline row is not comparable with earlier versions of this document |
| Variants | each relaxes exactly one dimension (see table) |
| Combo selection | variants with Sortino AND Mean% >= 95% of baseline, ranked by F/mo; top-2 and top-3 combined (qualified: sma16, p2, p3, cd15, sect+CommRE, adr2.5) |
| Universe load | mcap >= 1.0B, all sectors (variant filters applied per run) |

Variant key: `cd15` cooldown 30→15d; `p3` min price $5→$3; `mcap1.0B` market-cap floor $1.5B→$1.0B; `sect+CommRE` re-admit Communication Services/Real Estate; `p2` min price $5→$2; `sma16`/`sma12` close-above-SMA50 threshold 20%→16%/12%; `adr2.5` ADR%(20) floor 3.0%→2.5%.

## Results

```text
Variant                                   N   F/mo   Win%    Mean%     Med%  Sortino      PF   MaxDD%
─────────────────────────────────────────────────────────────────────────────────────────────────────
baseline (bk50d_s20_v2.0)              1517   11.1   75.1   +56.17   +40.74    3.375    9.33    37.42
p2                                     1666   12.2   75.1   +62.09   +40.78    3.612    9.96    38.31
cd15                                   1627   11.9   75.2   +56.41   +40.05    3.394    9.39    37.45
adr2.5                                 1523   11.1   75.1   +56.09   +40.70    3.375    9.33    37.39
sect+CommRE                            1621   11.8   75.2   +55.77   +40.66    3.357    9.30    37.39
p3                                     1629   11.9   75.0   +57.51   +40.34    3.346    9.30    38.08
sma16                                  1695   12.4   74.0   +56.22   +38.48    3.281    8.95    37.89
sma12                                  1761   12.9   73.4   +55.48   +37.75    3.130    8.48    38.31
mcap1.0B                               1743   12.7   72.6   +54.42   +38.69    3.075    8.15    38.30
combo(sma16+p2)                        1894   13.8   73.8   +61.86   +38.48    3.504    9.49    38.86
combo(sma16+p2+p3)                     1841   13.4   73.8   +57.90   +37.83    3.276    8.96    38.58
combo(p2+cd15)                         1791   13.1   75.2   +62.11   +40.27    3.612    9.99    38.33
combo(p2+cd15+adr2.5)                  1797   13.1   75.3   +62.07   +40.05    3.616   10.01    38.31
```

## F/mo gain per unit of Sortino given up

- `p2` — ΔF/mo +1.1, ΔSortino +0.237, ΔMean% +5.92pp → Sortino cost: none (improved)
- `cd15` — ΔF/mo +0.8, ΔSortino +0.019, ΔMean% +0.24pp → Sortino cost: none (improved)
- `adr2.5` — ΔF/mo +0.0, ΔSortino +0.000, ΔMean% -0.07pp → Sortino cost: none (improved)
- `sect+CommRE` — ΔF/mo +0.8, ΔSortino -0.018, ΔMean% -0.40pp → F/mo gain per unit Sortino lost: 41.3
- `p3` — ΔF/mo +0.8, ΔSortino -0.030, ΔMean% +1.35pp → F/mo gain per unit Sortino lost: 27.6
- `sma16` — ΔF/mo +1.3, ΔSortino -0.094, ΔMean% +0.05pp → F/mo gain per unit Sortino lost: 13.8
- `sma12` — ΔF/mo +1.8, ΔSortino -0.245, ΔMean% -0.68pp → F/mo gain per unit Sortino lost: 7.3
- `mcap1.0B` — ΔF/mo +1.6, ΔSortino -0.300, ΔMean% -1.75pp → F/mo gain per unit Sortino lost: 5.5

## Caveats

- Same survivorship/static-market-cap caveats as the v4 backtest (see docs/research/archive-v2/result-qullamaggie-backtest-v4.md Findings). The `mcap1.0B` and `p3` variants lean harder on the static market-cap snapshot: smaller/cheaper names that later grew into the snapshot are over-represented, so treat their gains as a ceiling.
- The 2015-2026 window differs from the headline 2021-2026 eval; absolute Sortino/Mean% levels are not directly comparable across the two docs — compare variants against the baseline row of THIS table.
- Single 366d hold only; relaxations may rank differently at 91d/184d.
