"""Tests for EodhdApiClient response parsing."""

from unittest.mock import AsyncMock

import httpx
import pytest
from pytest_mock import MockerFixture

from turtlex.client.eodhd import EodhdApiClient
from turtlex.config.model import AppConfig


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def _make_client() -> EodhdApiClient:
    return EodhdApiClient(AppConfig(name="test", debug=False, eodhd={"api_key": "test-key"}))


def _ticker_record(code: str, name: str | None) -> dict:
    return {"Code": code, "Name": name, "Country": "USA", "Exchange": "NASDAQ", "Currency": "USD", "Type": "Common Stock"}


@pytest.mark.anyio
async def test_get_tickers_skips_invalid_records() -> None:
    client = _make_client()
    client._get = AsyncMock(
        return_value=[
            _ticker_record("AAPL", "Apple Inc"),
            _ticker_record("BAD", None),  # null Name — must be skipped, not raise
            _ticker_record("MSFT", "Microsoft Corp"),
        ]
    )
    tickers = await client.get_tickers_for_exchange("US")
    assert [t.code for t in tickers] == ["AAPL", "MSFT"]


@pytest.mark.anyio
async def test_get_tickers_non_list_response_raises() -> None:
    client = _make_client()
    client._get = AsyncMock(return_value={"error": "unexpected"})
    with pytest.raises(TypeError):
        await client.get_tickers_for_exchange("US")


@pytest.mark.anyio
@pytest.mark.parametrize(("delisted", "params"), [(False, None), (True, {"delisted": "1"})])
async def test_get_tickers_asks_for_the_delisted_list(delisted: bool, params: dict | None) -> None:
    client = _make_client()
    client._get = AsyncMock(return_value=[])
    await client.get_tickers_for_exchange("US", delisted=delisted)
    client._get.assert_awaited_once_with("exchange-symbol-list/US", params=params)


def _responses(mocker: MockerFixture, client: EodhdApiClient, *status_codes: int) -> AsyncMock:
    request = httpx.Request("GET", "https://eodhd.com/api/eod/AAA.US?api_token=test-key")
    get = AsyncMock(side_effect=[httpx.Response(code, json=[], request=request) for code in status_codes])
    mocker.patch.object(client._client, "get", new=get)
    return get


@pytest.mark.anyio
async def test_too_many_requests_are_retried_after_the_minute_limit(mocker: MockerFixture) -> None:
    sleep = mocker.patch("asyncio.sleep", new=AsyncMock())
    client = _make_client()
    get = _responses(mocker, client, 429, 429, 200)
    assert await client.get_eod_historical_data("AAA.US", "2026-01-01", "2026-01-31") == []
    assert get.await_count == 3
    assert sum(call.args[0] for call in sleep.await_args_list) > 60


@pytest.mark.anyio
async def test_other_error_statuses_are_not_retried(mocker: MockerFixture) -> None:
    client = _make_client()
    get = _responses(mocker, client, 404)
    with pytest.raises(httpx.HTTPStatusError, match="404") as error:
        await client.get_eod_historical_data("AAA.US", "2026-01-01", "2026-01-31")
    assert get.await_count == 1
    assert "test-key" not in str(error.value)  # callers log the message
