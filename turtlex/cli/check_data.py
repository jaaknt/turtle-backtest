"""Nightly check of the downloaded prices and the database backup."""

import argparse
import logging
import sys
from dataclasses import asdict
from datetime import datetime

from turtlex.cli.common import add_logging_args, run_job
from turtlex.config.logging import setup_logging
from turtlex.config.settings import Settings
from turtlex.service.data_check_service import DataCheckService
from turtlex.service.job_run_service import JobRunRecorder

logger = logging.getLogger(__name__)


def create_argument_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(description="Check last night's price download and database backup; changes nothing")
    parser.add_argument(
        "--backup-remote",
        metavar="REMOTE:PATH",
        help="rclone path of the daily backups, e.g. hetzner-backup:turtle/daily. Default: don't check the backup",
    )
    add_logging_args(parser)

    return parser


def main() -> int:
    """Log the findings and return 1 if any of them is a problem."""
    args = create_argument_parser().parse_args()

    setup_logging(args.verbose)
    settings = Settings.from_toml()

    def body(recorder: JobRunRecorder) -> int:
        result = DataCheckService(settings.engine).run(datetime.now().astimezone(), args.backup_remote)
        recorder.add_parameters("result", asdict(result))
        for line in result.review:
            logger.warning(f"Review: {line}")
        for line in result.problems:
            logger.error(f"Problem: {line}")
        logger.info(f"Data check finished: {len(result.problems)} problems, {len(result.review)} to review")
        return 1 if result.problems else 0

    return run_job("check-data", args, settings, body)


if __name__ == "__main__":
    sys.exit(main())
