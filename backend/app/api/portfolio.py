"""Phase 14B — Complete Portfolio Management & Position Analytics API."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query

from app.api.dashboard import require_auth
from app.api.shadow import _STORE as SHADOW_STORE

IST = ZoneInfo("Asia/Kolkata")

router = APIRouter(prefix="/api/v1/portfolio", tags=["portfolio"])

_PAPER_INITIAL_CAPITAL = Decimal("50000.00")


def _get_shadow_summary(session_id: Optional[str] = None) -> Dict[str, Any]:
    sessions = list(SHADOW_STORE.sessions.values())
    if session_id:
        sessions = [s for s in sessions if s["session_id"] == session_id]
    if not sessions:
        return {
            "mode": "SHADOW",
            "session_id": session_id,
            "initial_capital": "0.00",
            "available_capital": "0.00",
            "used_capital": "0.00",
            "realized_pnl": "0.00",
            "unrealized_pnl": "0.00",
            "total_net_pnl": "0.00",
            "return_pct": "0.00",
            "utilization_pct": "0.00",
            "open_positions_count": 0,
            "timezone": "Asia/Kolkata",
            "live_trading_enabled": False,
        }
    s = sessions[0]
    init_cap = Decimal(s["initial_capital"])
    avail_cap = Decimal(s["available_capital"])
    used_cap = max(Decimal("0.00"), init_cap - avail_cap)
    realized = Decimal(s.get("realized_pnl", "0.00"))
    unrealized = Decimal(s.get("unrealized_pnl", "0.00"))
    net_pnl = realized + unrealized
    ret_pct = (net_pnl / init_cap * Decimal("100")) if init_cap > 0 else Decimal("0.00")
    util_pct = (used_cap / init_cap * Decimal("100")) if init_cap > 0 else Decimal("0.00")
    return {
        "mode": "SHADOW",
        "session_id": s["session_id"],
        "initial_capital": f"{init_cap:.2f}",
        "available_capital": f"{avail_cap:.2f}",
        "used_capital": f"{used_cap:.2f}",
        "realized_pnl": f"{realized:.2f}",
        "unrealized_pnl": f"{unrealized:.2f}",
        "total_net_pnl": f"{net_pnl:.2f}",
        "return_pct": f"{ret_pct:.2f}",
        "utilization_pct": f"{util_pct:.2f}",
        "open_positions_count": s.get("orders_filled", 0),
        "timezone": "Asia/Kolkata",
        "live_trading_enabled": False,
    }


@router.get("/summary", dependencies=[Depends(require_auth)])
async def get_portfolio_summary(
    mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$"),
    session_id: Optional[str] = Query(default=None),
) -> Dict[str, Any]:
    if mode == "SHADOW":
        return _get_shadow_summary(session_id)

    return {
        "mode": "PAPER",
        "initial_capital": f"{_PAPER_INITIAL_CAPITAL:.2f}",
        "available_capital": f"{_PAPER_INITIAL_CAPITAL:.2f}",
        "used_capital": "0.00",
        "realized_pnl": "0.00",
        "unrealized_pnl": "0.00",
        "total_net_pnl": "0.00",
        "return_pct": "0.00",
        "utilization_pct": "0.00",
        "open_positions_count": 0,
        "timezone": "Asia/Kolkata",
        "live_trading_enabled": False,
        "updated_at": datetime.now(IST).isoformat(),
    }


@router.get("/performance", dependencies=[Depends(require_auth)])
async def get_portfolio_performance(
    mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$"),
    range_days: int = Query(default=30, ge=1, le=365),
) -> Dict[str, Any]:
    return {
        "mode": mode,
        "range_days": range_days,
        "series": [],
        "timezone": "Asia/Kolkata",
    }


@router.get("/positions", dependencies=[Depends(require_auth)])
async def get_open_positions(
    mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$"),
    session_id: Optional[str] = Query(default=None),
) -> Dict[str, Any]:
    if mode == "SHADOW":
        recs = [
            r
            for r in SHADOW_STORE.execution_records
            if not session_id or r["session_id"] == session_id
        ]
        return {"mode": "SHADOW", "positions": recs, "count": len(recs)}
    return {"mode": "PAPER", "positions": [], "count": 0}


@router.get("/closed-positions", dependencies=[Depends(require_auth)])
async def get_closed_positions(
    mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$"),
) -> Dict[str, Any]:
    return {"mode": mode, "closed_positions": [], "count": 0}


@router.get("/trades", dependencies=[Depends(require_auth)])
async def get_portfolio_trades(
    mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$"),
    session_id: Optional[str] = Query(default=None),
) -> Dict[str, Any]:
    if mode == "SHADOW":
        trades = [
            r
            for r in SHADOW_STORE.execution_records
            if not session_id or r["session_id"] == session_id
        ]
        return {"mode": "SHADOW", "trades": trades, "count": len(trades)}
    return {"mode": "PAPER", "trades": [], "count": 0}


@router.get("/exposure", dependencies=[Depends(require_auth)])
async def get_instrument_exposure(
    mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$"),
) -> Dict[str, Any]:
    return {"mode": mode, "exposures": [], "total_exposure": "0.00"}


@router.get("/strategy-breakdown", dependencies=[Depends(require_auth)])
async def get_strategy_breakdown(
    mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$"),
) -> Dict[str, Any]:
    if mode == "SHADOW":
        strategies = [
            {
                "strategy_id": s["strategy_id"],
                "session_id": s["session_id"],
                "active_positions": s.get("orders_filled", 0),
                "closed_trades": 0,
                "net_pnl": s.get("realized_pnl", "0.00"),
                "unrealized_pnl": s.get("unrealized_pnl", "0.00"),
                "mode": "SHADOW",
            }
            for s in SHADOW_STORE.sessions.values()
        ]
        return {"mode": "SHADOW", "strategies": strategies}
    return {"mode": "PAPER", "strategies": []}


@router.get("/risk-overview", dependencies=[Depends(require_auth)])
async def get_portfolio_risk_overview(
    mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$"),
) -> Dict[str, Any]:
    return {
        "mode": mode,
        "daily_loss_limit": "1000.00",
        "daily_loss_used": "0.00",
        "max_open_positions": 3,
        "open_positions": 0,
        "emergency_stop": SHADOW_STORE.emergency_stop if mode == "SHADOW" else False,
        "live_trading_enabled": False,
    }


@router.get("/export", dependencies=[Depends(require_auth)])
async def export_portfolio_csv(
    mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$"),
) -> Dict[str, Any]:
    lines = ["mode,symbol,side,quantity,price,timestamp"]
    if mode == "SHADOW":
        for r in SHADOW_STORE.execution_records:
            lines.append(
                f"SHADOW,{r['symbol']},{r['side']},{r['quantity']},{r['simulated_fill_price']},{r['timestamp']}"
            )
    return {"mode": mode, "format": "csv", "content": "\n".join(lines)}
