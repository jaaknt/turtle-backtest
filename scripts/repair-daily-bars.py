#!/usr/bin/env python3
"""
Rebuild the price history of tickers for which EODHD serves the wrong prices.

After a merger or relisting EODHD can fill a ticker's history with another company or listing,
and for a few splits it scales the raw close wrongly. Each entry in REPAIRS names a source with
the right bars: the ticker's former EODHD code, or the local database's copy from before the
2026-12-24 full reload.

Reads the target database selected by ACTIVE_PROFILE and prints what would change. Nothing is
written without --apply. Keep the local database unrefreshed until the LOCAL entries are applied.
"""

import argparse
import asyncio
import logging
from dataclasses import dataclass, replace
from datetime import date, timedelta

from sqlalchemy import Engine, create_engine
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from turtlex.client.eodhd import EodhdApiClient
from turtlex.config.logging import setup_logging
from turtlex.config.settings import Settings
from turtlex.repository.ingest import DailyBarsRepository
from turtlex.repository.query.daily_bars import DailyBarsQueryRepository
from turtlex.schema import DailyBar

logger = logging.getLogger(__name__)

LOCAL = "local"
HISTORY_START = date(2000, 1, 1)
JUMP = 0.3


@dataclass(frozen=True)
class Repair:
    """How to rebuild one ticker's history.

    Attributes:
        source: EODHD code holding the right bars, or LOCAL for the local database
        before: Bars older than this are replaced; the bar on or after it anchors the scale.
            None replaces the whole history
        shares: Source shares that became one share of the ticker (2 for a 2-to-1 exchange)
        until: Last source bar to use when the whole history is replaced
    """

    source: str
    before: date | None = None
    shares: float = 1.0
    until: date | None = None


REPAIRS = {
    # Nasdaq ADSs became NYSE ordinary shares, two for one; EODHD fills in the OTC line AZNCF
    "AZN.US": Repair("AZN_old.US", before=date(2026, 2, 2), shares=2.0),
    # Merged into Indivior, which took the ticker; holders got 1.5401 new shares per old share
    "SUPN.US": Repair("SUPN_old.US", before=date(2026, 11, 3), shares=1 / 1.5401),
    # ADSs left the NYSE; EODHD fills in the Sao Paulo share, priced in reais
    "CSAN.US": Repair("CSANY.US", until=date(2026, 9, 18)),
    # EODHD scales the raw close before the split wrongly
    "TECH.US": Repair(LOCAL, before=date(2022, 11, 30)),
    "DSGR.US": Repair(LOCAL, before=date(2023, 9, 1)),
    "DBRG.US": Repair(LOCAL, before=date(2022, 8, 23)),
    "FBRX.US": Repair(LOCAL, before=date(2024, 8, 28)),
    "CMRE.US": Repair(LOCAL, before=date(2026, 5, 5)),
}


def _scaled(bar: DailyBar, ticker: str, close: float = 1.0, adjusted: float = 1.0, volume: float = 1.0) -> DailyBar:
    return DailyBar(
        ticker=ticker,
        date=bar.date,
        open=bar.open * close,
        high=bar.high * close,
        low=bar.low * close,
        close=bar.close * close,
        adjusted_close=bar.adjusted_close * adjusted,
        volume=round(bar.volume * volume),
    )


def rebuild(ticker: str, repair: Repair, current: list[DailyBar], source: list[DailyBar]) -> list[DailyBar]:
    """Return the bars to store instead of the current ones older than `repair.before`.

    Args:
        ticker: Ticker code being repaired, in "TICKER.US" format
        repair: Where the right bars come from and how they join the kept ones
        current: The ticker's stored bars, oldest first
        source: The source's bars, oldest first
    """
    if repair.before is None:
        return [_scaled(b, ticker) for b in source if repair.until is None or b.date <= repair.until]

    before = repair.before
    anchor = next(b for b in current if b.date >= before)
    same_day = next((b for b in source if b.date == anchor.date), None)
    # A source that covers the anchor day gives the scale directly. A former code ends earlier:
    # its last bars are unadjusted, so only later dividends and the share exchange apply
    adjusted = anchor.adjusted_close / same_day.adjusted_close if same_day else anchor.adjusted_close / anchor.close * repair.shares
    kept = [b for b in source if b.date < before]
    bars = [_scaled(b, ticker, adjusted=adjusted, volume=1 / repair.shares) for b in kept]
    if repair.source != LOCAL:
        return bars

    # The local copy starts in 2016. EODHD's error is constant before the split, so the first
    # day both have gives the correction for the older bars
    by_date = {b.date: b for b in current}
    first = next(b for b in bars if b.date in by_date)
    wrong = by_date[first.date]
    volume = first.volume / wrong.volume if wrong.volume else 1.0
    older = [
        _scaled(b, ticker, first.close / wrong.close, first.adjusted_close / wrong.adjusted_close, volume)
        for b in current
        if b.date < first.date
    ]
    return older + [b for b in bars if b.date >= first.date]


def jumps(bars: list[DailyBar]) -> int:
    """Count one-day adjusted moves larger than JUMP.

    Args:
        bars: Bars of one ticker, oldest first
    """
    return sum(abs(b.adjusted_close / a.adjusted_close - 1) > JUMP for a, b in zip(bars, bars[1:], strict=False) if a.adjusted_close > 0)


def load_stored(engine: Engine, ticker: str) -> list[DailyBar]:
    """Load every stored bar of a ticker.

    Args:
        engine: Database to read
        ticker: Ticker code in "TICKER.US" format
    """
    frame = DailyBarsQueryRepository(engine).get_bars_pl(ticker, HISTORY_START, date.today())
    return [DailyBar(ticker=ticker, **row) for row in frame.sort("date").iter_rows(named=True)]


def report(ticker: str, repair: Repair, current: list[DailyBar], bars: list[DailyBar]) -> None:
    """Print the effect of a repair: row counts, jumps, the join and sample days.

    Args:
        ticker: Ticker code being repaired
        repair: The repair behind `bars`
        current: The ticker's stored bars, oldest first
        bars: The replacement bars, oldest first
    """
    kept = [b for b in current if repair.before is not None and b.date >= repair.before]
    removed = len(current) - len(kept)
    print(f"\n{ticker} from {repair.source}: {removed} bars replaced by {len(bars)} ({bars[0].date} to {bars[-1].date})")
    print(f"  one-day moves over {JUMP:.0%}: {jumps(current)} -> {jumps(bars + kept)}")
    if kept:
        print(f"  join {bars[-1].date} -> {kept[0].date}: {kept[0].adjusted_close / bars[-1].adjusted_close - 1:+.1%}")
    old = {b.date: b for b in current}
    for b in (bars[len(bars) // 2], bars[-2], bars[-1]):
        o = old.get(b.date)
        was = f"close {o.close:.2f} adj {o.adjusted_close:.2f} vol {o.volume}" if o else "no bar"
        print(f"  {b.date}: {was} -> close {b.close:.2f} adj {b.adjusted_close:.2f} vol {b.volume}")


async def main() -> None:
    parser = argparse.ArgumentParser(description="Rebuild the history of tickers with wrong EODHD prices")
    parser.add_argument("--ticker", choices=sorted(REPAIRS), help="Repair one ticker only (default: all)")
    parser.add_argument("--apply", action="store_true", help="Write the changes; without it only print them")
    args = parser.parse_args()
    setup_logging(False)
    settings = Settings.from_toml()
    local_engine = create_engine(replace(settings.database, host="localhost").sqlalchemy_url)
    target = create_async_engine(settings.database.sqlalchemy_url)
    client = EodhdApiClient(settings.app)
    try:
        for ticker in [args.ticker] if args.ticker else REPAIRS:
            repair = REPAIRS[ticker]
            if args.apply and repair.source == LOCAL and settings.database.host == "localhost":
                raise ValueError("the local database is the source of this repair, not its target; set ACTIVE_PROFILE=hetzner-db")
            current = load_stored(settings.engine, ticker)
            if repair.source == LOCAL:
                source = load_stored(local_engine, ticker)
            else:
                source = await client.get_eod_historical_data(repair.source, HISTORY_START.isoformat(), date.today().isoformat())
            bars = rebuild(ticker, repair, current, source)
            report(ticker, repair, current, bars)
            if args.apply:
                async with async_sessionmaker(target)() as session:
                    before = repair.before or date.today() + timedelta(days=1)
                    stored = await DailyBarsRepository(session).replace_history(ticker, before, bars)
                print(f"  stored {stored} bars in {settings.database.host}")
    finally:
        await client.close()
        await target.dispose()
    if not args.apply:
        print("\nDry run: nothing was written. Add --apply to write.")


if __name__ == "__main__":
    asyncio.run(main())
