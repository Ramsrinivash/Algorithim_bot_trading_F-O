"""Phase 19 tests: Cloud Server & Static IP Deployment Preparation."""
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_production_compose_and_env_template_safety():
    compose = (ROOT / "docker-compose.production.yml").read_text(encoding="utf-8")
    assert "postgres:16-alpine" in compose
    assert "redis:7-alpine" in compose
    assert "5432:5432" not in compose
    assert "6379:6379" not in compose

    env_ex = (ROOT / ".env.production.example").read_text(encoding="utf-8")
    assert "TRADING_MODE=PAPER" in env_ex
    assert "LIVE_TRADING_ENABLED=false" in env_ex
    assert "STATIC_IP_VERIFIED=false" in env_ex
    assert "TZ=Asia/Kolkata" in env_ex


def test_deployment_documentation_present():
    for name in [
        "CLOUD_SERVER_SETUP.md",
        "BACKUP_RESTORE.md",
        "NGINX_SETUP.md",
        "PRODUCTION_DEPLOYMENT_GUIDE.md",
    ]:
        p = ROOT / "deployment" / name
        assert p.exists(), f"Missing {p}"
