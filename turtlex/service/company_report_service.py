"""Two checks on the company behind a signal, from the newest report it had filed by then.

Cash flow: operating cash flow of the last 12 months above zero. No dilution: at most 5% more shares
than a year earlier. They are recorded to be judged on new signals and must not filter anything: the
pair was picked by looking at past results, so those can't prove it.

`refresh` turns the SEC company facts into one small file with a row per report, and `checks` reads it.
"""

import logging
import tempfile
from bisect import bisect_left
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from functools import cached_property
from itertools import groupby
from operator import itemgetter
from pathlib import Path

import polars as pl

from turtlex.client.sec_reports import SecReportsClient
from turtlex.model import CompanyChecks

logger = logging.getLogger(__name__)

REPORTS_DIR = Path(__file__).resolve().parents[2] / ".cache" / "sec-reports"

# Reports are at most about four months apart (a 10-Q in early November, the 10-K in early March).
# After longer than this a newer one must exist that the data doesn't have, so the check is unknown.
MAX_REPORT_AGE_DAYS = 135
DOWNLOADS = 4

FORMS = ("10-Q", "10-K", "10-Q/A", "10-K/A", "10-KT", "10-QT")
# Best first: a company reports under one of these names, and some have changed it over the years
CASH_FLOW_TAGS = ("NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations")
SHARE_TAGS = (
    "WeightedAverageNumberOfSharesOutstandingBasic",
    "WeightedAverageNumberOfShareOutstandingBasicAndDiluted",
    "WeightedAverageNumberOfDilutedSharesOutstanding",
)
REPORT_SCHEMA = {"cik": pl.String, "filed": pl.Date, "period_end": pl.Date, "cash_flow": pl.Float64, "share_growth": pl.Float64}

MONTH_DAYS = 30.44
YEAR_DAYS = 365
PERIOD_TOLERANCE_DAYS = 16  # fiscal quarters have 12 to 14 weeks
END_TOLERANCE_DAYS = 10  # fiscal years end on a weekday, not on the same date
NEW_PERIOD_DAYS = 45  # a period that ends less than this after the last one is a correction, not a new report


class _Series:
    """One figure of one company: its value for each period, by the period's end day and length in months."""

    def __init__(self) -> None:
        self._values: dict[int, dict[int, float]] = {}

    def add(self, start: int, end: int, value: float) -> None:
        """Store a value; a later one for the same period replaces it. Unusual lengths are left out."""
        for months in (3, 6, 9, 12):
            if abs(end - start + 1 - months * MONTH_DAYS) <= PERIOD_TOLERANCE_DAYS:
                self._values.setdefault(end, {})[months] = value

    def get(self, end: int, months: int) -> float | None:
        """The value of the period of that length that ends nearest to `end`, None if there is none close."""
        near = min(self._values, key=lambda e: abs(e - end), default=None)
        return self._values[near].get(months) if near is not None and abs(near - end) <= END_TOLERANCE_DAYS else None

    def last_12_months(self, end: int) -> float | None:
        """The value over the year up to `end`: last fiscal year + this year so far - the same part of last year."""
        whole = self.get(end, 12)
        if whole is not None:
            return whole
        for months in (9, 6, 3):
            so_far, before = self.get(end, months), self.get(end - YEAR_DAYS, months)
            fiscal_year = self.get(end - round(months * MONTH_DAYS), 12)
            if so_far is not None and before is not None and fiscal_year is not None:
                return fiscal_year + so_far - before
        return None


def _share_growth(shares: dict[str, _Series], end: int) -> float | None:
    """Growth of the share count over a year, both counts from one report, so that a split cancels out."""
    for tag in SHARE_TAGS:
        if tag not in shares:
            continue
        for months in (3, 12, 6, 9):
            now, before = shares[tag].get(end, months), shares[tag].get(end - YEAR_DAYS, months)
            if now and before:
                return now / before - 1
    return None


def extract_reports(facts: pl.DataFrame) -> pl.DataFrame:
    """Work out both figures as they were known on the day each report was filed.

    Args:
        facts: Company facts with cik, tag, val, start_date, end_date, filed_date, accn, form and unit

    Returns:
        One row per company and newly reported period, with REPORT_SCHEMA.
    """
    day = {name: pl.col(f"{name}_date").str.to_date(strict=False).cast(pl.Int32).alias(name) for name in ("start", "end", "filed")}
    rows = (
        facts.filter(
            pl.col("tag").is_in([*CASH_FLOW_TAGS, *SHARE_TAGS]), pl.col("form").is_in(FORMS), pl.col("unit").is_in(["USD", "shares"])
        )
        .select("cik", "tag", "val", "accn", *day.values())
        .drop_nulls()
        .filter(pl.col("end") <= pl.col("filed"))
        .sort("cik", "filed", "accn", "end")
    )
    found: list[tuple[str, int, int, float | None, float | None]] = []
    # Plain tuples: a frame per report would take minutes for the 400,000 reports
    columns = rows.select("cik", "filed", "accn", "tag", "val", "start", "end").iter_rows()
    for cik, company in groupby(columns, key=itemgetter(0)):
        cash = {tag: _Series() for tag in CASH_FLOW_TAGS}
        newest = 0
        for (filed, _accn), report in groupby(company, key=itemgetter(1, 2)):
            shares: dict[str, _Series] = {}
            end = 0
            for *_, tag, value, first, last in report:
                if tag in cash:
                    cash[tag].add(first, last, value)
                    end = max(end, last)
                else:
                    shares.setdefault(tag, _Series()).add(first, last, value)
            if end <= newest + NEW_PERIOD_DAYS:
                continue
            newest = end
            flows = (cash[tag].last_12_months(end) for tag in CASH_FLOW_TAGS)
            found.append((cik, filed, end, next((f for f in flows if f is not None), None), _share_growth(shares, end)))
    days = {**REPORT_SCHEMA, "filed": pl.Int32, "period_end": pl.Int32}
    return pl.DataFrame(found, schema=days, orient="row").with_columns(pl.col("filed", "period_end").cast(pl.Date))


class CompanyReportService:
    """Answers the two checks for a stock and a day, and keeps the file behind them up to date."""

    def __init__(self, directory: Path = REPORTS_DIR) -> None:
        """
        Args:
            directory: Where the reports are stored
        """
        self._reports_path = directory / "reports.parquet"
        self._tickers_path = directory / "tickers.parquet"
        self._revision_path = directory / "revision"
        self._directory = directory

    def refresh(self, client: SecReportsClient) -> bool:
        """Download the ticker list, and the reports if the public copy has changed since the last time.

        Args:
            client: Source of the files

        Returns:
            bool: Whether there were new reports. An interrupted download leaves the stored ones in place.
        """
        self._directory.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self._directory) as name:
            temp = Path(name)
            client.download_tickers(temp / "tickers.parquet")
            pl.read_parquet(temp / "tickers.parquet", columns=["ticker", "cik"]).write_parquet(temp / "mapping.parquet")
            (temp / "mapping.parquet").replace(self._tickers_path)

            revision = client.get_revision()
            if self._reports_path.exists() and self._revision_path.exists() and self._revision_path.read_text() == revision:
                logger.info("No new SEC reports in the public copy")
                return False

            def load(file: str) -> pl.DataFrame:
                target = temp / Path(file).name
                client.download_facts(revision, file, target)
                wanted = pl.scan_parquet(target).filter(pl.col("tag").is_in([*CASH_FLOW_TAGS, *SHARE_TAGS]))
                facts = wanted.select("cik", "tag", "val", "start_date", "end_date", "filed_date", "accn", "form", "unit").collect(
                    engine="streaming"
                )
                target.unlink()
                logger.debug(f"{file}: {facts.height} facts")
                return extract_reports(facts)

            with ThreadPoolExecutor(DOWNLOADS) as pool:
                reports = pl.concat(pool.map(load, client.list_fact_files(revision)))
            reports.write_parquet(temp / "reports.parquet")
            (temp / "reports.parquet").replace(self._reports_path)
            self._revision_path.write_text(revision)
        logger.info(f"Stored {reports.height} SEC reports of {reports['cik'].n_unique()} companies")
        return True

    @cached_property
    def _by_symbol(self) -> dict[str, list[CompanyChecks]]:
        """The reports of each listed stock, oldest first; empty if nothing was downloaded yet."""
        if not (self._reports_path.exists() and self._tickers_path.exists()):
            logger.warning("No SEC reports stored, so the company checks are unknown; run download-sec-reports")
            return {}
        tickers = pl.read_parquet(self._tickers_path).select((pl.col("ticker").str.to_uppercase() + ".US").alias("symbol"), "cik")
        joined = pl.read_parquet(self._reports_path).join(tickers, on="cik").sort("symbol", "filed", "period_end")
        found: dict[str, list[CompanyChecks]] = {}
        for symbol, filed, cash_flow, share_growth in joined.select("symbol", "filed", "cash_flow", "share_growth").iter_rows():
            found.setdefault(symbol, []).append(CompanyChecks(filed, cash_flow, share_growth))
        return found

    @property
    def newest_report(self) -> date | None:
        """Filing date of the newest stored report, None if nothing was downloaded yet."""
        return max((reports[-1].report_filed for reports in self._by_symbol.values()), default=None)

    def checks(self, symbol: str, day: date) -> CompanyChecks | None:
        """The checks as they could be known on a signal date.

        Args:
            symbol: Ticker code in "TICKER.US" format
            day: Signal date; only reports filed before it count

        Returns:
            CompanyChecks | None: From the newest report, or None if the company has filed none, as is usual
                for foreign ones, or if it is so old that a newer one must be missing from the data.
        """
        reports = self._by_symbol.get(symbol, [])
        at = bisect_left(reports, day, key=lambda r: r.report_filed) - 1
        if at < 0 or (day - reports[at].report_filed).days > MAX_REPORT_AGE_DAYS:
            return None
        return reports[at]
