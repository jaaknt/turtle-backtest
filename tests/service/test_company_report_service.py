"""Tests for CompanyReportService: the figures per report, and what was known on a signal date."""

import json
import zipfile
from datetime import date
from pathlib import Path
from unittest.mock import Mock

import polars as pl
import pytest

from turtlex.model import CompanyChecks
from turtlex.service.company_report_service import OLD_NUMBERS, CompanyReportService, company_reports, extract_reports

CASH = "NetCashProvidedByUsedInOperatingActivities"
SHARES = "WeightedAverageNumberOfSharesOutstandingBasic"
Fact = tuple[str, float, str, str, str, str]


def _facts(rows: list[Fact], cik: str = "0000000001") -> pl.DataFrame:
    """Facts from (tag, value, start, end, filed, form); every filing date is one report."""
    columns = ["tag", "val", "start", "end", "filed", "form"]
    unit = pl.when(pl.col("tag") == SHARES).then(pl.lit("shares")).otherwise(pl.lit("USD")).alias("unit")
    return pl.DataFrame(rows, schema=columns, orient="row").with_columns(pl.lit(cik).alias("cik"), pl.col("filed").alias("accn"), unit)


ANNUAL: list[Fact] = [
    (CASH, 30.0, "2024-01-01", "2024-03-31", "2024-05-01", "10-Q"),
    (CASH, 100.0, "2024-01-01", "2024-12-31", "2025-02-20", "10-K"),
    (SHARES, 1000.0, "2023-01-01", "2023-12-31", "2025-02-20", "10-K"),
    (SHARES, 1040.0, "2024-01-01", "2024-12-31", "2025-02-20", "10-K"),
]
QUARTER: list[Fact] = [
    (CASH, 30.0, "2024-01-01", "2024-03-31", "2025-05-02", "10-Q"),
    (CASH, -90.0, "2025-01-01", "2025-03-31", "2025-05-02", "10-Q"),
    # after a 2-for-1 split, last year's count is restated in the same report
    (SHARES, 2000.0, "2024-01-01", "2024-03-31", "2025-05-02", "10-Q"),
    (SHARES, 2200.0, "2025-01-01", "2025-03-31", "2025-05-02", "10-Q"),
]


def _write(directory: Path, facts: pl.DataFrame) -> CompanyReportService:
    extract_reports(facts).write_parquet(directory / "reports.parquet")
    pl.DataFrame({"ticker": ["aaa"], "cik": ["0000000001"]}).write_parquet(directory / "tickers.parquet")
    return CompanyReportService(directory)


def test_twelve_months_and_share_growth() -> None:
    reports = extract_reports(_facts([*QUARTER, *ANNUAL]))

    # one quarter alone doesn't give 12 months; the year does; then 100 - 90 - 30
    assert reports["cash_flow"].to_list() == [None, 100.0, -20.0]
    # 2200 / 2000, not 2200 / 1040: both counts come from the same report
    assert reports["share_growth"].to_list() == [None, pytest.approx(0.04), pytest.approx(0.10)]


def test_a_correction_is_not_a_new_report() -> None:
    corrected: Fact = (CASH, 5.0, "2024-01-01", "2024-12-31", "2025-03-30", "10-K/A")

    assert extract_reports(_facts([*ANNUAL, corrected]))["filed"].to_list() == [date(2024, 5, 1), date(2025, 2, 20)]


def test_other_forms_do_not_count() -> None:
    assert extract_reports(_facts([(CASH, 1.0, "2024-01-01", "2024-12-31", "2025-02-01", "8-K")])).is_empty()


def test_a_new_number_goes_on_with_the_old_one() -> None:
    old, new = "0000000001", "0000000002"
    shell: Fact = (CASH, 1.0, "2024-01-01", "2024-12-31", "2025-02-10", "10-K")
    subsidiary: Fact = (CASH, 7.0, "2025-01-01", "2025-06-30", "2025-08-01", "10-Q")
    batches = [_facts([*ANNUAL, subsidiary], old), _facts([shell, *QUARTER], new)]
    links = pl.DataFrame({"cik": [new], "old_cik": [old], "until": ["2025-02-20"]})

    reports = company_reports(batches, links)

    joined = reports.filter(pl.col("cik") == new)
    assert joined["filed"].to_list() == [date(2024, 5, 1), date(2025, 2, 20), date(2025, 5, 2)]
    # the year comes from the old number; neither the shell's year nor the subsidiary's half counts
    assert joined["cash_flow"].to_list() == [None, 100.0, -20.0]
    assert reports.filter(pl.col("cik") == old)["filed"].to_list() == [date(2024, 5, 1), date(2025, 2, 20), date(2025, 8, 1)]


def test_the_list_of_old_numbers() -> None:
    numbers = OLD_NUMBERS["cik"].to_list() + OLD_NUMBERS["old_cik"].to_list()

    assert all(len(cik) == 10 and cik.isdigit() for cik in numbers)
    assert OLD_NUMBERS["old_cik"].is_unique().all()
    assert not set(OLD_NUMBERS["cik"]) & set(OLD_NUMBERS["old_cik"])  # a chain lists every old number under the last
    assert OLD_NUMBERS["until"].str.to_date().is_not_null().all()


def test_only_reports_filed_before_the_signal_count(tmp_path: Path) -> None:
    service = _write(tmp_path, _facts([*ANNUAL, *QUARTER]))

    same_day = service.checks("AAA.US", date(2025, 5, 2))
    next_day = service.checks("AAA.US", date(2025, 5, 3))

    assert same_day is not None
    assert (same_day.report_filed, same_day.passed) == (date(2025, 2, 20), 2)
    assert next_day is not None
    assert (next_day.cash_flow_ok, next_day.no_dilution_ok, next_day.passed) == (False, False, 0)


def test_unknown_without_a_recent_report(tmp_path: Path) -> None:
    service = _write(tmp_path, _facts([*ANNUAL, *QUARTER]))

    assert service.checks("AAA.US", date(2024, 5, 1)) is None  # nothing filed yet
    assert service.checks("AAA.US", date(2025, 9, 14)) is not None  # 135 days after the last one
    assert service.checks("AAA.US", date(2025, 9, 15)) is None  # a newer one must be missing
    assert service.checks("ZZZ.US", date(2025, 5, 3)) is None


def test_given_company_numbers_replace_the_ticker_list(tmp_path: Path) -> None:
    _write(tmp_path, _facts([*ANNUAL, *QUARTER]))
    service = CompanyReportService(tmp_path, ciks={"GONE.US": "0000000001"})

    assert service.checks("GONE.US", date(2025, 5, 3)) is not None
    assert service.checks("AAA.US", date(2025, 5, 3)) is None


def test_nothing_downloaded_yet(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    service = CompanyReportService(tmp_path)

    assert service.checks("AAA.US", date(2025, 5, 3)) is None
    assert service.newest_report is None
    assert "download-sec-reports" in caplog.text


@pytest.mark.parametrize(("growth", "ok"), [(0.049, True), (0.05, False), (None, None)])
def test_share_growth_limit(growth: float | None, ok: bool | None) -> None:
    checks = CompanyChecks(date(2025, 1, 1), 1.0, growth)

    assert checks.no_dilution_ok is ok
    assert checks.passed == (None if ok is None else 1 + ok)


def _client(rows: list[Fact]) -> Mock:
    """A client that serves the SEC's two files: the facts of one company, and an empty file of another."""
    tags: dict[str, dict[str, dict[str, list[dict[str, object]]]]] = {}
    for tag, val, start, end, filed, form in rows:
        units = tags.setdefault(tag, {"units": {}})["units"]
        fact = {"start": start, "end": end, "val": val, "accn": filed, "fy": 2024, "fp": "FY", "form": form, "filed": filed}
        units.setdefault("shares" if tag == SHARES else "USD", []).append(fact)

    def facts(target: Path) -> None:
        with zipfile.ZipFile(target, "w") as archive:
            archive.writestr("CIK0000000001.json", json.dumps({"cik": 1, "entityName": "A", "facts": {"us-gaap": tags}}))
            archive.writestr("CIK0000000002.json", "{}")

    tickers = {"fields": ["cik", "name", "ticker", "exchange"], "data": [[1, "A", "AAA", "NYSE"], [2, "B", "BBB", None]]}
    client = Mock()
    client.download_facts.side_effect = facts
    client.download_tickers.side_effect = lambda target: target.write_text(json.dumps(tickers))
    return client


def test_refresh_replaces_the_stored_reports(tmp_path: Path) -> None:
    CompanyReportService(tmp_path).refresh(_client(ANNUAL))
    CompanyReportService(tmp_path).refresh(_client([*ANNUAL, *QUARTER]))

    service = CompanyReportService(tmp_path)
    assert service.newest_report == date(2025, 5, 2)
    checks = service.checks("AAA.US", date(2025, 5, 3))
    assert checks is not None
    assert (checks.report_filed, checks.cash_flow) == (date(2025, 5, 2), -20.0)
    assert checks.share_growth == pytest.approx(0.10)
    assert service.last_reports() == {"0000000001": date(2025, 5, 2)}
    assert service.ciks() == {"AAA.US": "0000000001", "BBB.US": "0000000002"}
    assert service.checks("BBB.US", date(2025, 5, 3)) is None
    assert sorted(p.name for p in tmp_path.iterdir()) == ["reports.parquet", "tickers.parquet"]


def test_a_failed_refresh_keeps_the_stored_reports(tmp_path: Path) -> None:
    CompanyReportService(tmp_path).refresh(_client(ANNUAL))
    broken = _client(QUARTER)
    broken.download_facts.side_effect = OSError("connection lost")

    with pytest.raises(OSError, match="connection lost"):
        CompanyReportService(tmp_path).refresh(broken)
    with pytest.raises(ValueError, match="layout may have changed"):
        CompanyReportService(tmp_path).refresh(_client([]))

    assert CompanyReportService(tmp_path).newest_report == date(2025, 2, 20)
