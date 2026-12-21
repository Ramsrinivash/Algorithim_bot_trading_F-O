from fastapi.testclient import TestClient
from app.core.security import SessionManager
from app.main import app


def test_dashboard_endpoints_authenticated():
    client = TestClient(app)
    assert client.get("/api/v1/dashboard/summary").status_code == 401

    sm = SessionManager()
    token = sm.create_session()
    headers = {"Authorization": f"Bearer {token}"}

    s = client.get("/api/v1/dashboard/summary", headers=headers)
    assert s.status_code == 200
    assert s.json()["mode"] == "PAPER"
    assert s.json()["initial_capital"] == "50000.00"

    assert client.get("/api/v1/dashboard/market-overview", headers=headers).status_code == 200
    assert client.get("/api/v1/dashboard/risk-status", headers=headers).status_code == 200
    assert client.get("/api/v1/dashboard/recent-orders", headers=headers).status_code == 200
    assert client.get("/api/v1/dashboard/positions", headers=headers).status_code == 200
    assert client.get("/api/v1/dashboard/performance", headers=headers).status_code == 200

    sm.revoke_session(token)
