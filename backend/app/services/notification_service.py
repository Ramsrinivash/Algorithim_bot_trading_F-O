from datetime import datetime
from zoneinfo import ZoneInfo
from sqlalchemy.orm import Session
from app.db.schema import Notification

IST = ZoneInfo("Asia/Kolkata")


def create_notification(db: Session, title: str, message: str, level: str = "info") -> Notification:
    item = Notification(
        title=title,
        message=message,
        level=level,
        is_read=False,
        created_at=datetime.now(IST),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item
