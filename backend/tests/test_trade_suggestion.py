"""Tests for PAPER-only Trade Suggestion Card (checklist, 1/2/3 lots, BLOCKED, 30s expiry)."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.api.trade_suggestion import _SUG_STORE, DISCLAIMER
from app.main import app

IST = ZoneInfo("Asia/Kolkata")


def test_trade_suggestion_scoring_blocking_expiry_and_disclaimer(monkeypatch):
    import app.api.trade_suggestion as ts_mod
    monkeypatch.setattr(ts_mod, "AUTO_APPROVE_PAPER_SIGNALS", False)
    client = TestClient(app)
    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-suggestion-token"}
    try:
        payload = {
            "symbol": "NIFTY",
            "option_type": "CE",
            "strike": "25700",
            "expiry": "2026-12-24",
            "entry_price": "150.00",
            "stop_loss": "142.00",
            "target": "170.00",
            "lot_size": 75,
            "remaining_daily_loss_budget": "1000.00",
            "slippage_points": "0.50",
            "rules": [
                {"name": "breakout", "passed": True, "detail": "Above ORB high"},
                {"name": "vwap", "passed": True, "detail": "Above VWAP"},
                {"name": "oi_buildup", "passed": True, "detail": "Long buildup"},
                {"name": "liquidity", "passed": True, "detail": "High volume"},
                {"name": "spread", "passed": False, "detail": "Slightly wide"},
            ],
        }
        res = client.post("/api/v1/trade-suggestions/evaluate", headers=headers, json=payload)
        assert res.status_code == 200
        s = res.json()["suggestion"]
        assert s["checklist_score"] == "4 / 5"
        assert s["disclaimer"] == DISCLAIMER
        assert "probability" not in str(s).lower()
        assert "win_rate" not in str(s).lower()
        assert s["live_order_placement_enabled"] is False
        assert len(s["lot_table"]) == 3

        # 3 lots definitely exceeds ₹1,000 remaining daily loss budget -> BLOCKED
        lot3 = s["lot_table"][2]
        assert lot3["lots"] == 3
        assert lot3["status"] == "BLOCKED"
        assert lot3["block_reason"] is not None

        r_block = client.post(
            f"/api/v1/trade-suggestions/{s['id']}/approve",
            headers=headers,
            json={"lots": 3},
        )
        assert r_block.status_code == 403

        # Simulate 30s expiry -> SKIPPED
        _SUG_STORE.items[s["id"]]["expires_at"] = (datetime.now(IST) - timedelta(seconds=1)).isoformat()
        active = client.get("/api/v1/trade-suggestions/active", headers=headers).json()["suggestion"]
        assert active["status"] == "SKIPPED"
    finally:
        app.dependency_overrides.clear()
