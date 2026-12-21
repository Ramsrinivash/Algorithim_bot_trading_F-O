"""Phase 17 tests: Extended End-to-End Trading Validation & Operational Reliability."""
from decimal import Decimal
from pathlib import Path
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.api.pipeline import UnifiedTradingPipeline
from app.api.shadow import ShadowEngineStore, ShadowSessionCreate
from app.main import app


def test_phase17_paper_and_shadow_e2e_isolation_and_recovery(tmp_path: Path):
    # 1. PAPER pipeline
    pipe = UnifiedTradingPipeline()
    r_paper = pipe.process_tick("P17-T1", "NIFTY", Decimal("250.00"), mode="PAPER", quantity=40)
    assert r_paper["status"] == "filled_paper"
    assert pipe.paper_capital == Decimal("40000.00")

    # 2. SHADOW pipeline (isolated from PAPER)
    shadow = ShadowEngineStore()
    s = shadow.create_session(ShadowSessionCreate(name="P17 Shadow", underlying="NIFTY"))
    s["status"] = "RUNNING"
    r_shadow = shadow.on_market_tick("P17-S1", "NIFTY", Decimal("200.00"), quantity=50)
    assert r_shadow[0]["status"] == "filled_shadow"
    assert pipe.paper_capital == Decimal("40000.00")  # PAPER untouched

    # 3. Restart recovery
    snap = tmp_path / "p17_shadow.json"
    shadow.save_snapshot(snap)
    restored = ShadowEngineStore()
    restored.load_snapshot(snap)
    assert restored.sessions[s["session_id"]]["available_capital"] == s["available_capital"]
    assert restored.on_market_tick("P17-S1", "NIFTY", Decimal("200.00"), quantity=50)[0]["status"] == "duplicate_ignored"

    # 4. Emergency stop blocks new entries
    restored.emergency_stop = True
    assert restored.on_market_tick("P17-S2", "NIFTY", Decimal("200.00"), quantity=50)[0]["status"] == "rejected"


def test_phase17_operational_monitoring_and_live_safety():
    client = TestClient(app)
    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase17-token"}
    try:
        assert client.get("/api/v1/pipeline/reconciliation", headers=headers).status_code == 200
        assert client.get("/api/v1/operations/health", headers=headers).json()["live_trading_enabled"] is False
        assert client.get("/api/v1/admin/readiness-summary", headers=headers).json()["live_trading_enabled"] is False
        assert client.get("/api/v1/trading-mode/manager", headers=headers).json()["live_order_placement_enabled"] is False
    finally:
        app.dependency_overrides.clear()
