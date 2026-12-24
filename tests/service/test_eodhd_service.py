"""Tests for the split/dividend detection in turtlex/service/eodhd_service.py."""

from collections.abc import Iterator
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from turtlex.schema import DailyBar
from turtlex.service.eodhd_service import DATE_FROM, EodhdService, is_readjusted

OLD, D1, D2 = date(2020, 1, 2), date(2026, 11, 2), date(2026, 11, 3)


def _bar(adjusted_close: float, bar_date: date = D1, ticker: str = "AAA.US") -> DailyBar:
    return DailyBar(ticker=ticker, date=bar_date, open=80, high=80, low=80, close=80, adjusted_close=adjusted_close, volume=1)


@pytest.mark.parametrize(
    ("new", "stored", "expected"),
    [
        (10.0, 80.0, True),  # 8:1 split
        (80.0, 8.0, True),  # 1:10 reverse split
        (79.6, 80.0, True),  # 0.5% dividend
        (80.0, 80.0, False),
        (0.0101, 0.0102, False),  # rounding of a 4-decimal price
    ],
)
def test_is_readjusted_compares_adjusted_close(new: float, stored: float, expected: bool) -> None:
    assert is_readjusted([_bar(new)], {("AAA.US", D1): stored}) is expected


def test_is_readjusted_uses_oldest_overlapping_bar() -> None:
    bars = [_bar(80.0, D2), _bar(10.0, D1)]
    assert is_readjusted(bars, {("AAA.US", D1): 80.0, ("AAA.US", D2): 80.0})
    assert not is_readjusted(bars, {("AAA.US", D2): 80.0})


def test_is_readjusted_without_overlap_is_none() -> None:
    assert is_readjusted([_bar(10.0)], {("BBB.US", D1): 80.0}) is None
    assert is_readjusted([], {}) is None


@pytest.fixture
def service() -> Iterator[tuple[EodhdService, AsyncMock, AsyncMock]]:
    """Service with a mocked API client, ticker list (AAA.US, BBB.US) and bars repository."""
    module = "turtlex.service.eodhd_service"
    with (
        patch(f"{module}.EodhdApiClient") as client,
        patch(f"{module}.create_async_engine"),
        patch(f"{module}.async_sessionmaker"),
        patch(f"{module}.TickerRepository") as ticker_repo,
        patch(f"{module}.DailyBarsRepository") as bars_repo,
    ):
        api = AsyncMock()
        client.return_value.get_eod_historical_data = api
        svc = EodhdService(MagicMock())
        svc.AsyncSessionLocal = MagicMock()
        svc.AsyncSessionLocal.return_value.__aenter__ = AsyncMock()
        svc.AsyncSessionLocal.return_value.__aexit__ = AsyncMock(return_value=False)
        ticker_repo.return_value.fetch_us_downloadable_tickers = AsyncMock(
            return_value=[SimpleNamespace(code="AAA.US"), SimpleNamespace(code="BBB.US")]
        )
        repo = bars_repo.return_value
        repo.fetch_adjusted_closes = AsyncMock(return_value={("AAA.US", D1): 80.0, ("BBB.US", D1): 80.0})
        repo.fetch_symbols_with_bars_before = AsyncMock(return_value=set())
        repo.upsert_batch = AsyncMock(side_effect=lambda records: len(records))
        yield svc, api, repo


def _stored(repo: AsyncMock) -> list[tuple[str, date]]:
    return [(bar.ticker, bar.date) for call in repo.upsert_batch.call_args_list for bar in call.args[0]]


@pytest.mark.anyio
async def test_history_reloads_only_the_split_ticker(service: tuple[EodhdService, AsyncMock, AsyncMock]) -> None:
    svc, api, repo = service

    async def download(ticker: str, from_date: str, to_date: str) -> list[DailyBar]:
        if ticker == "BBB.US":
            return [_bar(80.0, ticker=ticker)]
        return [_bar(10.0, OLD), _bar(10.0)] if from_date == DATE_FROM else [_bar(10.0)]

    api.side_effect = download
    await svc.download_historical_data(start_date="2026-11-01", end_date="2026-11-30")

    assert api.await_count == 3
    assert _stored(repo) == [("AAA.US", OLD), ("AAA.US", D1), ("BBB.US", D1)]


@pytest.mark.anyio
async def test_history_reloads_after_a_gap_but_not_a_new_ticker(service: tuple[EodhdService, AsyncMock, AsyncMock]) -> None:
    """Neither ticker overlaps the stored bars, but only AAA.US has older ones that could be on another scale."""
    svc, api, repo = service
    repo.fetch_adjusted_closes.return_value = {}
    repo.fetch_symbols_with_bars_before.return_value = {"AAA.US"}
    api.side_effect = lambda ticker, from_date, to_date: [_bar(10.0, OLD if from_date == DATE_FROM else D1, ticker)]
    await svc.download_historical_data(start_date="2026-11-01", end_date="2026-11-30")

    assert _stored(repo) == [("AAA.US", OLD), ("BBB.US", D1)]


@pytest.mark.anyio
@pytest.mark.parametrize("empty", [False, True])
async def test_history_stores_nothing_when_the_reload_fails(service: tuple[EodhdService, AsyncMock, AsyncMock], empty: bool) -> None:
    """Storing the recent bars alone would hide the split from the next run."""
    svc, api, repo = service

    async def download(ticker: str, from_date: str, to_date: str) -> list[DailyBar]:
        if from_date == DATE_FROM:
            if empty:
                return []
            raise RuntimeError("API down")
        return [_bar(10.0 if ticker == "AAA.US" else 80.0, ticker=ticker)]

    api.side_effect = download
    await svc.download_historical_data(start_date="2026-11-01", end_date="2026-11-30")

    assert _stored(repo) == [("BBB.US", D1)]


@pytest.mark.anyio
async def test_full_history_download_skips_the_check(service: tuple[EodhdService, AsyncMock, AsyncMock]) -> None:
    svc, api, repo = service
    api.side_effect = lambda ticker, from_date, to_date: [_bar(10.0, ticker=ticker)]
    await svc.download_historical_data(start_date=DATE_FROM)

    assert api.await_count == 2
    repo.fetch_adjusted_closes.assert_not_awaited()
