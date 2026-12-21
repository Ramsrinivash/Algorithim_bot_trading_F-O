from fastapi.testclient import TestClient
from app.core.security import SessionManager
from app.main import app


def test_backtest_and_optimizer_apis():
    client = TestClient(app)
    assert client.post("/api/v1/backtest/run", json={}).status_code == 401

    sm = SessionManager()
    token = sm.create_session()
    headers = {"Authorization": f"Bearer {token}"}

    # Invalid date range rejected
    bad = client.post(
        "/api/v1/backtest/run",
        headers=headers,
        json={"start_date": "2026-12-20", "end_date": "2026-12-01"},
    )
    assert bad.status_code == 400

    # Valid run
    ok = client.post("/api/v1/backtest/run", headers=headers, json={"underlying": "NIFTY"})
    assert ok.status_code == 200
    bid = ok.json()["id"]

    # Export CSV
    csv_res = client.get(f"/api/v1/backtest/{bid}/export", headers=headers)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]

    # Optimizer run (never auto-deploys)
    opt = client.post("/api/v1/optimizer/run", headers=headers, json={"underlying": "NIFTY"})
    assert opt.status_code == 200
    assert opt.json()["auto_deployed"] is False

    sm.revoke_session(token)
