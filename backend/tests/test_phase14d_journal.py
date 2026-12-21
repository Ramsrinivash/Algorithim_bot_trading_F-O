"""Phase 14D tests: Trading Journal & Performance Review System."""
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.main import app


def test_journal_endpoints_reviews_tags_and_export():
    client = TestClient(app)
    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase14d-token"}
    try:
        s = client.get("/api/v1/journal/summary?mode=PAPER", headers=headers)
        assert s.status_code == 200
        assert s.json()["live_trading_enabled"] is False
        assert s.json()["timezone"] == "Asia/Kolkata"

        # Tags CRUD
        t_create = client.post("/api/v1/journal/tags", headers=headers, json={"name": "Custom Setup"})
        assert t_create.status_code == 200
        tid = t_create.json()["id"]
        assert client.delete(f"/api/v1/journal/tags/{tid}", headers=headers).status_code == 200

        # Trade review
        rev = client.put(
            "/api/v1/journal/trades/TRD-1/review",
            headers=headers,
            json={"entry_notes": "Clean ORB breakout", "tags": ["Breakout"]},
        )
        assert rev.status_code == 200
        assert rev.json()["status"] == "saved"

        # Daily & Weekly reviews
        d_res = client.post(
            "/api/v1/journal/daily-reviews",
            headers=headers,
            json={"review_date": "2026-12-18", "notes": "Followed rules"},
        )
        assert d_res.status_code == 200
        w_res = client.post(
            "/api/v1/journal/weekly-reviews",
            headers=headers,
            json={"week_label": "W51", "notes": "Good discipline"},
        )
        assert w_res.status_code == 200

        # Export & analysis endpoints
        for ep in [
            "/api/v1/journal/trades?mode=PAPER",
            "/api/v1/journal/strategies?mode=PAPER",
            "/api/v1/journal/instruments?mode=PAPER",
            "/api/v1/journal/export?mode=PAPER",
        ]:
            assert client.get(ep, headers=headers).status_code == 200
    finally:
        app.dependency_overrides.clear()
