"""Phase 22 tests: Complete Automated Trading Pipeline & End-to-End Validation."""
from decimal import Decimal
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.api.pipeline import UnifiedTradingPipeline
from app.main import app


def test_phase22_paper_e2e_lifecycle_and_idempotency():
    pipe = UnifiedTradingPipeline()

    # 1. Entry tick -> Signal -> Risk -> Paper Fill
    r1 = pipe.process_tick("P22-T1", "NIFTY", Decimal("200.00"), mode="PAPER", quantity=50)
    assert r1["status"] == "filled_paper"
    assert r1["correlation_id"].startswith("CORR-")
    assert pipe.paper_capital == Decimal("40000.00")
    assert len(pipe.paper_trades) == 1

    # 2. Duplicate tick ignored
    r2 = pipe.process_tick("P22-T1", "NIFTY", Decimal("200.00"), mode="PAPER", quantity=50)
    assert r2["status"] == "duplicate_ignored"
    assert len(pipe.paper_trades) == 1

    # 3. Stale tick rejected
    r3 = pipe.process_tick("P22-T2", "NIFTY", Decimal("200.00"), mode="PAPER", quantity=50, is_stale=True)
    assert r3["status"] == "rejected"
    assert pipe.paper_capital == Decimal("40000.00")


def test_phase22_live_safety_reconciliation_and_isolation():
    client = TestClient(app)
    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase22-token"}
    try:
        # LIVE remains disabled
        mgr = client.get("/api/v1/trading-mode/manager", headers=headers).json()
        assert mgr["current_mode"] == "PAPER"
        assert mgr["live_order_placement_enabled"] is False

        # Reconciliation endpoints
        p_rec = client.post("/api/v1/pipeline/reconciliation/run", headers=headers)
        assert p_rec.status_code == 200
        assert p_rec.json()["status"] == "reconciled"

        b_rec = client.post("/api/v1/broker/angel-one/reconciliation/run", headers=headers)
        assert b_rec.status_code == 200
        assert b_rec.json()["status"] == "reconciled"
        assert b_rec.json()["live_order_placement_enabled"] is False
    finally:
        app.dependency_overrides.clear()
