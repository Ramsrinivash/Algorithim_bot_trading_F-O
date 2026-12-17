from datetime import date
from decimal import Decimal
from app.strategy.forward_test import ForwardTestTracker


def test_forward_test_tracker_30_day_accounting():
    tracker = ForwardTestTracker(initial_capital=Decimal("50000.00"), target_days=30)
    tracker.record_day(date(2026, 12, 17), Decimal("1500.00"), Decimal("120.00"), trades=2, wins=1, losses=1)
    tracker.record_day(date(2026, 12, 18), Decimal("0.00"), Decimal("0.00"), trades=0, wins=0, losses=0, non_trading_day=True)

    summary = tracker.get_summary()
    assert summary["trading_days_completed"] == 1
    assert summary["total_paper_trades"] == 2
    assert summary["cumulative_net_pnl"] == "1380.00"
    assert summary["current_capital"] == "51380.00"
