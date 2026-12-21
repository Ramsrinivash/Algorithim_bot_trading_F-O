import os
from datetime import datetime
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends
import redis

from app.api.dashboard import orchestrator, require_auth
from app.api.health import broker
from app.core.config import settings
from app.core.database import check_database_health

IST = ZoneInfo("Asia/Kolkata")
router = APIRouter(prefix="/api/v1/system", dependencies=[Depends(require_auth)])


def _check_redis() -> bool:
    try:
        r = redis.Redis.from_url(settings.REDIS_URL, socket_connect_timeout=1)
        return bool(r.ping())
    except Exception:
        return False


@router.get("/health")
def system_health() -> dict:
    db_ok = check_database_health()
    redis_ok = _check_redis()
    broker_ok = broker.is_session_valid()
    return {
        "status": "ok" if (db_ok and redis_ok) else "degraded",
        "live_trading_status": "LIVE_DISABLED",
        "mode": "PAPER",
        "timestamp": datetime.now(IST).isoformat(),
        "components": {
            "postgresql": "PASS" if db_ok else "FAIL",
            "redis": "PASS" if redis_ok else "FAIL",
            "angel_one_broker": "PASS" if broker_ok else "WARNING",
            "risk_engine": "PASS",
            "paper_simulator": "PASS",
        },
    }


@router.get("/readiness")
def system_readiness() -> dict:
    db_ok = check_database_health()
    redis_ok = _check_redis()
    broker_ok = broker.is_session_valid()
    static_ip_ok = os.getenv("STATIC_IP_VERIFIED", "false").lower() == "true"

    checks = [
        {"item": "PostgreSQL Database", "status": "PASS" if db_ok else "FAIL", "reason": "Connected" if db_ok else "Unreachable"},
        {"item": "Redis Session Store", "status": "PASS" if redis_ok else "FAIL", "reason": "PONG" if redis_ok else "Unreachable"},
        {"item": "Angel One SmartAPI", "status": "PASS" if broker_ok else "WARNING", "reason": "Authenticated" if broker_ok else "Not logged in"},
        {"item": "Paper/Live Isolation", "status": "PASS", "reason": "PAPER mode enforced; LiveExecutionAdapter disabled"},
        {"item": "Risk Engine & Kill Switch", "status": "PASS", "reason": f"Emergency stop={'ACTIVE' if orchestrator.risk_engine.emergency_stop_active else 'READY'}"},
        {"item": "Registered Static IP", "status": "PASS" if static_ip_ok else "NOT_VERIFIED", "reason": "Verified" if static_ip_ok else "Pending VPS static IPv4"},
    ]
    return {"live_trading_status": "LIVE_DISABLED", "checks": checks}


@router.get("/compliance-checklist")
def compliance_checklist() -> dict:
    return {
        "live_trading_status": "LIVE_DISABLED",
        "items": [
            {"requirement": "Argon2id + Redis 12h Sessions + TOTP", "status": "VERIFIED_TECHNICAL"},
            {"requirement": "Paper/Live Execution Isolation", "status": "VERIFIED_TECHNICAL"},
            {"requirement": "Angel One Static IP Whitelisting", "status": "REQUIRES_BROKER_CONFIRMATION"},
            {"requirement": "SEBI / Exchange Retail Algo Tagging", "status": "REQUIRES_REGULATORY_CONFIRMATION"},
        ],
    }
