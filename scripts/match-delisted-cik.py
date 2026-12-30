#!/usr/bin/env python3
"""
Find the SEC company number (CIK) of delisted stocks by their name.

The SEC's ticker list has only current tickers, so stocks delisted before turtle.ticker had a cik
column are matched against its list of all current and former company names. A match counts only if
it is the one company of that name whose last 10-Q or 10-K was filed around the last trading day, and if
that company has no other ticker today.

Needs the reports of download-sec-reports and SEC_USER_AGENT. Reads the database selected by
ACTIVE_PROFILE and prints what would change. Nothing is written without --apply.
"""

import argparse
import logging
import re
import tempfile
from collections.abc import Iterable, Mapping
from datetime import date
from pathlib import Path

from turtlex.cli.common import add_logging_args
from turtlex.client.sec_reports import SecReportsClient
from turtlex.config.logging import setup_logging
from turtlex.config.settings import Settings
from turtlex.repository.ingest import TickerCikRepository
from turtlex.service.company_report_service import CompanyReportService

logger = logging.getLogger(__name__)

# The last report comes before the last trading day, or after it when the company filed on for a while
MAX_DAYS_BEFORE = 200
MAX_DAYS_AFTER = 400

_LEGAL_FORMS = frozenset(
    "the inc incorporated corp corporation co company ltd limited plc lp llc sa nv ag class a b c common stock ordinary shares".split()
)


def simplify(name: str) -> str:
    """Reduce a company name to what stays the same between sources.

    Args:
        name: Name as EODHD or the SEC writes it, such as "BED BATH & BEYOND INC"

    Returns:
        Lower-case letters and digits without the legal form, empty if nothing else is in the name.
    """
    name = re.sub(r"/[a-z]{2,3}/?$", "", name.lower().strip())  # the SEC adds a state or /NEW/: "ACME CORP /DE/"
    words = re.sub(r"[^a-z0-9]+", " ", name.replace("&", " and ").replace("'", "").replace(".", "")).split()
    if words[:1] == ["the"]:
        del words[0]
    while words and words[-1] in _LEGAL_FORMS:
        words.pop()
    return "".join(w for w in words if w != "and")


def read_names(path: Path, wanted: set[str]) -> dict[str, set[str]]:
    """Read which companies have or had a name.

    Args:
        path: The SEC's list, with a line "NAME:0000000001:" per name
        wanted: Simplified names to look for

    Returns:
        Company numbers by simplified name.
    """
    found: dict[str, set[str]] = {}
    with path.open(encoding="latin-1") as lines:
        for line in lines:
            name, cik, _ = line.rsplit(":", 2)
            if (key := simplify(name)) in wanted:
                found.setdefault(key, set()).add(cik)
    return found


def match(
    stocks: Iterable[tuple[str, str, date]],
    names: Mapping[str, set[str]],
    last_reports: Mapping[str, date],
    current: Mapping[str, str],
) -> tuple[dict[str, str], list[str]]:
    """Match stocks to companies.

    Args:
        stocks: Code, name and last trading day of each stock
        names: Company numbers by simplified name
        last_reports: Filing date of each company's last 10-Q or 10-K
        current: Company number by code of the tickers listed today

    Returns:
        Company number by code, and the codes for which several companies fit, or one that has another
        ticker today and so may only share the name.
    """
    matched: dict[str, str] = {}
    unclear: list[str] = []
    listed = set(current.values())
    for code, name, last_bar in stocks:
        ciks = [
            cik
            for cik in names.get(simplify(name), ())
            if cik in last_reports and -MAX_DAYS_BEFORE <= (last_reports[cik] - last_bar).days <= MAX_DAYS_AFTER
        ]
        if len(ciks) == 1 and (ciks[0] not in listed or current.get(code) == ciks[0]):
            matched[code] = ciks[0]
        elif ciks:
            unclear.append(code)
    return matched, unclear


def main() -> None:
    """Match the delisted stocks, print the matches and store them with --apply."""
    parser = argparse.ArgumentParser(description="Find the SEC company number of delisted stocks by name")
    parser.add_argument("--apply", action="store_true", help="write the matches to the database (default: only print them)")
    add_logging_args(parser)
    args = parser.parse_args()
    setup_logging(args.verbose)
    settings = Settings.from_toml()

    repository = TickerCikRepository(settings.engine)
    stocks = repository.fetch_delisted_without_cik()
    service = CompanyReportService()
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "names.txt"
        SecReportsClient(settings.sec_user_agent).download_names(path)
        names = read_names(path, {simplify(name) for _, name, _ in stocks} - {""})

    matched, unclear = match(stocks, names, service.last_reports(), service.ciks())
    for code, name, last_bar in stocks:
        if code in matched:
            print(f"{code:<16} {matched[code]}  last traded {last_bar}  {name}")
    print(f"{len(stocks)} delisted stocks without a company number: {len(matched)} matched, {len(unclear)} unclear, the rest not found")
    print(f"Unclear: {', '.join(unclear) or 'none'}")
    if args.apply:
        repository.set_ciks(matched, "inactive")
    else:
        print("Nothing written; use --apply to store the matches")


if __name__ == "__main__":
    main()
