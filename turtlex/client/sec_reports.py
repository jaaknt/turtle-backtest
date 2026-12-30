"""Downloads of company reports from the SEC: every number of every 10-Q and 10-K since 2009, and its ticker list."""

import logging
from pathlib import Path

import httpx
from tenacity import before_sleep_log, retry, retry_if_exception_type, stop_after_attempt, wait_fixed

logger = logging.getLogger(__name__)

HOST = "https://www.sec.gov"
FACTS = "/Archives/edgar/daily-index/xbrl/companyfacts.zip"
TICKERS = "/files/company_tickers_exchange.json"
NAMES = "/Archives/edgar/cik-lookup-data.txt"

_retry = retry(
    retry=retry_if_exception_type(httpx.HTTPError),
    stop=stop_after_attempt(3),
    wait=wait_fixed(2),
    before_sleep=before_sleep_log(logger, logging.DEBUG),
    reraise=True,
)


class SecReportsClient:
    """Reads the SEC's bulk file of company facts, rebuilt every night, and its ticker list."""

    def __init__(self, user_agent: str | None, transport: httpx.BaseTransport | None = None) -> None:
        """
        Args:
            user_agent: Who is asking, as a name and an email address; the SEC refuses requests without it
            transport: Replaces the network in tests

        Raises:
            ValueError: If there is no user agent.
        """
        if not user_agent:
            raise ValueError('The SEC refuses requests without a contact: set SEC_USER_AGENT="<name> <email>" in the environment')
        self._client = httpx.Client(
            base_url=HOST, headers={"User-Agent": user_agent}, timeout=60.0, follow_redirects=True, transport=transport
        )

    def download_facts(self, target: Path) -> None:
        """Download the facts of all companies, a zip file with one JSON file per company.

        Args:
            target: Where to store it
        """
        self._download(FACTS, target)

    def download_tickers(self, target: Path) -> None:
        """Download the list that says which company a ticker belongs to, a JSON file.

        Args:
            target: Where to store it
        """
        self._download(TICKERS, target)

    def download_names(self, target: Path) -> None:
        """Download the list of all current and former company names, a text file.

        Args:
            target: Where to store it
        """
        self._download(NAMES, target)

    @_retry
    def _download(self, url: str, target: Path) -> None:
        with self._client.stream("GET", url) as response:
            response.raise_for_status()
            with target.open("wb") as file:
                for chunk in response.iter_bytes():
                    file.write(chunk)
