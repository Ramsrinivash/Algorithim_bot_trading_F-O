"""Phase 25 tests: Production Cloud Deployment & Dedicated Static IP."""
from pathlib import Path
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.main import app

ROOT = Path(__file__).resolve().parents[2]


def test_phase25_production_docker_and_env_safety():
    compose = (ROOT / "docker-compose.production.yml").read_text(encoding="utf-8")
    for svc in ("postgres:", "redis:", "backend:", "frontend:"):
        assert svc in compose
    assert "5432:5432" not in compose
    assert "6379:6379" not in compose

    env_ex = (ROOT / ".env.production.example").read_text(encoding="utf-8")
    assert "TRADING_MODE=PAPER" in env_ex
    assert "LIVE_TRADING_ENABLED=false" in env_ex
    assert "STATIC_IP_VERIFIED=false" in env_ex
    assert "TZ=Asia/Kolkata" in env_ex


def test_phase25_paper_default_and_live_disabled():
    client = TestClient(app)
    assert client.get("/api/v1/trading-mode/manager").status_code == 401

    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase25-token"}
    try:
        mgr = client.get("/api/v1/trading-mode/manager", headers=headers).json()
        assert mgr["current_mode"] == "PAPER"
        assert mgr["live_authorized"] is False
        assert mgr["live_order_placement_enabled"] is False

        env = client.get("/api/v1/trading-mode/environment-summary", headers=headers).json()
        assert env["environment"] == "PAPER"
        assert env["initial_capital"] == "50000.00"
    finally:
        app.dependency_overrides.clear()
