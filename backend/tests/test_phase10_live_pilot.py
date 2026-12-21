from fastapi.testclient import TestClient
from app.core.security import SessionManager
from app.main import app


def test_live_pilot_authorization_gate_and_revoke():
    client = TestClient(app)
    assert client.get("/api/v1/live-pilot/status").status_code == 401

    sm = SessionManager()
    token = sm.create_session()
    headers = {"Authorization": f"Bearer {token}"}

    st = client.get("/api/v1/live-pilot/status", headers=headers)
    assert st.status_code == 200
    assert st.json()["state"] == "PAPER_ONLY"
    assert st.json()["live_enabled"] is False

    # Missing external approvals block authorization
    auth = client.post("/api/v1/live-pilot/authorize", headers=headers)
    assert auth.status_code == 400
    assert "Blocked" in auth.json()["detail"]

    # Emergency stop & revoke
    assert client.post("/api/v1/live-pilot/emergency-stop", headers=headers).json()["state"] == "LIVE_SUSPENDED"
    assert client.post("/api/v1/live-pilot/revoke", headers=headers).json()["state"] == "LIVE_REVOKED"
    assert client.get("/api/v1/live-pilot/reconciliation", headers=headers).status_code == 200
    assert len(client.get("/api/v1/live-pilot/audit", headers=headers).json()["events"]) >= 3

    sm.revoke_session(token)
