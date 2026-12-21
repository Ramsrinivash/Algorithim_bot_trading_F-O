"""Phase 14G-A tests: Administration Integration Gap Closure."""
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.main import app


def test_admin_integration_closure_and_safety():
    client = TestClient(app)

    # 1. Unauthenticated requests must be rejected
    assert client.get("/api/v1/admin/overview").status_code == 401
    assert client.get("/api/v1/settings/").status_code == 401

    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase14ga-token"}
    try:
        # 2. System Readiness & Compliance Checklist
        assert client.get("/api/v1/system/health", headers=headers).status_code == 200
        assert client.get("/api/v1/system/readiness", headers=headers).status_code == 200
        assert client.get("/api/v1/system/compliance-checklist", headers=headers).status_code == 200

        # 3. Admin overview & no secret leakage
        ov = client.get("/api/v1/admin/overview", headers=headers)
        assert ov.status_code == 200
        raw_text = ov.text.lower()
        for secret_key in ("totp_secret", "api_key", "password", "refresh_token", "access_token"):
            assert secret_key not in raw_text

        # 4. External approvals remain PENDING & LIVE disabled
        rs = client.get("/api/v1/admin/readiness-summary", headers=headers).json()
        assert rs["live_trading_enabled"] is False
        assert all(v == "PENDING" for v in rs["external_approvals"].values())

        # 5. Settings reset-defaults cannot enable LIVE
        reset = client.post("/api/v1/settings/reset-defaults", headers=headers, json={"confirm": True})
        assert reset.status_code == 200
        assert reset.json()["default_execution_mode"] == "PAPER"
        assert reset.json()["live_trading_enabled"] is False

        # 6. Audit events cannot be deleted by ordinary users (405 Method Not Allowed)
        assert client.delete("/api/v1/admin/operational-events", headers=headers).status_code == 405
    finally:
        app.dependency_overrides.clear()
