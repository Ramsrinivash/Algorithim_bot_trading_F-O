from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo

from app.broker.angel_one import AngelOneBroker
from app.core.config import Settings
from app.data.ws_feed import MarketFeedManager
from app.services.market_data_service import MarketDataService, validate_lot_size, validate_tick_size

IST = ZoneInfo("Asia/Kolkata")


def test_lot_size_and_tick_size_validation():
    assert validate_lot_size(75, 75) is True
    assert validate_lot_size(150, 75) is True
    assert validate_lot_size(50, 75) is False

    assert validate_tick_size(Decimal("100.05"), Decimal("0.05")) is True
    assert validate_tick_size(Decimal("100.03"), Decimal("0.05")) is False


def test_market_data_service_ltp_and_status():
    settings = Settings(
        SMARTAPI_API_KEY="k",
        SMARTAPI_CLIENT_ID="c",
        SMARTAPI_PIN="p",
        SMARTAPI_TOTP_SECRET="JBSWY3DPEHPK3PXP",
    )
    broker = AngelOneBroker(settings=settings)
    broker.client = MagicMock()
    broker.client.ltpData.return_value = {"status": True, "data": {"ltp": 24125.55}}
    broker.jwt_token = "jwt"
    broker.feed_token = "feed"
    broker.session_expires_at = datetime.now(IST) + timedelta(hours=1)

    feed = MarketFeedManager(broker=broker)
    svc = MarketDataService(broker=broker, feed=feed)

    status = svc.get_connection_status()
    assert status["broker_authenticated"] is True
    assert status["ws_connected"] is False

    ltp = svc.get_live_ltp("NFO", "NIFTY24DEC2624000CE", "123")
    assert ltp == Decimal("24125.55")
