from dataclasses import dataclass
from decimal import Decimal
from app.broker.angel_one import AngelOneBroker
from app.core.logging import get_logger
from app.risk.engine import ComprehensiveRiskEngine
from app.services.market_data_service import validate_lot_size, validate_tick_size

logger = get_logger(__name__)


@dataclass
class LiveOrderResult:
    client_order_id: str
    broker_order_id: str | None
    status: str
    reason: str = ""


class LiveExecutionAdapter:
    """
    Isolated Angel One SmartAPI live execution adapter.
    Disabled by default; requires explicit authorization before any live order.
    """

    def __init__(self, broker: AngelOneBroker, risk_engine: ComprehensiveRiskEngine) -> None:
        self.broker = broker
        self.risk_engine = risk_engine
        self.live_enabled: bool = False
        self.submitted_orders: dict[str, LiveOrderResult] = {}

    def authorize_live_mode(self, explicit_approval: bool) -> bool:
        if not explicit_approval:
            self.live_enabled = False
            return False
        self.broker.ensure_session()
        self.live_enabled = True
        logger.warning("LIVE TRADING MODE EXPLICITLY AUTHORIZED.")
        return True

    def submit_order(
        self,
        client_order_id: str,
        exchange: str,
        tradingsymbol: str,
        symboltoken: str,
        side: str,
        quantity: int,
        lot_size: int,
        price: Decimal,
        tick_size: Decimal = Decimal("0.05"),
        now=None,
    ) -> LiveOrderResult:
        if not self.live_enabled:
            return LiveOrderResult(client_order_id, None, "BLOCKED", "Live mode is disabled by default.")

        if client_order_id in self.submitted_orders:
            return self.submitted_orders[client_order_id]

        if not validate_lot_size(quantity, lot_size):
            res = LiveOrderResult(client_order_id, None, "REJECTED", "Invalid lot size.")
            self.submitted_orders[client_order_id] = res
            return res

        if not validate_tick_size(price, tick_size):
            res = LiveOrderResult(client_order_id, None, "REJECTED", "Invalid tick size.")
            self.submitted_orders[client_order_id] = res
            return res

        order_value = price * Decimal(quantity)
        risk_ok, risk_reason = self.risk_engine.validate_order(client_order_id, order_value, now=now)
        if not risk_ok:
            res = LiveOrderResult(client_order_id, None, "REJECTED", risk_reason)
            self.submitted_orders[client_order_id] = res
            return res

        self.broker.ensure_session()
        if not self.broker.client:
            return LiveOrderResult(client_order_id, None, "ERROR", "Broker client not connected.")

        broker_oid = self.broker.client.placeOrder(
            {
                "variety": "NORMAL",
                "tradingsymbol": tradingsymbol,
                "symboltoken": symboltoken,
                "transactiontype": side.upper(),
                "exchange": exchange,
                "ordertype": "LIMIT",
                "producttype": "NRML",
                "duration": "DAY",
                "price": str(price),
                "quantity": str(quantity),
            }
        )
        res = LiveOrderResult(client_order_id, str(broker_oid), "SUBMITTED", "Sent to Angel One SmartAPI.")
        self.submitted_orders[client_order_id] = res
        return res

    def reconcile_positions(self) -> list[dict]:
        self.broker.ensure_session()
        if not self.broker.client:
            return []
        resp = self.broker.client.position()
        return resp.get("data", []) if isinstance(resp, dict) and resp.get("status") else []
