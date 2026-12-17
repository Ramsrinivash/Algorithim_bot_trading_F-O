from datetime import date, datetime, timedelta
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo

from app.broker.angel_one import AngelOneBroker
from app.core.config import Settings
from app.data.candles import CandleAndVWAPBuilder
from app.data.instruments import InstrumentMaster
from app.data.ws_feed import MarketFeedManager

IST = ZoneInfo("Asia/Kolkata")


def test_5min_candles_and_futures_vwap():
    builder = CandleAndVWAPBuilder()
    t1 = datetime(2026, 12, 17, 9, 16, 10, tzinfo=IST)
    t2 = datetime(2026, 12, 17, 9, 18, 30, tzinfo=IST)
    t3 = datetime(2026, 12, 17, 9, 20, 5, tzinfo=IST)  # new 5-min bucket

    assert builder.process_tick("101", "NIFTYFUT", "NFO", 24000.0, 100, t1, is_future=True) is None
    assert builder.process_tick("101", "NIFTYFUT", "NFO", 24020.0, 200, t2, is_future=True) is None

    completed = builder.process_tick("101", "NIFTYFUT", "NFO", 24010.0, 50, t3, is_future=True)
    assert completed is not None
    assert completed.open == 24000.0
    assert completed.high == 24020.0
    assert completed.low == 24000.0
    assert completed.close == 24020.0
    assert completed.volume == 300
    # VWAP = (24000*100 + 24020*200) / 300 = 24013.33
    assert completed.vwap == 24013.33


def test_ws_reconnect_and_stale_flag():
    settings = Settings(
        SMARTAPI_API_KEY="k",
        SMARTAPI_CLIENT_ID="c",
        SMARTAPI_PIN="p",
        SMARTAPI_TOTP_SECRET="JBSWY3DPEHPK3PXP",
    )
    broker = AngelOneBroker(settings=settings)
    broker.jwt_token = "jwt"
    broker.feed_token = "feed"
    broker.session_expires_at = datetime.now(IST) + timedelta(hours=1)

    mock_ws = MagicMock()
    feed = MarketFeedManager(
        broker=broker,
        ws_factory=lambda *args: mock_ws,
        stale_seconds=5.0,
        max_reconnects=2,
        reconnect_backoff=0.0,
    )

    now = datetime(2026, 12, 17, 10, 0, 10, tzinfo=IST)
    assert feed.is_stale(now) is True

    feed.record_tick(datetime(2026, 12, 17, 10, 0, 7, tzinfo=IST))
    assert feed.is_stale(now) is False

    feed.record_tick(datetime(2026, 12, 17, 10, 0, 4, tzinfo=IST))
    assert feed.is_stale(now) is True

    feed.connect([{"exchangeType": 2, "tokens": ["101"]}])
    assert feed.is_connected is True
    assert feed.handle_disconnect_and_reconnect() is True
    assert feed.is_connected is True


def test_expiry_and_near_atm_selection():
    master = InstrumentMaster()
    master.load_from_list(
        [
            {"name": "NIFTY", "exch_seg": "NFO", "instrumenttype": "OPTIDX", "expiry": "18DEC2026", "strike": "2400000", "token": "1"},
            {"name": "NIFTY", "exch_seg": "NFO", "instrumenttype": "OPTIDX", "expiry": "18DEC2026", "strike": "2410000", "token": "2"},
            {"name": "NIFTY", "exch_seg": "NFO", "instrumenttype": "OPTIDX", "expiry": "18DEC2026", "strike": "2420000", "token": "3"},
            {"name": "NIFTY", "exch_seg": "NFO", "instrumenttype": "OPTIDX", "expiry": "25DEC2026", "strike": "2410000", "token": "4"},
        ]
    )
    ref = date(2026, 12, 17)
    nearest = master.get_nearest_expiry("NIFTY", "NFO", ref_date=ref)
    assert nearest == date(2026, 12, 18)

    atm_opts = master.get_near_atm_options("NIFTY", "NFO", spot_price=24110.0, num_strikes_each_side=1, ref_date=ref)
    tokens = {o["token"] for o in atm_opts}
    assert tokens == {"1", "2", "3"}
