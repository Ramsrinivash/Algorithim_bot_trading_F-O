from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
from app.risk.engine import ComprehensiveRiskEngine

IST = ZoneInfo("Asia/Kolkata")


def test_comprehensive_risk_engine_and_emergency_stop():
    eng = ComprehensiveRiskEngine()
    t_ok = datetime(2026, 12, 17, 10, 0, tzinfo=IST)

    ok, _ = eng.validate_order("o-1", Decimal("7500.00"), now=t_ok)
    assert ok is True

    # Duplicate order blocked
    dup, _ = eng.validate_order("o-1", Decimal("7500.00"), now=t_ok)
    assert dup is False

    # Exceeds ₹10,000 max order value
    big, _ = eng.validate_order("o-2", Decimal("12000.00"), now=t_ok)
    assert big is False

    # Emergency stop blocks new entries, but allows exits
    eng.trigger_emergency_stop()
    new_entry, _ = eng.validate_order("o-3", Decimal("5000.00"), is_exit=False, now=t_ok)
    assert new_entry is False
    exit_ok, _ = eng.validate_order("o-exit", Decimal("5000.00"), is_exit=True, now=t_ok)
    assert exit_ok is True
