from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo

from app.broker.angel_one import AngelOneBroker
from app.broker.live_adapter import LiveExecutionAdapter
from app.core.config import Settings
from app.risk.engine import ComprehensiveRiskEngine

IST = ZoneInfo("Asia/Kolkata")


def test_live_adapter_disabled_by_default_and_idempotent():
    settings = Settings(
        SMARTAPI_API_KEY="k",
        SMARTAPI_CLIENT_ID="c",
        SMARTAPI_PIN="p",
        SMARTAPI_TOTP_SECRET="JBSWY3DPEHPK3PXP",
    )
    broker = AngelOneBroker(settings=settings)
    broker.client = MagicMock()
    broker.client.placeOrder.return_value = "BRK-1001"
    broker.jwt_token = "jwt"
    broker.session_expires_at = datetime.now(IST) + timedelta(hours=1)

    risk = ComprehensiveRiskEngine()
    adapter = LiveExecutionAdapter(broker=broker, risk_engine=risk)

    # Disabled by default
    blocked = adapter.submit_order("cid-1", "NFO", "NIFTY24DEC2624000CE", "123", "BUY", 75, 75, Decimal("100.00"))
    assert blocked.status == "BLOCKED"
    assert broker.client.placeOrder.call_count == 0

    # Explicit authorization
    assert adapter.authorize_live_mode(True) is True
    t_mkt = datetime(2026, 12, 17, 10, 0, tzinfo=IST)
    ok = adapter.submit_order("cid-1", "NFO", "NIFTY24DEC2624000CE", "123", "BUY", 75, 75, Decimal("100.00"), now=t_mkt)
    assert ok.status == "SUBMITTED"
    assert ok.broker_order_id == "BRK-1001"

    # Idempotent: duplicate client_order_id does not call placeOrder again
    dup = adapter.submit_order("cid-1", "NFO", "NIFTY24DEC2624000CE", "123", "BUY", 75, 75, Decimal("100.00"), now=t_mkt)
    assert dup.broker_order_id == "BRK-1001"
    assert broker.client.placeOrder.call_count == 1
