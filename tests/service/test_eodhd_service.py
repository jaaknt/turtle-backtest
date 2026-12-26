"""Tests for how turtlex/service/eodhd_service.py reconciles downloaded bars with stored ones."""

from collections.abc import Iterator
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from sqlalchemy.exc import IntegrityError

from turtlex.model import HistoryDownload
from turtlex.repository.ingest.daily_bars import StoredBar
from turtlex.schema import DailyBar
from turtlex.service.eodhd_service import EodhdService, Rescaling, find_rescaling, peak_traded_value

DAYS = [date(2026, 11, 2) + timedelta(days=i) for i in range(10)]


def _bars(
    adjusted: float = 80.0, close: float = 80.0, volume: int = 100, ticker: str = "AAA.US", days: list[date] = DAYS
) -> list[DailyBar]:
    return [
        DailyBar(ticker=ticker, date=d, open=close, high=close, low=close, close=close, adjusted_close=adjusted, volume=volume)
        for d in days
    ]


def _stored(adjusted: float = 80.0, close: float = 80.0, volume: int = 100, days: list[date] = DAYS) -> dict[date, StoredBar]:
    return {d: StoredBar(close, adjusted, volume) for d in days}


@pytest.mark.parametrize(
    ("adjusted", "volume", "factor", "volume_factor"),
    [
        (10.0, 800, 0.125, 8.0),  # 8:1 split
        (800.0, 10, 10.0, 0.1),  # 1:10 reverse split
        (9.95, 800, 0.124375, 8.0),  # split and dividend together
        (79.6, 100, 0.995, 1.0),  # dividend
        (56.0, 100, 0.7, 1.0),  # spin-off: volume is not adjusted
    ],
)
def test_find_rescaling_measures_the_factors(adjusted: float, volume: int, factor: float, volume_factor: float) -> None:
    rescaling = find_rescaling(_bars(adjusted, volume=volume), _stored())
    assert rescaling is not None
    assert (rescaling.last_date, rescaling.close_factor) == (DAYS[-1], 1.0)
    assert (rescaling.adjusted_factor, rescaling.volume_factor) == pytest.approx((factor, volume_factor))


def test_find_rescaling_stops_at_bars_already_on_the_new_scale() -> None:
    """A split EODHD applied late: the stored bars after it were never on the old scale."""
    stored = _stored(80.0, days=DAYS[:6]) | _stored(10.0, days=DAYS[6:])
    rescaling = find_rescaling(_bars(10.0, volume=800), stored)
    assert rescaling is not None
    assert rescaling.last_date == DAYS[5]


def test_find_rescaling_is_none_without_a_change() -> None:
    assert find_rescaling(_bars(), _stored()) is None
    assert find_rescaling(_bars(0.0101), _stored(0.0102)) is None  # rounding of a 4-decimal price
    assert find_rescaling(_bars(), {}) is None


def test_find_rescaling_follows_a_restated_raw_close() -> None:
    """A spin-off can restate raw closes by one factor; bars after it keep theirs."""
    bars = _bars(96.0, close=96.0, days=DAYS[:7]) + _bars(days=DAYS[7:])
    assert find_rescaling(bars, _stored()) == Rescaling(DAYS[6], 1.2, 1.2, 1.0)


def test_find_rescaling_refuses_other_prices() -> None:
    other = [bar for i, day in enumerate(DAYS) for bar in _bars(close=60.0 + i, days=[day])]
    with pytest.raises(ValueError, match="another company or listing"):
        find_rescaling(other, _stored())
    find_rescaling(other[:4], _stored())  # too few bars to tell, so a new listing's corrections pass


def test_find_rescaling_refuses_an_implausible_raw_close() -> None:
    with pytest.raises(ValueError, match="factor of 16"):
        find_rescaling(_bars(1280.0, close=1280.0), _stored())


def test_find_rescaling_ignores_closes_rounded_to_cents() -> None:
    assert find_rescaling(_bars(0.2, close=0.22), _stored(0.2, close=0.2248)) is None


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
        svc.AsyncSessionLocal.return_value.__aenter__ = AsyncMock(return_value=AsyncMock())
        svc.AsyncSessionLocal.return_value.__aexit__ = AsyncMock(return_value=False)
        ticker_repo.return_value.fetch_us_downloadable_tickers = AsyncMock(
            return_value=[SimpleNamespace(code="AAA.US"), SimpleNamespace(code="BBB.US")]
        )
        ticker_repo.return_value.fetch_delisted_without_bars = AsyncMock(return_value=["AAA.US", "BBB.US"])
        repo = bars_repo.return_value
        repo.replace_history = AsyncMock()
        repo.fetch_stored_bars = AsyncMock(return_value={"AAA.US": _stored(), "BBB.US": _stored()})
        repo.fetch_last_dates = AsyncMock(return_value={})
        repo.rescale_history = AsyncMock()
        repo.upsert_batch = AsyncMock(side_effect=lambda records: len(records))
        yield svc, api, repo


def _upserted(repo: AsyncMock) -> set[str]:
    return {bar.ticker for call in repo.upsert_batch.call_args_list for bar in call.args[0]}


@pytest.mark.anyio
async def test_history_rescales_the_split_ticker_without_a_new_download(service: tuple[EodhdService, AsyncMock, AsyncMock]) -> None:
    svc, api, repo = service
    api.side_effect = lambda ticker, from_date, to_date: _bars(10.0, volume=800) if ticker == "AAA.US" else _bars(ticker=ticker)
    summary = HistoryDownload()
    await svc.download_historical_data(summary, start_date="2026-11-01", end_date="2026-11-30")

    assert (summary.rescaled, summary.not_stored) == ({"AAA.US": 0.125}, [])
    assert (summary.tickers, summary.rescaled_close) == (2, {})
    assert api.await_count == 2
    repo.rescale_history.assert_awaited_once_with("AAA.US", DAYS[-1], 0.125, 1.0, 8.0)
    assert _upserted(repo) == {"AAA.US", "BBB.US"}


@pytest.mark.anyio
async def test_history_leaves_a_ticker_that_became_another_listing_untouched(
    service: tuple[EodhdService, AsyncMock, AsyncMock], caplog: pytest.LogCaptureFixture
) -> None:
    svc, api, repo = service
    other = [bar for i, day in enumerate(DAYS) for bar in _bars(close=60.0 + i, days=[day])]
    api.side_effect = lambda ticker, from_date, to_date: other if ticker == "AAA.US" else _bars(ticker=ticker)
    summary = HistoryDownload()
    await svc.download_historical_data(summary, start_date="2026-11-01", end_date="2026-11-30")

    assert (summary.rescaled, summary.not_stored) == ({}, ["AAA.US"])
    repo.rescale_history.assert_not_awaited()
    assert _upserted(repo) == {"BBB.US"}
    assert "No historical data stored for AAA.US" in caplog.text


@pytest.mark.anyio
@pytest.mark.parametrize("reachable", [True, False])
async def test_history_downloads_across_a_gap(service: tuple[EodhdService, AsyncMock, AsyncMock], reachable: bool) -> None:
    """AAA.US has bars from before the gap to compare with; BBB.US is new and stored as it is."""
    svc, api, repo = service
    old_days = [date(2026, 8, 3) + timedelta(days=i) for i in range(5)]
    repo.fetch_stored_bars.side_effect = [{}, {"AAA.US": _stored(days=old_days)}]
    repo.fetch_last_dates.return_value = {"AAA.US": old_days[-1]}

    async def download(ticker: str, from_date: str, to_date: str) -> list[DailyBar]:
        if from_date == "2026-11-01":
            return _bars(10.0, volume=800, ticker=ticker)
        assert (ticker, from_date) == ("AAA.US", "2026-07-08")
        return _bars(10.0, volume=800, days=old_days + DAYS if reachable else DAYS)

    api.side_effect = download
    await svc.download_historical_data(HistoryDownload(), start_date="2026-11-01", end_date="2026-11-30")

    if reachable:
        repo.rescale_history.assert_awaited_once_with("AAA.US", old_days[-1], 0.125, 1.0, 8.0)
        assert _upserted(repo) == {"AAA.US", "BBB.US"}
    else:
        repo.rescale_history.assert_not_awaited()
        assert _upserted(repo) == {"BBB.US"}


@pytest.mark.anyio
async def test_history_reports_restated_raw_prices_and_empty_downloads(service: tuple[EodhdService, AsyncMock, AsyncMock]) -> None:
    """Raw closes doubled while the adjusted ones already matched; BBB.US has no bars any more."""
    svc, api, repo = service
    repo.fetch_stored_bars.return_value = {"AAA.US": _stored(80.0, close=40.0)}
    api.side_effect = lambda ticker, from_date, to_date: _bars(80.0, close=80.0) if ticker == "AAA.US" else []
    summary = HistoryDownload()
    await svc.download_historical_data(summary, start_date="2026-11-01", end_date="2026-11-30")

    assert summary == HistoryDownload(tickers=2, rescaled={"AAA.US": 1.0}, rescaled_close={"AAA.US": 2.0}, empty=["BBB.US"])


@pytest.mark.anyio
async def test_history_summary_survives_a_failing_download(service: tuple[EodhdService, AsyncMock, AsyncMock]) -> None:
    svc, api, repo = service
    api.side_effect = lambda ticker, from_date, to_date: _bars(10.0, volume=800) if ticker == "AAA.US" else _bars(ticker=ticker)
    repo.upsert_batch.side_effect = RuntimeError("database gone")
    summary = HistoryDownload()
    with pytest.raises(RuntimeError):
        await svc.download_historical_data(summary, start_date="2026-11-01", end_date="2026-11-30")

    assert summary.rescaled == {"AAA.US": 0.125}


LONG = [date(2020, 1, 1) + timedelta(days=i) for i in range(120)]


def test_peak_traded_value_is_the_highest_median() -> None:
    bars = _bars(10.0, close=1.0, volume=100, days=LONG[:60]) + _bars(10.0, close=10.0, volume=500, days=LONG[60:])  # 1:10 reverse split
    assert peak_traded_value(bars) == 5000.0
    one_busy_day = _bars(10.0, volume=100, days=LONG[:60]) + _bars(10.0, volume=10**9, days=LONG[60:61])
    assert peak_traded_value(one_busy_day) == 1000.0
    assert peak_traded_value(bars[:49]) == 0.0


async def _download_delisted(svc: EodhdService) -> HistoryDownload:
    summary = HistoryDownload()
    await svc.download_delisted_history(summary, "2008-01-01", "2026-11-30")
    return summary


@pytest.mark.anyio
async def test_delisted_history_stores_only_stocks_that_traded_enough(service: tuple[EodhdService, AsyncMock, AsyncMock]) -> None:
    svc, api, repo = service
    big = _bars(50.0, volume=100_000, days=LONG)
    api.side_effect = lambda ticker, start, end: big if ticker == "AAA.US" else _bars(49.0, volume=100_000, ticker=ticker, days=LONG)
    summary = await _download_delisted(svc)

    repo.replace_history.assert_awaited_once_with("AAA.US", date(2026, 12, 1), big)
    repo.upsert_batch.assert_not_awaited()
    assert summary == HistoryDownload(tickers=2, too_small=1)


@pytest.mark.anyio
async def test_delisted_history_continues_after_a_failed_ticker(service: tuple[EodhdService, AsyncMock, AsyncMock]) -> None:
    svc, api, _ = service
    api.side_effect = [TypeError("bad response"), []]
    assert await _download_delisted(svc) == HistoryDownload(tickers=2, not_stored=["AAA.US"], empty=["BBB.US"])


@pytest.mark.anyio
async def test_delisted_history_continues_after_bars_the_database_refuses(service: tuple[EodhdService, AsyncMock, AsyncMock]) -> None:
    svc, api, repo = service
    api.side_effect = lambda ticker, start, end: _bars(50.0, volume=100_000, ticker=ticker, days=LONG)
    repo.replace_history.side_effect = [IntegrityError("insert", {}, Exception("duplicate key")), len(LONG)]
    assert await _download_delisted(svc) == HistoryDownload(tickers=2, not_stored=["AAA.US"])
    assert repo.replace_history.await_count == 2


@pytest.mark.anyio
@pytest.mark.parametrize("status_code", [402, 429])
@pytest.mark.parametrize("method", ["download_delisted_history", "download_historical_data"])
async def test_history_stops_when_the_quota_is_used_up(
    service: tuple[EodhdService, AsyncMock, AsyncMock], method: str, status_code: int
) -> None:
    svc, api, _ = service
    request = httpx.Request("GET", "https://eodhd.com")
    api.side_effect = httpx.HTTPStatusError("limit", request=request, response=httpx.Response(status_code, request=request))
    summary = HistoryDownload()
    with pytest.raises(RuntimeError, match="quota is used up"):
        await getattr(svc, method)(summary, start_date="2008-01-01", end_date="2026-11-30")
    assert summary.not_stored == ["AAA.US", "BBB.US"]
