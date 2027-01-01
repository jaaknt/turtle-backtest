"""The versions of the entry rule study."""

import importlib.util
from datetime import date
from pathlib import Path
from types import ModuleType

import pytest

from turtlex.model import CompanyChecks
from turtlex.research import baseline
from turtlex.research import qullamaggie as qm

_PATH = Path(__file__).parents[2] / "scripts" / "qullamaggie-rules-delisted.py"


@pytest.fixture(scope="module")
def study() -> ModuleType:
    spec = importlib.util.spec_from_file_location("rules_delisted", _PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_version_drops_a_known_rule(study: ModuleType) -> None:
    known = qm.entry_filters(set(), 0.12).keys()
    assert all(set(version.drop) <= known for version in study.VERSIONS)


def test_no_version_needs_stocks_the_cache_lacks(study: ModuleType) -> None:
    assert min(version.traded_value for version in study.VERSIONS) * baseline.TRADED_VALUE_TIMES >= 1


@pytest.mark.parametrize(
    ("cash_flow", "share_growth", "bought_by"),
    [
        (1.0, 0.0, {"no checks", "cash flow only", "shares only", "unknown passes"}),
        (-1.0, 0.0, {"no checks", "shares only"}),
        (1.0, 0.5, {"no checks", "cash flow only"}),
        (1.0, None, {"no checks", "cash flow only", "unknown passes"}),
        (None, 0.5, {"no checks"}),
    ],
)
def test_company_check_versions(study: ModuleType, cash_flow: float | None, share_growth: float | None, bought_by: set[str]) -> None:
    checks = CompanyChecks(date(2020, 1, 1), cash_flow, share_growth)
    versions = [v for v in study.VERSIONS if v.company is not None]
    filters = {v.label: study.company_filter(v, lambda _symbol, _day: checks) for v in versions}
    found = {label: f("A.US", date(2020, 2, 1)) for label, f in filters.items()}
    assert {label for label, c in found.items() if c is not None and c.passed == 2} == bought_by


def test_a_company_without_a_report_passes_only_where_unknown_does(study: ModuleType) -> None:
    allowed = {v.label for v in study.VERSIONS if v.company is not None and v.company(None)}
    assert allowed == {"no checks", "unknown passes"}
