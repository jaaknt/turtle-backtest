"""Tests for LightyearActivityService: reading, proposing and storing orders fetched over MCP."""

import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from unittest.mock import Mock

import pytest

from turtlex.service.lightyear_activity_service import ActivityParseError, LightyearActivityService
from turtlex.service.lightyear_service import TickerGroupNotSeededError


def _usd(amount: float) -> dict[str, Any]:
    return {"amount": amount, "currency": "USD"}


def _order(
    symbol: str, side: str = "BUY", time: str = "2026-01-16T14:30:00.987Z", quantity: float = 8, price: float = 130.0, value: float = 1040
) -> dict[str, Any]:
    """Build an order with a 1.00 execution fee, plus a 0.02 SEC fee on a sell."""
    fees = {"EXECUTION_FEE": _usd(1)} | ({"SEC_FEE": _usd(0.02)} if side == "SELL" else {})
    total = value + 1 if side == "BUY" else round(value - 1.02, 2)
    return {
        "type": "ORDER",
        "state": "COMPLETE",
        "amount": _usd(-total if side == "BUY" else total),
        "instrumentId": symbol,
        "details": {
            "side": side,
            "filledQuantity": quantity,
            "averagePrice": _usd(price),
            "valueExcludingFees": _usd(value),
            "fees": fees,
            "totalCostOrProceeds": _usd(total),
            "fillTime": time,
        },
    }


def _write(tmp_path: Path, *items: dict[str, Any], has_more: bool = False) -> Path:
    instruments = {i["instrumentId"]: {"symbol": i["instrumentId"], "isin": f"ISIN-{i['instrumentId']}"} for i in items}
    path = tmp_path / "activity.json"
    path.write_text(json.dumps({"instruments": instruments, "items": items, "hasMore": has_more}), encoding="utf-8")
    return path


def _make_service(
    signals: dict[str, date] | None = None, stored: dict[Any, list[str]] | None = None
) -> tuple[LightyearActivityService, Mock, Mock]:
    repository = Mock()
    repository.get_stored_references.return_value = stored or {}
    repository.get_signal_date.side_effect = lambda ticker, _: (signals or {}).get(ticker)
    repository.insert_transactions.side_effect = len
    repository.link_signals.return_value = 1
    group_repo = Mock()
    ticker_repo = Mock()
    ticker_repo.get_group_ticker_codes.side_effect = lambda code: {"DUOL.US"} if code == "lightyear" else set()
    return LightyearActivityService(repository, group_repo, ticker_repo), repository, group_repo


class TestReading:
    def test_buy_is_stored_as_the_statement_prints_it(self, tmp_path: Path) -> None:
        service, _, _ = _make_service()
        (trade,) = service.preview(_write(tmp_path, _order("DUOL")))
        t = trade.transaction
        assert t.transacted_at == datetime(2026, 1, 16, 14, 30)
        assert (t.ticker_code, t.isin, t.transaction_type, t.source_file) == ("DUOL.US", "ISIN-DUOL", "buy", "activity.json")
        assert (t.gross_amount, t.fee, t.net_amount, t.tax) == (Decimal(1041), Decimal(1), Decimal(1040), Decimal(0))

    def test_sell_adds_up_its_fees_and_nets_them(self, tmp_path: Path) -> None:
        service, _, _ = _make_service()
        (trade,) = service.preview(_write(tmp_path, _order("DUOL", side="SELL")))
        t = trade.transaction
        assert (t.gross_amount, t.fee, t.net_amount) == (Decimal(1040), Decimal("1.02"), Decimal("1038.98"))

    def test_rounded_average_price_is_accepted(self, tmp_path: Path) -> None:
        service, _, _ = _make_service()
        assert len(service.preview(_write(tmp_path, _order("AMD", quantity=900, price=10.1234, value=9111.10)))) == 1

    def test_reference_does_not_depend_on_how_the_quantity_is_written(self, tmp_path: Path) -> None:
        service, _, _ = _make_service()
        (a,) = service.preview(_write(tmp_path, _order("DUOL", quantity=8)))
        (b,) = service.preview(_write(tmp_path, _order("DUOL", quantity=8.0)))
        assert a.transaction.reference == b.transaction.reference
        assert a.transaction.reference.startswith("MCP-")

    def test_other_currencies_unfinished_orders_and_orders_without_a_price_are_left_out(self, tmp_path: Path) -> None:
        eur, pending, savings = _order("ASML"), _order("DUOL"), _order("FUND")
        eur["details"]["averagePrice"]["currency"] = "EUR"
        pending["state"] = "PENDING"
        del savings["details"]["averagePrice"]
        service, _, _ = _make_service()
        assert service.preview(_write(tmp_path, eur, pending, savings)) == []

    @pytest.mark.parametrize("field", ["filledQuantity", "averagePrice", "valueExcludingFees", "totalCostOrProceeds"])
    def test_a_miscopied_number_is_refused(self, tmp_path: Path, field: str) -> None:
        order = _order("DUOL")
        order["details"][field] = 9 if field == "filledQuantity" else _usd(999)
        service, _, _ = _make_service()
        with pytest.raises(ActivityParseError, match="order 1"):
            service.preview(_write(tmp_path, order))

    def test_missing_field_is_refused(self, tmp_path: Path) -> None:
        order = _order("DUOL")
        del order["details"]["fillTime"]
        service, _, _ = _make_service()
        with pytest.raises(ActivityParseError, match="fillTime"):
            service.preview(_write(tmp_path, order))

    def test_incomplete_response_is_refused(self, tmp_path: Path) -> None:
        service, _, _ = _make_service()
        with pytest.raises(ActivityParseError, match="hasMore"):
            service.preview(_write(tmp_path, _order("DUOL"), has_more=True))

    def test_orders_inside_a_draft_are_read(self, tmp_path: Path) -> None:
        # Paid from EUR: the draft's own amounts are in EUR, the order's in USD and without `amount`
        order = _order("AMZN")
        del order["type"], order["amount"]
        path = _write(tmp_path, _order("AMZN"))
        data = json.loads(path.read_text(encoding="utf-8"))
        draft = {
            "type": "ORDER_DRAFT",
            "state": "COMPLETE",
            "amount": {"amount": -900.0, "currency": "EUR"},
            "details": {"orders": [order]},
        }
        path.write_text(json.dumps(data | {"items": [draft]}), encoding="utf-8")
        service, _, _ = _make_service()
        assert [t.transaction.ticker_code for t in service.preview(path)] == ["AMZN.US"]

    def test_unusual_orders_are_skipped_with_a_warning_and_block_nothing(self, tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
        partial, mixed = _order("PRGS"), _order("INTC")
        partial["state"] = "CANCELLED"
        mixed["details"]["fees"]["EXECUTION_FEE"]["currency"] = "EUR"
        service, _, _ = _make_service()
        trades = service.preview(_write(tmp_path, partial, mixed, _order("DUOL")))
        assert [t.transaction.ticker_code for t in trades] == ["DUOL.US"]
        assert "order 1 is CANCELLED but partly filled" in caplog.text
        assert "order 2 has amounts in another currency" in caplog.text

    def test_order_paid_from_another_currency_is_read(self, tmp_path: Path) -> None:
        order = _order("DUOL")
        order["amount"] = {"amount": -900.0, "currency": "EUR"}
        service, _, _ = _make_service()
        assert len(service.preview(_write(tmp_path, order))) == 1


class TestPreview:
    def test_only_buys_with_a_signal_are_proposed(self, tmp_path: Path) -> None:
        service, repository, group_repo = _make_service(signals={"AAPL.US": date(2026, 1, 15)})
        trades = service.preview(_write(tmp_path, _order("AAPL"), _order("AMD")))
        assert {t.transaction.ticker_code: t.proposed for t in trades} == {"AAPL.US": True, "AMD.US": False}
        repository.insert_transactions.assert_not_called()
        repository.link_signals.assert_not_called()
        group_repo.update_members.assert_not_called()

    def test_sell_is_proposed_only_after_an_imported_buy(self, tmp_path: Path) -> None:
        later = "2026-02-16T14:30:00Z"
        stored = {
            (datetime(2026, 1, 2), "DUOL.US", "buy", Decimal(8)): ["OR-A"],
            (datetime(2026, 3, 2), "PRGS.US", "buy", Decimal(8)): ["OR-B"],
        }
        service, _, _ = _make_service(signals={"AAPL.US": date(2026, 1, 15)}, stored=stored)
        path = _write(tmp_path, *(_order(s, side="SELL", time=later) for s in ("DUOL", "PRGS", "MSFT", "AAPL")), _order("AAPL"))
        sells = {t.transaction.ticker_code: t.proposed for t in service.preview(path) if t.transaction.transaction_type == "sell"}
        assert sells == {"DUOL.US": True, "PRGS.US": False, "MSFT.US": False, "AAPL.US": True}

    def test_sell_after_a_proposed_buy_older_than_the_stored_one_is_proposed(self, tmp_path: Path) -> None:
        stored = {(datetime(2026, 3, 2), "AAPL.US", "buy", Decimal(8)): ["OR-A"]}
        service, _, _ = _make_service(signals={"AAPL.US": date(2026, 1, 15)}, stored=stored)
        path = _write(tmp_path, _order("AAPL", side="SELL", time="2026-02-16T14:30:00Z"), _order("AAPL"))
        assert [t.proposed for t in service.preview(path)] == [True, True]

    def test_symbol_and_date_propose_that_trade_without_a_signal(self, tmp_path: Path) -> None:
        service, _, _ = _make_service()
        path = _write(tmp_path, _order("INTC"), _order("INTC", time="2026-01-20T14:30:00Z"), _order("AMD"))
        (trade,) = service.preview(path, "INTC.US", date(2026, 1, 16))
        assert trade.proposed
        assert trade.transaction.transacted_at.date() == date(2026, 1, 16)

    def test_stored_trade_is_recognised_by_what_it_is(self, tmp_path: Path) -> None:
        stored = {(datetime(2026, 1, 16, 14, 30), "DUOL.US", "buy", Decimal("8.000000000")): ["OR-AAA"]}
        service, _, _ = _make_service(stored=stored)
        (trade,) = service.preview(_write(tmp_path, _order("DUOL")))
        assert trade.stored_reference == "OR-AAA"


class TestImportConfirmed:
    def test_stores_only_the_confirmed_trade_and_adds_its_ticker_to_the_group(self, tmp_path: Path) -> None:
        service, repository, group_repo = _make_service()
        path = _write(tmp_path, _order("INTC"), _order("AMD"))
        reference = next(t.transaction.reference for t in service.preview(path) if t.transaction.ticker_code == "INTC.US")

        result = service.import_confirmed(path, {reference}, "lightyear")

        (inserted,) = repository.insert_transactions.call_args.args[0]
        assert inserted.ticker_code == "INTC.US"
        group_repo.update_members.assert_called_once_with("lightyear", add={"INTC.US"}, remove=set())
        assert (result.inserted, result.already_stored, result.linked) == (1, 0, 1)

    def test_trade_stored_from_a_statement_is_not_stored_again(self, tmp_path: Path) -> None:
        stored = {(datetime(2026, 1, 16, 14, 30), "DUOL.US", "buy", Decimal(8)): ["OR-AAA"]}
        service, repository, group_repo = _make_service(stored=stored)
        path = _write(tmp_path, _order("DUOL"))
        (trade,) = service.preview(path)

        result = service.import_confirmed(path, {trade.transaction.reference}, "lightyear")

        repository.insert_transactions.assert_called_once_with([])
        group_repo.update_members.assert_called_once_with("lightyear", add={"DUOL.US"}, remove=set())
        assert (result.inserted, result.already_stored) == (0, 1)

    def test_unknown_reference_stores_nothing(self, tmp_path: Path) -> None:
        service, repository, group_repo = _make_service()
        path = _write(tmp_path, _order("DUOL"))
        (trade,) = service.preview(path)
        with pytest.raises(ActivityParseError, match="MCP-NOPE"):
            service.import_confirmed(path, {trade.transaction.reference, "MCP-NOPE"}, "lightyear")
        repository.insert_transactions.assert_not_called()
        group_repo.update_members.assert_not_called()

    def test_unknown_ticker_group_stores_nothing(self, tmp_path: Path) -> None:
        service, repository, group_repo = _make_service()
        path = _write(tmp_path, _order("DUOL"))
        (trade,) = service.preview(path)
        with pytest.raises(TickerGroupNotSeededError, match="lightyaer"):
            service.import_confirmed(path, {trade.transaction.reference}, "lightyaer")
        repository.insert_transactions.assert_not_called()
        group_repo.update_members.assert_not_called()
