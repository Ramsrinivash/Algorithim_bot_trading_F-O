"""Optional OI-based filters, option-chain wall protection, and instrument ranking (PAPER/backtest only)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional, Tuple
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
OIClassification = Literal["Long Buildup", "Short Buildup", "Short Covering", "Long Unwinding"]


@dataclass
class OIFilterConfig:
    """All OI filters are individually optional (boolean toggles)."""

    enable_oi_buildup_filter: bool = False
    enable_pcr_filter: bool = False
    enable_wall_proximity_block: bool = False
    enable_instrument_ranking: bool = False
    oi_window_minutes: int = 15
    wall_buffer_points: float = 50.0
    pcr_bullish_min: float = 0.8
    pcr_bearish_max: float = 1.2


@dataclass
class OptionStrikeRow:
    strike: float
    call_oi: int
    put_oi: int


@dataclass
class InstrumentSnapshot:
    symbol: str
    range_expansion_pct: float
    volume: int
    bid_ask_spread_pct: float


@dataclass
class DecisionAuditLog:
    timestamp: str
    symbol: str
    direction: Literal["CE", "PE"]
    strike: float
    allowed: bool
    reason: str
    oi_classification: Optional[str] = None
    wall_distance: Optional[float] = None
    pcr: Optional[float] = None
    ranking_score: Optional[float] = None
    extra: Dict[str, Any] = field(default_factory=dict)


def classify_futures_oi(price_change: float, oi_change: int) -> OIClassification:
    if price_change >= 0 and oi_change >= 0:
        return "Long Buildup"
    if price_change < 0 and oi_change >= 0:
        return "Short Buildup"
    if price_change >= 0 and oi_change < 0:
        return "Short Covering"
    return "Long Unwinding"


def find_oi_walls(chain: List[OptionStrikeRow]) -> Tuple[Optional[float], Optional[float], Optional[float]]:
    """Returns (call_resistance_strike, put_support_strike, pcr)."""
    if not chain:
        return None, None, None
    call_wall = max(chain, key=lambda r: r.call_oi).strike
    put_wall = max(chain, key=lambda r: r.put_oi).strike
    total_call = sum(r.call_oi for r in chain)
    total_put = sum(r.put_oi for r in chain)
    pcr = round(total_put / total_call, 4) if total_call > 0 else None
    return call_wall, put_wall, pcr


def check_wall_proximity(
    direction: Literal["CE", "PE"],
    spot: float,
    call_wall: Optional[float],
    put_wall: Optional[float],
    buffer_points: float = 50.0,
) -> Tuple[bool, str, Optional[float]]:
    if direction == "CE" and call_wall is not None:
        dist = round(call_wall - spot, 2)
        if 0 <= dist <= buffer_points:
            return False, f"Blocked CE: spot {spot} is {dist} pts below call resistance wall {call_wall}", dist
        return True, "CE clear of resistance wall", dist
    if direction == "PE" and put_wall is not None:
        dist = round(spot - put_wall, 2)
        if 0 <= dist <= buffer_points:
            return False, f"Blocked PE: spot {spot} is {dist} pts above put support wall {put_wall}", dist
        return True, "PE clear of support wall", dist
    return True, "No wall data", None


def rank_instruments(snapshots: List[InstrumentSnapshot]) -> List[Tuple[str, float]]:
    """Ranks instruments higher for larger range expansion, higher liquidity, and tighter spread."""
    if not snapshots:
        return []
    max_vol = max(s.volume for s in snapshots) or 1
    scored: List[Tuple[str, float]] = []
    for s in snapshots:
        liq_norm = s.volume / max_vol
        spread_penalty = min(1.0, s.bid_ask_spread_pct / 2.0)
        score = round((s.range_expansion_pct * 0.5) + (liq_norm * 0.4) - (spread_penalty * 0.3), 4)
        scored.append((s.symbol, score))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored


def evaluate_entry_with_oi_filters(
    symbol: str,
    direction: Literal["CE", "PE"],
    strike: float,
    spot: float,
    price_change: float,
    oi_change: int,
    chain: List[OptionStrikeRow],
    config: OIFilterConfig,
    ranking_score: Optional[float] = None,
) -> DecisionAuditLog:
    oi_cls = classify_futures_oi(price_change, oi_change)
    call_wall, put_wall, pcr = find_oi_walls(chain)
    now = datetime.now(IST).isoformat()

    if config.enable_oi_buildup_filter:
        if direction == "CE" and oi_cls not in ("Long Buildup", "Short Covering"):
            return DecisionAuditLog(now, symbol, direction, strike, False, f"Rejected CE: OI is {oi_cls}", oi_cls, None, pcr, ranking_score)
        if direction == "PE" and oi_cls not in ("Short Buildup", "Long Unwinding"):
            return DecisionAuditLog(now, symbol, direction, strike, False, f"Rejected PE: OI is {oi_cls}", oi_cls, None, pcr, ranking_score)

    if config.enable_pcr_filter and pcr is not None:
        if direction == "CE" and pcr < config.pcr_bullish_min:
            return DecisionAuditLog(now, symbol, direction, strike, False, f"Rejected CE: PCR {pcr} < {config.pcr_bullish_min}", oi_cls, None, pcr, ranking_score)
        if direction == "PE" and pcr > config.pcr_bearish_max:
            return DecisionAuditLog(now, symbol, direction, strike, False, f"Rejected PE: PCR {pcr} > {config.pcr_bearish_max}", oi_cls, None, pcr, ranking_score)

    wall_dist = None
    if config.enable_wall_proximity_block:
        allowed, reason, wall_dist = check_wall_proximity(direction, spot, call_wall, put_wall, config.wall_buffer_points)
        if not allowed:
            return DecisionAuditLog(now, symbol, direction, strike, False, reason, oi_cls, wall_dist, pcr, ranking_score)

    return DecisionAuditLog(now, symbol, direction, strike, True, "All enabled OI filters passed", oi_cls, wall_dist, pcr, ranking_score)
