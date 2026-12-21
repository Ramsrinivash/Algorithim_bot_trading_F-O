"""Phase 21 tests: Complete Angel One LIVE Broker Integration."""
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.main import app


def test_angel_one_live_endpoints_auth_safety_and_reconciliation():
    client = TestClient(app)

    # 1. Authentication enforced
    assert client.get("/api/v1/broker/angel-one/status").status_code == 401
    assert client.get("/api/v1/broker/angel-one/funds").status_code == 401

    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase21-token"}
    try:
        st = client.get("/api/v1/broker/angel-one/status", headers=headers)
        assert st.status_code == 200
        d = st.json()
        assert d["live_authorized"] is False
        assert d["live_order_placement_enabled"] is False
        assert d["timezone"] == "Asia/Kolkata"

        # Zero secrets in response
        for secret in ("totp_secret", "api_key", "password", "refresh_token", "access_token", "jwt"):
            assert secret not in st.text.lower()

        for ep in [
            "/api/v1/broker/angel-one/account",
            "/api/v1/broker/angel-one/funds",
            "/api/v1/broker/angel-one/positions",
            "/api/v1/broker/angel-one/orders",
            "/api/v1/broker/angel-one/trades",
            "/api/v1/broker/angel-one/reconciliation",
        ]:
            assert client.get(ep, headers=headers).status_code == 200

        rec = client.post("/api/v1/broker/angel-one/reconciliation/run", headers=headers)
        assert rec.status_code == 200
        assert rec.json()["status"] == "reconciled"
        assert rec.json()["live_order_placement_enabled"] is False
    finally:
        app.dependency_overrides.clear()
