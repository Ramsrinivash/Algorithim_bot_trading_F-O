"""Phase 4 end-to-end simulated PAPER day test (09:10 -> 15:15 IST, zero live orders)."""
from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo

from app.api.trade_suggestion import EvaluateSuggestionRequest, ChecklistRule, _SUG_STORE
from app.broker.oi_reader import ReadOnlyOIReader
from app.orders.execution_guards import (
    CancelThenExitStateMachine,
    MultiLegSequencer,
    OrderRateLimiter,
    TradingScheduleConfig,
)
from app.strategy.oi_filters import OIFilterConfig, OptionStrikeRow

IST = ZoneInfo("Asia/Kolkata")


def test_phase4_full_simulated_paper_day(monkeypatch):
    import app.api.trade_suggestion as ts_mod
    monkeypatch.setattr(ts_mod, "AUTO_APPROVE_PAPER_SIGNALS", False)
    # 1. Schedule config (09:10 -> 15:15 IST)
    sched = TradingScheduleConfig()
    assert sched.listener_start == "09:10"
    assert sched.analysis_start == "09:15"
    assert sched.no_new_entry_cutoff == "14:40"
    assert sched.force_exit_start == "15:10"

    # 2. 09:15 IST — Read-only OI reader snapshot (mocked, zero live orders)
    mock_client = MagicMock()
    reader = ReadOnlyOIReader(smart_connect=mock_client, window_minutes=15)
    t0 = datetime(2026, 12, 21, 9, 15, tzinfo=IST)
    reader.buffer.record("NIFTY", 25600.0, 100000, ts=t0)
    reader.buffer.record("NIFTY", 25640.0, 108000, ts=t0 + timedelta(minutes=5))
    reader.chains["NIFTY"] = [
        OptionStrikeRow(strike=25500, call_oi=10000, put_oi=120000),
        OptionStrikeRow(strike=25800, call_oi=120000, put_oi=10000),
    ]
    audit = reader.evaluate_paper_entry(
        "NIFTY",
        "CE",
        25650,
        25640,
        OIFilterConfig(
            enable_oi_buildup_filter=True,
            enable_wall_proximity_block=True,
            wall_buffer_points=50,
        ),
    )
    assert audit.allowed is True
    assert audit.oi_classification == "Long Buildup"

    # 3. Trade Suggestion Card (1 lot ALLOWED, 3 lots BLOCKED, 30s approval)
    sug = _SUG_STORE.create(
        EvaluateSuggestionRequest(
            symbol="NIFTY",
            option_type="CE",
            strike=Decimal("25650"),
            expiry="2026-12-24",
            entry_price=Decimal("150.00"),
            stop_loss=Decimal("142.00"),
            target=Decimal("170.00"),
            lot_size=75,
            remaining_daily_loss_budget=Decimal("1000.00"),
            rules=[
                ChecklistRule(name="breakout", passed=True, detail="Above ORB high"),
                ChecklistRule(name="vwap", passed=True, detail="Above VWAP"),
                ChecklistRule(name="oi_buildup", passed=True, detail=audit.oi_classification or ""),
                ChecklistRule(name="liquidity", passed=True, detail="OK"),
                ChecklistRule(name="spread", passed=True, detail="Tight"),
            ],
        )
    )
    assert sug["checklist_score"] == "5 / 5"
    assert sug["lot_table"][2]["status"] == "BLOCKED"
    approved = _SUG_STORE.approve(sug["id"], lots=1)
    assert approved["status"] == "APPROVED"

    # 4. Rate limiter (<10 OPS) + Multi-leg hedge-first fill
    limiter = OrderRateLimiter(max_ops=8)
    assert limiter.allow("NFO", now_ts=100.0) is True
    seq_order = []
    ml = MultiLegSequencer().execute(
        buy_leg_fn=lambda: seq_order.append("BUY_HEDGE") or {"status": "FILLED"},
        sell_leg_fn=lambda: seq_order.append("SELL_MAIN") or {"status": "FILLED"},
        rollback_buy_fn=lambda _: seq_order.append("ROLLBACK") or {"status": "CLOSED"},
    )
    assert ml["status"] == "MULTI_LEG_COMPLETE"
    assert seq_order == ["BUY_HEDGE", "SELL_MAIN"]

    # 5. Cancel-then-exit SL state machine
    exit_res = CancelThenExitStateMachine().execute_exit(
        sl_order_id="SL-P4-001",
        cancel_fn=lambda oid: True,
        confirm_cancelled_fn=lambda oid: True,
        exit_fn=lambda: {"status": "FILLED", "reason": "TARGET_OR_FORCE_EXIT"},
    )
    assert exit_res["status"] == "EXITED"
    assert exit_res["sl_cancelled"] is True

    # 6. 14:40 cutoff & 15:10 force-exit checks
    assert "14:40" >= sched.no_new_entry_cutoff
    assert "15:10" >= sched.force_exit_start
    assert not mock_client.placeOrder.called
