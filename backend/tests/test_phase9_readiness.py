from fastapi.testclient import TestClient
from app.core.security import SessionManager
from app.main import app


def test_system_readiness_and_live_disabled():
    client = TestClient(app)
    assert client.get("/api/v1/system/health").status_code == 401

    sm = SessionManager()
    token = sm.create_session()
    headers = {"Authorization": f"Bearer {token}"}

    h = client.get("/api/v1/system/health", headers=headers)
    assert h.status_code == 200
    assert h.json()["live_trading_status"] == "LIVE_DISABLED"
    assert h.json()["mode"] == "PAPER"

    r = client.get("/api/v1/system/readiness", headers=headers)
    assert r.status_code == 200
    assert r.json()["live_trading_status"] == "LIVE_DISABLED"

    c = client.get("/api/v1/system/compliance-checklist", headers=headers)
    assert c.status_code == 200
    assert c.json()["live_trading_status"] == "LIVE_DISABLED"

    sm.revoke_session(token)
