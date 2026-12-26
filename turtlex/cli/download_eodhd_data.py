import argparse
import asyncio
import logging
import sys
from dataclasses import asdict
from datetime import date, timedelta
from typing import get_args

from turtlex.cli.common import add_logging_args, run_job
from turtlex.common.cli import iso_date_type
from turtlex.config.logging import setup_logging
from turtlex.config.settings import Settings
from turtlex.model import HistoryDownload
from turtlex.repository.tables import TickerStatus
from turtlex.service.eodhd_service import EodhdService
from turtlex.service.job_run_service import JobRunRecorder
from turtlex.service.renamed_ticker_service import RenamedTickerService

logger = logging.getLogger(__name__)

# Two years of warm-up before the first study window, which starts in 2010
DELISTED_START = date(2008, 1, 1)


async def download(
    settings: Settings,
    data: str,
    start_date: date,
    end_date: date,
    history: HistoryDownload,
    ticker_limit: int | None = None,
    status: TickerStatus = "active",
) -> None:
    """
    Download the requested EODHD dataset.

    Args:
        settings: Loaded application settings. Loaded by the caller rather than here so the
                 job-run recorder can use the same engine before this coroutine starts.
        data: Which dataset to download - exchange, us_ticker, company, or history.
        ticker_limit: Optional limit on number of tickers to download data for.
                     If None, downloads all tickers. Useful for testing.
        start_date: Start date for historical data. The CLI defaults to 30 days ago.
        end_date: End date for historical data. The CLI defaults to today.
        history: Filled in with what the history dataset's download did; unused for the others.
        status: "inactive" for the delisted stocks; only for us_ticker and history.
    """
    logger.info("Starting EODHD data download script.")
    logger.info(f"Dataset to download: {data}")
    if ticker_limit is not None:
        logger.info(f"Running in TEST MODE - limiting to {ticker_limit} tickers")
    logger.info(f"Date range: {start_date} to {end_date}")

    eodhd_service = None
    try:
        eodhd_service = EodhdService(settings)
        # Download based on data parameter
        if data == "exchange":
            logger.info("Downloading exchange data...")
            await eodhd_service.download_exchanges()

        elif data == "us_ticker":
            logger.info("Downloading US ticker data...")
            await eodhd_service.download_us_tickers(status=status)

        elif data == "company":
            logger.info("Downloading company data...")
            await eodhd_service.download_company_data(ticker_limit=ticker_limit)

        elif data == "history" and status == "inactive":
            logger.info("Downloading historical price data of delisted stocks...")
            await eodhd_service.download_delisted_history(
                history, start_date=start_date.isoformat(), end_date=end_date.isoformat(), ticker_limit=ticker_limit
            )

        elif data == "history":
            logger.info("Downloading historical price data...")
            await eodhd_service.download_historical_data(
                history,
                ticker_limit=ticker_limit,
                start_date=start_date.isoformat(),
                end_date=end_date.isoformat(),
            )

        logger.info("EODHD data download completed successfully.")
    except Exception as e:
        logger.error(f"EODHD data download script failed: {e}", exc_info=True)
        # Re-raise the exception for the script to exit with an error code
        raise
    finally:
        if eodhd_service is not None:
            await eodhd_service.close()
        logger.info("EODHD data download script finished.")


def create_argument_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(
        description="Download data from EODHD for US stocks",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Download exchange data
  uv run download-eodhd-data --data exchange

  # Download US ticker list
  uv run download-eodhd-data --data us_ticker

  # Download company data
  uv run download-eodhd-data --data company --ticker-limit 10

  # Download historical price data
  uv run download-eodhd-data --data history --start-date 2024-01-01 --end-date 2024-12-31

  # Test historical data with 10 tickers
  uv run download-eodhd-data --data history --ticker-limit 10

  # Download delisted stocks: their list first, then their full price history
  uv run download-eodhd-data --data us_ticker --status inactive
  uv run download-eodhd-data --data history --status inactive

  # Test with limited tickers and custom date range
  uv run download-eodhd-data --data history --ticker-limit 10 --start-date 2024-06-01 --end-date 2024-06-30
        """,
    )
    parser.add_argument(
        "--data",
        type=str,
        choices=["exchange", "us_ticker", "company", "history"],
        required=True,
        help="Which dataset to download: exchange, us_ticker, company, or history.",
    )
    parser.add_argument(
        "--status",
        choices=get_args(TickerStatus),
        default="active",
        help="Listed (active) or delisted (inactive) stocks. inactive works with us_ticker and history. Default: active",
    )
    parser.add_argument("--ticker-limit", type=int, metavar="N", help="Limit data download to first N tickers (for testing)")
    parser.add_argument(
        "--start-date",
        type=iso_date_type,
        metavar="YYYY-MM-DD",
        help=f"Start date for historical data (YYYY-MM-DD). Default: 30 days ago, always {DELISTED_START} for --status inactive.",
    )
    parser.add_argument(
        "--end-date",
        type=iso_date_type,
        metavar="YYYY-MM-DD",
        help="End date for historical data (YYYY-MM-DD). Default: today, always today for --status inactive.",
    )
    add_logging_args(parser)

    return parser


def main() -> int:
    """Main entry point for the EODHD download CLI."""
    parser = create_argument_parser()
    args = parser.parse_args()
    delisted = args.status == "inactive"
    if delisted and args.data not in ("us_ticker", "history"):
        parser.error("--status inactive works only with --data us_ticker or history")
    if delisted and (args.start_date or args.end_date):
        parser.error("--status inactive downloads each history once, so it can't be limited by date")
    if args.end_date is None:
        args.end_date = date.today()
    if args.start_date is None:
        args.start_date = DELISTED_START if delisted else date.today() - timedelta(days=30)

    setup_logging(args.verbose)
    settings = Settings.from_toml()

    def body(recorder: JobRunRecorder) -> int:
        history = HistoryDownload()
        try:
            asyncio.run(
                download(
                    settings,
                    data=args.data,
                    start_date=args.start_date,
                    end_date=args.end_date,
                    history=history,
                    ticker_limit=args.ticker_limit,
                    status=args.status,
                )
            )
        finally:
            # Also after a failure: what was rescaled until then is already committed
            if args.data == "history":
                recorder.add_parameters("history", asdict(history))
        if args.data == "history" and args.ticker_limit is None and delisted:
            RenamedTickerService(settings.engine).update_delisted()
        elif args.data == "history" and args.ticker_limit is None:
            # The prices are already stored: a failed search must not fail the run, which would also
            # keep the nightly signal scan from starting. The group stays as it was; check-data reports it
            try:
                RenamedTickerService(settings.engine).update(date.today())
            except Exception as e:
                logger.exception("Renamed ticker search failed; the download itself succeeded")
                recorder.add_parameters("renamed", {"error": str(e)})
        return 0

    return run_job("download-eodhd-data", args, settings, body)


if __name__ == "__main__":
    sys.exit(main())
