from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from app.services.orchestrator import PaperTradingOrchestrator

IST = ZoneInfo("Asia/Kolkata")


def test_e2e_paper_trading_pipeline_and_emergency_stop():
    orch = PaperTradingOrchestrator()

    # 1. 9:15 - 9:30 opening range ticks (is_future=True so VWAP is computed)
    t1 = datetime(2026, 12, 17, 9, 15, 10, tzinfo=IST)
    r1 = orch.process_market_tick("101", "NIFTY", "NFO", 24050.0, 100, t1, 99.0, 100.0, is_future=True)
    assert r1["status"] == "tick_recorded"

    # Duplicate tick ignored
    dup = orch.process_market_tick("101", "NIFTY", "NFO", 24050.0, 100, t1, 99.0, 100.0, is_future=True)
    assert dup["status"] == "duplicate_tick_ignored"

    # 9:30 bar closes the 9:15 candle
    t2 = datetime(2026, 12, 17, 9, 30, 5, tzinfo=IST)
    orch.process_market_tick("101", "NIFTY", "NFO", 24100.0, 100, t2, 99.0, 100.0, is_future=True)

    # 9:35 bar closes 9:30 candle above range & VWAP -> triggers CE signal & paper order
    t3 = datetime(2026, 12, 17, 9, 35, 5, tzinfo=IST)
    res = orch.process_market_tick("101", "NIFTY", "NFO", 24150.0, 100, t3, 99.0, 100.0, is_future=True)
    assert res["status"] == "FILLED"
    assert res["signal"] == "CE"
    assert orch.simulator.capital.available_capital < Decimal("50000.00")
    assert len(orch.trades_log) == 1

    # Emergency stop blocks new entries
    orch.trigger_emergency_stop()
    t4 = datetime(2026, 12, 17, 9, 40, 5, tzinfo=IST)
    blocked = orch.process_market_tick("101", "NIFTY", "NFO", 24200.0, 100, t4, 99.0, 100.0, is_future=True)
    assert blocked["status"] == "risk_rejected"
