"""Phase 26 tests: Production PAPER Testing & End-to-End Reliability."""
from decimal import Decimal
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.api.pipeline import UnifiedTradingPipeline
from app.main import app


def test_phase26_production_paper_e2e_and_reconciliation():
    pipe = UnifiedTradingPipeline()

    # 1. Valid PAPER order
    r1 = pipe.process_tick("P26-T1", "NIFTY", Decimal("250.00"), mode="PAPER", quantity=40)
    assert r1["status"] == "filled_paper"
    assert pipe.paper_capital == Decimal("40000.00")

    # 2. Duplicate tick ignored
    r2 = pipe.process_tick("P26-T1", "NIFTY", Decimal("250.00"), mode="PAPER", quantity=40)
    assert r2["status"] == "duplicate_ignored"

    # 3. Stale tick rejected
    r3 = pipe.process_tick("P26-T2", "NIFTY", Decimal("250.00"), mode="PAPER", quantity=40, is_stale=True)
    assert r3["status"] == "rejected"
    assert pipe.paper_capital == Decimal("40000.00")

    # 4. API-level PAPER & LIVE safety checks
    client = TestClient(app)
    assert client.get("/api/v1/pipeline/status").status_code == 401

    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase26-token"}
    try:
        mgr = client.get("/api/v1/trading-mode/manager", headers=headers).json()
        assert mgr["current_mode"] == "PAPER"
        assert mgr["live_order_placement_enabled"] is False

        rec = client.post("/api/v1/pipeline/reconciliation/run", headers=headers)
        assert rec.status_code == 200
        assert rec.json()["status"] == "reconciled"
    finally:
        app.dependency_overrides.clear()
