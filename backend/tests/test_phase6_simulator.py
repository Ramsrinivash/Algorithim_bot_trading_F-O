from decimal import Decimal
from app.orders.simulator import PaperTradingSimulator


def test_paper_simulator_order_types_modify_cancel_and_capital_guard():
    sim = PaperTradingSimulator(initial_capital=Decimal("50000.00"))

    # Invalid lot size rejected
    bad_lot = sim.place_order("NIFTY24DEC2624000CE", "BUY", "MARKET", 50, 75, Decimal("99"), Decimal("100"))
    assert bad_lot.status == "REJECTED"

    # Market order fills at ask + slippage and deducts capital
    mkt = sim.place_order("NIFTY24DEC2624000CE", "BUY", "MARKET", 75, 75, Decimal("99"), Decimal("100"))
    assert mkt.status == "FILLED"
    assert mkt.avg_fill_price == Decimal("101.50")
    assert sim.capital.available_capital == Decimal("42500.00")

    # Limit order acknowledged, modified, then cancelled
    lim = sim.place_order("NIFTY24DEC2624000PE", "BUY", "LIMIT", 75, 75, Decimal("99"), Decimal("100"), limit_price=Decimal("95"))
    assert lim.status == "ACKNOWLEDGED"
    sim.modify_order(lim.order_id, new_limit_price=Decimal("96"))
    assert lim.limit_price == Decimal("96")
    sim.cancel_order(lim.order_id)
    assert lim.status == "CANCELLED"

    # Exceeding remaining ₹50,000 capital is rejected
    too_big = sim.place_order("NIFTY24DEC2624000CE", "BUY", "MARKET", 750, 75, Decimal("99"), Decimal("100"))
    assert too_big.status == "REJECTED"
    assert "Insufficient" in too_big.reason
