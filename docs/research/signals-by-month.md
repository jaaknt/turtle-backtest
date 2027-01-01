# Signals by month, 2015 to 2026: `bk50d_s20_v3.4` and `bk50d_s20_v2.0`

How many signals each month gave, and what they returned on average. Calculated on 2027-01-01 with prices up to
2026-12-31. One-off calculation; no script in `scripts/` repeats it.

## How to read the tables

- A cell shows the number of signals / their mean return. A dash means no signals. Many cells hold only one to five
  trades, so their mean says little.
- A signal counts in the month it was given. It is bought at the next day's open and sold after 366 calendar days, or at the
  last price of a stock that stopped trading.
- \* **2026 is different:** its positions are sold at the close of 2026-12-31, after about half a year on average, and the
  late ones after only days. Don't compare it directly with the other years. The `All` row includes it.
- SPY is its mean return over the same holding periods, dividends included.
- Returns are before trading costs. Every signal counts the same, also those a portfolio would have had no cash for.
- Both versions are run on listed and delisted stocks. v2.0 is the one of the cohort documents: the traded value at the
  time replaces its market cap of $1.5B today, and no sector is left out. The live v2.0 gave other signals.

## `bk50d_s20_v3.4`

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Year total | SPY |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2015 | 4 / −21% | 5 / −12% | 1 / +19% | 3 / −1% | 1 / −39% | – | – | – | – | – | 3 / +28% | 2 / −11% | **19 / −5%** | 0% |
| 2016 | – | – | 20 / +33% | 24 / +11% | 4 / −24% | 7 / 0% | 8 / +10% | 3 / +7% | 6 / +25% | 3 / 0% | 1 / −20% | 3 / −4% | **79 / +13%** | +17% |
| 2017 | 6 / −21% | 1 / −29% | 1 / +106% | – | – | 3 / +39% | 3 / +21% | 1 / +8% | 1 / +65% | 1 / +53% | 1 / +18% | 3 / −14% | **21 / +11%** | +15% |
| 2018 | 5 / +6% | – | 4 / +14% | 2 / +53% | 2 / −35% | 2 / −28% | 2 / −26% | 3 / +48% | 1 / −1% | – | – | 1 / +1% | **22 / +7%** | +4% |
| 2019 | – | 10 / −2% | 6 / −43% | 1 / −10% | – | 1 / +45% | 2 / +88% | – | – | 2 / +68% | 3 / +220% | 2 / −38% | **27 / +24%** | +8% |
| 2020 | 2 / +40% | 3 / +94% | – | – | 139 / +87% | 106 / +79% | 33 / +74% | 30 / +64% | 8 / +85% | 7 / +10% | 32 / +89% | 48 / +29% | **408 / +74%** | +36% |
| 2021 | 32 / +39% | 18 / +19% | 15 / +16% | 8 / +10% | 5 / −3% | 12 / +73% | 1 / +19% | 3 / +17% | 3 / +36% | 3 / +29% | 3 / +40% | – | **103 / +30%** | +10% |
| 2022 | 1 / −15% | – | 12 / −10% | 4 / −17% | – | – | – | – | – | – | 13 / +20% | 5 / +9% | **35 / +3%** | +2% |
| 2023 | – | 5 / +3% | 6 / +235% | 1 / −29% | 3 / +39% | 6 / −20% | 22 / +34% | 3 / +25% | 4 / −31% | – | 3 / +66% | 12 / +33% | **65 / +41%** | +27% |
| 2024 | 10 / +2% | 1 / −31% | 8 / +37% | 1 / +86% | 6 / +49% | – | 2 / +8% | 7 / +6% | 8 / +76% | 9 / +18% | 9 / +14% | 10 / +8% | **71 / +24%** | +16% |
| 2025 | 2 / +67% | 2 / −15% | 1 / −18% | – | 7 / +66% | 41 / +148% | 12 / +103% | 7 / +63% | 18 / +19% | 11 / +37% | 1 / +61% | 14 / +30% | **116 / +82%** | +19% |
| 2026* | 14 / −8% | 3 / −2% | 5 / −29% | 28 / −24% | 27 / +1% | 22 / −10% | 19 / +7% | 53 / +3% | 13 / −21% | 7 / −33% | 4 / −9% | 13 / +1% | **208 / −7%** | −2% |
| **All** | 76 / +15% | 48 / +9% | 79 / +28% | 72 / −3% | 194 / +66% | 200 / +75% | 104 / +47% | 110 / +26% | 62 / +25% | 43 / +16% | 73 / +59% | 113 / +19% | **1,174 / +41%** | +19% |

## `bk50d_s20_v2.0`

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Year total | SPY |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2015 | 8 / −28% | 12 / −17% | 6 / −37% | 3 / −1% | 5 / −38% | 3 / −38% | 4 / −51% | – | – | 1 / −27% | 13 / +11% | 5 / −4% | **60 / −18%** | +1% |
| 2016 | – | – | 44 / +46% | 80 / +23% | 10 / −6% | 21 / −10% | 22 / +28% | 9 / +53% | 12 / +33% | 4 / +22% | 1 / −20% | 14 / +11% | **217 / +24%** | +17% |
| 2017 | 9 / −3% | 3 / +118% | 3 / +37% | 1 / −29% | 2 / −37% | 6 / +98% | 5 / 0% | 4 / −7% | 8 / −3% | 5 / +34% | 4 / +13% | 7 / +12% | **57 / +21%** | +14% |
| 2018 | 11 / −22% | – | 7 / −3% | 4 / −26% | 12 / −45% | 9 / −20% | 11 / −31% | 1 / +43% | 2 / −26% | – | – | 1 / +1% | **58 / −25%** | +5% |
| 2019 | – | 32 / −2% | 16 / −41% | 12 / −24% | – | 7 / −5% | 10 / −1% | 3 / +25% | 5 / +42% | 7 / +67% | 6 / +10% | 10 / +35% | **108 / +1%** | +10% |
| 2020 | 9 / +31% | 8 / +133% | – | – | 259 / +87% | 226 / +71% | 62 / +64% | 54 / +78% | 12 / +66% | 10 / +43% | 64 / +47% | 115 / +25% | **819 / +67%** | +36% |
| 2021 | 66 / +42% | 25 / +17% | 3 / −20% | 2 / −7% | 1 / −79% | 14 / +42% | 4 / −15% | 2 / +66% | 3 / −22% | 5 / −29% | 3 / −50% | – | **128 / +26%** | +14% |
| 2022 | 2 / −11% | 3 / +10% | 26 / −21% | 11 / −13% | – | – | – | – | – | – | 28 / +13% | 11 / −6% | **81 / −5%** | +2% |
| 2023 | 13 / +14% | 24 / 0% | 7 / +35% | 3 / +15% | 8 / +13% | 13 / −3% | 40 / +4% | 4 / +12% | 6 / 0% | – | 5 / +54% | 36 / +4% | **159 / +7%** | +27% |
| 2024 | 27 / +6% | 8 / −12% | 10 / −9% | 3 / −17% | 10 / +11% | 6 / +89% | 6 / +131% | 13 / −11% | 10 / +24% | 9 / +101% | 11 / 0% | 12 / 0% | **125 / +19%** | +17% |
| 2025 | 5 / +36% | 4 / +62% | 1 / −18% | – | 18 / +44% | 80 / +127% | 30 / +56% | 13 / +32% | 34 / +37% | 24 / +20% | 4 / −11% | 24 / −2% | **237 / +64%** | +20% |
| 2026* | 28 / −5% | 2 / +13% | 3 / +54% | 14 / −2% | 28 / −1% | 22 / +14% | 42 / +7% | 69 / 0% | 21 / −7% | 7 / −1% | 4 / −10% | 9 / 0% | **249 / +2%** | −2% |
| **All** | 178 / +16% | 121 / +15% | 126 / +7% | 133 / +9% | 353 / +64% | 407 / +68% | 236 / +29% | 172 / +31% | 113 / +23% | 72 / +33% | 143 / +25% | 244 / +14% | **2,298 / +35%** | +21% |

## Comparison

| | v3.4 | v2.0 |
| --- | --- | --- |
| Finished trades, 2015–2025 | 966 | 2,049 |
| Mean return | +51% | +39% |
| SPY, same holding periods | +24% | +23% |
| Mean return without May–June 2020 and June 2025 | +33% | +22% |
| SPY for those | +18% | +18% |
| Years ahead of SPY, 2015–2025 | 8 of 11 | 6 of 11 |
| Signals of 2026 | 208 | 249 |
| Mean return until 2026-12-31 | −6.6% | +1.7% |
| Median | −8.7% | −4.2% |
| Winners | 38% | 46% |
| SPY, same days | −1.5% | −1.9% |
| Mean without the five best trades | −9.2% | −1.2% |

- **A few months make much of the result.** May and June 2020 and June 2025 hold 286 of the 966 finished v3.4 trades and
  565 of the 2,049 of v2.0. Without them the lead over SPY falls from 27 to 15 points for v3.4, and from 16 to 3 for v2.0.
- **v3.4 had the higher mean in nine of the twelve years**, all but 2016, 2017 and 2026. Its rules were picked on
  these years, so the difference is probably overstated.
- **The v3.4 signals of 2026 are behind so far**, by 5 points to SPY, while those of v2.0 are 4 points ahead of it. Most of
  these trades still have months to run.
- **November 2020 rests on one trade:** GME returned +1,304%. Without it the month's mean is about +50% instead of +89%.
- **No calendar month stands out by itself.** May and June lead because of 2020 and 2025.
- **Empty months** often come when SPY is below its 200-day average, when neither version gives signals.
