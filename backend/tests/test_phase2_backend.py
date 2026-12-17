from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.db.schema import TradingAccount, User
from app.main import app
from app.services.audit_service import record_audit
from app.services.notification_service import create_notification
from app.services.pnl_service import calculate_realized_pnl, calculate_unrealized_pnl

IST = ZoneInfo("Asia/Kolkata")


def test_schema_tables_and_paper_account_init():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    tables = set(inspect(engine).get_table_names())
    expected = {
        "users", "trading_accounts", "instruments", "exchange_contracts",
        "strategies", "strategy_parameters", "strategy_signals", "orders",
        "order_fills", "trades", "positions", "risk_settings", "daily_pnl",
        "notifications", "audit_logs", "historical_market_candles",
        "broker_connection_metadata",
    }
    assert expected.issubset(tables)

    db = sessionmaker(bind=engine)()
    u = User(username="trader", password_hash="hash", created_at=datetime.now(IST))
    db.add(u)
    db.commit()
    db.refresh(u)

    acc = TradingAccount(user_id=u.id)
    db.add(acc)
    db.commit()
    db.refresh(acc)
    assert acc.initial_capital == Decimal("50000.00")
    assert acc.available_capital == Decimal("50000.00")
    assert acc.realized_pnl == Decimal("0.00")
    assert acc.unrealized_pnl == Decimal("0.00")
    assert acc.trading_mode == "PAPER"

    notif = create_notification(db, "Test", "Paper account initialized")
    assert notif.id is not None
    audit = record_audit(db, "system", "INIT", "Initialized paper account")
    assert audit.id is not None


def test_decimal_pnl_service():
    realized = calculate_realized_pnl(Decimal("100.00"), Decimal("120.00"), 75, Decimal("60.00"))
    assert realized == Decimal("1440.00")
    unrealized = calculate_unrealized_pnl(Decimal("100.00"), Decimal("105.50"), 75)
    assert unrealized == Decimal("412.50")


def test_v1_endpoints_require_auth():
    client = TestClient(app)
    assert client.get("/api/v1/account").status_code == 401
    assert client.get("/api/v1/orders?limit=10&offset=0").status_code == 401
