from datetime import datetime
from zoneinfo import ZoneInfo
from sqlalchemy.orm import Session
from app.db.schema import AuditLog

IST = ZoneInfo("Asia/Kolkata")


def record_audit(db: Session, actor: str, action: str, detail: str) -> AuditLog:
    entry = AuditLog(
        actor=actor,
        action=action,
        detail=detail,
        created_at=datetime.now(IST),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
