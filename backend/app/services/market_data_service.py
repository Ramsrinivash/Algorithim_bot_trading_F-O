from decimal import Decimal
from app.broker.angel_one import AngelOneBroker
from app.data.ws_feed import MarketFeedManager


def validate_lot_size(quantity: int, lot_size: int) -> bool:
    return quantity > 0 and lot_size > 0 and quantity % lot_size == 0


def validate_tick_size(price: Decimal, tick_size: Decimal = Decimal("0.05")) -> bool:
    if price <= Decimal("0") or tick_size <= Decimal("0"):
        return False
    return (price % tick_size) == Decimal("0")


class MarketDataService:
    """Provides live LTP, OHLC candles, market depth (where supported), and connection status."""

    def __init__(self, broker: AngelOneBroker, feed: MarketFeedManager) -> None:
        self.broker = broker
        self.feed = feed

    def get_connection_status(self) -> dict:
        return {
            "broker_authenticated": self.broker.is_session_valid(),
            "ws_connected": self.feed.is_connected,
            "ws_stale": self.feed.is_stale(),
        }

    def get_live_ltp(self, exchange: str, tradingsymbol: str, symboltoken: str) -> Decimal:
        self.broker.ensure_session()
        if not self.broker.client:
            raise RuntimeError("SmartAPI client not initialized")
        resp = self.broker.client.ltpData(exchange, tradingsymbol, symboltoken)
        if not resp or not resp.get("status"):
            raise RuntimeError(resp.get("message", "Failed to fetch LTP") if isinstance(resp, dict) else "Failed to fetch LTP")
        return Decimal(str(resp["data"]["ltp"]))
