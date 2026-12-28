# Test rules

**Status: approved 2026-12-29**, before any of the runs below. Nothing here changes after a result has been
seen. A mistake found later is corrected in a dated note at the end, and every run it affects is repeated.

## Goal

Beat SPY with dividends, after costs, with money that could really have been invested that way.

## What has been seen already

- **2010–2025 is well used.** More than 46 versions were tried on it, and ideas A, B and C come from those
  results. A good result there is a reason to test further, not proof.
- **2001–2009 is only partly unseen.** Archived studies ran the old rules, without delisted stocks, on 2007–2009,
  and some covered 2006 or went back to 2001. The ideas below have not been run there, nor has any study with delisted
  stocks. No result from before 2010 is looked at until step 5.
- **Luck is large.** If a portfolio's year typically differs from SPY's by 12 points (an assumption), a 16-year
  average is still uncertain by about ±5 points a year. A lead of 2 points can be luck, which is
  why one number is not enough to pass.

## Data

- All stocks of `turtlex/research/traded_universe.py`: delisted ones included, price corrections applied.
- Median traded value over the last 50 days of at least $10M from 2010, $12M from 2016 and $15M from 2021.
- Before 2010: at least **$5M**. That gives about 1,400 stocks a day on average, as many as the $10M limit gives in
  2010–2015. It was chosen from stock counts alone.
- Periods: 2010–2015, 2016–2020, 2021–2025. Portfolios are valued at the end of the period.
- The last test covers **2001–2009**, not 2000–2009: prices start in January 2000 and a 12-month return needs a year
  of them.

## Money, costs and fills

| Item | Rule |
| --- | --- |
| Start | $30,000, no borrowing |
| Costs | 0.25% of the amount on every buy and every sale, covering fee, spread and a worse fill |
| Cost check | the same runs at 0.50%; reported, not part of the pass mark |
| Buys and sales | at the next day's open after the close that decides them |
| Delisted while held | sold at the last price in the data |
| Idle cash | earns nothing, except in idea C |
| SPY | dividends included, same days, one buy at the same cost |
| Taxes, currency exchange | left out for both sides |

## The ideas

| | Idea | Definition |
| --- | --- | --- |
| A | Reference | `bk50d_s20_v2.0` without the ranking: more than 20% above the 50-day average, all other entry filters unchanged, 3% of the portfolio per trade, random order, held 366 calendar days |
| B | Trailing stop | A, but once a close is 25% above the entry price, sell after a close 25% below the highest close since entry; still sold after 366 days |
| C | Idle cash in SPY | A and B again, with all idle cash in SPY; SPY is sold to pay for each new trade, at the same costs |
| D | Plain momentum | see below |

That makes five versions: A, B, A+C, B+C and D.

**D, once a month:**

1. Take the stocks that meet the traded-value limit, cost more than $5 and have 252 days of prices.
2. Leave out the 30% with the highest ADR(50).
3. Rank the rest by the average of two ranks: 6-month and 12-month return, both without the latest month.
4. Hold 30 stocks, each bought with 1/30 of the portfolio. Sell a stock when it leaves the best 60, and buy the
   highest-ranked one not yet held. No market filter and no stop.

**Similar settings**, one change at a time:

| Version | Settings |
| --- | --- |
| A, A+C | 16% and 24% above the average |
| B, B+C | the same two; stop 20% and 30%; stop starting at +15% and +35% |
| D | 20 and 50 stocks (sold outside the best 40 and 100); only 6-month and only 12-month return; the most volatile 20% and 40% left out |

They only show whether the main setting is a lucky one. A similar setting that does better **does not replace it**.

## Measurement

- A, B and C: 120 runs per version and period, 12 start months with 10 random orders each.
- D has no random order: 48 runs, 12 start months with trading on the 1st, 6th, 11th or 16th trading day of the month.
- The result is the median run's yearly growth minus SPY's over the same days.
- Also reported: deepest fall, Sortino, trades per year, share of money invested, and the 90% range from draws of
  whole months.

**Compared with:**

- **SPY**, which decides.
- **Random stocks**, run through the same portfolio, costs and exits. For A, B and C each signal is replaced by a
  stock of similar ADR from the same day; for D the 30 stocks are drawn from those left after step 2. This shows
  whether the choice of stocks adds anything beyond taking more risk.
- **Momentum ETFs**, MTUM from 2013 and PDP from 2007. Reported only, over the years they existed. If one does as
  well as our version, buying it is the simpler choice.

## Pass mark on 2010–2025

A version passes only if all six hold, after costs:

1. At least **2 points a year** better than SPY over the whole period.
2. Better than SPY in at least 2 of the 3 periods.
3. Still better than SPY without its best year, meaning the calendar year with the largest lead.
4. At least 75% of the runs beat SPY.
5. Every similar setting beats SPY, and their median lead is at least 1 point a year.
6. Better than the random stocks over the whole period.

The deepest fall is reported but does not decide, because the goal is to beat SPY.

## What happens next

- **None passes:** the search on this data ends, and the conclusion is to hold SPY. No sixth idea and no changed
  setting. A new idea needs new written rules and has to count these tests among its attempts.
- **One or more pass:** only the one with the largest lead over SPY goes on to step 5.

**Step 5, one run on 2001–2009**, with settings, costs and measurement unchanged. It passes if it is at least 2 points a
year better than SPY and better than the random stocks. 2001–2005 and 2006–2009 are also shown separately, because
the later years are the ones partly seen. If it fails, it is dropped, not adjusted.

**On paper from January 2027**, for at least 12 months. One year is too short to prove a lead over SPY. It checks
that signals arrive on time, that fills match the assumed costs, and that the trades are the ones the test would make.

## Details settled before the first run

Added 2026-12-29, after the approval and before any run. They fill gaps in the rules and change none of them.

- **Value of a portfolio:** trades are sized on its value at the same open they are made at. Sales come first.
- **A, B and C, too little cash:** a signal that can't be paid for in full, costs included, is skipped.
- **D, too little cash:** the stocks to buy share what there is equally, never more than 1/30 of the portfolio each.
- **D, a stock that no longer qualifies** in steps 1 or 2 counts as outside the best 60 and is sold.
- **D, delisted while held:** its money waits in cash until the next monthly trading day.
- **Returns in D** end 21 trading days before the ranking day and start 126 and 252 trading days before it.
- **Random stocks for A, B and C:** one of the 50 stocks nearest in ADR(50) to the signal's stock, among those that meet
  the traded-value limit and cost $5 to $250 that day. Each of the 10 orders has its own draw.
- **Random stocks for D:** each month as many are sold as D sells, those that no longer qualify first and the rest by lot.
  Otherwise the comparison would differ in trading costs as well.
- **Best year:** the calendar year in which the median run's lead over SPY is largest.
