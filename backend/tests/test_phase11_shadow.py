"""Phase 11 tests: Shadow Trading, Execution Quality & Operational Reliability."""
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.main import app


def _auth_headers() -> dict:
    app.dependency_overrides[require_auth] = lambda: "test-user"
    return {"Authorization": "Bearer test-phase11-shadow-token"}


def test_shadow_session_lifecycle_and_isolation():
    client = TestClient(app)
    headers = _auth_headers()
    try:
        res = client.post(
            "/api/v1/shadow/sessions",
            headers=headers,
            json={"name": "NIFTY Shadow Test", "underlying": "NIFTY"},
        )
        assert res.status_code == 200
        session = res.json()["session"]
        sid = session["session_id"]
        assert session["mode"] == "SHADOW"
        assert session["status"] == "CREATED"
        assert session["live_broker_calls"] == 0

        assert client.post(f"/api/v1/shadow/sessions/{sid}/start", headers=headers).json()["session"]["status"] == "RUNNING"
        assert client.post(f"/api/v1/shadow/sessions/{sid}/pause", headers=headers).json()["session"]["status"] == "PAUSED"
        assert client.post(f"/api/v1/shadow/sessions/{sid}/resume", headers=headers).json()["session"]["status"] == "RUNNING"

        # Simulate signal and duplicate signal protection
        sig = {"signal_id": "SIG-1", "symbol": "NIFTY", "side": "BUY", "quantity": 50, "ltp": "250.00"}
        r1 = client.post(f"/api/v1/shadow/sessions/{sid}/simulate-signal", headers=headers, json=sig)
        assert r1.status_code == 200
        assert r1.json()["status"] == "filled_shadow"

        r2 = client.post(f"/api/v1/shadow/sessions/{sid}/simulate-signal", headers=headers, json=sig)
        assert r2.status_code == 200
        assert r2.json()["status"] == "duplicate_ignored"

        rep = client.get(f"/api/v1/shadow/sessions/{sid}/report", headers=headers)
        assert rep.status_code == 200
        assert rep.json()["isolation_verified"] is True
        assert rep.json()["execution_count"] == 1

        # Stale data must block new shadow entries
        stale_sig = {"signal_id": "SIG-STALE", "symbol": "NIFTY", "side": "BUY", "quantity": 50, "ltp": "250.00", "is_stale": True}
        r_stale = client.post(f"/api/v1/shadow/sessions/{sid}/simulate-signal", headers=headers, json=stale_sig)
        assert r_stale.status_code == 200
        assert r_stale.json()["status"] == "rejected"

        assert client.get(f"/api/v1/shadow/sessions/{sid}", headers=headers).status_code == 200
        assert len(client.get(f"/api/v1/shadow/sessions/{sid}/events", headers=headers).json()["events"]) >= 1
        assert len(client.get(f"/api/v1/shadow/sessions/{sid}/trades", headers=headers).json()["trades"]) == 1
        assert client.get(f"/api/v1/shadow/sessions/{sid}/export", headers=headers).json()["format"] == "csv"

        assert client.post(f"/api/v1/shadow/sessions/{sid}/stop", headers=headers).json()["session"]["status"] == "STOPPED"
    finally:
        app.dependency_overrides.clear()


def test_execution_quality_and_operational_integrity():
    client = TestClient(app)
    headers = _auth_headers()
    try:
        q = client.get("/api/v1/execution-quality/summary", headers=headers)
        assert q.status_code == 200
        assert q.json()["live_orders_sent"] == 0

        m = client.get("/api/v1/operations/metrics", headers=headers)
        assert m.status_code == 200
        assert m.json()["live_trading_enabled"] is False
        assert m.json()["timezone"] == "Asia/Kolkata"

        i = client.get("/api/v1/operations/integrity", headers=headers)
        assert i.status_code == 200
        assert i.json()["paper_live_isolation"] == "VERIFIED"
        assert i.json()["live_execution_disabled"] is True

        assert client.get("/api/v1/execution-quality/strategies", headers=headers).status_code == 200
        assert client.get("/api/v1/execution-quality/comparison", headers=headers).status_code == 200
        assert client.get("/api/v1/operations/health", headers=headers).json()["live_trading_enabled"] is False
        assert client.get("/api/v1/operations/data-quality", headers=headers).status_code == 200
    finally:
        app.dependency_overrides.clear()
