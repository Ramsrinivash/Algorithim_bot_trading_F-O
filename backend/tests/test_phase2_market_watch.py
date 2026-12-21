from fastapi.testclient import TestClient
from app.api.market import _master
from app.core.security import SessionManager
from app.main import app


def test_market_watch_search_quotes_and_auth():
    client = TestClient(app)
    assert client.get("/api/v1/market/search?q=NIFTY").status_code == 401

    _master.load_from_list(
        [
            {"symbol": "NIFTY24DEC2624000CE", "name": "NIFTY", "exch_seg": "NFO", "instrumenttype": "OPTIDX", "expiry": "24DEC2026", "strike": "2400000", "token": "1", "lotsize": "75"},
            {"symbol": "NIFTY24DECFUT", "name": "NIFTY", "exch_seg": "NFO", "instrumenttype": "FUTIDX", "expiry": "24DEC2026", "strike": "0", "token": "2", "lotsize": "75"},
        ]
    )

    sm = SessionManager()
    token = sm.create_session()
    headers = {"Authorization": f"Bearer {token}"}

    r_opt = client.get("/api/v1/market/search?q=NIFTY&exchange=NFO&category=OPTIONS", headers=headers)
    assert r_opt.status_code == 200
    assert len(r_opt.json()["results"]) == 1
    assert r_opt.json()["results"][0]["instrumenttype"] == "OPTIDX"

    r_fut = client.get("/api/v1/market/search?q=NIFTY&exchange=NFO&category=FUTURES", headers=headers)
    assert r_fut.status_code == 200
    assert len(r_fut.json()["results"]) == 1
    assert r_fut.json()["results"][0]["instrumenttype"] == "FUTIDX"

    r_q = client.get("/api/v1/market/quotes?exchange=NSE&symbol=Nifty%2050&token=99926000", headers=headers)
    assert r_q.status_code == 200

    sm.revoke_session(token)
