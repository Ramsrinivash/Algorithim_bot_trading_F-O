"""Phase 14C tests: Algo Execution Control Center & Strategy Orchestration."""
from fastapi.testclient import TestClient

from app.api.dashboard import require_auth
from app.main import app


def test_algo_execution_lifecycle_and_safety():
    client = TestClient(app)
    app.dependency_overrides[require_auth] = lambda: "test-user"
    headers = {"Authorization": "Bearer test-phase14c-token"}
    try:
        s = client.get("/api/v1/algo-execution/summary?mode=PAPER", headers=headers)
        assert s.status_code == 200
        assert s.json()["live_trading_enabled"] is False

        # Start orb_vwap
        r_start = client.post("/api/v1/algo-execution/strategies/orb_vwap/start", headers=headers)
        assert r_start.status_code == 200
        assert r_start.json()["strategy"]["status"] == "RUNNING"

        # Duplicate start blocked (409)
        r_dup = client.post("/api/v1/algo-execution/strategies/orb_vwap/start", headers=headers)
        assert r_dup.status_code == 409

        # Pause -> Resume -> Stop
        assert client.post("/api/v1/algo-execution/strategies/orb_vwap/pause", headers=headers).json()["strategy"]["status"] == "PAUSED"
        assert client.post("/api/v1/algo-execution/strategies/orb_vwap/resume", headers=headers).json()["strategy"]["status"] == "RUNNING"
        assert client.post("/api/v1/algo-execution/strategies/orb_vwap/stop", headers=headers).json()["strategy"]["status"] == "STOPPED"

        # Disabled strategy cannot start
        assert client.post("/api/v1/algo-execution/strategies/nifty_momentum/start", headers=headers).status_code == 400

        # Monitoring endpoints
        for ep in [
            "/api/v1/algo-execution/strategies",
            "/api/v1/algo-execution/instances",
            "/api/v1/algo-execution/signals",
            "/api/v1/algo-execution/executions?mode=PAPER",
            "/api/v1/algo-execution/health",
            "/api/v1/algo-execution/events",
        ]:
            assert client.get(ep, headers=headers).status_code == 200
    finally:
        app.dependency_overrides.clear()
