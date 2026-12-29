"""Import orders from a saved Lightyear MCP ``listActivity`` response.

The response carries no order reference, the unique key of turtle.lightyear_transaction, so a trade
gets a generated ``MCP-`` reference and is recognised as stored by its symbol, side, time to the
second and quantity. An agent copies the response into the file, so every order's amounts are
checked against each other before anything is stored.
"""

import hashlib
import json
import logging
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from turtlex.model import LightyearTransaction
from turtlex.repository.ingest.lightyear import MCP_REFERENCE_PREFIX, LightyearRepository, transaction_key
from turtlex.repository.ingest.ticker_group import TickerGroupRepository
from turtlex.repository.query.ticker import TickerQueryRepository
from turtlex.service.lightyear_service import IMPORTED_CURRENCY, get_seeded_group

logger = logging.getLogger(__name__)

CENT = Decimal("0.01")
# averagePrice is rounded to 4 decimals, so quantity x price can miss the value by this much per share
PRICE_ROUNDING = Decimal("0.00005")


class ActivityParseError(ValueError):
    """The activity file is malformed or its numbers contradict each other. Nothing was stored."""


@dataclass
class ActivityTrade:
    """
    One USD order from an activity file and whether it should be imported.

    Attributes:
        transaction: The order in stored form, with its generated reference
        proposed: True if the trade belongs to the strategy or was asked for by symbol and date
        reason: Why the trade is proposed or not, for the operator
        stored_reference: Reference of the row that already holds this trade, None if it is new
    """

    transaction: LightyearTransaction
    proposed: bool
    reason: str
    stored_reference: str | None


@dataclass
class ActivityImportResult:
    """
    Outcome of storing confirmed trades.

    Attributes:
        inserted: Rows the database accepted
        already_stored: Confirmed trades that were stored before
        linked: Stored buys newly linked to a turtle.signal row
        tickers: Ticker codes made members of the ticker group
    """

    inserted: int
    already_stored: int
    linked: int
    tickers: set[str]


def _check(condition: bool, message: str) -> None:
    if not condition:
        raise ActivityParseError(message)


def _is_importable(order: dict[str, Any], label: str) -> bool:
    """Whether an order is a completed USD trade; warns if it is left out although shares may have moved."""
    details = order["details"]
    if order["state"] != "COMPLETE":
        if details.get("filledQuantity", 0) > 0:
            logger.warning("%s is %s but partly filled, skipped: import it from a statement", label, order["state"])
        return False
    # Savings deposits are listed as orders too, but have no price
    if "averagePrice" not in details:
        logger.warning("%s has no price, skipped", label)
        return False
    if details["averagePrice"]["currency"] != IMPORTED_CURRENCY:
        return False
    amounts = [details["valueExcludingFees"], details["totalCostOrProceeds"], *details["fees"].values()]
    if any(a["currency"] != IMPORTED_CURRENCY for a in amounts):
        logger.warning("%s has amounts in another currency than its price, skipped: import it from a statement", label)
        return False
    return True


def _build_transaction(item: dict[str, Any], instrument: dict[str, Any], file_name: str) -> LightyearTransaction:
    details = item["details"]
    side = details["side"].lower()
    _check(side in ("buy", "sell"), f"unknown side {details['side']!r}")
    quantity = details["filledQuantity"]
    price = details["averagePrice"]["amount"]
    value = details["valueExcludingFees"]["amount"]
    total = details["totalCostOrProceeds"]["amount"]
    fee = sum((f["amount"] for f in details["fees"].values()), Decimal("0"))

    _check(quantity > 0 and price > 0, f"quantity {quantity} and price {price} must be positive")
    _check(abs(quantity * price - value) <= CENT + quantity * PRICE_ROUNDING, f"{quantity} x {price} does not match the value {value}")
    _check(total == (value + fee if side == "buy" else value - fee), f"value {value} and fees {fee} do not add up to the total {total}")
    # Missing for an order inside a draft or plan, and not in USD when paid from another currency
    cash = item.get("amount")
    if cash is not None and cash["currency"] == IMPORTED_CURRENCY:
        _check(cash["amount"] == (-total if side == "buy" else total), f"cash moved does not match the total {total}")

    filled_at = datetime.fromisoformat(details["fillTime"])
    offset = filled_at.utcoffset()
    _check(offset is not None and not offset, f"fillTime {details['fillTime']} is not UTC")

    transaction = LightyearTransaction(
        reference="",
        # The statement prints the same time in whole seconds
        transacted_at=filled_at.replace(tzinfo=None, microsecond=0),
        ticker_code=f"{instrument['symbol']}.US",
        isin=instrument["isin"],
        transaction_type=side,
        quantity=quantity,
        currency=IMPORTED_CURRENCY,
        price=price,
        # As the statement prints them: a buy's gross includes the fee, a sell's net is after it
        gross_amount=total if side == "buy" else value,
        fee=fee,
        tax=Decimal("0"),
        net_amount=value if side == "buy" else total,
        source_file=file_name,
    )
    transaction.reference = _build_reference(transaction)
    return transaction


def _build_reference(transaction: LightyearTransaction) -> str:
    """Derive a reference from what identifies the trade, so the same trade always gets the same one."""
    transacted_at, ticker_code, side, quantity = transaction_key(transaction)
    identity = f"{transacted_at.isoformat()}|{ticker_code}|{side}|{quantity.normalize():f}"
    return MCP_REFERENCE_PREFIX + hashlib.sha256(identity.encode()).hexdigest()[:10].upper()


class LightyearActivityService:
    """Previews and imports orders from a saved Lightyear MCP ``listActivity`` response."""

    def __init__(self, repository: LightyearRepository, group_repo: TickerGroupRepository, ticker_repo: TickerQueryRepository) -> None:
        """
        Initialize the Lightyear activity import service.

        Args:
            repository: Repository for turtle.lightyear_transaction
            group_repo: Repository that adds imported tickers to the ticker group
            ticker_repo: Repository used to check that the ticker group exists
        """
        self.repository = repository
        self.ticker_repo = ticker_repo
        self.group_repo = group_repo

    def preview(self, path: Path, ticker_code: str | None = None, trade_date: date | None = None) -> list[ActivityTrade]:
        """
        List the file's USD orders and which of them to import. Writes nothing.

        A buy is proposed if a signal fired for its symbol in the lookback before it, a sell if an
        earlier buy of its symbol is stored or proposed. Given a symbol and date, only that
        trade is listed, and it is proposed whether or not it has a signal.

        Args:
            path: JSON file holding one listActivity response
            ticker_code: Symbol of the one trade asked for, in "TICKER.US" format
            trade_date: UTC date on which that trade was filled

        Returns:
            list[ActivityTrade]: The orders, oldest first

        Raises:
            ActivityParseError: If the file is malformed or an order's amounts contradict each other
        """
        stored = self.repository.get_stored_references()
        # Newest first, so the earliest buy of a ticker is the one that stays
        first_buys = {ticker: bought_at for bought_at, ticker, side, _ in sorted(stored, reverse=True) if side == "buy"}

        trades: list[ActivityTrade] = []
        for t in self._read_transactions(path):
            if ticker_code is not None and (t.ticker_code, t.transacted_at.date()) != (ticker_code, trade_date):
                continue
            if ticker_code is not None:
                proposed, reason = True, "asked for by symbol and date"
            elif t.transaction_type == "buy":
                signal_date = self.repository.get_signal_date(t.ticker_code, t.transacted_at)
                proposed = signal_date is not None
                reason = f"signal on {signal_date}" if proposed else "no signal before the buy"
            else:
                proposed = t.ticker_code in first_buys and first_buys[t.ticker_code] < t.transacted_at
                reason = "sells an imported buy" if proposed else "no imported buy"
            if proposed and t.transaction_type == "buy":
                first_buys[t.ticker_code] = min(t.transacted_at, first_buys.get(t.ticker_code, t.transacted_at))
            trades.append(ActivityTrade(t, proposed, reason, next(iter(stored.get(transaction_key(t), [])), None)))
        return trades

    def import_confirmed(self, path: Path, references: set[str], group_code: str) -> ActivityImportResult:
        """
        Store the confirmed trades, add their tickers to the group and link buys to signals.

        Args:
            path: The JSON file the preview was made from
            references: Generated references of the trades the user confirmed
            group_code: turtle.ticker_group code that every confirmed ticker joins

        Returns:
            ActivityImportResult: What was stored

        Raises:
            ActivityParseError: If the file is malformed, or a reference is not in it
            TickerGroupNotSeededError: If the ticker group is empty, so its code is probably misspelled
        """
        get_seeded_group(self.ticker_repo, group_code)
        confirmed = [t for t in self._read_transactions(path) if t.reference in references]
        unknown = references - {t.reference for t in confirmed}
        _check(not unknown, f"{path.name} has no trade {', '.join(sorted(unknown))}, nothing was stored")

        stored = self.repository.get_stored_references()
        new = [t for t in confirmed if transaction_key(t) not in stored]
        inserted = self.repository.insert_transactions(new)
        tickers = {t.ticker_code for t in confirmed}
        self.group_repo.update_members(group_code, add=tickers, remove=set())
        return ActivityImportResult(
            inserted=inserted, already_stored=len(confirmed) - inserted, linked=self.repository.link_signals(), tickers=tickers
        )

    def _read_transactions(self, path: Path) -> list[LightyearTransaction]:
        """Read the file's completed USD orders, oldest first."""
        transactions: dict[str, LightyearTransaction] = {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"), parse_float=Decimal, parse_int=Decimal)
            _check(data["hasMore"] is False, "hasMore is not false, so orders are missing: fetch a shorter period or a larger page")
            items = data["items"]
            instruments = data["instruments"]
        except (OSError, ValueError, KeyError, TypeError) as e:
            raise ActivityParseError(f"{path.name}: {e!r}") from e

        for number, item in enumerate(items, start=1):
            label = f"{path.name}: order {number}"
            try:
                # An order draft or plan execution holds its orders, which are not listed on their own
                orders = [item] if item["type"] == "ORDER" else item["details"].get("orders", [])
                found = [
                    _build_transaction(order, instruments[order["instrumentId"]], path.name)
                    for order in orders
                    if _is_importable(order, label)
                ]
            except (ValueError, KeyError, TypeError, AttributeError, ArithmeticError) as e:
                raise ActivityParseError(f"{label}: {e!r}") from e
            for t in found:
                if t.reference in transactions:
                    logger.warning(
                        "%s repeats a %s of %s in the same second, only the first is imported", label, t.transaction_type, t.ticker_code
                    )
                    continue
                transactions[t.reference] = t
        return sorted(transactions.values(), key=lambda t: t.transacted_at)
