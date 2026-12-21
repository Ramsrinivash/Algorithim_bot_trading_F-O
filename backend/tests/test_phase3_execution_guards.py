"""Tests for Phase 3 execution safety guards (PAPER only, zero live orders)."""
import pytest

from app.orders.execution_guards import (
    CancelThenExitStateMachine,
    MultiLegSequencer,
    OrderRateLimiter,
    TradingScheduleConfig,
)


def test_schedule_config_defaults():
    cfg = TradingScheduleConfig()
    assert cfg.listener_start == "09:10"
    assert cfg.analysis_start == "09:15"
    assert cfg.no_new_entry_cutoff == "14:40"
    assert cfg.force_exit_start == "15:10"
    assert cfg.force_exit_end == "15:15"


def test_order_rate_limiter_under_10_ops():
    with pytest.raises(ValueError):
        OrderRateLimiter(max_ops=10)
    lim = OrderRateLimiter(max_ops=2)
    assert lim.allow("NFO", now_ts=1.0) is True
    assert lim.allow("NFO", now_ts=1.1) is True
    assert lim.allow("NFO", now_ts=1.2) is False
    assert lim.allow("NFO", now_ts=2.1) is True


def test_cancel_then_exit_state_machine():
    sm = CancelThenExitStateMachine()
    calls = []

    res_blocked = sm.execute_exit(
        sl_order_id="SL-1",
        cancel_fn=lambda oid: True,
        confirm_cancelled_fn=lambda oid: False,
        exit_fn=lambda: calls.append("EXIT") or {"ok": True},
    )
    assert res_blocked["status"] == "BLOCKED"
    assert calls == []

    res_ok = sm.execute_exit(
        sl_order_id="SL-1",
        cancel_fn=lambda oid: True,
        confirm_cancelled_fn=lambda oid: True,
        exit_fn=lambda: calls.append("EXIT") or {"ok": True},
    )
    assert res_ok["status"] == "EXITED"
    assert res_ok["sl_cancelled"] is True
    assert calls == ["EXIT"]


def test_multi_leg_sequencer_hedge_first_and_rollback():
    seq = MultiLegSequencer()
    order = []

    ok = seq.execute(
        buy_leg_fn=lambda: order.append("BUY") or {"status": "FILLED", "id": "B1"},
        sell_leg_fn=lambda: order.append("SELL") or {"status": "FILLED", "id": "S1"},
        rollback_buy_fn=lambda b: order.append("ROLLBACK") or {"status": "CLOSED"},
    )
    assert ok["status"] == "MULTI_LEG_COMPLETE"
    assert order == ["BUY", "SELL"]

    order.clear()
    rb = seq.execute(
        buy_leg_fn=lambda: order.append("BUY") or {"status": "FILLED", "id": "B2"},
        sell_leg_fn=lambda: order.append("SELL_FAIL") or {"status": "REJECTED"},
        rollback_buy_fn=lambda b: order.append("ROLLBACK") or {"status": "CLOSED"},
    )
    assert rb["status"] == "ROLLED_BACK_SELL_FAILED"
    assert order == ["BUY", "SELL_FAIL", "ROLLBACK"]
