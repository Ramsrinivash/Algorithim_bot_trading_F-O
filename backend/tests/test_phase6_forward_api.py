from fastapi.testclient import TestClient
from app.core.security import SessionManager
from app.main import app


def test_forward_test_lifecycle_and_export():
    client = TestClient(app)
    assert client.get("/api/v1/forward-test").status_code == 401

    sm = SessionManager()
    token = sm.create_session()
    headers = {"Authorization": f"Bearer {token}"}

    c = client.post(
        "/api/v1/forward-test",
        headers=headers,
        json={"strategy_name": "ORB + VWAP", "underlying": "NIFTY", "duration_days": 30},
    )
    assert c.status_code == 200
    fid = c.json()["id"]
    assert c.json()["mode"] == "PAPER"

    assert client.post(f"/api/v1/forward-test/{fid}/start", headers=headers).json()["status"] == "RUNNING"
    assert client.post(f"/api/v1/forward-test/{fid}/pause", headers=headers).json()["status"] == "PAUSED"
    assert client.post(f"/api/v1/forward-test/{fid}/resume", headers=headers).json()["status"] == "RUNNING"
    assert client.post(f"/api/v1/forward-test/{fid}/stop", headers=headers).json()["status"] == "STOPPED"

    csv_res = client.get(f"/api/v1/forward-test/{fid}/export", headers=headers)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]

    sm.revoke_session(token)
