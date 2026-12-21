"""Phase 20 tests: Production Security, PAPER/LIVE Architecture & LIVE Execution Readiness."""
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.main import app


def test_phase20_two_mode_architecture_security_and_live_readiness():
    client = TestClient(app)

    # 1. Authentication enforced on sensitive APIs
    assert client.get("/api/v1/trading-mode/manager").status_code == 401
    assert client.get("/api/v1/admin/overview").status_code == 401
    assert client.get("/api/v1/settings/").status_code == 401

    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase20-token"}
    try:
        # 2. PAPER is default, LIVE disabled
        mgr = client.get("/api/v1/trading-mode/manager", headers=headers).json()
        assert mgr["current_mode"] == "PAPER"
        assert mgr["live_authorized"] is False
        assert mgr["live_order_placement_enabled"] is False

        # 3. SHADOW cannot be selected in TradingModeManager
        r_shadow = client.post(
            "/api/v1/trading-mode/switch",
            headers=headers,
            json={"target_mode": "SHADOW", "confirm": True},
        )
        assert r_shadow.status_code == 400

        # 4. LIVE cannot be enabled without authorization
        r_live = client.post(
            "/api/v1/trading-mode/switch",
            headers=headers,
            json={"target_mode": "LIVE", "confirm": True},
        )
        assert r_live.status_code == 403

        # 5. Admin & System Logs endpoints work with zero secrets
        ov = client.get("/api/v1/admin/overview", headers=headers)
        assert ov.status_code == 200
        for secret in ("totp_secret", "api_key", "password", "refresh_token", "access_token"):
            assert secret not in ov.text.lower()

        assert client.get("/api/v1/admin/operational-events", headers=headers).status_code == 200
        assert client.get("/api/v1/portfolio/summary?mode=PAPER", headers=headers).json()["initial_capital"] == "50000.00"
        assert client.get("/api/v1/reports/summary?mode=PAPER", headers=headers).json()["live_trading_enabled"] is False
    finally:
        app.dependency_overrides.clear()
