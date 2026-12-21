"""Phase 27 tests: LIVE Activation Readiness Audit (No Live Trading)."""
from decimal import Decimal
from pathlib import Path
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.api.pipeline import UnifiedTradingPipeline
from app.main import app

ROOT = Path(__file__).resolve().parents[2]


def test_phase27_live_readiness_audit_safety_and_isolation():
    client = TestClient(app)

    # 1. Unauthorized access blocked
    assert client.get("/api/v1/trading-mode/manager").status_code == 401
    assert client.get("/api/v1/broker/angel-one/status").status_code == 401

    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase27-token"}
    try:
        # 2. PAPER default, LIVE disabled, SHADOW excluded
        mgr = client.get("/api/v1/trading-mode/manager", headers=headers).json()
        assert mgr["current_mode"] == "PAPER"
        assert mgr["live_authorized"] is False
        assert mgr["live_order_placement_enabled"] is False

        assert client.post(
            "/api/v1/trading-mode/switch",
            headers=headers,
            json={"target_mode": "SHADOW", "confirm": True},
        ).status_code == 400

        assert client.post(
            "/api/v1/trading-mode/switch",
            headers=headers,
            json={"target_mode": "LIVE", "confirm": True},
        ).status_code == 403

        # 3. External approvals remain PENDING
        rs = client.get("/api/v1/admin/readiness-summary", headers=headers).json()
        assert rs["live_trading_enabled"] is False
        assert all(v == "PENDING" for v in rs["external_approvals"].values())

        # 4. Credential redaction
        ov = client.get("/api/v1/admin/overview", headers=headers)
        for secret in ("totp_secret", "api_key", "password", "refresh_token", "access_token"):
            assert secret not in ov.text.lower()

        # 5. PAPER capital protection & duplicate prevention
        pipe = UnifiedTradingPipeline()
        assert pipe.paper_capital == Decimal("50000.00")
        r1 = pipe.process_tick("P27-T1", "NIFTY", Decimal("200.00"), mode="PAPER", quantity=50)
        assert r1["status"] == "filled_paper"
        assert pipe.paper_capital == Decimal("40000.00")
        r2 = pipe.process_tick("P27-T1", "NIFTY", Decimal("200.00"), mode="PAPER", quantity=50)
        assert r2["status"] == "duplicate_ignored"

        # 6. Deployment config defaults remain PAPER
        env_ex = (ROOT / ".env.production.example").read_text(encoding="utf-8")
        assert "TRADING_MODE=PAPER" in env_ex
        assert "LIVE_TRADING_ENABLED=false" in env_ex
        assert "STATIC_IP_VERIFIED=false" in env_ex
    finally:
        app.dependency_overrides.clear()
