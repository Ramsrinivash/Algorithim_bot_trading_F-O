"""Phase 15 tests: End-to-End Trading Pipeline Integration & Validation."""
from decimal import Decimal
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.api.pipeline import UnifiedTradingPipeline
from app.main import app


def test_unified_pipeline_paper_execution_dedup_and_rejection():
    pipe = UnifiedTradingPipeline()

    # 1. Valid PAPER execution
    r1 = pipe.process_tick("TICK-001", "NIFTY", Decimal("200.00"), mode="PAPER", quantity=50)
    assert r1["status"] == "filled_paper"
    assert r1["correlation_id"].startswith("CORR-")
    assert pipe.paper_capital == Decimal("40000.00")

    # 2. Duplicate tick ignored
    r2 = pipe.process_tick("TICK-001", "NIFTY", Decimal("200.00"), mode="PAPER", quantity=50)
    assert r2["status"] == "duplicate_ignored"
    assert pipe.duplicate_events == 1

    # 3. Stale tick rejected, capital unchanged
    r3 = pipe.process_tick("TICK-002", "NIFTY", Decimal("200.00"), mode="PAPER", quantity=50, is_stale=True)
    assert r3["status"] == "rejected"
    assert pipe.paper_capital == Decimal("40000.00")

    # 4. Insufficient capital rejected
    r4 = pipe.process_tick("TICK-003", "NIFTY", Decimal("1000.00"), mode="PAPER", quantity=100)
    assert r4["status"] == "rejected"
    assert pipe.paper_capital == Decimal("40000.00")


def test_pipeline_api_endpoints_and_safety():
    client = TestClient(app)
    assert client.get("/api/v1/pipeline/status").status_code == 401

    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase15-token"}
    try:
        st = client.get("/api/v1/pipeline/status", headers=headers)
        assert st.status_code == 200
        assert st.json()["default_mode"] == "PAPER"
        assert st.json()["live_trading_enabled"] is False

        assert client.get("/api/v1/pipeline/events", headers=headers).status_code == 200
        assert client.get("/api/v1/pipeline/metrics", headers=headers).status_code == 200
        assert client.get("/api/v1/pipeline/reconciliation", headers=headers).status_code == 200
        assert client.post("/api/v1/pipeline/reconciliation/run", headers=headers).json()["status"] == "reconciled"
        assert client.get("/api/v1/pipeline/health", headers=headers).json()["live_trading_enabled"] is False
    finally:
        app.dependency_overrides.clear()
