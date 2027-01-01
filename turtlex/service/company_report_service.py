"""Two checks on the company behind a signal, from the newest report it had filed by then.

Cash flow: operating cash flow of the last 12 months above zero. No dilution: less than 5% more shares
than a year earlier. Since 2027-01-01 the baseline only takes signals that pass both. The pair was picked by
looking at past results, so those can't prove it.

`refresh` turns the SEC's company facts into one small file with a row per report, and `checks` reads it.

A company that gets a new SEC number, mostly with a new holding company, starts there without any history.
`company_report_service.csv` lists the earlier numbers, so that both parts count as one company.
"""

import json
import logging
import tempfile
import zipfile
from bisect import bisect_left
from collections.abc import Iterable, Iterator, Mapping
from datetime import date
from functools import cached_property
from itertools import batched, groupby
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
COMPANIES_PER_BATCH = 500
CIK_DIGITS = 10

FORMS = ("10-Q", "10-K", "10-Q/A", "10-K/A", "10-KT", "10-QT")
# Best first: a company reports under one of these names, and some have changed it over the years
CASH_FLOW_TAGS = ("NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations")
SHARE_TAGS = (
    "WeightedAverageNumberOfSharesOutstandingBasic",
    "WeightedAverageNumberOfShareOutstandingBasicAndDiluted",
    "WeightedAverageNumberOfDilutedSharesOutstanding",
)
REPORT_SCHEMA = {"cik": pl.String, "filed": pl.Date, "period_end": pl.Date, "cash_flow": pl.Float64, "share_growth": pl.Float64}

# What the SEC stores with each number, and with it the company, tag and unit it is filed under
FACT_FIELDS = {"val": pl.Float64, "start": pl.String, "end": pl.String, "filed": pl.String, "accn": pl.String, "form": pl.String}
FACT_SCHEMA = {"cik": pl.String, "tag": pl.String, "unit": pl.String, **FACT_FIELDS}

# The earlier numbers of a company (`old_cik`), each with the last filing date (`until`) that is read from it: many old
# companies go on reporting as a subsidiary. Only those whose figures the new company repeats as its own are listed,
# not takeovers where the accounts go on with the other company's (WWE in TKO, Impax in Amneal)
OLD_NUMBERS = pl.read_csv(Path(__file__).with_suffix(".csv"), infer_schema=False)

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


def read_tickers(path: Path) -> pl.DataFrame:
    """Read the SEC's ticker list.

    Args:
        path: JSON file with the column names under "fields" and the rows under "data"

    Returns:
        One row per ticker, with ticker and cik.
    """
    content = json.loads(path.read_bytes())
    tickers = pl.DataFrame(content["data"], schema=content["fields"], orient="row", infer_schema_length=None)
    return tickers.select("ticker", pl.col("cik").cast(pl.String).str.zfill(CIK_DIGITS))


def read_facts(path: Path) -> Iterator[pl.DataFrame]:
    """Read the facts that the checks need from the SEC's bulk file, some companies at a time to save memory.

    Args:
        path: Zip file with one JSON file per company, named CIK<number>.json

    Yields:
        Frames for `extract_reports`; a company is never split over two of them.
    """
    with zipfile.ZipFile(path) as archive:
        for names in batched(archive.namelist(), COMPANIES_PER_BATCH, strict=False):
            rows: list[tuple[object, ...]] = []
            for name in names:
                cik = name.removeprefix("CIK").removesuffix(".json")
                # Companies without any numbers have an empty file
                tags = json.loads(archive.read(name)).get("facts", {}).get("us-gaap", {})
                for tag in (*CASH_FLOW_TAGS, *SHARE_TAGS):
                    for unit, facts in tags.get(tag, {}).get("units", {}).items():
                        rows.extend((cik, tag, unit, *map(fact.get, FACT_FIELDS)) for fact in facts)
            yield pl.DataFrame(rows, schema=FACT_SCHEMA, orient="row", strict=False)


def extract_reports(facts: pl.DataFrame) -> pl.DataFrame:
    """Work out both figures as they were known on the day each report was filed.

    Args:
        facts: Company facts with the columns of FACT_SCHEMA

    Returns:
        One row per company and newly reported period, with REPORT_SCHEMA.
    """
    days = pl.col("start", "end", "filed").str.to_date(strict=False).cast(pl.Int32)
    rows = (
        facts.filter(
            pl.col("tag").is_in([*CASH_FLOW_TAGS, *SHARE_TAGS]), pl.col("form").is_in(FORMS), pl.col("unit").is_in(["USD", "shares"])
        )
        .select("cik", "tag", "val", "accn", days)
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
    schema = {**REPORT_SCHEMA, "filed": pl.Int32, "period_end": pl.Int32}
    return pl.DataFrame(found, schema=schema, orient="row").with_columns(pl.col("filed", "period_end").cast(pl.Date))


def join_old_numbers(facts: pl.DataFrame, old_numbers: pl.DataFrame = OLD_NUMBERS) -> pl.DataFrame:
    """The facts of the companies with an earlier number, all under the new one.

    Args:
        facts: Company facts with the columns of FACT_SCHEMA
        old_numbers: Columns cik, old_cik and until, as in OLD_NUMBERS

    Returns:
        The old number's facts up to `until`, then the new number's. What the new company filed before is left out: it
        was still an empty shell, or a part of another company.
    """
    old = (
        facts.rename({"cik": "old_cik"})
        .join(old_numbers.select("cik", "old_cik", "until"), on="old_cik")
        .filter(pl.col("filed") <= pl.col("until"))
    )
    new = facts.join(old_numbers.group_by("cik").agg(pl.col("until").max()), on="cik").filter(pl.col("filed") > pl.col("until"))
    return pl.concat([old.select(facts.columns), new.select(facts.columns)])


def company_reports(batches: Iterable[pl.DataFrame], old_numbers: pl.DataFrame = OLD_NUMBERS) -> pl.DataFrame:
    """The reports of all companies, those with an earlier number as one.

    Args:
        batches: Frames from `read_facts`
        old_numbers: Columns cik, old_cik and until, as in OLD_NUMBERS

    Returns:
        One row per company and newly reported period, with REPORT_SCHEMA. An old number also keeps its own reports.
    """
    reports, joined = [], []
    for facts in batches:
        reports.append(extract_reports(facts.filter(~pl.col("cik").is_in(old_numbers["cik"].to_list()))))
        joined.append(join_old_numbers(facts, old_numbers))  # the two numbers are rarely in the same batch
    return pl.concat([*reports, extract_reports(pl.concat(joined))])


class CompanyReportService:
    """Answers the two checks for a stock and a day, and keeps the file behind them up to date."""

    def __init__(self, directory: Path = REPORTS_DIR, ciks: Mapping[str, str] | None = None) -> None:
        """
        Args:
            directory: Where the reports are stored
            ciks: SEC company number of each ticker, as from `TickerQueryRepository.get_ciks`, which also knows
                delisted stocks. Without it the SEC's list of current tickers is used
        """
        self._given_ciks = ciks
        self._reports_path = directory / "reports.parquet"
        self._tickers_path = directory / "tickers.parquet"
        self._directory = directory

    def refresh(self, client: SecReportsClient) -> None:
        """Download the ticker list and the facts, and replace the stored reports.

        Args:
            client: Source of the files

        Raises:
            ValueError: If the facts hold no reports, because the SEC has changed their layout. As after an
                interrupted download, the stored reports stay in place.
        """
        self._directory.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self._directory) as name:
            temp = Path(name)
            client.download_tickers(temp / "tickers.json")
            read_tickers(temp / "tickers.json").write_parquet(temp / "tickers.parquet")
            client.download_facts(temp / "facts.zip")
            reports = company_reports(read_facts(temp / "facts.zip"))
            if reports.is_empty():
                raise ValueError("The SEC file has no reports; its layout may have changed")
            reports.write_parquet(temp / "reports.parquet")
            (temp / "tickers.parquet").replace(self._tickers_path)
            (temp / "reports.parquet").replace(self._reports_path)
        logger.info(f"Stored {reports.height} SEC reports of {reports['cik'].n_unique()} companies")

    def ciks(self) -> dict[str, str]:
        """The SEC company number of each current ticker, by ticker code in "TICKER.US" format."""
        tickers = pl.read_parquet(self._tickers_path)
        return {f"{ticker.upper()}.US": cik for ticker, cik in tickers.select("ticker", "cik").iter_rows()}

    def last_reports(self) -> dict[str, date]:
        """Filing date of the newest stored report of each company, by its SEC company number."""
        reports = pl.read_parquet(self._reports_path, columns=["cik", "filed"])
        return dict(reports.group_by("cik").agg(pl.col("filed").max()).iter_rows())

    @cached_property
    def _by_symbol(self) -> dict[str, list[CompanyChecks]]:
        """The reports of each stock, oldest first; empty if nothing was downloaded yet."""
        if not self._reports_path.exists() or (self._given_ciks is None and not self._tickers_path.exists()):
            logger.warning("No SEC reports stored, so the company checks are unknown; run download-sec-reports")
            return {}
        ciks = self.ciks() if self._given_ciks is None else self._given_ciks
        reports = pl.read_parquet(self._reports_path).filter(pl.col("cik").is_in(set(ciks.values()))).sort("cik", "filed", "period_end")
        by_cik: dict[str, list[CompanyChecks]] = {}
        for cik, filed, cash_flow, share_growth in reports.select("cik", "filed", "cash_flow", "share_growth").iter_rows():
            by_cik.setdefault(cik, []).append(CompanyChecks(filed, cash_flow, share_growth))
        return {symbol: by_cik[cik] for symbol, cik in ciks.items() if cik in by_cik}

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
