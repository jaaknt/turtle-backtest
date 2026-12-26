# Summary: The Qullamaggie Rules With Delisted Stocks

Date: 2026-12-26

The earlier studies chose stocks by their market cap **today** and had no prices of delisted stocks, so most
companies that failed or shrank were missing. This page sums up what is left of the results without that error, and
gives a verdict on every rule. The figures come from four studies:

- [Baseline with and without delisted stocks](result-qullamaggie-delisted.md)
- [Entry rules](result-qullamaggie-rules-delisted.md)
- [Ranking](result-qullamaggie-ranking-delisted.md)
- [Portfolio](result-qullamaggie-portfolio-delisted.md)

## Conclusion

**The evidence doesn't support expecting this strategy to beat SPY.** A portfolio run once through from 2010 to 2025
grew like this (medians of 120 runs, before costs and taxes; idle cash earns nothing):

| Version | Per year | Per year without 2020 | Deepest fall | Runs that beat SPY |
|---|---|---|---|---|
| Rules now: more than 12% above the 50-day average, ranking at least 44 | +7.1% | +5.2% | −60.9% | 0% |
| More than 20% above, ranking at least 44 | +9.9% | +8.7% | −51.4% | 0% |
| **More than 20% above, no ranking limit** | **+10.5%** | **+8.2%** | **−53.7%** | **0%** |
| SPY, dividends included | +13.9% | +13.6% | −33.7% | |

The third version is the best one of the rules, not a strategy that works.

## How far off the published figures are

`bk50d_s12_v2.0`, ranking at least 44:

| Period | Mean trade, published stocks | Mean trade, with delisted | SPY over the same days | Portfolio a year, published | Portfolio a year, with delisted | SPY a year |
|---|---|---|---|---|---|---|
| 2010–2015 | +20.3% | +5.3% | +11.0% | +14.0% | +2.4% | about +13% |
| 2016–2020 | +58.9% | +47.7% | +27.4% | +35.8% | +2.3% | about +16% |
| 2021–2025 | +49.7% | +22.5% | +17.0% | +56.3% | +8.3% | about +13% |

The two portfolio columns differ for two reasons. With delisted stocks, the same single run gives +3.0%, +13.6% and
+28.3%. The rest is luck: that run starts on the first trading day of the period, while the last column but one is
the median over 12 start months and 10 random buying orders.

The mean trade beats SPY in two periods, but only because of 2020 and 2025: without 2020, the trades of 2016–2020
trail SPY by 7.5 points.

## Verdict per rule

A rule changes only if another version is better in all three periods, **and** the 90% range of the difference
excludes 0. Without the second condition, versions that differ only by luck would pass: 46 were tried.

| Rule now | Verdict | Why |
|---|---|---|
| Market cap at least $1.5B today | **Drop** in studies | Knows the future. Replaced by a traded value of at least $10M / $12M / $15M a day at the time (from 2010 / 2016 / 2021) |
| More than 12% above the 50-day average | **Change to 20%** | The only entry rule that passes: +3.2 points per trade (+0.9 to +5.3) |
| Ranking at least 44 | **Drop, together with the change to 20%** | At 20% the limit adds nothing reliable: without it +0.1 points per trade (−1.8 to +2.2). At 12% it must stay, since dropping it costs 5.4 points: there it acts as a hidden distance rule |
| Best ranking first | **Drop** | A portfolio that buys in random order does as well; without 2020 the ranking doesn't sort the trades of a month |
| Average volume at least 100K shares | **Keep**, but count the shares really traded in studies | The stored volume is adjusted for later splits, so it knows which stocks later merged their shares. This also makes limits of 500K and 1M look better than they are |
| RSI below 70 | Keep | No other limit is reliably better |
| Daily range (ADR) at least 3% | Keep | No other limit is reliably better |
| ADR(10) / ADR(50) below 90% | Keep | Dropping it costs 4.1 points. Below 70% was better in all three periods, but the range includes 0 and two periods have fewer than 90 trades |
| 12-month return below 100% | Keep | No other limit is reliably better |
| Volume below 2 times its average | Keep | Dropping it costs 1.7 points |
| Price $5 to $250 | Keep | No other limit is reliably better |
| SPY above its 200-day average | Keep | 250 days was better in all three periods, but only by 0.6 points, and the range includes 0 |
| Hold 366 days | Keep | One of 11 other exits passes, at 20% without a ranking limit: sell on a 25% fall from the peak once a trade is up 25%. Of 13 such settings only this one and the same sold a day later beat SPY, so it is too narrow to rely on |
| 3% of the portfolio per trade | Keep | 2% to 10% tried, none reliably better |
| No limit on new trades a month | Keep | 2 to 10 a month tried, none reliably better |

"Keep" means that nothing better was found, not that the rule is proven.

Both changes together, compared with the rules now:

- **Per trade:** +3.3 points (+0.1 to +6.5), better in two of three periods by mean trade and in all three by Sortino.
- **Portfolio:** +3.6 points a year (+0.8 to +6.1), better in all three periods.

## Not rechecked

- **Never varied with delisted stocks:** the 50-day breakout, the 30-day cooldown and the entry at the next open.
- **Sectors:** delisted stocks have no sector in the database, so these studies include all sectors.
- **Market cap:** needs the market cap of the time, which the database doesn't have.
- **Still with today's stocks, so too optimistic in level:** the limit order, fill rate, monthly, long-term, relax
  sweep and ranking weight studies.

## Limits of these results

- No costs, taxes or slippage; real results would be somewhat worse.
- The versions were picked on the same years they are measured on, so the best one probably looks better than it is.
- False prices of 98 stocks were corrected by hand; others may remain.

## Recommendation

1. **Stop tuning these rules.** More versions would mostly find luck.
2. **Use the stocks with delisted ones included for every new study**, and compare portfolios by the median of many
   runs, never by one run.
3. **Don't buy fundamentals data for this strategy.** For a different idea it can still be worth it.
4. **Don't trade the signals expecting to beat SPY.**

No code has changed: the live scan, the strategy and the `bk50d_s12_v2.0` baseline still use the rules now.
