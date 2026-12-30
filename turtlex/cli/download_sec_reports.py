"""Download the SEC company reports behind the cash-flow and dilution checks of each signal."""

import argparse
import logging
import sys

from turtlex.cli.common import add_logging_args, run_job
from turtlex.client.sec_reports import SecReportsClient
from turtlex.config.logging import setup_logging
from turtlex.config.settings import Settings
from turtlex.repository.ingest import TickerCikRepository
from turtlex.service.company_report_service import CompanyReportService
from turtlex.service.job_run_service import JobRunRecorder

logger = logging.getLogger(__name__)


def create_argument_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(description="Download SEC company reports (about 1.4 GB)")
    add_logging_args(parser)
    return parser


def main() -> int:
    """Refresh the stored reports and log how recent they are."""
    args = create_argument_parser().parse_args()

    setup_logging(args.verbose)
    settings = Settings.from_toml()

    def body(recorder: JobRunRecorder) -> int:
        service = CompanyReportService()
        service.refresh(SecReportsClient(settings.sec_user_agent))
        ciks_changed = TickerCikRepository(settings.engine).set_ciks(service.ciks(), "active")
        recorder.add_parameters("result", {"ciks_changed": ciks_changed, "newest_report": str(service.newest_report)})
        logger.info(f"SEC reports go up to {service.newest_report}")
        return 0

    return run_job("download-sec-reports", args, settings, body)


if __name__ == "__main__":
    sys.exit(main())
