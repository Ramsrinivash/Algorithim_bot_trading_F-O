from decimal import Decimal
from app.core.capital import PaperCapitalTracker


def test_decimal_capital_tracker():
    tracker = PaperCapitalTracker(Decimal("50000.00"))
    assert tracker.available_capital == Decimal("50000.00")

    assert tracker.reserve_margin(Decimal("10000.00")) is True
    assert tracker.available_capital == Decimal("40000.00")

    # Cannot reserve more than available
    assert tracker.reserve_margin(Decimal("45000.00")) is False

    tracker.release_margin_and_apply_pnl(Decimal("10000.00"), Decimal("1500.50"))
    assert tracker.available_capital == Decimal("51500.50")
