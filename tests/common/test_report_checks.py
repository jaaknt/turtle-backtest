"""Tests for the company check cells shared by signal-runner and the signal report."""

from datetime import date

import pytest

from turtlex.common.report import CHECKS_HEADER, format_checks
from turtlex.model import CompanyChecks


@pytest.mark.parametrize(
    ("cash_flow", "share_growth", "cells"),
    [
        (275_751_000.0, 0.0332, ["+$276M", "+3.3%", "2/2"]),
        (-1_353_000_000.0, -0.006, ["-$1.4B", "-0.6%", "1/2"]),
        (999_900_000.0, None, ["+$1.0B", "--", "--"]),
    ],
)
def test_cells_line_up_with_the_header(cash_flow: float, share_growth: float | None, cells: list[str]) -> None:
    text = format_checks(CompanyChecks(date(2026, 5, 1), cash_flow, share_growth))

    assert [c.strip() for c in text.split("│")] == cells
    assert len(text) == len(CHECKS_HEADER) == len(format_checks(None))
