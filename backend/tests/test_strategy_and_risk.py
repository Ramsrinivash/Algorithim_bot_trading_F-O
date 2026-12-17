from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.data.instruments import InstrumentMaster
from app.risk.filters import check_liquidity_and_spread
from app.risk.manager import RiskManager
from app.strategy.selector import select_atm_option, select_underlying
from app.strategy.signals import OpeningRangeStrategy

IST = ZoneInfo("Asia/Kolkata")


def test_opening_range_and_ce_pe_signals_and_cutoff():
    strat = OpeningRangeStrategy()
    strat.update_range(datetime(2026, 12, 17, 9, 15, tzinfo=IST), high=24100.0, low=24000.0)
    strat.update_range(datetime(2026, 12, 17, 9, 25, tzinfo=IST), high=24120.0, low=23990.0)

    # CE: close > 24120 and futures > VWAP
    res_ce = strat.evaluate(datetime(2026, 12, 17, 9, 35, tzinfo=IST), 24130.0, 24150.0, 24100.0)
    assert res_ce.signal == "CE"

    # PE: close < 23990 and futures < VWAP
    res_pe = strat.evaluate(datetime(2026, 12, 17, 9, 40, tzinfo=IST), 23980.0, 23970.0, 24050.0)
    assert res_pe.signal == "PE"

    # Rejected: no entry from 2:30 PM
    res_late = strat.evaluate(datetime(2026, 12, 17, 14, 30, tzinfo=IST), 24150.0, 24160.0, 24100.0)
    assert res_late.signal is None
    assert "14:30" in res_late.reason


def test_underlying_and_never_same_day_expiry():
    master = InstrumentMaster()
    master.load_from_list(
        [
            {"name": "NIFTY", "exch_seg": "NFO", "instrumenttype": "OPTIDX", "expiry": "17DEC2026", "strike": "2400000", "symbol": "NIFTY17DEC2624000CE", "token": "1"},
            {"name": "NIFTY", "exch_seg": "NFO", "instrumenttype": "OPTIDX", "expiry": "24DEC2026", "strike": "2400000", "symbol": "NIFTY24DEC2624000CE", "token": "2"},
            {"name": "SENSEX", "exch_seg": "BFO", "instrumenttype": "OPTIDX", "expiry": "18DEC2026", "strike": "7900000", "symbol": "SENSEX18DEC2679000CE", "token": "3"},
        ]
    )
    # On NIFTY expiry day (17 Dec), selects SENSEX
    name, exch, _ = select_underlying(master, today=date(2026, 12, 17))
    assert (name, exch) == ("SENSEX", "BFO")

    # On non-expiry day (16 Dec), selects NIFTY
    name2, exch2, _ = select_underlying(master, today=date(2026, 12, 16))
    assert (name2, exch2) == ("NIFTY", "NFO")

    # Never same-day expiry: on 17 Dec, skips 17DEC2026 and picks 24DEC2026
    opt, _ = select_atm_option(master, "NIFTY", "NFO", 24010.0, "CE", today=date(2026, 12, 17))
    assert opt is not None
    assert opt["token"] == "2"


def test_liquidity_and_spread_filter():
    ok, _ = check_liquidity_and_spread(bid=100.0, ask=101.0, volume=5000, oi=20000)
    assert ok is True

    low_liq, _ = check_liquidity_and_spread(bid=100.0, ask=101.0, volume=100, oi=20000)
    assert low_liq is False

    wide_spread, _ = check_liquidity_and_spread(bid=100.0, ask=110.0, volume=5000, oi=20000)
    assert wide_spread is False


def test_risk_manager_rules():
    rm = RiskManager()

    # Sensex blocked until SL/target configured
    sensex_dec = rm.can_enter("SENSEX", "CE", lot_size=10)
    assert sensex_dec.allowed is False

    # Valid NIFTY entry (10 * 75 + 60 + 50 = 860 <= 1000)
    dec1 = rm.can_enter("NIFTY", "CE", lot_size=75)
    assert dec1.allowed is True
    assert dec1.sl_points == 10.0
    assert dec1.target_points == 20.0
    rm.record_entry("CE")

    # 1 open position rule
    assert rm.can_enter("NIFTY", "PE", lot_size=75).allowed is False

    # Exit with -200 loss -> remaining budget = 800; next trade risk 860 > 800 -> blocked!
    rm.record_exit(-200.0)
    budget_block = rm.can_enter("NIFTY", "PE", lot_size=75)
    assert budget_block.allowed is False
    assert "exceeds remaining loss budget" in budget_block.reason

    # No re-entry on CE
    rm2 = RiskManager()
    rm2.record_entry("CE")
    rm2.record_exit(500.0)
    assert rm2.can_enter("NIFTY", "CE", lot_size=75).allowed is False

    # Max 2 trades/day
    assert rm2.can_enter("NIFTY", "PE", lot_size=75).allowed is True
    rm2.record_entry("PE")
    rm2.record_exit(500.0)
    assert rm2.can_enter("NIFTY", "CE", lot_size=75).allowed is False
