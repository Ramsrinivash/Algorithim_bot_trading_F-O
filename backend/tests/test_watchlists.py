from fastapi.testclient import TestClient
from app.core.security import SessionManager
from app.main import app


def test_watchlist_crud_and_duplicate_prevention():
    sm = SessionManager()
    token = sm.create_session()
    headers = {"Authorization": f"Bearer {token}"}
    client = TestClient(app)

    r = client.get("/api/v1/watchlists", headers=headers)
    assert r.status_code == 200
    wl_id = r.json()["items"][0]["id"]

    # Add instrument
    add = client.post(
        f"/api/v1/watchlists/{wl_id}/instruments",
        headers=headers,
        json={"symbol": "NIFTY24DEC2624000CE", "token": "TEST-999", "exchange": "NFO", "lot_size": 75},
    )
    assert add.status_code == 200

    # Duplicate prevented
    dup = client.post(
        f"/api/v1/watchlists/{wl_id}/instruments",
        headers=headers,
        json={"symbol": "NIFTY24DEC2624000CE", "token": "TEST-999", "exchange": "NFO", "lot_size": 75},
    )
    assert dup.status_code == 400

    # Remove instrument
    rem = client.delete(f"/api/v1/watchlists/{wl_id}/instruments/TEST-999", headers=headers)
    assert rem.status_code == 200

    sm.revoke_session(token)
