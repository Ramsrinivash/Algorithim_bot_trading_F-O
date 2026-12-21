"""Phase 16 tests: Unified PAPER / LIVE Trading Mode & Environment Isolation."""
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.main import app


def test_trading_mode_manager_isolation_and_safety():
    client = TestClient(app)
    assert client.get("/api/v1/trading-mode/manager").status_code == 401

    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase16-token"}
    try:
        st = client.get("/api/v1/trading-mode/manager", headers=headers)
        assert st.status_code == 200
        assert st.json()["current_mode"] == "PAPER"
        assert st.json()["live_authorized"] is False
        assert st.json()["live_order_placement_enabled"] is False

        env = client.get("/api/v1/trading-mode/environment-summary", headers=headers)
        assert env.status_code == 200
        assert env.json()["environment"] == "PAPER"
        assert env.json()["initial_capital"] == "50000.00"

        # Mode switch during active order submission -> 409
        r_busy = client.post(
            "/api/v1/trading-mode/switch",
            headers=headers,
            json={"target_mode": "LIVE", "confirm": True, "active_order_in_progress": True},
        )
        assert r_busy.status_code == 409

        # Mode switch to LIVE without authorization -> 403
        r_live = client.post(
            "/api/v1/trading-mode/switch",
            headers=headers,
            json={"target_mode": "LIVE", "confirm": True, "active_order_in_progress": False},
        )
        assert r_live.status_code == 403

        # Audit log recorded
        aud = client.get("/api/v1/trading-mode/audit", headers=headers)
        assert aud.status_code == 200
        assert len(aud.json()["audit_log"]) >= 1
    finally:
        app.dependency_overrides.clear()
