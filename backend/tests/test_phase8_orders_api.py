from datetime import datetime
from zoneinfo import ZoneInfo
from fastapi.testclient import TestClient
from app.api.dashboard import orchestrator
from app.core.security import SessionManager
from app.main import app

IST = ZoneInfo("Asia/Kolkata")


def test_paper_order_lifecycle_idempotency_modify_cancel(monkeypatch):
    client = TestClient(app)
    assert client.post("/api/v1/orders", json={}).status_code == 401

    sm = SessionManager()
    token = sm.create_session()
    headers = {"Authorization": f"Bearer {token}"}

    # Ensure risk engine allows order during market hours
    monkeypatch.setattr(orchestrator.risk_engine, "validate_order", lambda cid, val, **kw: (True, "OK"))

    payload = {
        "client_order_id": "idem-ord-1",
        "symbol": "NIFTY24DEC2624000CE",
        "side": "BUY",
        "order_type": "LIMIT",
        "quantity": 75,
        "lot_size": 75,
        "bid": "99.00",
        "ask": "100.00",
        "limit_price": "95.00",
    }
    r1 = client.post("/api/v1/orders", headers=headers, json=payload)
    assert r1.status_code == 200
    oid = r1.json()["order_id"]
    assert r1.json()["status"] == "ACKNOWLEDGED"

    # Idempotent retry returns same order_id
    r2 = client.post("/api/v1/orders", headers=headers, json=payload)
    assert r2.status_code == 200
    assert r2.json()["order_id"] == oid

    # Modify limit price
    mod = client.put(f"/api/v1/orders/{oid}/modify", headers=headers, json={"limit_price": "96.00"})
    assert mod.status_code == 200
    assert mod.json()["limit_price"] == "96.00"

    # Cancel order
    can = client.post(f"/api/v1/orders/{oid}/cancel", headers=headers)
    assert can.status_code == 200
    assert can.json()["status"] == "CANCELLED"

    # Summary & trades
    assert client.get("/api/v1/orders/summary", headers=headers).status_code == 200
    assert client.get("/api/v1/trades", headers=headers).status_code == 200

    sm.revoke_session(token)
