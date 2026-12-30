"""Tests for the client of the public SEC copies."""

from pathlib import Path

import httpx
import pytest

from turtlex.client.sec_reports import FACTS, HOST, SecReportsClient


def _client(answers: dict[str, httpx.Response]) -> SecReportsClient:
    transport = httpx.MockTransport(lambda request: answers[request.url.path])
    return SecReportsClient(httpx.Client(base_url=HOST, transport=transport))


def test_lists_only_the_fact_files() -> None:
    names = ["data/sec_companies.parquet", "data/facts_part_001.parquet", "data/facts_part_000.parquet"]
    client = _client(
        {
            f"/api/datasets/{FACTS}": httpx.Response(200, json={"sha": "abc"}),
            f"/api/datasets/{FACTS}/tree/abc/data": httpx.Response(200, json=[{"path": n} for n in names]),
        }
    )

    assert client.list_fact_files(client.get_revision()) == ["data/facts_part_000.parquet", "data/facts_part_001.parquet"]


def test_a_changed_layout_is_an_error() -> None:
    client = _client({f"/api/datasets/{FACTS}/tree/abc/data": httpx.Response(200, json=[])})

    with pytest.raises(ValueError, match="no data/facts_part_"):
        client.list_fact_files("abc")


def test_downloads_the_given_version(tmp_path: Path) -> None:
    client = _client({f"/datasets/{FACTS}/resolve/abc/data/facts_part_000.parquet": httpx.Response(200, content=b"facts")})

    client.download_facts("abc", "data/facts_part_000.parquet", tmp_path / "file")

    assert (tmp_path / "file").read_bytes() == b"facts"
