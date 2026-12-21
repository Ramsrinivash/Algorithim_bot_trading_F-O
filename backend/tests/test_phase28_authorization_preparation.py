"""Phase 28 tests: External Authorization & Controlled LIVE Pilot Preparation."""
from pathlib import Path
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.main import app

ROOT = Path(__file__).resolve().parents[2]


def test_phase28_documents_and_live_safety_gates():
    for doc in [
        "PHASE_28_ANGEL_ONE_REQUIREMENTS.md",
        "PHASE_28_EXCHANGE_COMPLIANCE.md",
        "PHASE_28_CONTROLLED_PILOT_DESIGN.md",
        "PHASE_28_AUTHORIZATION_PREPARATION_REPORT.md",
    ]:
        assert (ROOT / doc).exists(), f"Missing {doc}"

    client = TestClient(app)
    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase28-token"}
    try:
        mgr = client.get("/api/v1/trading-mode/manager", headers=headers).json()
        assert mgr["current_mode"] == "PAPER"
        assert mgr["live_authorized"] is False
        assert mgr["live_order_placement_enabled"] is False

        # Missing approvals block LIVE
        r_live = client.post(
            "/api/v1/trading-mode/switch",
            headers=headers,
            json={"target_mode": "LIVE", "confirm": True},
        )
        assert r_live.status_code == 403

        rs = client.get("/api/v1/admin/readiness-summary", headers=headers).json()
        assert all(v == "PENDING" for v in rs["external_approvals"].values())
    finally:
        app.dependency_overrides.clear()
