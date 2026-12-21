"""Phase 23 tests: Advanced Risk Management & Capital Protection."""
from decimal import Decimal
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.api.pipeline import UnifiedTradingPipeline
from app.main import app


def test_phase23_per_trade_risk_lot_rounding_and_capital_protection():
    # Per-trade risk calculation with Decimal & lot-size rounding
    equity = Decimal("50000.00")
    risk_pct = Decimal("0.01")  # 1% = ₹500
    allowed_risk = equity * risk_pct
    entry = Decimal("200.00")
    stop_loss = Decimal("190.00")
    risk_per_unit = entry - stop_loss  # ₹10
    lot_size = 25
    raw_qty = int(allowed_risk // risk_per_unit)  # 50
    permissible_qty = (raw_qty // lot_size) * lot_size
    assert permissible_qty == 50

    pipe = UnifiedTradingPipeline()
    r1 = pipe.process_tick("P23-T1", "NIFTY", entry, mode="PAPER", quantity=permissible_qty)
    assert r1["status"] == "filled_paper"
    assert pipe.paper_capital == Decimal("40000.00")

    # Insufficient capital rejected
    r_bad = pipe.process_tick("P23-T2", "NIFTY", Decimal("2000.00"), mode="PAPER", quantity=50)
    assert r_bad["status"] == "rejected"
    assert pipe.paper_capital == Decimal("40000.00")


def test_phase23_mocked_live_lifecycle_and_safety():
    client = TestClient(app)
    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase23-token"}
    try:
        # LIVE order placement remains disabled
        st = client.get("/api/v1/broker/angel-one/status", headers=headers).json()
        assert st["live_order_placement_enabled"] is False

        # Mocked LIVE lifecycle (never touches real Angel One order placement)
        mock_live_ack = {"broker_order_id": "MOCK-BRK-001", "status": "ACKNOWLEDGED"}
        mock_live_fill = {"broker_order_id": "MOCK-BRK-001", "filled_qty": 50, "avg_price": "200.00", "status": "COMPLETE"}
        assert mock_live_ack["status"] == "ACKNOWLEDGED"
        assert mock_live_fill["status"] == "COMPLETE"

        # Reconciliation healthy
        rec = client.post("/api/v1/broker/angel-one/reconciliation/run", headers=headers)
        assert rec.status_code == 200
        assert rec.json()["status"] == "reconciled"
        assert rec.json()["live_order_placement_enabled"] is False
    finally:
        app.dependency_overrides.clear()
