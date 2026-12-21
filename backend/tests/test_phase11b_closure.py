"""Phase 11B Closure Tests: Live-Tick Integration, Risk, Persistence & Failure Simulation."""
from decimal import Decimal
from pathlib import Path

from app.api.shadow import ShadowEngineStore, ShadowSessionCreate


def test_live_tick_to_shadow_execution_and_isolation(tmp_path: Path):
    store = ShadowEngineStore()
    s1 = store.create_session(ShadowSessionCreate(name="NIFTY Shadow 1", underlying="NIFTY"))
    s2 = store.create_session(ShadowSessionCreate(name="BANKNIFTY Shadow 2", underlying="BANKNIFTY"))
    s1["status"] = "RUNNING"
    s2["status"] = "RUNNING"

    # 1. Live tick for NIFTY -> only s1 evaluates and fills
    res = store.on_market_tick(
        market_event_id="EVT-001",
        symbol="NIFTY",
        ltp=Decimal("200.00"),
        bid=Decimal("199.90"),
        ask=Decimal("200.10"),
        quantity=50,
    )
    assert len(res) == 1
    assert res[0]["status"] == "filled_shadow"
    ex = res[0]["execution"]
    assert ex["market_event_id"] == "EVT-001"
    assert ex["risk_decision"] == "APPROVED"
    assert ex["shadow_order_id"].startswith("SHD-ORD-")
    assert ex["fill_id"].startswith("SHD-FILL-")
    assert Decimal(ex["capital_before"]) == Decimal("50000.00")
    assert Decimal(ex["capital_after"]) < Decimal("50000.00")
    assert s2["orders_filled"] == 0
    assert s1["live_broker_calls"] == 0

    # 2. Duplicate market event -> ignored
    dup = store.on_market_tick(market_event_id="EVT-001", symbol="NIFTY", ltp=Decimal("200.00"), quantity=50)
    assert dup[0]["status"] == "duplicate_ignored"

    # 3. Restart recovery: save snapshot -> new store -> load snapshot
    snap = tmp_path / "shadow_snapshot.json"
    store.save_snapshot(snap)
    restored = ShadowEngineStore()
    restored.load_snapshot(snap)
    assert restored.sessions[s1["session_id"]]["available_capital"] == s1["available_capital"]
    dup_after_restart = restored.on_market_tick(market_event_id="EVT-001", symbol="NIFTY", ltp=Decimal("200.00"), quantity=50)
    assert dup_after_restart[0]["status"] == "duplicate_ignored"


def test_risk_rejections_and_failure_simulations():
    store = ShadowEngineStore()
    s = store.create_session(ShadowSessionCreate(name="Risk Test", underlying="NIFTY"))
    s["status"] = "RUNNING"
    cap_initial = s["available_capital"]

    # Stale tick -> rejected, capital unchanged
    r_stale = store.on_market_tick(market_event_id="EVT-STALE", symbol="NIFTY", ltp=Decimal("200.00"), is_stale=True)
    assert r_stale[0]["status"] == "rejected"
    assert s["available_capital"] == cap_initial

    # Insufficient capital -> rejected, capital unchanged
    r_cap = store.on_market_tick(market_event_id="EVT-BIG", symbol="NIFTY", ltp=Decimal("2000.00"), quantity=100)
    assert r_cap[0]["status"] == "rejected"
    assert s["available_capital"] == cap_initial

    # Emergency stop -> blocks new entries
    store.emergency_stop = True
    r_estop = store.on_market_tick(market_event_id="EVT-ESTOP", symbol="NIFTY", ltp=Decimal("200.00"), quantity=10)
    assert r_estop[0]["status"] == "rejected"
    assert r_estop[0]["reason"] == "Emergency stop active"
    assert s["available_capital"] == cap_initial
