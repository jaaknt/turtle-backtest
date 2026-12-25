"""Nightly check of the downloaded prices and the database backup.

Reads only: it reports what looks wrong and never changes a price.
"""

import json
import logging
import subprocess
from datetime import date, datetime, timedelta

import polars as pl
from sqlalchemy import Engine

from turtlex.model import DataCheckResult, HistoryDownload
from turtlex.repository.query.daily_bars import DailyBarsQueryRepository
from turtlex.repository.query.job_run import JobRunQueryRepository

logger = logging.getLogger(__name__)

# The nightly jobs run every 24 hours, so anything older than this is from the night before
MAX_JOB_AGE = timedelta(hours=24)
BARS_WINDOW_DAYS = 45
# On a market holiday one to three stocks still get a bar; such a date is no trading day
MIN_TRADING_DAY_SHARE = 0.5
# Normally 99.8% of the universe has a bar on the newest day
MIN_COVERAGE = 0.95
# Friday to Tuesday morning, the longest normal wait for a new bar
MAX_NEWEST_BAR_AGE_DAYS = 4
# About one stock a day in the $1.5B+ universe
LARGE_MOVE = 0.3
# Ordinary dividends move the scale far less than this
LARGE_RESCALING = 0.1
# Reported on exactly this many missed trading days, so a delisted stock isn't listed every night
STOPPED_AFTER_DAYS = 3
MAX_LISTED = 20


def _listed(items: list[str]) -> str:
    more = f" and {len(items) - MAX_LISTED} more" if len(items) > MAX_LISTED else ""
    return ", ".join(items[:MAX_LISTED]) + more


def check_bars(bars: pl.DataFrame, download: HistoryDownload, today: date) -> DataCheckResult:
    """Check the recent bars of the strategy universe.

    Args:
        bars: Columns symbol, date and adjusted_close, covering the last weeks
        download: What last night's download rescaled; those tickers have their whole window
            checked for large moves instead of the newest day only
        today: Date the check runs on
    """
    problems: list[str] = []
    review: list[str] = []
    counts = bars.group_by("date").len().sort("date")
    typical = counts["len"].median()
    if not isinstance(typical, int | float):
        return DataCheckResult([f"no bars at all in the last {BARS_WINDOW_DAYS} days"], [])
    trading_days = counts.filter(pl.col("len") >= typical * MIN_TRADING_DAY_SHARE)
    days = trading_days["date"].to_list()
    newest, newest_count = trading_days.row(-1)

    if (today - newest).days > MAX_NEWEST_BAR_AGE_DAYS:
        problems.append(f"the newest bars are from {newest}")
    else:
        expected = today - timedelta(days=1)
        while expected.weekday() >= 5:
            expected -= timedelta(days=1)
        if newest < expected:
            found = counts.filter(pl.col("date") == expected)["len"].sum()
            review.append(f"only {found} of about {typical:.0f} stocks have a bar for {expected}; normal after a market holiday")
    if newest_count < typical * MIN_COVERAGE:
        problems.append(f"only {newest_count} of about {typical:.0f} stocks have a bar for {newest}")

    bars = bars.filter(pl.col("date").is_in(days)).sort("symbol", "date")
    if len(days) > STOPPED_AFTER_DAYS:
        last_day = days[-1 - STOPPED_AFTER_DAYS]
        last_bars = bars.group_by("symbol").agg(pl.col("date").max())
        stopped = sorted(last_bars.filter(pl.col("date") == last_day)["symbol"])
        if stopped:
            review.append(f"no bars since {last_day}: {_listed(stopped)}")

    rescaled = {symbol: factor for symbol, factor in download.rescaled.items() if abs(factor - 1) > LARGE_RESCALING}
    if rescaled:
        review.append(f"history rescaled by more than {LARGE_RESCALING:.0%}: {_listed([f'{s} x{f:.4g}' for s, f in rescaled.items()])}")
    moves = (
        bars.with_columns((pl.col("adjusted_close") / pl.col("adjusted_close").shift(1).over("symbol") - 1).alias("move"))
        .filter(pl.col("move").abs() > LARGE_MOVE, (pl.col("date") == newest) | pl.col("symbol").is_in(list(rescaled)))
        .select("symbol", "date", "move")
    )
    if not moves.is_empty():
        review.append(f"one-day moves over {LARGE_MOVE:.0%}: {_listed([f'{s} {m:+.0%} on {d}' for s, d, m in moves.iter_rows()])}")
    return DataCheckResult(problems, review)


def check_backup(remote: str, now: datetime) -> list[str]:
    """Return a problem if the newest database backup is missing, too old or can't be read.

    Args:
        remote: rclone path of the folder with the daily backups, e.g. "hetzner-backup:turtle/daily"
        now: Current time, timezone-aware
    """
    command = ["rclone", "lsjson", "--files-only", "--include", "trading_*.dump", remote]
    try:
        output = subprocess.run(command, capture_output=True, text=True, check=True, timeout=120).stdout
    except subprocess.CalledProcessError as e:
        return [f"can't list the backups in {remote}: {e.stderr.strip()}"]
    except (OSError, subprocess.TimeoutExpired) as e:
        return [f"can't list the backups in {remote}: {e}"]
    times = [datetime.fromisoformat(file["ModTime"]) for file in json.loads(output)]
    if not times:
        return [f"there is no backup in {remote}"]
    if now - max(times) > MAX_JOB_AGE:
        return [f"the newest backup is from {max(times):%Y-%m-%d %H:%M %Z}"]
    return []


class DataCheckService:
    """Runs every data check against one database."""

    def __init__(self, engine: Engine) -> None:
        """Create the service.

        Args:
            engine: Database holding the bars and the job runs
        """
        self._bars = DailyBarsQueryRepository(engine)
        self._job_runs = JobRunQueryRepository(engine)

    def run(self, now: datetime, backup_remote: str | None = None) -> DataCheckResult:
        """Check last night's download, the recent bars and optionally the backup.

        Args:
            now: Current time, timezone-aware
            backup_remote: rclone path of the daily backups; None skips that check
        """
        problems: list[str] = []
        review: list[str] = []
        download = HistoryDownload(rescaled={}, not_stored=[])
        runs = [
            parameters
            for parameters in self._job_runs.get_successful_run_parameters("download-eodhd-data", now - MAX_JOB_AGE)
            if parameters["cli"]["data"] == "history" and parameters["cli"]["ticker_limit"] is None
        ]
        if not runs:
            problems.append("no history download succeeded in the last 24 hours")
        for parameters in runs:
            # Absent from runs recorded before the download reported it
            history = parameters.get("history", {"rescaled": {}, "not_stored": []})
            download.rescaled.update(history["rescaled"])
            download.not_stored.extend(t for t in history["not_stored"] if t not in download.not_stored)
        if download.not_stored:
            review.append(f"nothing stored by the download, see its log: {_listed(download.not_stored)}")

        today = now.date()
        bars = self._bars.get_qualified_universe_bars_pl(today - timedelta(days=BARS_WINDOW_DAYS), today)
        result = check_bars(bars, download, today)
        backup = check_backup(backup_remote, now) if backup_remote else []
        return DataCheckResult(problems + result.problems + backup, review + result.review)
