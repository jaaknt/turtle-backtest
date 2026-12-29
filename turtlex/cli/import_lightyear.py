#!/usr/bin/env python3
"""Import Lightyear account-statement CSVs, or orders fetched over MCP, into turtle.lightyear_transaction.

Download the statement from Lightyear, drop it into the folder, and run this. Only
Buy/Sell rows in USD whose symbol is in the named ticker group are stored, and the
run is idempotent — re-importing overlapping statements never double-counts.

The ticker group is hand-maintained; seed it with SQL before the first run::

    INSERT INTO turtle.ticker_group (code, ticker_code)
    VALUES ('lightyear', 'DUOL.US') ON CONFLICT DO NOTHING;

With --activity it reads a saved response of the Lightyear MCP tool listActivity instead. That only
lists the trades; --confirm stores the ones named and adds their tickers to the group.

Usage:
    uv run lightyear-import [options]

Options:
    --folder PATH          Folder to scan for *.csv statements (default: data/lightyear)
    --ticker-group CODE    turtle.ticker_group code listing held symbols (default: lightyear)
    --activity FILE        List the trades of a saved listActivity response, storing nothing
    --symbol SYMBOL        With --activity: list only this symbol's trade, signal or not (needs --date)
    --date YYYY-MM-DD      With --activity: UTC date that trade was filled (needs --symbol)
    --confirm REF [REF...] With --activity: store the trades with these references
    --verbose              Enable verbose logging
"""

import argparse
import logging
import sys
from pathlib import Path

from turtlex.cli.common import add_logging_args, run_job
from turtlex.common.cli import iso_date_type
from turtlex.config.logging import setup_logging
from turtlex.config.settings import Settings
from turtlex.repository.ingest.lightyear import LightyearRepository
from turtlex.repository.ingest.ticker_group import TickerGroupRepository
from turtlex.repository.query.ticker import TickerQueryRepository
from turtlex.service.lightyear_activity_service import LightyearActivityService
from turtlex.service.lightyear_service import LightyearService, TickerGroupNotSeededError

logger = logging.getLogger(__name__)


def create_argument_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(
        description="Import Lightyear statement CSVs, or orders fetched over MCP, into turtle.lightyear_transaction",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--folder", type=Path, default=Path("data/lightyear"), help="Folder to scan for *.csv statements")
    parser.add_argument("--ticker-group", type=str, default="lightyear", help="turtle.ticker_group code listing held symbols")
    parser.add_argument("--activity", type=Path, help="List the trades of a saved listActivity response, storing nothing")
    parser.add_argument("--symbol", type=str, help="With --activity: list only this symbol's trade, signal or not (needs --date)")
    parser.add_argument("--date", type=iso_date_type, help="With --activity: UTC date that trade was filled (needs --symbol)")
    parser.add_argument("--confirm", nargs="+", metavar="REF", help="With --activity: store the trades with these references")
    add_logging_args(parser)

    return parser


def main() -> int:
    """Import the drop folder's statement CSVs, or list or store the trades of an activity file."""
    parser = create_argument_parser()
    args = parser.parse_args()
    if args.symbol == "":
        parser.error("--symbol is empty")
    if args.activity is None and (args.symbol or args.date or args.confirm):
        parser.error("--symbol, --date and --confirm need --activity")
    if (args.symbol is None) != (args.date is None):
        parser.error("--symbol and --date go together")
    if args.symbol and args.confirm:
        parser.error("--confirm names the trades itself, leave out --symbol and --date")

    setup_logging(args.verbose)

    # Checked before Settings.from_toml(): a missing drop folder should report itself, not
    # surface as a config or env-var error from a bootstrap this run never needed. It also means
    # this one failure records no job_runs row — there is no engine yet to write it with.
    if args.activity is None and not args.folder.is_dir():
        logger.error("Folder does not exist: %s — create it and drop a Lightyear statement CSV in it", args.folder)
        return 1

    settings = Settings.from_toml()
    body = _import_statements if args.activity is None else _import_activity
    return run_job("lightyear-import", args, settings, lambda _recorder: body(args, settings))


def _import_activity(args: argparse.Namespace, settings: Settings) -> int:
    service = LightyearActivityService(
        repository=LightyearRepository(settings.engine),
        group_repo=TickerGroupRepository(settings.engine),
        ticker_repo=TickerQueryRepository(settings.engine),
    )

    if args.confirm:
        result = service.import_confirmed(args.activity, set(args.confirm), args.ticker_group)
        logger.info(
            "Import complete: %d inserted, %d already stored, %d buys linked to a signal; in group '%s': %s",
            result.inserted,
            result.already_stored,
            result.linked,
            args.ticker_group,
            ", ".join(sorted(result.tickers)),
        )
        return 0

    ticker_code = f"{args.symbol.upper().removesuffix('.US')}.US" if args.symbol else None
    trades = service.preview(args.activity, ticker_code, args.date)
    if not trades:
        logger.warning("No matching USD trades in %s", args.activity)
    for trade in trades:
        t = trade.transaction
        if trade.stored_reference is not None:
            status = f"STORED as {trade.stored_reference}"
        else:
            status = f"{'PROPOSED' if trade.proposed else 'SKIPPED'} ({trade.reason})"
        logger.info(
            "%s  %s  %s %s %s @ %s, fee %s, total %s  %s",
            t.reference,
            t.transacted_at,
            t.transaction_type,
            t.quantity,
            t.ticker_code,
            t.price,
            t.fee,
            t.gross_amount if t.transaction_type == "buy" else t.net_amount,
            status,
        )
    logger.info("Nothing stored. To import, pass the references to --confirm")
    return 0


def _import_statements(args: argparse.Namespace, settings: Settings) -> int:
    service = LightyearService(
        repository=LightyearRepository(settings.engine),
        ticker_repo=TickerQueryRepository(settings.engine),
    )

    try:
        summary = service.import_folder(args.folder, args.ticker_group)
    except TickerGroupNotSeededError as e:
        logger.error("%s — seed turtle.ticker_group with the symbols you hold, then re-run", e)
        return 1

    if not summary.files:
        logger.warning("No CSV files found in %s — nothing to import", args.folder)
        return 0

    for f in summary.files:
        if f.failed:
            logger.info("%s: FAILED to parse, nothing stored (see the error above)", f.file_name)
            continue
        logger.info(
            "%s: %d rows, %d buy/sell, %d matched, %d inserted, %d already stored",
            f.file_name,
            f.rows,
            f.buy_sell,
            f.matched,
            f.inserted,
            f.already_stored,
        )
    logger.info(
        "Import complete: %d files, %d rows, %d buy/sell, %d matched, %d inserted, %d already stored, %d buys linked to a signal",
        len(summary.files),
        summary.rows,
        summary.buy_sell,
        summary.matched,
        summary.inserted,
        summary.already_stored,
        summary.linked,
    )

    unseeded = summary.unseeded_symbols
    if unseeded:
        logger.warning(
            "skipped %d USD buy/sell rows for symbols not in group '%s': %s — seed them if held",
            summary.skipped_not_in_group,
            args.ticker_group,
            ", ".join(sorted(unseeded)),
        )

    # Reported after the summary, not instead of it: the operator needs to see what the
    # healthy files stored before being told which one to fix.
    if summary.failed_files:
        logger.error(
            "%d of %d files could not be parsed and stored nothing: %s — fix or remove them and re-run",
            len(summary.failed_files),
            len(summary.files),
            ", ".join(summary.failed_files),
        )
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
