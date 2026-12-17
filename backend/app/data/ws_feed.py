import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from SmartApi.smartWebSocketV2 import SmartWebSocketV2
from app.broker.angel_one import AngelOneBroker
from app.core.logging import get_logger

IST = ZoneInfo("Asia/Kolkata")
logger = get_logger(__name__)


class MarketFeedManager:
    """Manages SmartWebSocketV2 feed with auto-reconnect, >5s stale flag, and candle recovery."""

    def __init__(
        self,
        broker: AngelOneBroker,
        ws_factory=SmartWebSocketV2,
        stale_seconds: float = 5.0,
        max_reconnects: int = 5,
        reconnect_backoff: float = 1.0,
    ) -> None:
        self.broker = broker
        self._ws_factory = ws_factory
        self.stale_seconds = stale_seconds
        self.max_reconnects = max_reconnects
        self.reconnect_backoff = reconnect_backoff
        self.ws: SmartWebSocketV2 | None = None
        self.is_connected: bool = False
        self.last_tick_at: datetime | None = None
        self.subscriptions: list[dict] = []

    def is_stale(self, now: datetime | None = None) -> bool:
        if self.last_tick_at is None:
            return True
        ref = now or datetime.now(IST)
        return (ref - self.last_tick_at).total_seconds() > self.stale_seconds

    def record_tick(self, ts: datetime | None = None) -> None:
        self.last_tick_at = ts or datetime.now(IST)

    def connect(self, subscriptions: list[dict]) -> None:
        self.broker.ensure_session()
        self.subscriptions = subscriptions
        self.ws = self._ws_factory(
            self.broker.jwt_token,
            self.broker.settings.SMARTAPI_API_KEY,
            self.broker.settings.SMARTAPI_CLIENT_ID,
            self.broker.feed_token,
        )
        self.is_connected = True
        if subscriptions:
            self.ws.subscribe("market_feed", 3, subscriptions)
        logger.info("WebSocket market feed connected.")

    def handle_disconnect_and_reconnect(self) -> bool:
        self.is_connected = False
        for attempt in range(1, self.max_reconnects + 1):
            try:
                logger.warning("WebSocket disconnected. Reconnect attempt %d/%d", attempt, self.max_reconnects)
                self.connect(self.subscriptions)
                return True
            except Exception as exc:
                logger.warning("Reconnect attempt %d failed: %s", attempt, exc)
                if attempt < self.max_reconnects:
                    time.sleep(self.reconnect_backoff * (2 ** (attempt - 1)))
        return False

    def recover_missing_candles(
        self,
        exchange: str,
        symboltoken: str,
        from_dt: datetime,
        to_dt: datetime,
    ) -> list[list]:
        self.broker.ensure_session()
        if not self.broker.client:
            return []
        params = {
            "exchange": exchange,
            "symboltoken": symboltoken,
            "interval": "FIVE_MINUTE",
            "fromdate": from_dt.astimezone(IST).strftime("%Y-%m-%d %H:%M"),
            "todate": to_dt.astimezone(IST).strftime("%Y-%m-%d %H:%M"),
        }
        resp = self.broker.client.getCandleData(params)
        if resp and resp.get("status") and resp.get("data"):
            return resp["data"]
        return []
