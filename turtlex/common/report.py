"""Helpers shared by the research report writers in ``scripts/``."""

from collections.abc import Sequence
from datetime import datetime
from zoneinfo import ZoneInfo

from turtlex.model import CompanyChecks

REPORT_TIMEZONE = ZoneInfo("Europe/Tallinn")


def run_timestamp() -> str:
    """Return the current Tallinn wall-clock time for a report's ``Run date:`` header.

    Studies are re-run from more than one host, so the stamp is pinned to Tallinn rather
    than taken from the host's local zone — otherwise two results written on the same day
    cannot be ordered against each other. The zone name is spelled out in the output so a
    committed result is unambiguous without knowing where it was produced.

    Returns:
        Timestamp formatted as ``YYYY-MM-DD HH:MM:SS Tallinn time``.
    """
    return datetime.now(REPORT_TIMEZONE).strftime("%Y-%m-%d %H:%M:%S Tallinn time")


def config_table(rows: Sequence[tuple[str, str]]) -> str:
    """Render a study's run configuration as the standard `| Parameter | Value |` table.

    Every study writes the same table so its settings can be diffed against another
    study's at a glance. Values that depart from the shared setup — a dropped filter,
    an ungated run, a non-standard algorithm set — are bolded by the caller.

    Args:
        rows: ``(parameter, value)`` pairs, rendered in the order given

    Returns:
        The markdown table, header row included, terminated by a newline.
    """
    lines = ["| Parameter | Value |", "|---|---|"]
    lines.extend(f"| {param} | {value} |" for param, value in rows)
    return "\n".join(lines) + "\n"


CHECKS_HEADER = f"{'Cash 12m':>9} │ {'Shares 1y':>9} │ {'Checks':>6}"


def _dollars(amount: float) -> str:
    """An amount with its sign in millions, or in billions from one billion on: `+$276M`, `-$1.4B`."""
    sign, millions = "-" if amount < 0 else "+", abs(amount) / 1e6
    return f"{sign}${millions / 1000:.1f}B" if millions >= 999.5 else f"{sign}${millions:.0f}M"


def format_checks(checks: CompanyChecks | None) -> str:
    """Render the company checks of a signal as the table cells under CHECKS_HEADER.

    Args:
        checks: The checks, None when the company has no recent SEC report

    Returns:
        str: Cash flow of 12 months, share growth of a year and checks passed, "--" for what is unknown
    """
    cash = _dollars(checks.cash_flow) if checks and checks.cash_flow is not None else "--"
    shares = f"{checks.share_growth * 100:+.1f}%" if checks and checks.share_growth is not None else "--"
    passed = f"{checks.passed}/2" if checks and checks.passed is not None else "--"
    return f"{cash:>9} │ {shares:>9} │ {passed:>6}"
