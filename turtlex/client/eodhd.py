import logging
from typing import Any

import httpx
from httpx import URL, AsyncClient
from pydantic import ValidationError
from tenacity import (
    RetryCallState,
    before_sleep_log,
    retry,
    retry_if_exception,
    stop_after_attempt,
)

from turtlex.config.model import AppConfig
from turtlex.schema import Company, DailyBar, Exchange, Ticker

logger = logging.getLogger(__name__)

# EODHD answers 429 to more than 1000 requests a minute. Two waits outlast that minute; a 429
# that remains after them means the daily quota is used up
RATE_LIMIT_WAIT_SECONDS = 31.0
RETRY_WAIT_SECONDS = 2.0


def _is_rate_limited(error: BaseException | None) -> bool:
    return isinstance(error, httpx.HTTPStatusError) and error.response.status_code == httpx.codes.TOO_MANY_REQUESTS


def _is_retryable(error: BaseException) -> bool:
    return isinstance(error, httpx.RequestError) or _is_rate_limited(error)


def _retry_wait(state: RetryCallState) -> float:
    return RATE_LIMIT_WAIT_SECONDS if state.outcome and _is_rate_limited(state.outcome.exception()) else RETRY_WAIT_SECONDS


class EodhdApiClient:
    """EODHD API client for fetching financial data."""

    BASE_URL = "https://eodhd.com/api/"

    def __init__(self, config: AppConfig):
        self.api_key = config.eodhd["api_key"]
        if self.api_key == "**REPLACE_ME**":
            logger.error("EODHD API key is not configured. Please update config/settings.toml")
            raise ValueError("EODHD API key is not configured")
        self._client = AsyncClient(base_url=self.BASE_URL, timeout=30.0)

    @retry(
        retry=retry_if_exception(_is_retryable),
        stop=stop_after_attempt(3),
        wait=_retry_wait,
        before_sleep=before_sleep_log(logger, logging.DEBUG),
        reraise=True,
    )
    async def _get(self, path: str, params: dict | None = None) -> Any:
        """
        Helper method to make authenticated GET requests to the EODHD API with retry logic.
        """
        if params is None:
            params = {}
        params["api_token"] = self.api_key
        params["fmt"] = "json"

        url = URL(path, params=params)
        safe_params = {k: ("***" if k == "api_token" else v) for k, v in params.items()}
        logger.debug(f"Fetching data from EODHD: {URL(path, params=safe_params)}")

        response = await self._client.get(url)
        try:
            response.raise_for_status()  # Raise an exception for 4xx/5xx responses
        except httpx.HTTPStatusError as e:
            # The message holds the full URL and callers log it, so take the API key out
            raise httpx.HTTPStatusError(str(e).replace(self.api_key, "***"), request=e.request, response=e.response) from None
        return response.json()

    async def get_exchanges(self) -> list[Exchange]:
        """
        Fetches the list of all available exchanges.
        """
        response_data = await self._get("exchanges-list")
        if isinstance(response_data, list):
            return [Exchange(**data) for data in response_data]
        raise TypeError("Unexpected response format from EODHD API for exchanges")

    async def get_tickers_for_exchange(self, ticker_code: str, *, delisted: bool = False) -> list[Ticker]:
        """
        Fetches the list of all available tickers for a given exchange.

        Records that fail schema validation (e.g. a null Name) are logged and
        skipped so one malformed upstream record does not fail the whole download.

        Args:
            ticker_code: EODHD exchange code (e.g., "US")
            delisted: Fetch the delisted tickers instead of the listed ones
        """
        response_data = await self._get(f"exchange-symbol-list/{ticker_code}", params={"delisted": "1"} if delisted else None)
        if not isinstance(response_data, list):
            raise TypeError("Unexpected response format from EODHD API for tickers")
        tickers: list[Ticker] = []
        skipped = 0
        for data in response_data:
            try:
                tickers.append(Ticker(**data))
            except ValidationError as e:
                skipped += 1
                logger.warning(f"Skipping invalid ticker record {data.get('Code')!r}: {e.error_count()} validation error(s)")
        if skipped:
            logger.warning(f"Skipped {skipped}/{len(response_data)} invalid ticker records from EODHD")
        return tickers

    async def get_eod_historical_data(self, ticker: str, from_date: str, to_date: str) -> list[DailyBar]:
        """
        Fetches End-of-Day historical price data for a given ticker with exchange suffix (e.g., "AAPL.US").

        Args:
            ticker: Ticker symbol with exchange suffix (e.g., "AAPL.US")
            from_date: Start date for historical data
            to_date: End date for historical data
        """
        path = f"eod/{ticker}"
        params = {"from": from_date, "to": to_date, "period": "d", "order": "a"}
        response_data = await self._get(path, params=params)
        if isinstance(response_data, list):
            return [DailyBar(ticker=ticker, **data) for data in response_data]
        raise TypeError("Unexpected response format from EODHD API for historical data")

    async def get_us_quote_delayed(self, ticker: str) -> Company:
        """
        Fetches extended quote data for a US ticker from the delayed quotes API.

        Args:
            ticker: Ticker symbol with exchange suffix (e.g., "AAPL.US")

        Returns:
            Company object with extended ticker information
        """
        params = {"s": ticker}
        response_data = await self._get("us-quote-delayed", params=params)
        if isinstance(response_data, dict):
            # Debug: Log full API response to understand format
            logger.debug(f"=== EODHD API Response for {ticker} ===")
            logger.debug(f"Response keys: {list(response_data.keys())}")
            logger.debug(f"Full response data: {response_data}")

            # Extract nested data - the actual ticker data is inside data[ticker]
            if "data" not in response_data:
                raise TypeError(f"Expected 'data' key in API response, got: {response_data.keys()}")

            # Check if data is empty or ticker is not in data
            if not response_data["data"] or ticker not in response_data["data"]:
                logger.warning(f"No data available for {ticker} in API response")
                raise TypeError(f"No data found for {ticker} in API response")

            ticker_data = response_data["data"][ticker]
            logger.debug(f"Extracted ticker data keys: {list(ticker_data.keys())}")

            # Add symbol to ticker data (redundant but ensures consistency)
            ticker_data["symbol"] = ticker

            # Create Company object
            company = Company(**ticker_data)

            # Debug: Log the parsed object to see what values were extracted
            logger.debug("Parsed Company object:")
            logger.debug(f"  symbol: {company.symbol}")
            logger.debug(f"  type: {company.type}")
            logger.debug(f"  name: {company.name}")
            logger.debug(f"  sector: {company.sector}")
            logger.debug(f"  industry: {company.industry}")
            logger.debug(f"  average_volume: {company.average_volume}")
            logger.debug(f"  fifty_day_average_price: {company.fifty_day_average_price}")
            logger.debug(f"  dividend_yield: {company.dividend_yield}")
            logger.debug(f"  market_cap: {company.market_cap}")
            logger.debug(f"  pe: {company.pe}")
            logger.debug(f"  forward_pe: {company.forward_pe}")
            logger.debug("=" * 50)

            return company
        raise TypeError("Unexpected response format from EODHD API for US quote delayed")

    async def close(self) -> None:
        """Close the underlying HTTP client session."""
        await self._client.aclose()
