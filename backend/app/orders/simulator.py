from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal
from zoneinfo import ZoneInfo

from app.core.capital import PaperCapitalTracker
from app.orders.charges import ChargesConfig, calculate_charges
from app.services.market_data_service import validate_lot_size

IST = ZoneInfo("Asia/Kolkata")
OrderType = Literal["MARKET", "LIMIT", "SL", "SL-M"]


@dataclass
class SimOrder:
    order_id: str
    symbol: str
    side: Literal["BUY", "SELL"]
    order_type: OrderType
    quantity: int
    lot_size: int
    limit_price: Decimal | None
    trigger_price: Decimal | None
    status: Literal["ACKNOWLEDGED", "PARTIAL", "FILLED", "CANCELLED", "REJECTED"]
    filled_qty: int = 0
    avg_fill_price: Decimal = Decimal("0.00")
    charges: Decimal = Decimal("0.00")
    reason: str = ""
    timestamp: datetime | None = None


class PaperTradingSimulator:
    """Isolated ₹50,000 paper trading engine. Never calls live broker order APIs."""

    def __init__(
        self,
        initial_capital: Decimal = Decimal("50000.00"),
        slippage_points: Decimal = Decimal("1.50"),
        charges_cfg: ChargesConfig | None = None,
    ) -> None:
        self.capital = PaperCapitalTracker(initial_capital)
        self.slippage_points = slippage_points
        self.charges_cfg = charges_cfg or ChargesConfig()
        self.orders: dict[str, SimOrder] = {}
        self._seq = 0

    def place_order(
        self,
        symbol: str,
        side: Literal["BUY", "SELL"],
        order_type: OrderType,
        quantity: int,
        lot_size: int,
        bid: Decimal,
        ask: Decimal,
        limit_price: Decimal | None = None,
        trigger_price: Decimal | None = None,
        now: datetime | None = None,
    ) -> SimOrder:
        self._seq += 1
        oid = f"SIM-{self._seq}"
        ts = (now or datetime.now(IST)).astimezone(IST)

        if not validate_lot_size(quantity, lot_size):
            order = SimOrder(oid, symbol, side, order_type, quantity, lot_size, limit_price, trigger_price, "REJECTED", reason="Invalid lot size", timestamp=ts)
            self.orders[oid] = order
            return order

        est_price = ask if side == "BUY" else bid
        required_margin = (est_price * Decimal(quantity)).quantize(Decimal("0.01"))
        if not self.capital.reserve_margin(required_margin):
            order = SimOrder(oid, symbol, side, order_type, quantity, lot_size, limit_price, trigger_price, "REJECTED", reason="Insufficient paper capital", timestamp=ts)
            self.orders[oid] = order
            return order

        if order_type == "MARKET":
            fill_px = (ask + self.slippage_points) if side == "BUY" else (bid - self.slippage_points)
            ch = Decimal(str(calculate_charges(side, float(fill_px), quantity, self.charges_cfg)))
            order = SimOrder(oid, symbol, side, order_type, quantity, lot_size, limit_price, trigger_price, "FILLED", quantity, fill_px, ch, "Filled at market", ts)
            self.orders[oid] = order
            return order

        order = SimOrder(oid, symbol, side, order_type, quantity, lot_size, limit_price, trigger_price, "ACKNOWLEDGED", reason="Order acknowledged", timestamp=ts)
        self.orders[oid] = order
        return order

    def modify_order(self, order_id: str, new_limit_price: Decimal | None = None, new_trigger_price: Decimal | None = None) -> SimOrder:
        order = self.orders[order_id]
        if order.status in ("FILLED", "CANCELLED", "REJECTED"):
            raise ValueError(f"Cannot modify order in status {order.status}")
        if new_limit_price is not None:
            order.limit_price = new_limit_price
        if new_trigger_price is not None:
            order.trigger_price = new_trigger_price
        return order

    def cancel_order(self, order_id: str) -> SimOrder:
        order = self.orders[order_id]
        if order.status in ("FILLED", "REJECTED"):
            raise ValueError(f"Cannot cancel order in status {order.status}")
        order.status = "CANCELLED"
        order.reason = "Cancelled by user"
        return order
