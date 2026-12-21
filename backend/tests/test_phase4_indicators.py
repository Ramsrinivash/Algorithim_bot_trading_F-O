from fastapi.testclient import TestClient
from app.core.security import SessionManager
from app.main import app
from app.strategy.indicators import (
    compute_atr,
    compute_bollinger,
    compute_ema,
    compute_macd,
    compute_rsi,
    compute_sma,
    evaluate_condition,
    evaluate_group,
)


def test_technical_indicators_and_conditions():
    prices = [float(100 + i) for i in range(30)]
    assert compute_sma(prices, 5) == 127.0
    assert compute_ema(prices, 9) is not None
    assert compute_rsi(prices, 14) == 100.0
    assert compute_macd(prices) is not None
    bb = compute_bollinger(prices, 20, 2.0)
    assert bb is not None and bb[0] > bb[1] > bb[2]
    assert compute_atr(prices, [p - 1 for p in prices], prices, 14) is not None

    assert evaluate_condition(22.0, "CROSSES_ABOVE", 21.0, prev_lhs=20.0, prev_rhs=21.0) is True
    assert evaluate_condition(20.0, "CROSSES_BELOW", 21.0, prev_lhs=22.0, prev_rhs=21.0) is True
    assert evaluate_group([True, True], "AND") is True
    assert evaluate_group([True, False], "AND") is False
    assert evaluate_group([True, False], "OR") is True


def test_strategy_edit_validate_delete_endpoints():
    sm = SessionManager()
    token = sm.create_session()
    headers = {"Authorization": f"Bearer {token}"}
    client = TestClient(app)

    created = client.post(
        "/api/v1/strategies",
        headers=headers,
        json={
            "name": "EMA Cross",
            "category": "TECHNICAL",
            "template": "EMA Crossover",
            "stop_loss_points": 10,
            "target_points": 20,
            "quantity": 75,
        },
    )
    assert created.status_code == 200
    sid = created.json()["id"]

    assert client.post(f"/api/v1/strategies/{sid}/validate", headers=headers).status_code == 200
    assert client.get(f"/api/v1/strategies/{sid}/signals", headers=headers).status_code == 200
    assert client.delete(f"/api/v1/strategies/{sid}", headers=headers).status_code == 200

    sm.revoke_session(token)
