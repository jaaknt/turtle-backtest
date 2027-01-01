# Baseline: `bk50d_s20_v3.0`

The reference for every comparison since 2027-01-01, and what the nightly scan stores. It replaced `bk50d_s20_v2.0`.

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

### Breakout

- Close above the highest close of the previous 50 days
- Close at least 20% above the 50-day average
- Volume that day below 2× its 50-day average
- RSI(14) of the previous day below 70
- Up less than 100% over the past year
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

| | v2.0 | v3.0 |
| --- | --- | --- |
| Size | Market cap of $1.5B today, 100,000 shares a day | Traded value at the time |
| Sectors | Without Communication Services, Real Estate and unknown ones | All |
| Company checks | Only shown | Both must pass |

## Result, 2016-01-04 to 2026-12-29

$30,000 at the start, 3% of the portfolio per trade, 0.25% cost per purchase and sale, idle cash earns nothing, 500 runs
with a random buying order. One-off calculation; no script in `scripts/` repeats it.

| | v3.0 | SPY |
| --- | --- | --- |
| Return a year, median | 20.2% (90% of runs: 18.2 to 21.4%) | 14.4% |
| Return a year over 12 start months in 2016, median | 19.5% | 14.5% |
| End value, median | $226,385 | $131,104 |
| Value at the end of 2025, median | $132,894 | $120,094 |
| Deepest fall, median | −47% | −34% |

There were 1,183 signals, 515 of them in 2020. The 1,030 finished trades made 51.7% on average (median 36.9%, 77%
winners), against 26.7% for SPY over the same days.

Until 2027-01-01 companies with a new SEC number were unknown for up to a year, or for good before the change. Linking the
old numbers (`turtlex/service/company_report_service.csv`) added 15 signals and took the return from 19.9% to 20.2% a year.

A daily range of at least 4% instead of 3% was tried and rejected before that: 13.3% a year, with 816 signals. The minimum of 100,000
shares a day made no difference.

Seven limits were checked on their own, by removing one and grouping the trades by its value
(`scripts/qullamaggie-cohorts-v3.py`): [price](qullamaggie-cohort-price-v3.md),
[daily range (ADR%)](qullamaggie-cohort-adr-v3.md), [ADR compression](qullamaggie-cohort-adr-compression-v3.md),
[RSI](qullamaggie-cohort-rsi-v3.md), [12-month return](qullamaggie-cohort-roc-v3.md),
[volume surge](qullamaggie-cohort-vol-surge-v3.md) and
[distance above the 50-day SMA](qullamaggie-cohort-pct-above-sma50-v3.md).

With and without delisted stocks, next to `bk50d_s12_v2.0`:
[delisted stocks](result-qullamaggie-delisted-v3.md). Both as a portfolio, with other sizes, paces and exits:
[portfolio](result-qullamaggie-portfolio-delisted-v3.md). Every entry rule with other limits:
[entry rules](result-qullamaggie-rules-delisted-v3.md).

The signals of each month and their mean return, next to v2.0: [signals by month](signals-by-month.md).

## Limits of this result

- **It is no proof.** Both company checks were chosen after seeing the results of these years. Only new signals can confirm
  them.
- **2026 provides most of the lead over SPY.** Without the five best stocks (BE, LITE, MU, AMC, SIG) it makes 15.9% a year.
- The fall of 47% was deeper than SPY's.
- The live scan gets new reports once a week, so for a few days it can still use a company's previous report. A stored
  signal stays when the newer report would have rejected it.

## Code

`turtlex/strategy/trading/qullamaggie.py` for the live scan and `turtlex/research/baseline.py` for studies and reports;
`tests/research/test_qullamaggie_parity.py` keeps them the same. `turtlex/research/qullamaggie.py` keeps the filters of
v2.0, which the studies with delisted stocks compare. Both need the reports of `download-sec-reports`.
