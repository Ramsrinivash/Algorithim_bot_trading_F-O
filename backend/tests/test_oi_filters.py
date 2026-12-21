"""Tests for OI-based filters, wall-proximity blocking, ranking, and audit logging."""
from app.strategy.oi_filters import (
    InstrumentSnapshot,
    OIFilterConfig,
    OptionStrikeRow,
    check_wall_proximity,
    classify_futures_oi,
    evaluate_entry_with_oi_filters,
    find_oi_walls,
    rank_instruments,
)


def test_futures_oi_classification():
    assert classify_futures_oi(10.0, 100) == "Long Buildup"
    assert classify_futures_oi(-10.0, 100) == "Short Buildup"
    assert classify_futures_oi(10.0, -100) == "Short Covering"
    assert classify_futures_oi(-10.0, -100) == "Long Unwinding"


def test_walls_pcr_and_proximity_blocking():
    chain = [
        OptionStrikeRow(strike=25500, call_oi=1000, put_oi=9000),
        OptionStrikeRow(strike=25600, call_oi=2000, put_oi=4000),
        OptionStrikeRow(strike=25700, call_oi=10000, put_oi=1000),
    ]
    call_wall, put_wall, pcr = find_oi_walls(chain)
    assert call_wall == 25700
    assert put_wall == 25500
    assert pcr == round(14000 / 13000, 4)

    # CE immediately below call wall -> blocked
    ok_ce, reason_ce, dist_ce = check_wall_proximity("CE", 25670, call_wall, put_wall, buffer_points=50)
    assert ok_ce is False and dist_ce == 30 and "resistance wall" in reason_ce

    # PE immediately above put wall -> blocked
    ok_pe, reason_pe, dist_pe = check_wall_proximity("PE", 25525, call_wall, put_wall, buffer_points=50)
    assert ok_pe is False and dist_pe == 25 and "support wall" in reason_pe


def test_instrument_ranking_and_optional_toggles():
    ranked = rank_instruments([
        InstrumentSnapshot("NIFTY", range_expansion_pct=1.2, volume=500000, bid_ask_spread_pct=0.05),
        InstrumentSnapshot("BANKNIFTY", range_expansion_pct=0.8, volume=300000, bid_ask_spread_pct=0.10),
        InstrumentSnapshot("MIDCPNIFTY", range_expansion_pct=0.3, volume=100000, bid_ask_spread_pct=0.40),
    ])
    assert ranked[0][0] == "NIFTY"

    chain = [OptionStrikeRow(strike=25700, call_oi=10000, put_oi=5000)]
    # All filters OFF -> allowed even with bearish OI & near call wall
    log_off = evaluate_entry_with_oi_filters(
        "NIFTY", "CE", 25700, 25680, -15.0, 500, chain, OIFilterConfig()
    )
    assert log_off.allowed is True

    # OI buildup filter ON -> rejected
    log_oi = evaluate_entry_with_oi_filters(
        "NIFTY", "CE", 25700, 25680, -15.0, 500, chain, OIFilterConfig(enable_oi_buildup_filter=True)
    )
    assert log_oi.allowed is False and "Short Buildup" in log_oi.reason

    # Wall filter ON -> rejected
    log_wall = evaluate_entry_with_oi_filters(
        "NIFTY", "CE", 25700, 25680, 15.0, 500, chain, OIFilterConfig(enable_wall_proximity_block=True)
    )
    assert log_wall.allowed is False and "resistance wall" in log_wall.reason
