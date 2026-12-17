from fastapi.testclient import TestClient
from app.core.security import SessionManager, hash_password
from app.main import app


def test_trading_mode_default_paper_and_live_blocked(monkeypatch):
    sm = SessionManager()
    token = sm.create_session()
    headers = {"Authorization": f"Bearer {token}"}
    client = TestClient(app)

    # Default mode is PAPER
    r = client.get("/api/v1/trading-mode", headers=headers)
    assert r.status_code == 200
    assert r.json()["mode"] == "PAPER"

    # Live blocked without static IP / credentials
    monkeypatch.setenv("DASHBOARD_PASSWORD_HASH", hash_password("secret123"))
    monkeypatch.setenv("DASHBOARD_TOTP_SECRET", "")
    monkeypatch.setenv("SMARTAPI_CLIENT_ID", "")
    monkeypatch.setenv("STATIC_IP_VERIFIED", "false")

    blocked = client.post(
        "/api/v1/trading-mode/request-live",
        headers=headers,
        json={"password": "secret123", "totp": "", "acknowledge_risk": True},
    )
    assert blocked.status_code == 400
    assert "Blocked" in blocked.json()["detail"]

    # Mocked 2-stage live authorization succeeds when all checks pass
    monkeypatch.setenv("SMARTAPI_CLIENT_ID", "TEST123")
    monkeypatch.setenv("SMARTAPI_PIN", "1234")
    monkeypatch.setenv("STATIC_IP_VERIFIED", "true")

    req = client.post(
        "/api/v1/trading-mode/request-live",
        headers=headers,
        json={"password": "secret123", "totp": "", "acknowledge_risk": True},
    )
    assert req.status_code == 200

    conf = client.post("/api/v1/trading-mode/confirm-live", headers=headers)
    assert conf.status_code == 200
    assert conf.json()["mode"] == "LIVE"

    # Switch back to PAPER
    back = client.post("/api/v1/trading-mode/paper", headers=headers)
    assert back.status_code == 200
    assert back.json()["mode"] == "PAPER"

    sm.revoke_session(token)
