"""Phase 14B tests: Portfolio Management & Position Analytics."""
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.main import app


def test_portfolio_endpoints_and_paper_shadow_isolation():
    client = TestClient(app)
    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase14b-token"}
    try:
        # PAPER summary
        r_paper = client.get("/api/v1/portfolio/summary?mode=PAPER", headers=headers)
        assert r_paper.status_code == 200
        d_paper = r_paper.json()
        assert d_paper["mode"] == "PAPER"
        assert d_paper["initial_capital"] == "50000.00"
        assert d_paper["live_trading_enabled"] is False
        assert d_paper["timezone"] == "Asia/Kolkata"

        # SHADOW summary
        r_shadow = client.get("/api/v1/portfolio/summary?mode=SHADOW", headers=headers)
        assert r_shadow.status_code == 200
        assert r_shadow.json()["mode"] == "SHADOW"
        assert r_shadow.json()["live_trading_enabled"] is False

        # All other portfolio endpoints
        for ep in [
            "/api/v1/portfolio/performance?mode=PAPER&range_days=30",
            "/api/v1/portfolio/positions?mode=PAPER",
            "/api/v1/portfolio/closed-positions?mode=PAPER",
            "/api/v1/portfolio/trades?mode=PAPER",
            "/api/v1/portfolio/exposure?mode=PAPER",
            "/api/v1/portfolio/strategy-breakdown?mode=PAPER",
            "/api/v1/portfolio/risk-overview?mode=PAPER",
            "/api/v1/portfolio/export?mode=PAPER",
        ]:
            res = client.get(ep, headers=headers)
            assert res.status_code == 200
    finally:
        app.dependency_overrides.clear()
