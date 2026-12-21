from fastapi.testclient import TestClient
from app.core.security import SessionManager
from app.main import app


def test_risk_api_overview_limits_kill_switch_and_stress():
    client = TestClient(app)
    assert client.get("/api/v1/risk/overview").status_code == 401

    sm = SessionManager()
    token = sm.create_session()
    headers = {"Authorization": f"Bearer {token}"}

    ov = client.get("/api/v1/risk/overview", headers=headers)
    assert ov.status_code == 200
    assert ov.json()["simulation_capital"] == "50000.00"

    upd = client.put(
        "/api/v1/risk/limits",
        headers=headers,
        json={"max_daily_loss": "1500.00", "max_order_value": "10000.00", "max_open_positions": 3},
    )
    assert upd.status_code == 200
    assert upd.json()["max_daily_loss"] == "1500.00"

    act = client.post("/api/v1/risk/kill-switch/activate", headers=headers)
    assert act.status_code == 200
    assert act.json()["emergency_stop_active"] is True

    rst = client.post("/api/v1/risk/kill-switch/reset", headers=headers)
    assert rst.status_code == 200
    assert rst.json()["emergency_stop_active"] is False

    st = client.post("/api/v1/risk/stress-test", headers=headers, json={"price_shock_pct": -5})
    assert st.status_code == 200
    assert st.json()["label"] == "SCENARIO_ESTIMATE_NOT_GUARANTEED"

    sm.revoke_session(token)
