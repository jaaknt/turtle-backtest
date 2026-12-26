"""The versions of the entry rule study."""

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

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
