from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.orders.engine import PaperExecutionEngine

IST = ZoneInfo("Asia/Kolkata")


def _make_db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_limit_entry_partial_fill_and_5s_cancel():
    db = _make_db()
    eng = PaperExecutionEngine(db=db, slippage_points=1.5, cancel_after_seconds=5.0)
    t0 = datetime(2026, 12, 17, 10, 0, 0, tzinfo=IST)

    order = eng.submit_limit_order("ord-1", "NIFTY24DEC2624000CE", "123", "BUY", 100.0, 75, now=t0)
    # Partial fill of 50 qty at ask=99.0 + 1.5 slippage = 100.5
    order = eng.process_order_tick(order, bid=98.5, ask=99.0, available_qty=50, now=t0 + timedelta(seconds=2))
    assert order.status == "PARTIAL"
    assert order.filled_quantity == 50
    assert order.avg_fill_price == 100.5

    # After 5 seconds, remaining order is cancelled
    order = eng.process_order_tick(order, bid=98.5, ask=99.0, available_qty=50, now=t0 + timedelta(seconds=5))
    assert order.status == "CANCELLED"


def test_no_duplicate_orders_and_restore_after_restart():
    db = _make_db()
    eng1 = PaperExecutionEngine(db=db, slippage_points=1.0)
    t0 = datetime(2026, 12, 17, 10, 5, 0, tzinfo=IST)

    o1 = eng1.submit_limit_order("dup-1", "NIFTY24DEC2624000CE", "123", "BUY", 100.0, 75, now=t0)
    o2 = eng1.submit_limit_order("dup-1", "NIFTY24DEC2624000CE", "123", "BUY", 100.0, 75, now=t0)
    assert o1.id == o2.id

    eng1.process_order_tick(o1, bid=99.0, ask=100.0, available_qty=75, now=t0 + timedelta(seconds=1))
    assert "NIFTY24DEC2624000CE" in eng1.open_positions

    # Simulate restart with a fresh engine instance reading from the same DB
    eng2 = PaperExecutionEngine(db=db, slippage_points=1.0)
    assert "NIFTY24DEC2624000CE" in eng2.open_positions


def test_gap_sl_230_square_off_and_kill_switch():
    db = _make_db()
    eng = PaperExecutionEngine(db=db, slippage_points=1.0)
    t0 = datetime(2026, 12, 17, 10, 10, 0, tzinfo=IST)

    o1 = eng.submit_limit_order("ord-sl", "NIFTY24DEC2624000CE", "123", "BUY", 100.0, 75, now=t0)
    eng.process_order_tick(o1, bid=99.0, ask=100.0, available_qty=75, now=t0 + timedelta(seconds=1), sl_points=10.0)

    # Gap down below SL (101 - 10 = 91): bid=80 -> exits at 80 - 1.0 = 79
    closed = eng.check_exits("NIFTY24DEC2624000CE", bid=80.0, now=t0 + timedelta(minutes=5))
    assert closed is not None
    assert closed.status == "CLOSED"
    assert closed.realized_pnl < 0

    # 2:30 PM square-off
    o2 = eng.submit_limit_order("ord-230", "NIFTY24DEC2624000PE", "124", "BUY", 100.0, 75, now=t0)
    eng.process_order_tick(o2, bid=99.0, ask=100.0, available_qty=75, now=t0 + timedelta(seconds=1))
    closed_230 = eng.check_exits("NIFTY24DEC2624000PE", bid=105.0, now=datetime(2026, 12, 17, 14, 30, tzinfo=IST))
    assert closed_230 is not None
    assert closed_230.status == "CLOSED"

    # Kill switch blocks new entries
    eng.trigger_kill_switch({}, now=t0)
    with pytest.raises(RuntimeError, match="Kill switch is active"):
        eng.submit_limit_order("ord-kill", "NIFTY24DEC2624000CE", "123", "BUY", 100.0, 75, now=t0)
