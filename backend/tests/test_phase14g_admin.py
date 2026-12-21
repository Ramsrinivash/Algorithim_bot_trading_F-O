"""Phase 14G tests: Administration & Platform Operations Integration."""
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.main import app


def test_admin_overview_components_events_and_readiness():
    client = TestClient(app)
    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase14g-token"}
    try:
        ov = client.get("/api/v1/admin/overview", headers=headers)
        assert ov.status_code == 200
        d = ov.json()
        assert d["operating_mode"] == "PAPER"
        assert d["live_trading_enabled"] is False
        assert d["timezone"] == "Asia/Kolkata"
        assert "postgresql" in d["components"]
        assert "redis" in d["components"]

        cs = client.get("/api/v1/admin/component-status", headers=headers)
        assert cs.status_code == 200
        assert cs.json()["live_trading_enabled"] is False

        ev = client.get("/api/v1/admin/operational-events?limit=10&offset=0", headers=headers)
        assert ev.status_code == 200
        assert ev.json()["limit"] == 10

        rs = client.get("/api/v1/admin/readiness-summary", headers=headers)
        assert rs.status_code == 200
        approvals = rs.json()["external_approvals"]
        assert approvals["SEBI"] == "PENDING"
        assert approvals["NSE_BSE"] == "PENDING"
        assert approvals["ANGEL_ONE_API"] == "PENDING"
        assert approvals["STATIC_IP"] == "PENDING"
        assert rs.json()["live_trading_enabled"] is False
    finally:
        app.dependency_overrides.clear()
