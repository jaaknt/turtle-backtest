# Signals by month, 2015 to 2026: `bk50d_s20_v3.0` and `bk50d_s20_v2.0`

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

## `bk50d_s20_v3.0`

| Year | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec | Year total | SPY |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2015 | 2 / −31% | 7 / −12% | 2 / −65% | 4 / −10% | 1 / −39% | 1 / −18% | – | – | – | – | 6 / +20% | 2 / −11% | **25 / −11%** | +1% |
| 2016 | – | – | 26 / +34% | 31 / +24% | 5 / −21% | 8 / −11% | 10 / +38% | 5 / +90% | 6 / +62% | 3 / +17% | 1 / −20% | 6 / +3% | **101 / +27%** | +17% |
| 2017 | 6 / −4% | 1 / −29% | 2 / +76% | – | – | 3 / +39% | 3 / +21% | 1 / +8% | 1 / +65% | – | 3 / +15% | 3 / −14% | **23 / +16%** | +14% |
| 2018 | 3 / −4% | – | 2 / +5% | 1 / +38% | 2 / −35% | 3 / +4% | 4 / −6% | 1 / +43% | – | – | – | 1 / +1% | **17 / 0%** | +6% |
| 2019 | – | 15 / −6% | 8 / −49% | 2 / −81% | – | 2 / +31% | 1 / +126% | 1 / −21% | 1 / −57% | 4 / +58% | 2 / +5% | 4 / +19% | **40 / −6%** | +10% |
| 2020 | 2 / +39% | 2 / +105% | – | – | 197 / +90% | 130 / +72% | 27 / +66% | 33 / +82% | 8 / +78% | 6 / +86% | 40 / +54% | 70 / +29% | **515 / +72%** | +36% |
| 2021 | 34 / +60% | 15 / +38% | 3 / −20% | 1 / −17% | – | 8 / +70% | – | – | 1 / +88% | – | – | – | **62 / +51%** | +17% |
| 2022 | – | 1 / +33% | 6 / −18% | 4 / −17% | – | – | – | – | – | – | 19 / +8% | 4 / +8% | **34 / +1%** | +7% |
| 2023 | – | 10 / −2% | 4 / +51% | 1 / −29% | 2 / +38% | 4 / −12% | 23 / +13% | 4 / +12% | 4 / −31% | – | 3 / +66% | 18 / +21% | **73 / +13%** | +27% |
| 2024 | 8 / −10% | – | 5 / +12% | – | 4 / +41% | 1 / −33% | 2 / −1% | 10 / 0% | 5 / +34% | 3 / −14% | 8 / −7% | 9 / +6% | **55 / +4%** | +16% |
| 2025 | 3 / +43% | 1 / −10% | 1 / −18% | – | 7 / +36% | 44 / +153% | 13 / +76% | 9 / +46% | 17 / +5% | 8 / +40% | – | 8 / +3% | **111 / +80%** | +21% |
| 2026* | 14 / −11% | – | – | 6 / −12% | 11 / +27% | 16 / +10% | 34 / +9% | 48 / +6% | 9 / −3% | 5 / −22% | 3 / −10% | 6 / +1% | **152 / +4%** | −2% |
| **All** | 72 / +27% | 52 / +11% | 59 / +10% | 50 / +8% | 229 / +80% | 220 / +76% | 117 / +33% | 112 / +35% | 52 / +23% | 29 / +33% | 85 / +30% | 131 / +19% | **1,208 / +44%** | +22% |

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

| | v3.0 | v2.0 |
| --- | --- | --- |
| Finished trades, 2015–2025 | 1,056 | 2,049 |
| Mean return | +50% | +39% |
| SPY, same holding periods | +26% | +23% |
| Mean return without May–June 2020 and June 2025 | +28% | +22% |
| SPY for those | +20% | +18% |
| Years ahead of SPY, 2015–2025 | 5 of 11 | 6 of 11 |
| Signals of 2026 | 152 | 249 |
| Mean return until 2026-12-31 | +4.2% | +1.7% |
| Median | −0.6% | −4.2% |
| Winners | 49% | 46% |
| SPY, same days | −2.5% | −1.9% |
| Mean without the five best trades | +1.1% | −1.2% |

- **A few months make most of the result.** May and June 2020 and June 2025 hold 371 of the 1,056 finished v3.0 trades and
  565 of the 2,049 of v2.0. Without them the lead over SPY falls from 24 to 8 points for v3.0, and from 16 to 3 for v2.0.
- **v3.0 had the higher mean in nine of the twelve years**, all but 2017, 2019 and 2024. Its company checks were picked on
  these years, so the difference is probably overstated.
- **No calendar month stands out by itself.** May and June lead because of 2020 and 2025.
- **Empty months** often come when SPY is below its 200-day average, when neither version gives signals.
