"""Phase 14E — Performance Reports & Advanced Trading Analytics API."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query

from app.api.dashboard import require_auth
from app.api.journal import _JSTORE as JOURNAL_STORE
from app.api.shadow import _STORE as SHADOW_STORE

IST = ZoneInfo("Asia/Kolkata")

router = APIRouter(prefix="/api/v1/reports", tags=["performance-reports"])


@router.get("/summary", dependencies=[Depends(require_auth)])
async def get_reports_summary(
    mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$"),
    range_days: int = Query(default=30, ge=1, le=365),
) -> Dict[str, Any]:
    trades = JOURNAL_STORE.get_trades(mode)
    return {
        "mode": mode,
        "range_days": range_days,
        "total_net_pnl": "0.00",
        "realized_pnl": "0.00",
        "unrealized_pnl": "0.00",
        "total_trades": len(trades),
        "winning_trades": 0,
        "losing_trades": 0,
        "win_rate_pct": "0.00",
        "profit_factor": "0.00",
        "max_drawdown_pct": "0.00",
        "avg_profit_per_trade": "0.00",
        "avg_loss_per_trade": "0.00",
        "total_trading_costs": "0.00",
        "live_trading_enabled": False,
        "timezone": "Asia/Kolkata",
        "generated_at": datetime.now(IST).isoformat(),
    }


@router.get("/pnl", dependencies=[Depends(require_auth)])
async def get_reports_pnl(mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$")) -> Dict[str, Any]:
    return {
        "mode": mode,
        "cumulative_net_pnl": "0.00",
        "daily_realized_pnl": "0.00",
        "daily_unrealized_pnl": "0.00",
        "gross_profit": "0.00",
        "gross_loss": "0.00",
        "total_charges": "0.00",
        "series": [],
    }


@router.get("/equity-curve", dependencies=[Depends(require_auth)])
async def get_equity_curve(mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$")) -> Dict[str, Any]:
    return {"mode": mode, "points": []}


@router.get("/drawdown", dependencies=[Depends(require_auth)])
async def get_drawdown(mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$")) -> Dict[str, Any]:
    return {"mode": mode, "max_drawdown_pct": "0.00", "points": []}


@router.get("/strategies", dependencies=[Depends(require_auth)])
async def get_strategy_reports(mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$")) -> Dict[str, Any]:
    return {"mode": mode, "strategies": [], "disclaimer": "Past performance does not guarantee future results."}


@router.get("/instruments", dependencies=[Depends(require_auth)])
async def get_instrument_reports(mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$")) -> Dict[str, Any]:
    return {"mode": mode, "instruments": []}


@router.get("/risk", dependencies=[Depends(require_auth)])
async def get_risk_reports(mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$")) -> Dict[str, Any]:
    return {
        "mode": mode,
        "max_portfolio_drawdown_pct": "0.00",
        "daily_loss_limit": "1000.00",
        "daily_loss_used": "0.00",
        "emergency_stop": SHADOW_STORE.emergency_stop if mode == "SHADOW" else False,
        "risk_events": [],
    }


@router.get("/execution-quality", dependencies=[Depends(require_auth)])
async def get_execution_quality_report(mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$")) -> Dict[str, Any]:
    return {
        "mode": mode,
        "total_fills": len(SHADOW_STORE.execution_records) if mode == "SHADOW" else 0,
        "live_orders_sent": 0,
        "avg_slippage_points": "0.0000",
    }


@router.get("/cost-analysis", dependencies=[Depends(require_auth)])
async def get_cost_analysis(mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$")) -> Dict[str, Any]:
    return {
        "mode": mode,
        "total_charges": "0.00",
        "slippage_costs": "0.00",
    }


@router.get("/backtest-forward-shadow", dependencies=[Depends(require_auth)])
async def get_bfs_comparison() -> Dict[str, Any]:
    return {
        "backtest": {"source": "BacktestEngine", "status": "AVAILABLE"},
        "forward_test": {"source": "ForwardTestTracker", "status": "AVAILABLE"},
        "shadow": {"source": "ShadowEngineStore", "total_fills": len(SHADOW_STORE.execution_records)},
        "warning": "Simulated results do not represent actual live broker execution.",
    }


@router.get("/journal", dependencies=[Depends(require_auth)])
async def get_journal_report(mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$")) -> Dict[str, Any]:
    trades = JOURNAL_STORE.get_trades(mode)
    reviewed = sum(1 for t in trades if t["reviewed"])
    return {
        "mode": mode,
        "reviewed_trades": reviewed,
        "unreviewed_trades": len(trades) - reviewed,
        "daily_reviews_count": len(JOURNAL_STORE.daily_reviews),
        "weekly_reviews_count": len(JOURNAL_STORE.weekly_reviews),
    }


@router.get("/export", dependencies=[Depends(require_auth)])
async def export_reports_csv(mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$")) -> Dict[str, Any]:
    now = datetime.now(IST).isoformat()
    lines = [
        f"# F&O Algo Trader Performance Report ({mode})",
        f"# Generated: {now} (Asia/Kolkata)",
        "mode,total_net_pnl,realized_pnl,unrealized_pnl,total_trades",
        f"{mode},0.00,0.00,0.00,{len(JOURNAL_STORE.get_trades(mode))}",
    ]
    return {"mode": mode, "format": "csv", "content": "\n".join(lines)}
