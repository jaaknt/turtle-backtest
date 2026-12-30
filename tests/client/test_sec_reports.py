"""Tests for the client of the SEC's files."""

from pathlib import Path

import httpx
import pytest
from pytest_mock import MockerFixture

from turtlex.client.sec_reports import FACTS, HOST, TICKERS, SecReportsClient

CONTACT = "Test test@example.com"


def test_downloads_both_files_and_names_the_contact(tmp_path: Path) -> None:
    requests: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, content=request.url.path.encode())

    client = SecReportsClient(CONTACT, httpx.MockTransport(answer))
    client.download_facts(tmp_path / "facts")
    client.download_tickers(tmp_path / "tickers")

    assert (tmp_path / "facts").read_text() == FACTS
    assert (tmp_path / "tickers").read_text() == TICKERS
    assert [str(r.url) for r in requests] == [HOST + FACTS, HOST + TICKERS]
    assert {r.headers["User-Agent"] for r in requests} == {CONTACT}


def test_a_refused_request_is_an_error(tmp_path: Path, mocker: MockerFixture) -> None:
    mocker.patch("tenacity.nap.time.sleep")
    client = SecReportsClient(CONTACT, httpx.MockTransport(lambda _: httpx.Response(403)))

    with pytest.raises(httpx.HTTPStatusError, match="403"):
        client.download_facts(tmp_path / "facts")


@pytest.mark.parametrize("user_agent", [None, ""])
def test_needs_a_contact(user_agent: str | None) -> None:
    with pytest.raises(ValueError, match="SEC_USER_AGENT"):
        SecReportsClient(user_agent)
