"""The cohorts of the v3.0 study."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import polars as pl
import pytest

_PATH = Path(__file__).parents[2] / "scripts" / "qullamaggie-cohorts-v3.py"


@pytest.fixture(scope="module")
def study() -> ModuleType:
    spec = importlib.util.spec_from_file_location("cohorts_v3", _PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses looks the module up
    spec.loader.exec_module(module)
    return module


def test_every_value_is_in_exactly_one_cohort(study: ModuleType) -> None:
    for rule in study.RULES:
        edges = [float(edge) for edge in rule.edges]
        values = pl.DataFrame({rule.column: [edges[0] - 1, *edges, *((a + b) / 2 for a, b in zip(edges, edges[1:], strict=False)), 9e9]})

        hits = values.select(condition.cast(pl.Int8).alias(name) for name, condition in rule.groups())

        assert hits.sum_horizontal().to_list() == [1] * values.height, rule.name
