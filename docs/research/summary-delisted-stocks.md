# Summary: The Qullamaggie Rules With Delisted Stocks

Date: 2026-12-26, figures updated on 2026-12-28 after correcting the false prices and volumes of 713 more stocks

The earlier studies chose stocks by their market cap **today** and had no prices of delisted stocks, so most
companies that failed or shrank were missing. This page sums up what is left of the results without that error, and
gives a verdict on every rule. The figures come from four studies:

- [Baseline with and without delisted stocks](result-qullamaggie-delisted-v3.md). It was rerun on 2027-01-01 for v3.0, with
  prices to the end of 2026, so its figures for `bk50d_s12_v2.0` differ a little from those below. The original is in the git
  history, at commit `c047477`
- [Entry rules](result-qullamaggie-rules-delisted.md)
- [Ranking](result-qullamaggie-ranking-delisted.md)
- [Portfolio](result-qullamaggie-portfolio-delisted.md)

## Conclusion

**The evidence doesn't support expecting this strategy to beat SPY.** A portfolio run once through from 2010 to 2025
grew like this (medians of 120 runs, before costs and taxes; idle cash earns nothing):

| Version | Per year | Per year without 2020 | Deepest fall | Runs that beat SPY |
|---|---|---|---|---|
| Rules now: more than 12% above the 50-day average, ranking at least 44 | +7.0% | +5.3% | −61.4% | 0% |
| More than 20% above, ranking at least 44 | +10.7% | +9.3% | −52.3% | 0% |
| **More than 20% above, no ranking limit** | **+10.6%** | **+8.5%** | **−53.5%** | **0%** |
| SPY, dividends included | +13.9% | +13.6% | −33.7% | |

The third version is the simplest of the two best ones, not a strategy that works.

## The final test on 2010–2025

Added 2026-12-29. Five versions were tested once, by [rules fixed beforehand](test-rules.md) and with costs of 0.25% per
buy and sale. **None passed**, so by those rules the search on this data ends, the conclusion is to hold SPY, and
2001–2009 stays unused. Full result: [Do the ideas beat SPY?](result-beat-spy.md)

| Version | Lead over SPY per year | Periods ahead of SPY | Deepest fall |
|---|---|---|---|
| A: more than 20% above the 50-day average, no ranking, 366 days | −3.6 | 0 of 3 | −51.2% |
| B: A with a 25% trailing stop once up 25% | −0.6 | 1 of 3 | −39.0% |
| A with idle cash in SPY | −1.1 | 0 of 3 | −57.0% |
| **B with idle cash in SPY** | **+1.8** | **1 of 3** | **−46.8%** |
| D: 30 stocks with the best momentum, monthly | −1.4 | 0 of 3 | −45.0% |

The best one owes its lead to 2021–2025, and has almost none (+0.1) without its best year, 2025. Its 90%
range is −5.0 to +8.6 points.

## Does each filter help to beat SPY?

Added 2026-12-29. Every filter was removed on its own, at 12% with the ranking limit and at 20% without it, and judged by the
trades' lead over SPY. Full result: [Which entry filters help to beat SPY?](result-qullamaggie-filter-check.md)

| Filter | Lead lost without it, 12% / 20% | Verdict |
|---|---|---|
| Distance over the 50-day average | 0.0 / 9.1 | Helps; at 12% the ranking limit hides it |
| Ranking at least 44 | 4.6 / not used | Helps per trade at 12%, but the portfolio does better without it |
| SPY over its 200-day average | 2.3 / 2.9 | Helps per trade, but the portfolio does better without it |
| ADR(10) / ADR(50) below 90% | 2.7 / 5.8 | Helps at 20%, unclear at 12% |
| ADR at least 3% | 0.2 / 0.7 | Hardly matters |
| RSI below 70 | 1.8 / 4.1 | Unclear |
| 50-day high | 2.9 / 2.6 | Unclear; 20, 100 and 252 days are not better |
| 12-month return below 100% | 2.1 / 3.4 | Unclear |
| Volume below 2 times its average | 1.0 / 1.5 | Unclear |
| 30-day cooldown | −1.6 / −3.2 | No use per trade; without it the same stock is bought again and again |
| Price $5 to $250 | −0.5 / −0.4 | No use |
| 100K shares a day | 0.0 / 0.0 | No use: the traded-value limit already covers it |

**Dropping the three useless filters doesn't help.** The portfolio's lead over SPY, after costs and with idle cash in SPY, goes
from −6.4 to −8.0 points a year at 12%, and from −0.8 to −1.7 at 20%. None of the 35 single changes reaches the pass mark of
+2 points; the best two get +0.6.

## How far off the published figures are

`bk50d_s12_v2.0`, ranking at least 44:

| Period | Mean trade, published stocks | Mean trade, with delisted | SPY over the same days | Portfolio a year, published | Portfolio a year, with delisted | SPY a year |
|---|---|---|---|---|---|---|
| 2010–2015 | +20.3% | +5.1% | +10.9% | +14.0% | +1.7% | about +13% |
| 2016–2020 | +58.9% | +49.4% | +27.6% | +35.8% | +3.2% | about +16% |
| 2021–2025 | +49.7% | +23.0% | +17.1% | +56.3% | +8.9% | about +13% |

The two portfolio columns differ for two reasons. With delisted stocks, the same single run gives +3.0%, +14.4% and
+27.4%. The rest is luck: that run starts on the first trading day of the period, while the last column but one is
the median over 12 start months and 10 random buying orders.

The mean trade beats SPY in two periods, but only because of 2020 and 2025: without 2020, the trades of 2016–2020
trail SPY by 5.4 points.

## Verdict per rule

A rule changes only if another version is better in all three periods, **and** the 90% range of the difference
excludes 0. Without the second condition, versions that differ only by luck would pass: 46 were tried.

| Rule now | Verdict | Why |
|---|---|---|
| Market cap at least $1.5B today | **Drop** in studies | Knows the future. Replaced by a traded value of at least $10M / $12M / $15M a day at the time (from 2010 / 2016 / 2021) |
| More than 12% above the 50-day average | **Change to 20%** | +3.0 points per trade (+0.7 to +5.1), better in all three periods |
| Ranking at least 44 | **Drop, together with the change to 20%** | At 20% the limit adds nothing reliable: without it 0.0 points per trade (−2.0 to +2.0). At 12% it must stay, since dropping it costs 5.6 points: there it acts as a hidden distance rule |
| Best ranking first | **Drop** | A portfolio that buys in random order does as well; without 2020 the ranking doesn't sort the trades of a month |
| Average volume at least 100K shares | **Keep**, but count the shares really traded in studies | The stored volume is adjusted for later splits, so it knows which stocks later merged their shares. This also makes limits of 500K and 1M look better than they are |
| RSI below 70 | Keep | No other limit is reliably better |
| Daily range (ADR) at least 3% | Keep | No other limit is reliably better |
| ADR(10) / ADR(50) below 90% | Keep | Dropping it costs 3.6 points. Below 70% now passes (+13.0 points, +1.1 to +19.4), but two periods have only 55 and 84 trades, too few to rely on |
| 12-month return below 100% | Keep | No other limit is reliably better |
| Volume below 2 times its average | Keep | Dropping it costs 1.1 points, but the range includes 0 |
| Price $5 to $250 | Keep | No other limit is reliably better |
| SPY above its 200-day average | Keep | 250 days was better in all three periods, but only by 0.6 points, and the range includes 0 |
| Hold 366 days | Keep | None of 11 other exits passes. The one that did before the corrections, at 20% without a ranking limit (sell on a 25% fall from the peak once a trade is up 25%), beats SPY by only 0.4 points a year instead of 1.5, and no longer in all three periods |
| 3% of the portfolio per trade | Keep | 2% to 10% tried, none reliably better |
| No limit on new trades a month | Keep | 2 to 10 a month tried, none reliably better |

"Keep" means that nothing better was found, not that the rule is proven.

Both changes together, compared with the rules now:

- **Per trade:** +3.0 points (−0.3 to +6.1, so the range includes 0), better in two of three periods by mean trade and in all three by Sortino.
- **Portfolio:** +3.6 points a year (+0.6 to +6.4), better in all three periods.

## Not rechecked

- **Never varied with delisted stocks:** the entry at the next open.
- **Sectors:** delisted stocks have no sector in the database, so these studies include all sectors.
- **Market cap:** needs the market cap of the time, which the database doesn't have.
- **Still with today's stocks, so too optimistic in level:** the limit order, fill rate, monthly, long-term, relax
  sweep and ranking weight studies.

## Limits of these results

- No costs, taxes or slippage; real results would be somewhat worse.
- The versions were picked on the same years they are measured on, so the best one probably looks better than it is.
- False prices and volumes of about 810 stocks were corrected, 713 of them after a check of all stocks from 2000 on.
  Smaller errors may remain.

## Recommendation

1. **Stop tuning these rules.** More versions would mostly find luck.
2. **Use the stocks with delisted ones included for every new study**, and compare portfolios by the median of many
   runs, never by one run.
3. **Don't buy fundamentals data for this strategy.** For a different idea it can still be worth it.
4. **Don't trade the signals expecting to beat SPY.**

On 2026-12-29 the live scan, the strategy's default and the baseline moved to more than 20% above the 50-day average
without a ranking limit (`bk50d_s20_v2.0`). It is the better of the two, not a strategy that beats SPY. "Rules now" on this
page and in the studies means the rules until then.

On 2027-01-01 the baseline moved on to `bk50d_s20_v3.0`, which adds two checks of the company and chooses
stocks by their traded value at the time, and then to `bk50d_s20_v3.1`, which also needs 1M shares a day,
`bk50d_s20_v3.2`, which drops the limit on the 12-month return, `bk50d_s20_v3.3`, which needs twice the traded value instead
of 1M shares, and `bk50d_s20_v3.4`, which needs a 20-day instead of a 50-day high and has no price limit. On 2027-01-02
[`bk50d_s20_v3.5`](baseline-v3.md) added a limit of 200% on the 12-month return.
