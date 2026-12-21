from datetime import datetime, time
from zoneinfo import ZoneInfo
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.logging import get_logger
from app.orders.charges import ChargesConfig, calculate_charges
from app.orders.execution_guards import CancelThenExitStateMachine, MultiLegSequencer
from app.orders.models import PaperOrder, PaperPosition

IST = ZoneInfo("Asia/Kolkata")
SQUARE_OFF_TIME = time(14, 30)
logger = get_logger(__name__)


class PaperExecutionEngine:
    """Simulated paper-trading execution engine. Never calls broker order APIs."""

    def __init__(
        self,
        db: Session,
        charges_cfg: ChargesConfig | None = None,
        slippage_points: float = 1.5,
        cancel_after_seconds: float = 5.0,
    ) -> None:
        if not (1.0 <= slippage_points <= 2.0):
            raise ValueError("slippage_points must be between 1.0 and 2.0")
        self.db = db
        self.charges_cfg = charges_cfg or ChargesConfig()
        self.slippage_points = slippage_points
        self.cancel_after_seconds = cancel_after_seconds
        self.kill_switch_active: bool = False
        self.cancel_then_exit = CancelThenExitStateMachine()
        self.multi_leg = MultiLegSequencer()
        self.open_positions: dict[str, PaperPosition] = {}
        self.restore_positions()

    def restore_positions(self) -> None:
        rows = self.db.execute(
            select(PaperPosition).where(PaperPosition.status == "OPEN")
        ).scalars().all()
        self.open_positions = {p.symbol: p for p in rows}
        if self.open_positions:
            logger.info("Restored %d open paper position(s) from database.", len(self.open_positions))

    def submit_limit_order(
        self,
        client_order_id: str,
        symbol: str,
        token: str,
        side: str,
        limit_price: float,
        quantity: int,
        now: datetime | None = None,
    ) -> PaperOrder:
        if self.kill_switch_active and side.upper() == "BUY":
            raise RuntimeError("Kill switch is active; new entries are blocked.")

        existing = self.db.execute(
            select(PaperOrder).where(PaperOrder.client_order_id == client_order_id)
        ).scalar_one_or_none()
        if existing is not None:
            logger.info("Duplicate order blocked for client_order_id=%s", client_order_id)
            return existing

        order = PaperOrder(
            client_order_id=client_order_id,
            symbol=symbol,
            token=token,
            side=side.upper(),
            limit_price=limit_price,
            quantity=quantity,
            filled_quantity=0,
            avg_fill_price=0.0,
            charges=0.0,
            status="OPEN",
            created_at=(now or datetime.now(IST)).astimezone(IST),
        )
        self.db.add(order)
        self.db.commit()
        self.db.refresh(order)
        return order

    def process_order_tick(
        self,
        order: PaperOrder,
        bid: float,
        ask: float,
        available_qty: int,
        now: datetime,
        sl_points: float = 10.0,
        target_points: float = 20.0,
    ) -> PaperOrder:
        if order.status in ("FILLED", "CANCELLED"):
            return order

        now_ist = now.astimezone(IST)
        elapsed = (now_ist - order.created_at.astimezone(IST)).total_seconds()
        if elapsed >= self.cancel_after_seconds:
            order.status = "CANCELLED"
            self.db.commit()
            logger.info("Order %s cancelled after %.1fs timeout.", order.client_order_id, elapsed)
            return order

        can_fill = (order.side == "BUY" and ask <= order.limit_price) or (
            order.side == "SELL" and bid >= order.limit_price
        )
        if not can_fill or available_qty <= 0:
            return order

        remaining = order.quantity - order.filled_quantity
        fill_qty = min(remaining, available_qty)
        fill_price = (
            round(ask + self.slippage_points, 2)
            if order.side == "BUY"
            else round(bid - self.slippage_points, 2)
        )

        prev_val = order.avg_fill_price * order.filled_quantity
        new_val = fill_price * fill_qty
        order.filled_quantity += fill_qty
        order.avg_fill_price = round((prev_val + new_val) / order.filled_quantity, 2)
        order.charges = calculate_charges(order.side, order.avg_fill_price, order.filled_quantity, self.charges_cfg)
        order.status = "FILLED" if order.filled_quantity == order.quantity else "PARTIAL"

        if order.side == "BUY" and order.symbol not in self.open_positions:
            pos = PaperPosition(
                symbol=order.symbol,
                token=order.token,
                quantity=order.filled_quantity,
                entry_price=order.avg_fill_price,
                sl_price=round(order.avg_fill_price - sl_points, 2),
                target_price=round(order.avg_fill_price + target_points, 2),
                status="OPEN",
                opened_at=now_ist,
            )
            self.db.add(pos)
            self.open_positions[order.symbol] = pos
        elif order.side == "BUY" and order.symbol in self.open_positions:
            pos = self.open_positions[order.symbol]
            pos.quantity = order.filled_quantity
            pos.entry_price = order.avg_fill_price

        self.db.commit()
        self.db.refresh(order)
        return order

    def check_exits(self, symbol: str, bid: float, now: datetime) -> PaperPosition | None:
        pos = self.open_positions.get(symbol)
        if not pos or pos.status != "OPEN":
            return None

        now_ist = now.astimezone(IST)
        exit_reason: str | None = None
        if self.kill_switch_active:
            exit_reason = "KILL_SWITCH"
        elif now_ist.time() >= SQUARE_OFF_TIME:
            exit_reason = "2:30_SQUARE_OFF"
        elif bid <= pos.sl_price:
            exit_reason = "STOP_LOSS"
        elif bid >= pos.target_price:
            exit_reason = "TARGET"

        if not exit_reason:
            return None

        exit_price = round(bid - self.slippage_points, 2)
        gross_pnl = (exit_price - pos.entry_price) * pos.quantity
        exit_charges = calculate_charges("SELL", exit_price, pos.quantity, self.charges_cfg)
        entry_charges = calculate_charges("BUY", pos.entry_price, pos.quantity, self.charges_cfg)
        pos.realized_pnl = round(gross_pnl - entry_charges - exit_charges, 2)
        pos.status = "CLOSED"
        pos.closed_at = now_ist
        self.open_positions.pop(symbol, None)
        self.db.commit()
        logger.info("Closed %s (%s) at %.2f, net P&L=%.2f", symbol, exit_reason, exit_price, pos.realized_pnl)
        return pos

    def trigger_kill_switch(self, bids: dict[str, float], now: datetime) -> list[PaperPosition]:
        self.kill_switch_active = True
        closed = []
        for sym in list(self.open_positions.keys()):
            bid = bids.get(sym, self.open_positions[sym].sl_price)
            res = self.check_exits(sym, bid, now)
            if res:
                closed.append(res)
        return closed
