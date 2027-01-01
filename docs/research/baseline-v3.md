# Baseline: `bk50d_s20_v3.2`

The reference for every comparison since 2027-01-01, and what the nightly scan stores. It replaced two versions that were
the baseline for a few hours that day: `bk50d_s20_v3.0`, and `bk50d_s20_v3.1`, which added the minimum of shares traded a
day. v3.2 is v3.1 without the rule that a stock must be up less than 100% over the past year.

## Rules

### Stock

- US common stock, listed or delisted, without the old tickers of renamed companies. No sector or market cap limit
- Price above $5 and below $250 (not adjusted)
- Median traded value over the previous 50 days of at least:

  | Signal date | Dollars a day |
  | --- | --- |
  | Until 2015 | $10M |
  | 2016–2020 | $12M |
  | From 2021 | $15M |

- Average of at least 1,000,000 shares traded a day over the previous 20 days, as really traded at the time. The stored
  volume counts shares after later splits, which would know the future. The splits are read from jumps of 20% or more
  in the ratio of adjusted to raw close; smaller ones are dividends and don't count

### Breakout

- Close above the highest close of the previous 50 days
- Close at least 20% above the 50-day average
- Volume that day below 2× its 50-day average
- RSI(14) of the previous day below 70
- At least a year of prices (the nightly scan needs 300 trading days), but no limit on the return over that year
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

| | v2.0 | v3.0 | v3.1 | v3.2 |
| --- | --- | --- | --- | --- |
| Size | Market cap of $1.5B today | Traded value at the time | As v3.0 | As v3.0 |
| Shares a day | 100,000, adjusted for later splits | No limit | 1,000,000, as really traded | As v3.1 |
| Sectors | Without Communication Services, Real Estate and unknown ones | All | All | All |
| Company checks | Only shown | Both must pass | Both must pass | Both must pass |
| Return over the past year | Below 100% | Below 100% | Below 100% | No limit |

## Result, 2016-01-04 to 2026-12-29

$30,000 at the start, 3% of the portfolio per trade, 0.25% cost per purchase and sale, idle cash earns nothing, 500 runs
with a random buying order. One-off calculation; no script in `scripts/` repeats it.

| | v3.2 | v3.1 | v3.0 | SPY |
| --- | --- | --- | --- | --- |
| Return a year, median | 23.6% (90% of runs: 21.3 to 25.5%) | 21.0% (20.2 to 22.0%) | 20.2% (18.2 to 21.4%) | 14.4% |
| Return a year over 12 start months in 2016, median | 22.8% | 20.5% | 19.5% | 14.5% |
| End value, median | $306,476 | $243,500 | $226,385 | $131,104 |
| Value at the end of 2025, median | $225,187 | $148,718 | $132,894 | $120,094 |
| Deepest fall, median | −49% | −48% | −47% | −34% |
| Signals | 1,014 | 823 | 1,183 | |
| of them in 2020 | 365 | 340 | 515 | |
| Finished trades | 859 | 720 | 1,030 | |
| Their mean return | 54.0% | 56.1% | 51.7% | 24.3%, 26.3% and 26.7% over the same days |
| Their median return and winners | 37.0%, 75% | 39.0%, 78% | 36.9%, 77% | |

In the portfolio study, 2010–2025 in one go and without costs, v3.2 makes 15.6% a year, v3.1 11.4% and v3.0 10.4%, against
13.9% for SPY. Averaged over its three periods, v3.2 leads v3.1 by 2.6 points a year, with a 90% range of −0.0 to +5.3, and
v3.1 leads v3.0 by 0.1 points, −2.1 to +2.2.

Without the limit on the past year's return the average trade is no better: 54.0% instead of 56.1%. The portfolio gains because
191 more signals leave less cash idle, 23% instead of 32% in a typical run.

SPY above its 300-day instead of its 200-day average was tried at the same time and rejected: 16.6% a year on v3.0, and
14.7% together with the share limit.

Until 2027-01-01 companies with a new SEC number were unknown for up to a year, or for good before the change. Linking the
old numbers (`turtlex/service/company_report_service.csv`) added 15 signals to v3.0 and took its return from 19.9% to 20.2% a year.

A daily range of at least 4% instead of 3% was tried on v3.0 and rejected before that: 13.3% a year, with 816 signals.
v2.0's minimum of 100,000 shares a day made no difference.

## Studies

Each was made for every version since v3.0. Seven limits were checked on their own, by removing one and
grouping the trades by its value (`scripts/qullamaggie-cohorts-v3.py`). The others compare the baseline with
`bk50d_s12_v2.0`, or change one entry rule at a time.

| Study | v3.2 | v3.1 | v3.0 |
| --- | --- | --- | --- |
| Price | [v3.2](qullamaggie-cohort-price-v3.2.md) | [v3.1](qullamaggie-cohort-price-v3.1.md) | [v3.0](qullamaggie-cohort-price-v3.md) |
| Daily range (ADR%) | [v3.2](qullamaggie-cohort-adr-v3.2.md) | [v3.1](qullamaggie-cohort-adr-v3.1.md) | [v3.0](qullamaggie-cohort-adr-v3.md) |
| ADR compression | [v3.2](qullamaggie-cohort-adr-compression-v3.2.md) | [v3.1](qullamaggie-cohort-adr-compression-v3.1.md) | [v3.0](qullamaggie-cohort-adr-compression-v3.md) |
| RSI | [v3.2](qullamaggie-cohort-rsi-v3.2.md) | [v3.1](qullamaggie-cohort-rsi-v3.1.md) | [v3.0](qullamaggie-cohort-rsi-v3.md) |
| 12-month return | [v3.2](qullamaggie-cohort-roc-v3.2.md) | [v3.1](qullamaggie-cohort-roc-v3.1.md) | [v3.0](qullamaggie-cohort-roc-v3.md) |
| Volume surge | [v3.2](qullamaggie-cohort-vol-surge-v3.2.md) | [v3.1](qullamaggie-cohort-vol-surge-v3.1.md) | [v3.0](qullamaggie-cohort-vol-surge-v3.md) |
| Distance above the 50-day SMA | [v3.2](qullamaggie-cohort-pct-above-sma50-v3.2.md) | [v3.1](qullamaggie-cohort-pct-above-sma50-v3.1.md) | [v3.0](qullamaggie-cohort-pct-above-sma50-v3.md) |
| With and without delisted stocks | [v3.2](result-qullamaggie-delisted-v3.2.md) | [v3.1](result-qullamaggie-delisted-v3.1.md) | [v3.0](result-qullamaggie-delisted-v3.md) |
| Portfolio, with other sizes, paces and exits | [v3.2](result-qullamaggie-portfolio-delisted-v3.2.md) | [v3.1](result-qullamaggie-portfolio-delisted-v3.1.md) | [v3.0](result-qullamaggie-portfolio-delisted-v3.md) |
| Every entry rule with other limits | [v3.2](result-qullamaggie-rules-delisted-v3.2.md) | [v3.1](result-qullamaggie-rules-delisted-v3.1.md) | [v3.0](result-qullamaggie-rules-delisted-v3.md) |

The signals of each month and their mean return, v3.0 next to v2.0: [signals by month](signals-by-month.md).

## Limits of this result

- **It is no proof.** Both company checks and the share limit were chosen, and the limit on the past year's return was
  dropped, after seeing the results of these years. Only new signals can confirm them.
- **A few years and stocks provide much of the lead over SPY.** At the end of 2025 it was $105,000, at the end of 2026 $175,000.
  Without the five best stocks (BE, LITE, SMCI, MU, AMC) it makes 17.5% a year.
- The fall of 49% was deeper than SPY's.
- The live scan gets new reports once a week, so for a few days it can still use a company's previous report. A stored
  signal stays when the newer report would have rejected it.

## Code

`turtlex/strategy/trading/qullamaggie.py` for the live scan and `turtlex/research/baseline.py` for studies and reports;
`tests/research/test_qullamaggie_parity.py` keeps them the same. `turtlex/research/qullamaggie.py` keeps the filters of
v2.0, which the studies with delisted stocks compare. Both need the reports of `download-sec-reports`.
