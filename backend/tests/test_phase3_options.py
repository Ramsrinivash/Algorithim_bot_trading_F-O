from fastapi.testclient import TestClient
from app.api.market import _master
from app.api.options import compute_max_pain
from app.core.security import SessionManager
from app.main import app


def test_max_pain_calculation():
    rows = [
        {"strike": 25500.0, "ce_oi": 1000, "pe_oi": 5000},
        {"strike": 25600.0, "ce_oi": 4000, "pe_oi": 4000},
        {"strike": 25700.0, "ce_oi": 6000, "pe_oi": 1000},
    ]
    assert compute_max_pain(rows) == 25600.0
    assert compute_max_pain([{"strike": 25600.0, "ce_oi": 0, "pe_oi": 0}]) is None


def test_options_endpoints_and_itm_otm_classification():
    client = TestClient(app)
    assert client.get("/api/v1/options/expiries").status_code == 401

    _master.load_from_list(
        [
            {"symbol": "NIFTY24DEC2625500CE", "name": "NIFTY", "exch_seg": "NFO", "instrumenttype": "OPTIDX", "expiry": "24DEC2026", "strike": "2550000", "token": "11", "lotsize": "75"},
            {"symbol": "NIFTY24DEC2625500PE", "name": "NIFTY", "exch_seg": "NFO", "instrumenttype": "OPTIDX", "expiry": "24DEC2026", "strike": "2550000", "token": "12", "lotsize": "75"},
            {"symbol": "NIFTY24DEC2625700CE", "name": "NIFTY", "exch_seg": "NFO", "instrumenttype": "OPTIDX", "expiry": "24DEC2026", "strike": "2570000", "token": "13", "lotsize": "75"},
            {"symbol": "NIFTY24DEC2625700PE", "name": "NIFTY", "exch_seg": "NFO", "instrumenttype": "OPTIDX", "expiry": "24DEC2026", "strike": "2570000", "token": "14", "lotsize": "75"},
        ]
    )

    sm = SessionManager()
    token = sm.create_session()
    headers = {"Authorization": f"Bearer {token}"}

    exp_res = client.get("/api/v1/options/expiries?underlying=NIFTY", headers=headers)
    assert exp_res.status_code == 200
    assert "2026-12-24" in exp_res.json()["expiries"]

    chain_res = client.get("/api/v1/options/chain?underlying=NIFTY&strikes_each_side=5", headers=headers)
    assert chain_res.status_code == 200
    body = chain_res.json()
    assert len(body["rows"]) == 2
    assert body["pcr"] is None  # Zero OI -> None

    sm.revoke_session(token)
