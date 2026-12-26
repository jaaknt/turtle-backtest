"""Tests for the shared cohort-study pipeline and the filter controls it adds to the research layer."""

from datetime import date, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import polars as pl
import pytest

from turtlex.repository.query.daily_bars import UNIVERSE_BARS_SCHEMA
from turtlex.research import cohorts
from turtlex.research import qullamaggie as qm
from turtlex.research import traded_universe as tu

D0 = date(2020, 1, 1)


def _candidate(symbol: str, day: date, **overrides: float) -> dict:
    """One indicator row that passes every production entry filter unless overridden."""
    row = {
        "symbol": symbol,
        "date": day,
        "sma50": 100.0,
        "max_c_50d": 100.0,
        "rsi14": 50.0,
        "roc_252d": 0.5,
        "adr_pct_change": 0.5,
        "raw_close": 8.0,
        "avg_vol_20": 1_000_000.0,
        "adr_pct": 0.09,
        "adj_close": 120.0,
        "pct_vs_sma50": 0.32,
        "volume": 1_000_000.0,
        "avg_vol_50": 1_000_000.0,
    }
    row.update(overrides)
    return row


def _frame(rows: list[dict]) -> pl.DataFrame:
    return pl.DataFrame(rows).with_columns(pl.col("date").cast(pl.Date))


class TestGetSignalsControls:
    def test_drop_removes_only_the_named_filter(self) -> None:
        df = _frame([_candidate("HOT", D0, rsi14=85.0), _candidate("COLD", D0)])
        bull = {D0}
        assert qm.get_signals(df, bull, D0)["symbol"].to_list() == ["COLD"]
        assert sorted(qm.get_signals(df, bull, D0, drop={"rsi"})["symbol"].to_list()) == ["COLD", "HOT"]

    def test_dropping_the_regime_ignores_bull_dates(self) -> None:
        df = _frame([_candidate("A", D0)])
        assert qm.get_signals(df, set(), D0).is_empty()
        assert qm.get_signals(df, set(), D0, drop={"regime"}).height == 1

    def test_unknown_filter_name_raises(self) -> None:
        with pytest.raises(ValueError, match="Unknown entry filter"):
            qm.get_signals(_frame([_candidate("A", D0)]), {D0}, D0, drop={"rsi_cap"})

    def test_extra_conditions_apply_before_the_cooldown(self) -> None:
        # Two triggers ten days apart: normally the second falls inside the first's cooldown.
        second = D0 + timedelta(days=10)
        df = _frame([_candidate("A", D0, avg_vol_10=1.0), _candidate("A", second, avg_vol_10=2.0)])
        bull = {D0, second}
        assert qm.get_signals(df, bull, D0)["date"].to_list() == [D0]
        excluded_first = qm.get_signals(df, bull, D0, extra=[pl.col("avg_vol_10") > 1.0])
        assert excluded_first["date"].to_list() == [second]


class TestLoadUniverse:
    def test_the_universe_reaches_load_bars(self) -> None:
        """A study that widens the universe passes a `Universe`; the bar read must honour it."""
        repo = MagicMock()
        repo.get_qualified_universe_bars_pl.return_value = pl.DataFrame(schema=UNIVERSE_BARS_SCHEMA)
        slab = qm.Universe(min_market_cap=0, max_market_cap=qm.MIN_MARKET_CAP, excluded_sectors=())
        end = D0 + timedelta(days=30)

        # How `load_bars` maps a `Universe` onto the repository is test_qullamaggie_load_bars'
        # concern; this only checks that `load_universe` hands it the right arguments.
        with patch.object(qm, "load_bars", wraps=qm.load_bars) as load_bars:
            cohorts.load_universe(repo, D0, universe=slab, end=end)

        load_bars.assert_called_once_with(repo, D0, end, slab)


class TestRunCohortStudy:
    def test_the_spec_shapes_the_bar_load(self) -> None:
        """A `CohortSpec`'s universe and indicator step must reach the bar load, or a widened
        study reads the baseline universe and a cohort column goes missing."""
        spec = cohorts.CohortSpec(
            title="t",
            result_path=Path("unused.md"),
            config_rows=[],
            tables=lambda arm, trades: [],
            add_indicators=lambda df: df,
            universe=qm.Universe(min_market_cap=0),
        )

        class Loaded(Exception):
            pass

        with (
            patch.object(cohorts, "Settings"),
            patch.object(qm, "load_spy_regime"),
            patch.object(cohorts, "load_universe", side_effect=Loaded) as load_universe,
            pytest.raises(Loaded),
        ):
            cohorts.run_cohort_study(spec)

        kwargs = load_universe.call_args.kwargs
        assert kwargs["universe"] is spec.universe
        assert kwargs["add_indicators"] is spec.add_indicators


class TestTradedStudy:
    def test_each_period_gets_a_table_of_its_own_trades_from_every_part(self, tmp_path: Path) -> None:
        """BIG and GONE sit in different parts; SMALL trades too little; GONE stopped during the hold."""
        days = [period[1] - timedelta(days=30) for period in tu.PERIODS]

        def bars(symbol: str, day: date, traded_value: float, last: int) -> pl.DataFrame:
            signal = _candidate(symbol, day, traded_value=traded_value, adj_open=100.0)
            later = [{"symbol": symbol, "date": day + timedelta(days=d), "adj_open": 100.0, "adj_close": 150.0} for d in (1, last)]
            return pl.concat([_frame([signal]), _frame(later)], how="diagonal")

        stocks = MagicMock()
        stocks.bull_dates, stocks.days = set(days), [tu.DATA_END]
        stocks.parts.return_value = [
            pl.concat([bars("BIG", days[0], 1e9, 367), bars("SMALL", days[1], 1e6, 367)]),
            bars("GONE", days[2], 1e9, 10).with_columns(pl.col("date") - pl.duration(days=300)),
        ]
        stocks.bull_dates.add(days[2] - timedelta(days=300))
        spec = cohorts.CohortSpec(
            title="Study",
            result_path=tmp_path / "result.md",
            config_rows=cohorts.config_rows({"Cohort variable": "x"}),
            tables=lambda arm, trades: [f"### {arm.label}", ",".join(trades["symbol"])],
            arms=[cohorts.Arm("s12", 0.12)],
        )
        with patch.object(tu, "load_cache", return_value=stocks), patch.object(qm, "add_indicators", side_effect=lambda df: df):
            cohorts.run_traded_study(spec)

        text = (tmp_path / "result-delisted.md").read_text()
        labels = [tu.period_label(period) for period in tu.PERIODS]
        assert f"### s12, {labels[0]}\nBIG\n### s12, {labels[1]}\n\n### s12, {labels[2]}\nGONE\n" in text
        assert "listed and delisted" in text
        assert not (tmp_path / "result.md").exists()


class TestForwardReturns:
    def test_exit_is_first_bar_on_or_after_the_hold_and_order_is_kept(self) -> None:
        entry = D0
        bars = _frame(
            [
                {"symbol": "A", "date": entry, "adj_close": 10.0},
                # No bar exactly at +366: the exit rolls forward to the next one.
                {"symbol": "A", "date": entry + timedelta(days=368), "adj_close": 15.0},
                {"symbol": "B", "date": entry, "adj_close": 20.0},
                {"symbol": "B", "date": entry + timedelta(days=366), "adj_close": 10.0},
                {"symbol": "B", "date": entry + timedelta(days=367), "adj_close": 99.0},
            ]
        )
        signals = _frame(
            [
                {"symbol": "B", "date": entry, "entry_date": entry, "entry_price": 20.0},
                {"symbol": "A", "date": entry, "entry_date": entry, "entry_price": 10.0},
            ]
        )
        out = cohorts.forward_returns(signals, bars)
        assert out["symbol"].to_list() == ["B", "A"]
        assert out["ret"].to_list() == pytest.approx([-0.5, 0.5])
        assert out.columns == [*signals.columns, "exit_date", "ret"]

    def test_signal_without_a_full_hold_is_dropped(self) -> None:
        bars = _frame(
            [
                {"symbol": "A", "date": D0, "adj_close": 10.0},
                {"symbol": "A", "date": D0 + timedelta(days=365), "adj_close": 12.0},
            ]
        )
        signals = _frame([{"symbol": "A", "date": D0, "entry_date": D0, "entry_price": 10.0}])
        assert cohorts.forward_returns(signals, bars).is_empty()

    def test_a_stopped_stock_is_sold_at_its_last_close(self) -> None:
        """TAKEN stopped after 100 days; LATE too, but its hold isn't over by the newest bar."""
        late = D0 + timedelta(days=50)
        bars = _frame(
            [
                {"symbol": "TAKEN", "date": D0, "adj_close": 10.0},
                {"symbol": "TAKEN", "date": D0 + timedelta(days=100), "adj_close": 14.0},
                {"symbol": "LATE", "date": late, "adj_close": 10.0},
                {"symbol": "LATE", "date": D0 + timedelta(days=100), "adj_close": 14.0},
                {"symbol": "LIVE", "date": D0 + timedelta(days=qm.HOLD_CAL), "adj_close": 1.0},
            ]
        )
        signals = _frame(
            [
                {"symbol": "TAKEN", "date": D0, "entry_date": D0, "entry_price": 10.0},
                {"symbol": "LATE", "date": late, "entry_date": late, "entry_price": 10.0},
            ]
        )
        out = cohorts.forward_returns(signals, bars)
        assert out["symbol"].to_list() == ["TAKEN"]
        assert out["ret"].to_list() == pytest.approx([0.4])

    def test_a_stock_missing_only_the_newest_bars_has_not_stopped(self) -> None:
        bars = _frame(
            [
                {"symbol": "A", "date": D0, "adj_close": 10.0},
                {"symbol": "A", "date": D0 + timedelta(days=qm.HOLD_CAL - 1), "adj_close": 12.0},
                {"symbol": "B", "date": D0 + timedelta(days=qm.HOLD_CAL), "adj_close": 1.0},
            ]
        )
        signals = _frame([{"symbol": "A", "date": D0, "entry_date": D0, "entry_price": 10.0}])
        assert cohorts.forward_returns(signals, bars).is_empty()

    def test_data_end_is_the_callers_when_the_frame_ends_earlier(self) -> None:
        """A part with only stopped stocks still sells them at their last close."""
        bars = _frame([{"symbol": "A", "date": D0 + timedelta(days=d), "adj_close": 10.0 + d} for d in (0, 5)])
        signals = _frame([{"symbol": "A", "date": D0, "entry_date": D0, "entry_price": 10.0}])
        assert cohorts.forward_returns(signals, bars).is_empty()
        assert cohorts.forward_returns(signals, bars, D0 + timedelta(days=qm.HOLD_CAL))["ret"].to_list() == pytest.approx([0.5])


class TestExitHelpers:
    DATES = np.array([100, 101, 200, 100 + qm.HOLD_CAL + 1])

    def test_exit_index_is_the_first_bar_after_the_hold(self) -> None:
        assert qm.exit_index(self.DATES, 100, data_end=1000) == 3

    def test_exit_index_needs_the_hold_to_be_over(self) -> None:
        assert qm.exit_index(self.DATES[:3], 100, data_end=100 + qm.HOLD_CAL - 1) is None
        assert qm.exit_index(self.DATES[:3], 100, data_end=100 + qm.HOLD_CAL) == 2

    def test_exit_index_does_not_sell_a_stock_missing_only_the_newest_bars(self) -> None:
        last = 100 + qm.HOLD_CAL - 1
        dates = np.array([100, last])
        assert qm.exit_index(dates, 100, data_end=last + qm.STOPPED_DAYS) is None
        assert qm.exit_index(dates, 100, data_end=last + qm.STOPPED_DAYS + 1) == 1

    def test_only_symbols_missing_more_than_a_few_days_are_stopped(self) -> None:
        end = 500
        sym_dates = {
            "LIVE": np.array([1, end]),
            "GAP": np.array([1, end - qm.STOPPED_DAYS]),
            "GONE": np.array([1, end - qm.STOPPED_DAYS - 1]),
        }
        assert qm.last_days_of_stopped(sym_dates) == {"GONE": end - qm.STOPPED_DAYS - 1}


class TestCohortTrades:
    def test_ranking_gate_window_end_and_returns(self) -> None:
        signal_day = cohorts.EVAL_END
        entry_day = signal_day + timedelta(days=2)
        exit_day = entry_day + timedelta(days=qm.HOLD_CAL)
        candidates = [
            # ADR 9% + 32% above SMA50 + $8 close score 40 + 35 + 25 = 100.
            _candidate("HIGH", signal_day),
            # ADR 3.2% + 13% above SMA50 + $200 close score 4 + 7 + 9 = 20, below the gate.
            _candidate("LOW", signal_day, adr_pct=0.032, pct_vs_sma50=0.13, raw_close=200.0),
            # Clears every filter but falls after the window end.
            _candidate("LATE", signal_day + timedelta(days=1)),
        ]
        # Entry and exit bars carry no indicators, so the not-null guards keep them out of the candidates.
        later = [{"symbol": s, "date": d, "adj_close": 150.0} for s in ("HIGH", "LOW", "LATE") for d in (entry_day, exit_day)]
        df = pl.concat([_frame(candidates), _frame(later)], how="diagonal").sort("symbol", "date")
        bars = df.select("symbol", "date", pl.lit(100.0).alias("adj_open"))
        bull = {row["date"] for row in candidates}

        gated = cohorts.cohort_trades(df, bars, bull, 0.12, start=D0)
        assert gated["symbol"].to_list() == ["HIGH"]
        assert gated["ranking"].to_list() == [100]

        ungated = cohorts.cohort_trades(df, bars, bull, 0.12, start=D0, gated=False)
        assert ungated["symbol"].to_list() == ["HIGH", "LOW"]
        assert ungated["ranking"].to_list() == [100, 20]
        assert ungated["entry_date"].to_list() == [entry_day, entry_day]
        assert ungated["ret"].to_list() == pytest.approx([0.5, 0.5])


class TestTables:
    def test_bucket_groups_are_half_open(self) -> None:
        trades = pl.DataFrame({"x": [0.0, 1.0, 2.0], "ret": [0.1, 0.2, 0.3]})
        groups = cohorts.bucket_groups(trades, "x", [("lo", 0.0, 1.0), ("hi", 1.0, float("inf"))])
        assert [(label, rets.tolist()) for label, rets in groups] == [("lo", [0.1]), ("hi", [0.2, 0.3])]

    def test_render_table_rows(self) -> None:
        rets = np.array([0.1, -0.2, 0.3, -0.1, 0.2, 0.05])
        lines = cohorts.render_table("arm", [("big", rets), ("small", rets[:2])], [("ALL", rets), ("tiny", rets[:1])], label_width=8)
        assert lines[0] == "### arm"
        assert lines[2].startswith("Cohort  ")
        assert lines[4].startswith("big     ")
        assert lines[5] == f"{'small':<8}  {2:>5}  {'—':>7}  {'—':>7}  {'—':>6}  {'—':>8}  {'—':>6}  {'—':>8}"
        assert lines[6] == lines[3]  # closing rule
        assert lines[7].startswith("ALL     ")
        assert lines[-1] == ""
        assert not any(line.startswith("tiny") for line in lines)

    def test_render_table_without_footer_has_no_closing_rule(self) -> None:
        rets = np.array([0.1, -0.2, 0.3, -0.1, 0.2])
        lines = cohorts.render_table("arm", [("row", rets)], [], label_header="Regime")
        assert lines[2].startswith("Regime")
        assert lines[3:] == [lines[3], lines[4], ""]
        assert lines.count(lines[3]) == 1


class TestConfigRows:
    def test_override_omit_and_insert(self) -> None:
        rows = cohorts.config_rows(
            {
                "Cohort variable": "x",
                "Filter under study": "y",
                "⚠ Note": "z",
                "Fixed filters": "f",
                "Market regime": None,
            }
        )
        names = [name for name, _ in rows]
        assert names.index("⚠ Note") == names.index("Filter under study") + 1
        assert "Market regime" not in names
        assert names[0] == "Period"
        assert dict(rows)["Cohort variable"] == "x"

    def test_leading_new_row_goes_first(self) -> None:
        rows = cohorts.config_rows({"Period": None, "Periods": "p", "Cohort variable": "x", "Fixed filters": "f"})
        assert rows[0] == ("Periods", "p")
