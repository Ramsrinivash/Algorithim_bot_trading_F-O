"""Phase 14F tests: Settings & User Configuration Management."""
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.main import app


def test_settings_crud_validation_history_and_live_safety():
    client = TestClient(app)
    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase14f-token"}
    try:
        # 1. Default settings
        r = client.get("/api/v1/settings/", headers=headers)
        assert r.status_code == 200
        d = r.json()
        assert d["trading"]["default_execution_mode"] == "PAPER"
        assert d["live_trading_enabled"] is False
        assert d["general"]["timezone"] == "Asia/Kolkata"

        # 2. Update general
        g = client.put(
            "/api/v1/settings/general",
            headers=headers,
            json={"dashboard_refresh_seconds": 10},
        )
        assert g.status_code == 200
        assert g.json()["dashboard_refresh_seconds"] == 10

        # 3. LIVE cannot be enabled via trading settings
        bad_live = client.put(
            "/api/v1/settings/trading",
            headers=headers,
            json={"default_execution_mode": "LIVE"},
        )
        assert bad_live.status_code == 422

        # 4. Unknown fields rejected
        bad_field = client.put(
            "/api/v1/settings/general",
            headers=headers,
            json={"unknown_key": "evil"},
        )
        assert bad_field.status_code == 422

        # 5. History recorded
        h = client.get("/api/v1/settings/history", headers=headers)
        assert h.status_code == 200
        assert len(h.json()["history"]) >= 1

        # 6. Reset defaults requires confirmation
        assert client.post("/api/v1/settings/reset-defaults", headers=headers, json={"confirm": False}).status_code == 400
        res_ok = client.post("/api/v1/settings/reset-defaults", headers=headers, json={"confirm": True})
        assert res_ok.status_code == 200
        assert res_ok.json()["default_execution_mode"] == "PAPER"
        assert res_ok.json()["live_trading_enabled"] is False
    finally:
        app.dependency_overrides.clear()
