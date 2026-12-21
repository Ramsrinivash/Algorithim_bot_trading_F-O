"""Phase 14E tests: Performance Reports & Advanced Trading Analytics."""
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.main import app


def test_performance_reports_endpoints_and_isolation():
    client = TestClient(app)
    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase14e-token"}
    try:
        s = client.get("/api/v1/reports/summary?mode=PAPER&range_days=30", headers=headers)
        assert s.status_code == 200
        assert s.json()["mode"] == "PAPER"
        assert s.json()["live_trading_enabled"] is False
        assert s.json()["timezone"] == "Asia/Kolkata"

        for ep in [
            "/api/v1/reports/pnl?mode=PAPER",
            "/api/v1/reports/equity-curve?mode=PAPER",
            "/api/v1/reports/drawdown?mode=PAPER",
            "/api/v1/reports/strategies?mode=PAPER",
            "/api/v1/reports/instruments?mode=PAPER",
            "/api/v1/reports/risk?mode=PAPER",
            "/api/v1/reports/execution-quality?mode=SHADOW",
            "/api/v1/reports/cost-analysis?mode=PAPER",
            "/api/v1/reports/backtest-forward-shadow",
            "/api/v1/reports/journal?mode=PAPER",
            "/api/v1/reports/export?mode=PAPER",
        ]:
            res = client.get(ep, headers=headers)
            assert res.status_code == 200
    finally:
        app.dependency_overrides.clear()
