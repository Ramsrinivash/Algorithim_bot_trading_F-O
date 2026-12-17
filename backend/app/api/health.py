from datetime import datetime
from zoneinfo import ZoneInfo
from fastapi import APIRouter
from app.broker.angel_one import AngelOneBroker
from app.core.config import settings
from app.core.database import check_database_health

IST = ZoneInfo("Asia/Kolkata")
router = APIRouter()
broker = AngelOneBroker(settings=settings)


@router.get("/health")
def health_check() -> dict:
    db_ok = check_database_health()
    return {
        "status": "ok" if db_ok else "degraded",
        "mode": settings.MODE,
        "timezone": settings.TIMEZONE,
        "timestamp": datetime.now(IST).isoformat(),
        "database": {"connected": db_ok},
        "broker": {
            "authenticated": broker.is_session_valid(),
            "session_expires_at": (
                broker.session_expires_at.isoformat() if broker.session_expires_at else None
            ),
        },
    }
