# Baseline: `bk50d_s20_v3.5`

The reference for every comparison since 2027-01-02, and what the nightly scan stores. It replaced five versions that were
the baseline for a day or less:

- `bk50d_s20_v3.0`
- `bk50d_s20_v3.1`, which added a minimum of 1,000,000 shares traded a day
- `bk50d_s20_v3.2`, which dropped the rule that a stock must be up less than 100% over the past year
- `bk50d_s20_v3.3`, which has one size filter instead of two: no minimum of shares, but twice the traded value
- `bk50d_s20_v3.4`, which has no price limit and needs a 20-day instead of a 50-day high

v3.5 adds that a stock must be up less than 200% over the past year. Its name kept the `bk50d`.

## Rules

### Stock

- US common stock, listed or delisted, without the old tickers of renamed companies. No sector or market cap limit
- No limit on the price
- Median traded value over the previous 50 days of at least:

  | Signal date | Dollars a day |
  | --- | --- |
  | Until 2015 | $20M |
  | 2016–2020 | $24M |
  | From 2021 | $30M |

### Breakout

- Close above the highest close of the previous 20 days
- Close at least 20% above the 50-day average
- Volume that day below 2× its 50-day average
- RSI(14) of the previous day below 70
- Up less than 200% over the past year, so at least a year of prices (the nightly scan needs 300 trading days)
- Average daily range (high to low) over 20 days of at least 3%
- Average daily range over 10 days below 90% of that over 50 days

### Market

- SPY above its 200-day average

### Company

From the newest 10-Q or 10-K filed before the signal date and at most 135 days old

- Operating cash flow of the last 12 months above 0
- Share count up less than 5% over a year
- If either figure is unknown, there is no signal. That leaves out most foreign companies, which file neither report

### Repeats and trades

After a signal, the same stock can't give another for 30 days. A breakout of a company that fails the
checks is no signal, so it doesn't start the 30 days.

A trade is bought at the next day's open and held for 366 calendar days, or until the last price of a stock that stops
trading. There is no ranking limit; the ranking is only shown.

## Changes from v2.0

| | v2.0 | v3.0 | v3.1 | v3.2 | v3.3 | v3.4 | v3.5 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Size | Market cap of $1.5B today | $10M / $12M / $15M traded a day at the time | As v3.0 | As v3.0 | $20M / $24M / $30M | As v3.3 | As v3.3 |
| Shares a day | 100,000, adjusted for later splits | No limit | 1,000,000, as really traded | As v3.1 | No limit | No limit | No limit |
| Sectors | Without Communication Services, Real Estate and unknown ones | All | All | All | All | All | All |
| Company checks | Only shown | Both must pass | Both must pass | Both must pass | Both must pass | Both must pass | Both must pass |
| Return over the past year | Below 100% | Below 100% | Below 100% | No limit | No limit | No limit | Below 200% |
| Price | $5 to $250 | $5 to $250 | $5 to $250 | $5 to $250 | $5 to $250 | No limit | No limit |
| Close above the highest close of | 50 days | 50 days | 50 days | 50 days | 50 days | 20 days | 20 days |

## Result, 2016-01-04 to 2026-12-29

$30,000 at the start, 3% of the portfolio per trade, 0.25% cost per purchase and sale, idle cash earns nothing, 500 runs
with a random buying order. One-off calculation; no script in `scripts/` repeats it.

| | v3.5 | v3.4 | v3.3 | v3.2 | v3.1 | v3.0 | SPY |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Return a year, median | 28.9% | 26.7% | 26.1% | 23.6% | 21.0% | 20.2% | 14.4% |
| 90% of runs | 28.1 to 29.7% | 24.9 to 28.5% | 24.6 to 27.6% | 21.3 to 25.5% | 20.2 to 22.0% | 18.2 to 21.4% | |
| Return a year over 12 start months in 2016, median | 28.1% | 25.7% | 25.1% | 22.8% | 20.5% | 19.5% | 14.5% |
| End value, median | $486,014 | $404,435 | $384,452 | $306,476 | $243,500 | $226,385 | $131,104 |
| Value at the end of 2025, median | $274,143 | $256,371 | $252,366 | $225,187 | $148,718 | $132,894 | $120,094 |
| Deepest fall, median | −37% | −40% | −33% | −49% | −48% | −47% | −34% |
| Signals | 1,032 | 1,155 | 1,000 | 1,014 | 823 | 1,183 | |
| of them in 2020 | 398 | 408 | 364 | 365 | 340 | 515 | |
| Finished trades | 867 | 946 | 837 | 859 | 720 | 1,030 | |
| Their mean return | 55.1% | 52.2% | 52.1% | 54.0% | 56.1% | 51.7% | |
| SPY over the same days | 25.2% | 24.2% | 24.4% | 24.3% | 26.3% | 26.7% | |
| Their median return and winners | 36.4%, 75% | 33.7%, 73% | 33.7%, 74% | 37.0%, 75% | 39.0%, 78% | 36.9%, 77% | |

In the portfolio study, 2010–2025 in one go and without costs, v3.5 makes 16.9% a year, v3.4 17.1%, v3.3 17.5%, v3.2 15.6%, v3.1
11.4% and v3.0 10.3%, against 13.9% for SPY. Averaged over its three periods, v3.3 leads v3.2 by 0.7 points a year, with a 90% range of
−1.6 to +2.9.

### A 12-month return below 200%

From June 2026 to 2026-12-31 the signals of v3.4 lost 3.9% on average. Those of v3.0 to v3.2 gained 0.5 to 4.8%, and those of
v3.3 lost 0.7%. The worst large group was the 40 signals of stocks up 100% or more over the past year (−17%), so several limits
were tried. The last two columns are the return a year of the portfolio, 2016–2026 as above and 2010–2025 without costs. This was a
one-off calculation, so its figures can differ by 0.1 from the portfolio study, which has other random orders:

| | Signals since June 2026 and their mean | 2016–2026 | 2010–2025 |
| --- | --- | --- | --- |
| v3.4 | 131, −3.9% | 26.7% | 17.2% |
| **12-month return below 200%, as v3.5** | 115, +0.2% | 28.9% | 17.0% |
| 12-month return below 100% | | 22.9% | 12.6% |
| Price below $250 | | 26.8% | 17.9% |
| Both 200% and $250 | | 21.4% | 13.8% |
| 50-day high | | 25.0% | |

- **In 2010–2025 v3.5 is no better than v3.4.** The portfolio differs by −0.9 points a year, averaged over the three periods, with a
  90% range of −2.4 to +0.5. Most of its lead in 2016–2026 comes from 2026.
- In 2010–2025 a limit of 250% made 16.7% a year, one of 150% 15.2%. So a stricter limit than 200% costs return, and a looser one
  changes little.
- The mean trade of 2010–2025 is 0.7 points better than without a limit, averaged over the three periods, with a 90% range
  of −1.3 to +2.6.
- The signals since June 2026 have been open for half a year at most. A hold of 366 days can still change their order.

### No price limit and a 20-day high

2016–2026 as above, and 2010–2025 from the study of the entry rules. *Difference* is the
mean trade minus that of v3.3, averaged over the three periods, in points.

| | Signals 2016–2026 | Mean | Return a year | Deepest fall | Difference 2010–2025 | 90% range |
| --- | --- | --- | --- | --- | --- | --- |
| v3.3 | 1,000 | 52.1% | 26.1% | −33% | | |
| No price limit | 1,115 | 51.1% | 25.0% | −34% | −0.5 | −1.7 to +1.2 |
| **No price limit and a 20-day high, as v3.4** | 1,155 | 52.2% | 26.7% | −40% | 0.0 | −1.7 to +2.5 |
| v3.4 without one GME trade | 1,154 | 50.8% | 24.8% | −40% | | |

- **More signals, the same mean trade.** The added trades average 50%, those of v3.3 52%.
- **One trade makes the lead.** GME, bought on 2020-11-24, returned +1,304%. The 50-day high missed it. Without that trade
  v3.4 makes 24.8% a year, less than v3.3.
- **The deepest fall is larger**, 40% instead of 33%, with or without that trade.
- The price limit made no clear difference. Nearly all stocks it left out cost more than $250.

### One size filter instead of two

Traded value and shares a day mostly choose the same stocks (rank correlation 0.78). Each was tried alone, with a limit that
gives about as many trades as both together. This was a one-off calculation too. 2010–2025, finished trades:

| | Trades | Mean | Sortino | Sortino 2010–2015 / 2016–2020 / 2021–2025 |
| --- | --- | --- | --- | --- |
| Both, as v3.2 | 949 | 50.4% | 2.71 | 0.66 / 4.04 / 2.15 |
| **$20M / $24M / $30M, as v3.3** | 919 | 49.1% | 2.83 | 0.80 / 4.49 / 2.20 |
| At least $23.9M in all years | 949 | 47.8% | 2.67 | 0.92 / 4.49 / 1.92 |
| At least 1.25M shares | 957 | 49.5% | 2.60 | 0.73 / 3.94 / 2.00 |
| The old $10M / $12M / $15M alone | 1,354 | 45.1% | 2.32 | 0.48 / 3.87 / 1.54 |

The mean trade is no better than that of v3.2: averaged over the periods it is 0.3 points lower, with a 90% range of −2.8 to
+2.2. Limits from 1.5 to 2.5 times the old ones all make 26 to 29% a year in 2016–2026, so the result doesn't
depend on the exact limit. Higher ones have a better mean and Sortino, but far fewer trades: 450 at 5 times the old limits.

### Other rules tried

More RSI for calm stocks (up to 75 if the daily range over 10 days is below 80% of that over 50 days), with no price limit and a
50-day high, gave 1,265 signals in 2016–2026 with a mean trade of 50.9%. It wasn't chosen.

SPY above its 300-day instead of its 200-day average was tried and rejected: 16.6% a year on v3.0, and
14.7% on v3.1.

Until 2027-01-01 companies with a new SEC number were unknown for up to a year, or for good before the change. Linking the
old numbers (`turtlex/service/company_report_service.csv`) added 15 signals to v3.0 and took its return from 19.9% to 20.2% a year.

A daily range of at least 4% instead of 3% was tried on v3.0 and rejected before that: 13.3% a year, with 816 signals.
v2.0's minimum of 100,000 shares a day made no difference.

## Studies

Each was made for every version since v3.0. Seven limits were checked on their own, by removing one and
grouping the trades by its value (`scripts/qullamaggie-cohorts-v3.py`). The others compare the baseline with
`bk50d_s12_v2.0`, or change one entry rule at a time.

| Study | v3.5 | v3.4 | v3.3 | v3.2 | v3.1 | v3.0 |
| --- | --- | --- | --- | --- | --- | --- |
| Price | [v3.5](qullamaggie-cohort-price-v3.5.md) | [v3.4](qullamaggie-cohort-price-v3.4.md) | [v3.3](qullamaggie-cohort-price-v3.3.md) | [v3.2](qullamaggie-cohort-price-v3.2.md) | [v3.1](qullamaggie-cohort-price-v3.1.md) | [v3.0](qullamaggie-cohort-price-v3.md) |
| Daily range (ADR%) | [v3.5](qullamaggie-cohort-adr-v3.5.md) | [v3.4](qullamaggie-cohort-adr-v3.4.md) | [v3.3](qullamaggie-cohort-adr-v3.3.md) | [v3.2](qullamaggie-cohort-adr-v3.2.md) | [v3.1](qullamaggie-cohort-adr-v3.1.md) | [v3.0](qullamaggie-cohort-adr-v3.md) |
| ADR compression | [v3.5](qullamaggie-cohort-adr-compression-v3.5.md) | [v3.4](qullamaggie-cohort-adr-compression-v3.4.md) | [v3.3](qullamaggie-cohort-adr-compression-v3.3.md) | [v3.2](qullamaggie-cohort-adr-compression-v3.2.md) | [v3.1](qullamaggie-cohort-adr-compression-v3.1.md) | [v3.0](qullamaggie-cohort-adr-compression-v3.md) |
| RSI | [v3.5](qullamaggie-cohort-rsi-v3.5.md) | [v3.4](qullamaggie-cohort-rsi-v3.4.md) | [v3.3](qullamaggie-cohort-rsi-v3.3.md) | [v3.2](qullamaggie-cohort-rsi-v3.2.md) | [v3.1](qullamaggie-cohort-rsi-v3.1.md) | [v3.0](qullamaggie-cohort-rsi-v3.md) |
| 12-month return | [v3.5](qullamaggie-cohort-roc-v3.5.md) | [v3.4](qullamaggie-cohort-roc-v3.4.md) | [v3.3](qullamaggie-cohort-roc-v3.3.md) | [v3.2](qullamaggie-cohort-roc-v3.2.md) | [v3.1](qullamaggie-cohort-roc-v3.1.md) | [v3.0](qullamaggie-cohort-roc-v3.md) |
| Volume surge | [v3.5](qullamaggie-cohort-vol-surge-v3.5.md) | [v3.4](qullamaggie-cohort-vol-surge-v3.4.md) | [v3.3](qullamaggie-cohort-vol-surge-v3.3.md) | [v3.2](qullamaggie-cohort-vol-surge-v3.2.md) | [v3.1](qullamaggie-cohort-vol-surge-v3.1.md) | [v3.0](qullamaggie-cohort-vol-surge-v3.md) |
| Distance above the 50-day SMA | [v3.5](qullamaggie-cohort-pct-above-sma50-v3.5.md) | [v3.4](qullamaggie-cohort-pct-above-sma50-v3.4.md) | [v3.3](qullamaggie-cohort-pct-above-sma50-v3.3.md) | [v3.2](qullamaggie-cohort-pct-above-sma50-v3.2.md) | [v3.1](qullamaggie-cohort-pct-above-sma50-v3.1.md) | [v3.0](qullamaggie-cohort-pct-above-sma50-v3.md) |
| With and without delisted stocks | [v3.5](result-qullamaggie-delisted-v3.5.md) | [v3.4](result-qullamaggie-delisted-v3.4.md) | [v3.3](result-qullamaggie-delisted-v3.3.md) | [v3.2](result-qullamaggie-delisted-v3.2.md) | [v3.1](result-qullamaggie-delisted-v3.1.md) | [v3.0](result-qullamaggie-delisted-v3.md) |
| Portfolio, with other sizes, paces and exits | [v3.5](result-qullamaggie-portfolio-delisted-v3.5.md) | [v3.4](result-qullamaggie-portfolio-delisted-v3.4.md) | [v3.3](result-qullamaggie-portfolio-delisted-v3.3.md) | [v3.2](result-qullamaggie-portfolio-delisted-v3.2.md) | [v3.1](result-qullamaggie-portfolio-delisted-v3.1.md) | [v3.0](result-qullamaggie-portfolio-delisted-v3.md) |
| Every entry rule with other limits | [v3.5](result-qullamaggie-rules-delisted-v3.5.md) | [v3.4](result-qullamaggie-rules-delisted-v3.4.md) | [v3.3](result-qullamaggie-rules-delisted-v3.3.md) | [v3.2](result-qullamaggie-rules-delisted-v3.2.md) | [v3.1](result-qullamaggie-rules-delisted-v3.1.md) | [v3.0](result-qullamaggie-rules-delisted-v3.md) |

The signals of each month and their mean return, still for v3.4, next to v2.0: [signals by month](signals-by-month.md).

## Limits of this result

- **It is no proof.** Both company checks, the traded value limits, the 20-day high and the limit on the past year's return
  were chosen, and the price limit dropped, after seeing the results of these years. Only new signals can confirm them.
- **A few years and stocks provide much of the lead over SPY.** At the end of 2025 it was $154,000, at the end of 2026 $355,000.
  Without the five best stocks (GME, BE, LITE, SMCI, MU) it makes 21.2% a year.
- The fall of 37% was deeper than SPY's 34%. That of v3.3 was 33% and that of v3.2 49%, with mostly the same trades.
- The traded value uses prices adjusted for splits and dividends, so dividends paid after a signal lower it. Past signals of
  some stocks that pay dividends are missing, while a live scan would have found them.
- The simulations buy fractions of a share. `portfolio-runner` buys whole shares, so it skips a stock that costs more than the
  size of one position, which the price limit of $250 had prevented.
- The live scan gets new reports once a week, so for a few days it can still use a company's previous report. A stored
  signal stays when the newer report would have rejected it.

## Code

`turtlex/strategy/trading/qullamaggie.py` for the live scan and `turtlex/research/baseline.py` for studies and reports;
`tests/research/test_qullamaggie_parity.py` keeps them the same. `turtlex/research/qullamaggie.py` keeps the filters of
v2.0, which the studies with delisted stocks compare. Both need the reports of `download-sec-reports`.
