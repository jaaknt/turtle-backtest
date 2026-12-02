#!/usr/bin/env python3
"""
Company-sector cohort analysis for bk50d_s20_v2.0, bk50d_s16_v2.0, bk50d_s12_v2.0 (366d hold).

All strategy filters applied EXCEPT the sector exclusion (Communication Services,
Real Estate), so we can see performance across all GICS sectors including the
two excluded from the baseline universe.

Period: 2015-01-01 – 2026-06-26  (burn-in from 2013-01-01)
"""

from pathlib import Path

import polars as pl

from turtlex.config.logging import setup_logging
from turtlex.config.settings import Settings
from turtlex.repository.query.ticker import TickerQueryRepository
from turtlex.research import cohorts
from turtlex.research import qullamaggie as qm

UNKNOWN_SECTOR = "(unknown)"

# The qualified universe without the sector exclusion, which is this study's whole point.
# `qm.NO_SUCH_SECTOR` rather than no exclusion at all keeps NULL-sector names out, as the
# production universe does, so the only difference from the baseline universe is the two
# restored sectors.
ALL_SECTORS = qm.Universe(excluded_sectors=(qm.NO_SUCH_SECTOR,))

CONFIG_ROWS = cohorts.config_rows(
    {
        "Cohort variable": "company GICS sector",
        "Filter under study": "**Comm Services / Real Estate universe exclusion — removed; returns as the `excl Comm/RE (cap)` row**",
        "Universe": "**US common stocks, market_cap >= 1.5B — sector exclusion lifted (the cohort variable)**",
    }
)

RESULT_PATH = Path(__file__).parent.parent / "docs" / "research" / "result-qullamaggie-cohorts-sector.md"


def build_table(label: str, trades: pl.DataFrame) -> list[str]:
    """One row per sector, alphabetical with unknown last, then ALL and the production universe.

    Args:
        label: Table heading, the algorithm variant
        trades: Its completed trades, carrying a `sector` column
    """
    sectors = sorted(set(trades["sector"].to_list()), key=lambda s: (s == UNKNOWN_SECTOR, s))
    groups = [(sector, cohorts.returns(trades, pl.col("sector") == sector)) for sector in sectors]
    footer = [
        ("ALL", cohorts.returns(trades)),
        ("excl Comm/RE (cap)", cohorts.returns(trades, ~pl.col("sector").is_in(qm.EXCLUDED_SECTORS))),
    ]
    return cohorts.render_table(label, groups, footer, label_width=24)


def main() -> None:
    setup_logging()
    print("Loading sector map …", flush=True)
    # Sector is the dimension this study cohorts on; a ticker with no sector lands in UNKNOWN_SECTOR.
    sector_map = TickerQueryRepository(Settings.from_toml().engine).get_sectors()

    def tables(arm: cohorts.Arm, trades: pl.DataFrame) -> list[str]:
        sector = trades["symbol"].replace_strict(sector_map, default=UNKNOWN_SECTOR, return_dtype=pl.String)
        return build_table(arm.label, trades.with_columns(sector.alias("sector")))

    cohorts.run_cohort_study(
        cohorts.CohortSpec(
            title="Qullamaggie Sector Cohort Analysis",
            result_path=RESULT_PATH,
            config_rows=CONFIG_ROWS,
            tables=tables,
            universe=ALL_SECTORS,
        )
    )


if __name__ == "__main__":
    main()
