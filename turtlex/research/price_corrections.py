"""False prices in the bars of `turtlex.research.traded_universe`, and what is done about each.

The entries in this file were checked by hand. Those in `price_corrections.csv` come from the check of
all US stocks from 2000 on, on 2026-12-28: a script proposed them, the long deletions and the jumps it
could not explain were reviewed by hand. The user approved both. No rule runs on new data, because a
real collapse looks the same as an error. Smaller errors can remain.

Only the bars a study reads are corrected, not the database or the local copy of it.
"""

from datetime import date
from pathlib import Path

import polars as pl

# Foreign companies that EODHD keeps under the ticker of a former US company, often in another currency
FOREIGN = tuple(
    f"{ticker}.US"
    for ticker in (
        "ACL AGII_old1 NDN NHP_old RLOG SKS SPF TRMR_old VEI_old "  # only partly foreign, see REAL_BARS
        "AKSO ANG_old ASMI BDO BEC_old BOOZT CCBL CGS CK CMIG3 CRG EOAN FEES FNOX HAI HMB ICCM_old ICT IGL KAHOT "
        "KBL KNEBV LACO LDG LUNE MFEC MFRI MVL NIND NLMK NVTK PLZL PNB SBER SBMO SDRL_old SGP_old1 SPM STCK_old "
        "STEC_old1 TCR TNT TPE TPP UCG VACN VIP_old VNA VPI"
    ).split()
)

_FOREIGN_LATER = "a foreign company uses the ticker afterwards; its prices dropped"
_SPLIT = "a split applied twice, or only on some days; put on one scale"
_NEW_SHARES = "bankrupt; the old shares end there and the new ones count as another stock"

# What is wrong with each stock that isn't dropped completely
CORRECTIONS = {
    "ACL.US": _FOREIGN_LATER,
    "AGII_old1.US": _FOREIGN_LATER,
    "NDN.US": _FOREIGN_LATER,
    "NHP_old.US": _FOREIGN_LATER,
    "RLOG.US": _FOREIGN_LATER,
    "SKS.US": _FOREIGN_LATER,
    "SPF.US": _FOREIGN_LATER,
    "TRMR_old.US": _FOREIGN_LATER,
    "VEI_old.US": "a foreign company had the ticker before the listing of April 2021; its prices dropped",
    "BPY.US": "taken over in July 2021; stray bars after that dropped",
    "CEO.US": "delisted in March 2021; stray bars after that dropped",
    "CPN.US": "taken over in March 2018; stray bars after that dropped",
    "CZZ.US": "stopped trading in March 2021; stray bars after that dropped",
    "ECA.US": "became Ovintiv in January 2020; stray bars after that dropped, and those before 2016, which show "
    "about 1,000 shares a day at a wrong price",
    "GOV.US": "merged at the end of 2018; stray bars after that dropped",
    "LFT_old.US": "the collapse of 2011 is real; the bars of another company from 2020 on dropped",
    "MDR.US": "delisted in January 2020; stray bars after that dropped",
    "RNA.US": "taken over by Novartis in February 2026; the bars of the company that has the ticker now dropped",
    "TRLA.US": "taken over by Zillow in February 2015; stray bars from September 2017 dropped",
    "ALR.US": "three companies under one ticker; only the bars of 2016 and 2017 kept",
    "HK.US": "prices of other shares before 2016 and after July 2019 dropped",
    "KEG.US": "several price scales; only the bars between the bankruptcy of 2016 and October 2019 kept",
    "LK.US": "bars of another company before the listing of May 2019 and after June 2020 dropped",
    "PKD.US": "bankrupt in December 2018; the bars after that, on several scales, dropped",
    "SIR.US": "bars of another company between December 2014 and December 2015, and after the end of 2018, dropped",
    "BAS.US": "two price scales around the bankruptcy of December 2016; all bars put on the scale of the new shares, "
    "which keeps the real 85% loss",
    "CAA.US": f"bars of another company before August 2008 dropped; {_SPLIT}",
    "PTX.US": "the reverse split of October 2016 was applied twice; the unadjusted close, which already contains it, used instead",
    "ACH.US": _SPLIT,
    "CBI.US": _SPLIT,
    "CEMP.US": _SPLIT,
    "FVE.US": _SPLIT,
    "GNVC.US": _SPLIT,
    "IMBI.US": _SPLIT,
    "LSTA.US": _SPLIT,
    "MAG.US": _SPLIT,
    "MCEP.US": _SPLIT,
    "NEW.US": f"{_SPLIT}; three stray bars of 2022 dropped",
    "OCAT.US": _SPLIT,
    "ORIG.US": _SPLIT,
    "REXX.US": _SPLIT,
    "SNDE.US": _SPLIT,
    "ZEV.US": _SPLIT,
    "MIC_old.US": "the distribution of $37.39 per unit in October 2021 is missing from the adjusted prices; added",
    "OREX.US": "one false bar on 2010-12-07 dropped",
    "VSEE.US": "one false bar on 2026-02-11 dropped",
    "CHRD.US": _NEW_SHARES,
    "WFRD.US": _NEW_SHARES,
    "WLL.US": _NEW_SHARES,
    "DYN_old.US": _NEW_SHARES,
    "WOLF.US": _NEW_SHARES,
    "SI_old1.US": "Siemens until May 2014, Silvergate Capital afterwards; they count as two stocks",
}

# First and last bar that belong to the stock
REAL_BARS = {
    "ACL.US": (date.min, date(2011, 4, 8)),
    "AGII_old1.US": (date.min, date(2018, 3, 1)),
    "ALR.US": (date(2016, 1, 4), date(2017, 10, 2)),
    "BPY.US": (date.min, date(2021, 7, 26)),
    "CAA.US": (date(2008, 8, 22), date.max),
    "CEO.US": (date.min, date(2021, 3, 8)),
    "CPN.US": (date.min, date(2018, 3, 8)),
    "CZZ.US": (date.min, date(2021, 3, 8)),
    "ECA.US": (date(2016, 1, 4), date(2020, 1, 24)),
    "GOV.US": (date.min, date(2018, 12, 31)),
    "HK.US": (date(2016, 1, 5), date(2019, 7, 22)),
    "KEG.US": (date(2016, 12, 16), date(2019, 10, 31)),
    "LFT_old.US": (date.min, date(2011, 12, 13)),
    "LK.US": (date(2019, 5, 17), date(2020, 6, 26)),
    "MDR.US": (date.min, date(2020, 1, 17)),
    "NDN.US": (date.min, date(2012, 1, 13)),
    "NHP_old.US": (date.min, date(2011, 7, 1)),
    "PKD.US": (date.min, date(2018, 12, 12)),
    "RLOG.US": (date.min, date(2017, 11, 6)),
    "RNA.US": (date.min, date(2026, 2, 26)),
    "SIR.US": (date.min, date(2018, 12, 27)),
    "SKS.US": (date.min, date(2013, 11, 4)),
    "SPF.US": (date.min, date(2015, 10, 1)),
    "TRLA.US": (date.min, date(2015, 2, 17)),
    "TRMR_old.US": (date.min, date(2017, 9, 19)),
    "VEI_old.US": (date(2021, 4, 7), date.max),
}

# Single false bars between good ones
FALSE_BARS = {
    "OREX.US": (date(2010, 12, 7),),
    "VSEE.US": (date(2026, 2, 11),),
    "NEW.US": (date(2022, 5, 18), date(2022, 6, 13), date(2022, 6, 14)),
}
# SIR's bars below this price are another company's
SIR_MIN_PRICE = 1.0

# (symbol, first day, last day, column, factor): the right adjusted close on these days is column * factor
_RESCALED: tuple[tuple[str, date, date, str, float], ...] = (
    ("ACH.US", date(2014, 1, 7), date(2014, 1, 7), "adj_close", 30),
    ("ACH.US", date(2015, 10, 16), date(2015, 10, 16), "adj_close", 30),
    ("ACH.US", date(2019, 10, 23), date(2019, 10, 24), "adj_close", 30),
    ("ACH.US", date(2020, 7, 22), date(2020, 7, 22), "adj_close", 30),
    ("ACH.US", date(2020, 7, 24), date(2020, 7, 24), "adj_close", 30),
    ("ACH.US", date(2021, 8, 27), date(2021, 8, 27), "adj_close", 30),
    ("ACH.US", date(2023, 4, 6), date(2023, 4, 6), "adj_close", 30),
    ("ACH.US", date(2024, 8, 2), date(2024, 8, 2), "adj_close", 30),
    ("BAS.US", date.min, date(2016, 1, 3), "raw_close", 1),
    ("BAS.US", date(2016, 12, 16), date.max, "raw_close", 1),
    ("CAA.US", date.min, date(2015, 9, 30), "raw_close", 1),
    ("CBI.US", date.min, date(2015, 9, 23), "raw_close", 1),
    ("CEMP.US", date.min, date(2016, 1, 3), "raw_close", 1),
    ("FVE.US", date.min, date(2011, 12, 18), "raw_close", 10),
    ("FVE.US", date(2011, 12, 19), date(2012, 12, 14), "raw_close", 1),
    ("FVE.US", date(2012, 12, 15), date(2013, 12, 15), "raw_close", 10),
    ("FVE.US", date(2013, 12, 16), date(2014, 12, 16), "raw_close", 1),
    ("FVE.US", date(2014, 12, 17), date(2019, 7, 29), "raw_close", 10),
    ("GNVC.US", date(2011, 4, 19), date(2011, 5, 17), "adj_close", 0.1),
    ("IMBI.US", date(2013, 12, 16), date(2015, 12, 16), "raw_close", 1),
    ("IMBI.US", date(2016, 12, 15), date(2018, 12, 14), "raw_close", 1),
    ("LSTA.US", date(2013, 8, 5), date(2013, 8, 9), "adj_close", 15),
    ("LSTA.US", date(2014, 1, 7), date(2014, 1, 7), "adj_close", 15),
    ("LSTA.US", date(2016, 12, 16), date(2016, 12, 16), "adj_close", 15),
    ("LSTA.US", date(2023, 4, 6), date(2023, 4, 6), "adj_close", 15),
    ("MAG.US", date.min, date(2011, 12, 4), "raw_close", 1),
    ("MCEP.US", date.min, date(2012, 12, 16), "raw_close", 20),
    ("MCEP.US", date(2012, 12, 17), date(2013, 12, 16), "raw_close", 1),
    ("MCEP.US", date(2013, 12, 17), date(2014, 12, 15), "raw_close", 20),
    ("MCEP.US", date(2014, 12, 16), date(2015, 12, 16), "raw_close", 1),
    ("MCEP.US", date(2015, 12, 17), date(2020, 3, 23), "raw_close", 20),
    # The last close before the distribution was $40.70
    ("MIC_old.US", date.min, date(2021, 10, 7), "adj_close", (40.70 - 37.386817) / 40.70),
    ("NEW.US", date(2022, 1, 31), date(2022, 1, 31), "adj_close", 0.1),
    ("OCAT.US", date.min, date(2014, 8, 27), "raw_close", 1),
    ("ORIG.US", date.min, date(2016, 1, 3), "raw_close", 1),
    ("PTX.US", date.min, date.max, "raw_close", 1),
    ("REXX.US", date.min, date(2016, 1, 3), "raw_close", 1),
    ("REXX.US", date(2016, 12, 16), date(2017, 5, 12), "raw_close", 1),
    ("SNDE.US", date.min, date(2019, 11, 25), "raw_close", 10),
    ("SNDE.US", date(2019, 11, 26), date(2020, 1, 20), "raw_close", 1),
    ("ZEV.US", date(2021, 5, 7), date(2023, 4, 27), "raw_close", 1),
)
RESCALED = pl.DataFrame(_RESCALED, schema=["symbol", "first", "last", "column", "factor"], orient="row", strict=False)

# Their volume counts the shares of the unadjusted price, so it is put on the scale of the adjusted one
UNADJUSTED_VOLUME = tuple(
    f"{ticker}.US" for ticker in "ACH BAS CAA CBI CEMP FVE IMBI KEG LSTA MAG MCEP OCAT ORIG PTX REXX SNDE ZEV".split()
)

# First day of the new shares. The bars before it get a symbol of their own, from `old_shares`
NEW_SHARES = {
    "CHRD.US": date(2020, 11, 20),
    "DYN_old.US": date(2012, 10, 3),
    "SI_old1.US": date(2014, 5, 16),
    "WFRD.US": date(2019, 12, 20),
    "WLL.US": date(2020, 9, 2),
    "WOLF.US": date(2025, 9, 29),
}

# The corrections of the check of all stocks. `action` is what happens to the bars from `first` to `last`
# (both included, empty means open): "drop", or "price" or "volume" multiplied by `factor`. The factors of
# overlapping rows multiply. They apply after the corrections above, before the new shares are split off
CHECKED = pl.read_csv(
    Path(__file__).with_suffix(".csv"),
    schema={"symbol": pl.String, "problem": pl.String, "action": pl.String, "first": pl.Date, "last": pl.Date, "factor": pl.Float64},
).with_columns(pl.col("first").fill_null(date.min), pl.col("last").fill_null(date.max))


def dropped() -> frozenset[str]:
    """Codes of the stocks whose bars are all dropped."""
    return frozenset(FOREIGN) - CORRECTIONS.keys()


def old_shares(symbol: str) -> str:
    """The symbol of a bankrupt company's old shares, `WLL_1.US` for `WLL.US`.

    Args:
        symbol: A key of `NEW_SHARES`
    """
    return symbol.replace(".US", "_1.US")


def company_ticker(symbol: str) -> str:
    """The ticker the database knows a stock by: `WLL.US` for the old shares `WLL_1.US`, else the symbol itself.

    Args:
        symbol: Ticker code, or a symbol from `old_shares`
    """
    return next((name for name in NEW_SHARES if old_shares(name) == symbol), symbol)


def _apply_checked(df: pl.DataFrame) -> pl.DataFrame:
    """Apply the rows of `CHECKED`.

    Args:
        df: Frame as for `correct_prices`
    """
    df = df.with_row_index("_row")
    hits = df.select("_row", "symbol", "date").join(CHECKED, on="symbol").filter(pl.col("date").is_between("first", "last"))
    factors = hits.group_by("_row").agg(
        pl.col("factor").filter(pl.col("action") == "price").product().alias("_price"),
        pl.col("factor").filter(pl.col("action") == "volume").product().alias("_volume"),
    )
    volume = (pl.col("volume") * pl.col("_volume").fill_null(1.0)).round().cast(df.schema["volume"])
    return (
        df.join(hits.filter(pl.col("action") == "drop"), on="_row", how="anti")
        .join(factors, on="_row", how="left")
        .with_columns(
            pl.col("adj_open", "adj_close", "adj_high", "adj_low") * pl.col("_price").fill_null(1.0),
            pl.when(pl.col("_volume") != 1.0).then(volume).otherwise("volume").alias("volume"),
        )
        .drop("_row", "_price", "_volume")
    )


def correct_prices(df: pl.DataFrame) -> pl.DataFrame:
    """Drop or rescale the false bars of the stocks named above and in `price_corrections.csv`.

    Args:
        df: Frame with symbol, date, raw_close, the four adjusted prices and volume

    Returns:
        The corrected frame, sorted by symbol and date. Whatever was computed from the prices or
        volumes before has to be computed again.
    """
    symbol, day = pl.col("symbol"), pl.col("date")
    df = df.filter(~symbol.is_in(list(dropped())), (symbol != "SIR.US") | (pl.col("raw_close") >= SIR_MIN_PRICE))
    for name, (first, last) in REAL_BARS.items():
        df = df.filter((symbol != name) | day.is_between(first, last))
    for name, days in FALSE_BARS.items():
        df = df.filter((symbol != name) | ~day.is_in(days))

    scale = pl.lit(1.0)
    for name, first, last, column, factor in RESCALED.iter_rows():
        scale = pl.when((symbol == name) & day.is_between(first, last)).then(pl.col(column) * factor / pl.col("adj_close")).otherwise(scale)
    df = df.with_columns(pl.col("adj_open", "adj_close", "adj_high", "adj_low") * scale)

    volume = (pl.col("raw_close") * pl.col("volume") / pl.col("adj_close")).round().cast(df.schema["volume"])
    df = df.with_columns(pl.when(symbol.is_in(UNADJUSTED_VOLUME)).then(volume).otherwise("volume").alias("volume"))
    df = _apply_checked(df)
    for name, first in NEW_SHARES.items():
        df = df.with_columns(pl.when((symbol == name) & (day < first)).then(pl.lit(old_shares(name))).otherwise(symbol).alias("symbol"))
    return df.sort("symbol", "date")
