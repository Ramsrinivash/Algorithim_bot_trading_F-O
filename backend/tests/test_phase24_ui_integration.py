"""Phase 24 tests: Complete Dashboard, UI & API Integration Validation."""
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.main import app


def test_phase24_all_ui_endpoints_authenticated_and_safe():
    client = TestClient(app)

    # Unauthenticated check
    assert client.get("/api/v1/admin/overview").status_code == 401
    assert client.get("/api/v1/portfolio/summary?mode=PAPER").status_code == 401

    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase24-token"}
    try:
        endpoints = [
            "/api/v1/trading-mode/manager",
            "/api/v1/trading-mode/environment-summary",
            "/api/v1/portfolio/summary?mode=PAPER",
            "/api/v1/portfolio/positions?mode=PAPER",
            "/api/v1/portfolio/trades?mode=PAPER",
            "/api/v1/algo-execution/summary?mode=PAPER",
            "/api/v1/algo-execution/strategies",
            "/api/v1/journal/summary?mode=PAPER",
            "/api/v1/journal/trades?mode=PAPER",
            "/api/v1/reports/summary?mode=PAPER&range_days=30",
            "/api/v1/settings/",
            "/api/v1/admin/overview",
            "/api/v1/admin/operational-events",
            "/api/v1/admin/readiness-summary",
            "/api/v1/system/health",
            "/api/v1/system/readiness",
            "/api/v1/broker/angel-one/status",
            "/api/v1/pipeline/status",
            "/api/v1/pipeline/health",
        ]
        for ep in endpoints:
            res = client.get(ep, headers=headers)
            assert res.status_code == 200, f"Endpoint {ep} failed with {res.status_code}"

        # Confirm PAPER default & LIVE disabled
        mgr = client.get("/api/v1/trading-mode/manager", headers=headers).json()
        assert mgr["current_mode"] == "PAPER"
        assert mgr["live_order_placement_enabled"] is False
    finally:
        app.dependency_overrides.clear()
