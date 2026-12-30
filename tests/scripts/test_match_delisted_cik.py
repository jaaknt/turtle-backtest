"""Tests for how scripts/match-delisted-cik.py matches delisted stocks to SEC companies."""

import importlib.util
from datetime import date
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "match-delisted-cik.py"
spec = importlib.util.spec_from_file_location("match_delisted_cik", SCRIPT)
assert spec is not None and spec.loader is not None
script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(script)

LAST_BAR = date(2023, 5, 1)


@pytest.mark.parametrize(
    ("eodhd", "sec"),
    [
        ("Bed Bath & Beyond Inc.", "BED BATH & BEYOND INC"),
        ("Macy's Inc", "MACYS, INC."),
        ("Acme Corporation Class A", "ACME CORP /DE/"),
        ("U.S. Steel", "US STEEL CORP"),
    ],
)
def test_names_that_are_the_same_company(eodhd: str, sec: str) -> None:
    assert script.simplify(eodhd) == script.simplify(sec) != ""


@pytest.mark.parametrize(("one", "other"), [("New Home Company Inc", "HOME CO"), ("New England Realty", "ENGLAND REALTY")])
def test_names_of_different_companies(one: str, other: str) -> None:
    assert script.simplify(one) != script.simplify(other)


def test_reads_only_the_wanted_names(tmp_path: Path) -> None:
    path = tmp_path / "names.txt"
    path.write_text("ACME CORP:0000000001:\nACME INC:0000000002:\nA: B LTD:0000000003:\nOTHER:0000000004:\n")

    assert script.read_names(path, {"acme"}) == {"acme": {"0000000001", "0000000002"}}


@pytest.mark.parametrize(
    ("last_reports", "matched", "unclear"),
    [
        ({"1": date(2023, 2, 1)}, {"AAA.US": "1"}, []),
        ({"1": date(2023, 2, 1), "2": date(2010, 2, 1)}, {"AAA.US": "1"}, []),  # the other one stopped long before
        ({"1": date(2023, 2, 1), "2": date(2023, 3, 1)}, {}, ["AAA.US"]),
        ({"1": date(2026, 2, 1)}, {}, []),  # still files years later, so not the delisted one
        ({}, {}, []),
    ],
)
def test_match_needs_one_company_that_stopped_reporting_then(
    last_reports: dict[str, date], matched: dict[str, str], unclear: list[str]
) -> None:
    stocks = [("AAA.US", "Acme Inc", LAST_BAR), ("BBB.US", "Inc", LAST_BAR)]

    assert script.match(stocks, {"acme": {"1", "2"}}, last_reports, {}) == (matched, unclear)


@pytest.mark.parametrize(("ticker", "matched", "unclear"), [("ZZZ.US", {}, ["AAA.US"]), ("AAA.US", {"AAA.US": "1"}, [])])
def test_a_company_with_another_ticker_today_is_unclear(ticker: str, matched: dict[str, str], unclear: list[str]) -> None:
    result = script.match([("AAA.US", "Acme Inc", LAST_BAR)], {"acme": {"1"}}, {"1": date(2023, 6, 1)}, {ticker: "1"})

    assert result == (matched, unclear)
