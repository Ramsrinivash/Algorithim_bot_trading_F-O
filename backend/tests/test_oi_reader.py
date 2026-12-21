"""Tests for read-only Angel One OI reader & 15-minute rolling buffer (mocked, zero live orders)."""
from datetime import datetime, timedelta
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo

from app.broker.oi_reader import ReadOnlyOIReader, parse_full_quote_oi
from app.strategy.oi_filters import OIFilterConfig, OptionStrikeRow

IST = ZoneInfo("Asia/Kolkata")


def test_parse_full_quote_oi_and_empty_failsafe():
    payload = {
        "data": {
            "fetched": [
                {
                    "symbolToken": "12345",
                    "tradingSymbol": "NIFTY24DEC2625700CE",
                    "ltp": "152.50",
                    "opnInterest": 450000,
                    "tradeVolume": 120000,
                    "depth": {"buy": [{"price": 152.25}], "sell": [{"price": 152.75}]},
                }
            ]
        }
    }
    rows = parse_full_quote_oi(payload)
    assert len(rows) == 1
    assert rows[0]["ltp"] == 152.5
    assert rows[0]["oi"] == 450000
    assert rows[0]["bid"] == 152.25
    assert rows[0]["ask"] == 152.75
    assert parse_full_quote_oi(None) == []
    assert parse_full_quote_oi({}) == []


def test_rolling_buffer_and_api_timeout_failsafe():
    mock_client = MagicMock()
    mock_client.getMarketData.side_effect = TimeoutError("Simulated timeout")
    mock_client.putCallRatio.side_effect = RuntimeError("Rate limit")
    mock_client.oIBuildup.return_value = {"status": True, "data": []}

    reader = ReadOnlyOIReader(smart_connect=mock_client, window_minutes=15)
    assert reader.fetch_full_quotes({"NFO": ["12345"]}) == []
    assert reader.fetch_pcr() is None
    assert reader.fetch_oi_buildup({"datatype": "Long Built Up"}) == {"status": True, "data": []}

    t0 = datetime(2026, 12, 21, 9, 15, tzinfo=IST)
    reader.buffer.record("NIFTY", 25600.0, 100000, ts=t0)
    reader.buffer.record("NIFTY", 25650.0, 105000, ts=t0 + timedelta(minutes=10))
    # Point outside 15m window should roll off
    reader.buffer.record("NIFTY", 25700.0, 112000, ts=t0 + timedelta(minutes=20))
    p_chg, oi_chg = reader.buffer.get_change("NIFTY")
    assert p_chg == 50.0
    assert oi_chg == 7000

    reader.chains["NIFTY"] = [OptionStrikeRow(strike=25720, call_oi=100000, put_oi=20000)]
    audit = reader.evaluate_paper_entry(
        "NIFTY",
        "CE",
        25700,
        25700,
        OIFilterConfig(enable_wall_proximity_block=True, wall_buffer_points=50),
    )
    assert audit.allowed is False
    assert "resistance wall" in audit.reason
    # Prove zero live order methods were ever called
    assert not mock_client.placeOrder.called
