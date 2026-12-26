"""Nightly check of the downloaded prices and the database backup.

Reads only: it reports what looks wrong and never changes a price.
"""

import json
import logging
import subprocess
from datetime import date, datetime, timedelta

import polars as pl
from sqlalchemy import Engine

from turtlex.model import DataCheckResult, HistoryDownload, JobRun
from turtlex.repository.query.daily_bars import DailyBarsQueryRepository
from turtlex.repository.query.job_run import JobRunQueryRepository
from turtlex.repository.query.ticker import TickerQueryRepository

logger = logging.getLogger(__name__)

BARS_WINDOW_DAYS = 45
# About 7% of the tickers are delisted and return no bars
MAX_WITHOUT_BARS = 0.15
# On a market holiday one to three stocks still get a bar; such a date is no trading day
MIN_TRADING_DAY_SHARE = 0.05
# Normally 99.8% of the universe has a bar on the newest day
MIN_COVERAGE = 0.95
# Friday to Tuesday morning, the longest normal wait for a new bar
MAX_NEWEST_BAR_AGE_DAYS = 4
# Less than one stock a day in the $1.5B+ universe
LARGE_MOVE = 0.3
# Ordinary dividends move the scale far less than this
LARGE_RESCALING = 0.1
# Trading days without a bar after which a stock is reported, once
STOPPED_AFTER_DAYS = 3
MAX_LISTED = 20


def _listed(items: list[str]) -> str:
    more = f" and {len(items) - MAX_LISTED} more" if len(items) > MAX_LISTED else ""
    return ", ".join(items[:MAX_LISTED]) + more


def _universe_first(symbols: list[str], universe: set[str]) -> str:
    inside = sorted(s for s in symbols if s in universe)
    outside = len(symbols) - len(inside)
    return "; ".join(([_listed(inside)] if inside else []) + ([f"{outside} outside the universe"] if outside else []))


def check_download(download: HistoryDownload, universe: set[str]) -> DataCheckResult:
    """Check what the download reported about itself.

    Args:
        download: Summary of the download; its rescalings may add up several runs
        universe: Tickers listed by name; the others are only counted
    """
    problems: list[str] = []
    review: list[str] = []
    without_bars = len(download.not_stored) + len(download.empty)
    if without_bars > download.tickers * MAX_WITHOUT_BARS and download.tickers:
        problems.append(f"the download got no bars for {without_bars} of {download.tickers} tickers")
    if download.not_stored:
        review.append(f"download failed or was refused, see its log: {_universe_first(download.not_stored, universe)}")
    for kind, factors in (("history", download.rescaled), ("raw prices", download.rescaled_close)):
        large = {s: f for s, f in factors.items() if s in universe and abs(f - 1) > LARGE_RESCALING}
        if large:
            review.append(f"{kind} rescaled by more than {LARGE_RESCALING:.0%}: {_listed([f'{s} x{f:.4g}' for s, f in large.items()])}")
    return DataCheckResult(problems, review)


def check_bars(bars: pl.DataFrame, rescaled: set[str], today: date, checked_until: date | None = None) -> DataCheckResult:
    """Check the recent bars of the strategy universe.

    Args:
        bars: Columns symbol, date and adjusted_close, covering the last weeks
        rescaled: Tickers whose history was just rescaled; checked for large moves in all of
            `bars` instead of the new trading days only
        today: Date the check runs on
        checked_until: Newest trading day covered by the previous check; None checks only the
            newest day
    """
    problems: list[str] = []
    review: list[str] = []
    counts = bars.group_by("date").len().sort("date")
    typical = counts["len"].median()
    if not isinstance(typical, int | float):
        return DataCheckResult([f"no bars at all in the last {BARS_WINDOW_DAYS} days"], [], checked_until)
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
    complete = newest_count >= typical * MIN_COVERAGE
    if not complete:
        problems.append(f"only {newest_count} of about {typical:.0f} stocks have a bar for {newest}")

    # Number of trading days the previous check covered
    covered = len(days) - 1 if checked_until is None else sum(day <= checked_until for day in days)
    new_days = days[covered:]
    bars = bars.filter(pl.col("date").is_in(days)).sort("symbol", "date")

    # Stocks that passed the limit since the previous check, however many days it is ago
    last_bars = bars.group_by("symbol").agg(pl.col("date").max()).sort("date", "symbol")
    newly_stopped = days[max(covered - STOPPED_AFTER_DAYS, 0) : max(len(days) - STOPPED_AFTER_DAYS, 0)]
    stopped = [f"{s} (last {d})" for s, d in last_bars.filter(pl.col("date").is_in(newly_stopped)).iter_rows()]
    if stopped:
        review.append(f"no bars for {STOPPED_AFTER_DAYS} trading days or more: {_listed(stopped)}")

    moves = (
        bars.with_columns((pl.col("adjusted_close") / pl.col("adjusted_close").shift(1).over("symbol") - 1).alias("move"))
        .filter(pl.col("move").abs() > LARGE_MOVE, pl.col("date").is_in(new_days) | pl.col("symbol").is_in(list(rescaled)))
        .select("symbol", "date", "move")
    )
    if not moves.is_empty():
        review.append(f"one-day moves over {LARGE_MOVE:.0%}: {_listed([f'{s} {m:+.0%} on {d}' for s, d, m in moves.iter_rows()])}")
    # An incomplete day is checked again once the rest of its bars have arrived
    until = newest if complete or len(days) == 1 else days[-2]
    return DataCheckResult(problems, review, until)


def check_backup(remote: str, since: datetime) -> list[str]:
    """Return a problem if the newest database backup is missing, too old or can't be read.

    Args:
        remote: rclone path of the folder with the daily backups, e.g. "hetzner-backup:turtle/daily"
        since: The newest backup has to be at least this recent, timezone-aware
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
    if max(times) < since:
        return [f"no backup today, the newest is from {max(times):%Y-%m-%d %H:%M %Z}"]
    return []


def summarize_downloads(runs: list[JobRun]) -> HistoryDownload:
    """Combine what several history downloads did.

    Rescalings add up over all runs, including failed ones, because each is committed at once.
    The other fields come from the last run.

    Args:
        runs: History download runs, oldest first
    """
    summary = HistoryDownload()
    for run in runs:
        # Absent from runs recorded before the download reported it
        history = HistoryDownload(**run.parameters.get("history", {}))
        for total, factors in ((summary.rescaled, history.rescaled), (summary.rescaled_close, history.rescaled_close)):
            for ticker, factor in factors.items():
                total[ticker] = total.get(ticker, 1.0) * factor
        summary.tickers, summary.not_stored, summary.empty = history.tickers, history.not_stored, history.empty
    return summary


class DataCheckService:
    """Runs every data check against one database."""

    def __init__(self, engine: Engine) -> None:
        """Create the service.

        Args:
            engine: Database holding the bars and the job runs
        """
        self._bars = DailyBarsQueryRepository(engine)
        self._job_runs = JobRunQueryRepository(engine)
        self._tickers = TickerQueryRepository(engine)

    def run(self, now: datetime, backup_remote: str | None = None) -> DataCheckResult:
        """Check the last downloads, the recent bars and optionally the backup.

        Covers everything since the last check of an earlier day, so a missed night is made up
        for and a second run on the same day repeats the findings.

        Args:
            now: Current time, timezone-aware
            backup_remote: rclone path of the daily backups; None skips that check
        """
        today = now.date()
        # Not "24 hours ago": a job run by hand yesterday would hide that last night's failed
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
        window_start = midnight - timedelta(days=BARS_WINDOW_DAYS)
        previous = [
            run
            for run in self._job_runs.get_finished_runs("check-data", window_start)
            if run.start_at < midnight and run.parameters.get("result", {}).get("checked_until")
        ]
        checked_until = date.fromisoformat(previous[-1].parameters["result"]["checked_until"]) if previous else None

        downloads = [
            run
            for run in self._job_runs.get_finished_runs("download-eodhd-data", previous[-1].start_at if previous else midnight)
            # Runs from before --status existed don't record it
            if run.parameters["cli"]["data"] == "history" and run.parameters["cli"].get("status") != "inactive"
        ]
        # A run for a few tickers or an old period doesn't replace the nightly one
        nightly = [
            run
            for run in downloads
            if run.status == "success"
            and run.start_at >= midnight
            and run.parameters["cli"]["ticker_limit"] is None
            and date.fromisoformat(run.parameters["cli"]["end_date"]) >= today - timedelta(days=1)
        ]
        problems = [] if nightly else [f"no full history download succeeded on {today}"]

        universe = set(self._tickers.get_qullamaggie_qualified_symbols())
        download = summarize_downloads(downloads)
        if nightly:
            last = summarize_downloads(nightly[-1:])
            download.tickers, download.not_stored, download.empty = last.tickers, last.not_stored, last.empty
            # The download succeeds without it, but new renames would stay in the universe twice
            if "error" in (renamed := nightly[-1].parameters.get("renamed", {})):
                problems.append(f"the renamed ticker search failed: {renamed['error']}")
        of_download = check_download(download, universe)

        rescaled = {s for s, factor in download.rescaled.items() if abs(factor - 1) > LARGE_RESCALING}
        bars = self._bars.get_qualified_universe_bars_pl(window_start.date(), today)
        of_bars = check_bars(bars, rescaled, today, checked_until)
        backup = check_backup(backup_remote, midnight) if backup_remote else []
        return DataCheckResult(
            problems + of_download.problems + of_bars.problems + backup, of_download.review + of_bars.review, of_bars.checked_until
        )
