"""Repositories for the data-ingest paths' reads and writes.

The EODHD download repositories are async (AsyncSession); the Lightyear statement
importer, the signal writer, the job-run recorder and the ticker group writer are sync
(Engine), matching the sync code they run from.
"""

from turtlex.repository.ingest.company import CompanyRepository
from turtlex.repository.ingest.daily_bars import DailyBarsRepository
from turtlex.repository.ingest.exchange import ExchangeRepository
from turtlex.repository.ingest.job_run import JobRunRepository
from turtlex.repository.ingest.lightyear import LightyearRepository
from turtlex.repository.ingest.signal import SignalRepository
from turtlex.repository.ingest.ticker import TickerRepository
from turtlex.repository.ingest.ticker_group import TickerGroupRepository

__all__ = [
    "CompanyRepository",
    "DailyBarsRepository",
    "ExchangeRepository",
    "JobRunRepository",
    "LightyearRepository",
    "SignalRepository",
    "TickerGroupRepository",
    "TickerRepository",
]
