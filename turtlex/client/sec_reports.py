"""Downloads of SEC company reports from public copies on Hugging Face.

sec.gov refuses requests that don't name a contact, so the data comes from two public copies: every
number of every 10-Q and 10-K since 2009, and SEC's list of tickers. Neither has a fixed update
schedule, so callers have to show how recent the reports are.
"""

import logging
from pathlib import Path

import httpx
from tenacity import before_sleep_log, retry, retry_if_exception_type, stop_after_attempt, wait_fixed

logger = logging.getLogger(__name__)

HOST = "https://huggingface.co"
FACTS = "japan-opendata/us-sec-edgar-company-facts-xbrl"
TICKERS = "DenyTranDFW/SEC_Company_Tickers_Exchange"
TICKERS_FILE = "company_tickers_exchange.parquet"

_retry = retry(
    retry=retry_if_exception_type(httpx.HTTPError),
    stop=stop_after_attempt(3),
    wait=wait_fixed(2),
    before_sleep=before_sleep_log(logger, logging.DEBUG),
    reraise=True,
)


class SecReportsClient:
    """Reads the public copies of SEC's company facts and ticker list."""

    def __init__(self, client: httpx.Client | None = None) -> None:
        """
        Args:
            client: HTTP client to use, a default one if None
        """
        self._client = client or httpx.Client(base_url=HOST, timeout=60.0, follow_redirects=True)

    @_retry
    def get_revision(self) -> str:
        """The id of the newest version of the company facts; it changes when the copy is updated."""
        response = self._client.get(f"/api/datasets/{FACTS}")
        response.raise_for_status()
        return str(response.json()["sha"])

    @_retry
    def list_fact_files(self, revision: str) -> list[str]:
        """Paths of the files that hold the company facts.

        Args:
            revision: Version from `get_revision`

        Raises:
            ValueError: If there are none, because the copy has changed its layout.
        """
        response = self._client.get(f"/api/datasets/{FACTS}/tree/{revision}/data")
        response.raise_for_status()
        names = [str(f["path"]) for f in response.json()]
        files = sorted(n for n in names if n.startswith("data/facts_part_") and n.endswith(".parquet"))
        if not files:
            raise ValueError(f"{FACTS} has no data/facts_part_*.parquet files any more")
        return files

    def download_facts(self, revision: str, name: str, target: Path) -> None:
        """Download one file of company facts.

        Args:
            revision: Version from `get_revision`, so that all files belong together
            name: Path from `list_fact_files`
            target: Where to store it
        """
        self._download(f"/datasets/{FACTS}/resolve/{revision}/{name}", target)

    def download_tickers(self, target: Path) -> None:
        """Download the list that says which company a ticker belongs to.

        Args:
            target: Where to store it
        """
        self._download(f"/datasets/{TICKERS}/resolve/main/{TICKERS_FILE}", target)

    @_retry
    def _download(self, url: str, target: Path) -> None:
        with self._client.stream("GET", url) as response:
            response.raise_for_status()
            with target.open("wb") as file:
                for chunk in response.iter_bytes():
                    file.write(chunk)
