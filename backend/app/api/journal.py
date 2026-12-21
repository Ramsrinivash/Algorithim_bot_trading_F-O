"""Phase 14D — Trading Journal & Performance Review System API."""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.api.dashboard import require_auth
from app.api.shadow import _STORE as SHADOW_STORE

IST = ZoneInfo("Asia/Kolkata")

router = APIRouter(prefix="/api/v1/journal", tags=["journal"])


class TradeReviewPayload(BaseModel):
    entry_notes: str = ""
    exit_notes: str = ""
    lessons_learned: str = ""
    tags: List[str] = Field(default_factory=list)
    discipline_checks: Dict[str, str] = Field(default_factory=dict)


class TagCreatePayload(BaseModel):
    name: str = Field(..., min_length=1, max_length=40)


class DailyReviewPayload(BaseModel):
    review_date: str
    notes: str = ""
    goals: str = ""


class WeeklyReviewPayload(BaseModel):
    week_label: str
    notes: str = ""
    goals: str = ""


class JournalStore:
    def __init__(self) -> None:
        self.reviews: Dict[str, Dict[str, Any]] = {}
        self.tags: Dict[str, str] = {
            "trend": "Trend Following",
            "breakout": "Breakout",
            "good_exec": "Good Execution",
            "rule_violation": "Rule Violation",
        }
        self.daily_reviews: List[Dict[str, Any]] = []
        self.weekly_reviews: List[Dict[str, Any]] = []

    def get_trades(self, mode: str) -> List[Dict[str, Any]]:
        if mode != "SHADOW":
            return []
        trades = []
        for rec in SHADOW_STORE.execution_records:
            tid = rec.get("fill_id") or rec.get("signal_id")
            rev = self.reviews.get(tid, {})
            trades.append(
                {
                    "trade_id": tid,
                    "mode": "SHADOW",
                    "symbol": rec["symbol"],
                    "side": rec["side"],
                    "quantity": rec["quantity"],
                    "entry_price": rec["simulated_fill_price"],
                    "net_pnl": "0.00",
                    "timestamp": rec["timestamp"],
                    "reviewed": tid in self.reviews,
                    "review": rev,
                }
            )
        return trades


_JSTORE = JournalStore()


@router.get("/summary", dependencies=[Depends(require_auth)])
async def get_journal_summary(
    mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$"),
) -> Dict[str, Any]:
    trades = _JSTORE.get_trades(mode)
    reviewed = sum(1 for t in trades if t["reviewed"])
    return {
        "mode": mode,
        "total_trades": len(trades),
        "reviewed_trades": reviewed,
        "unreviewed_trades": len(trades) - reviewed,
        "winning_trades": 0,
        "losing_trades": 0,
        "win_rate_pct": "0.00",
        "net_realized_pnl": "0.00",
        "live_trading_enabled": False,
        "timezone": "Asia/Kolkata",
    }


@router.get("/trades", dependencies=[Depends(require_auth)])
async def list_journal_trades(
    mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$"),
) -> Dict[str, Any]:
    trades = _JSTORE.get_trades(mode)
    return {"mode": mode, "trades": trades, "count": len(trades)}


@router.get("/trades/{trade_id}", dependencies=[Depends(require_auth)])
async def get_journal_trade(
    trade_id: str,
    mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$"),
) -> Dict[str, Any]:
    for t in _JSTORE.get_trades(mode):
        if t["trade_id"] == trade_id:
            return {"trade": t}
    raise HTTPException(status_code=404, detail=f"Trade {trade_id} not found")


@router.put("/trades/{trade_id}/review", dependencies=[Depends(require_auth)])
async def save_trade_review(trade_id: str, payload: TradeReviewPayload) -> Dict[str, Any]:
    _JSTORE.reviews[trade_id] = {
        "entry_notes": payload.entry_notes,
        "exit_notes": payload.exit_notes,
        "lessons_learned": payload.lessons_learned,
        "tags": payload.tags,
        "discipline_checks": payload.discipline_checks,
        "updated_at": datetime.now(IST).isoformat(),
    }
    return {"status": "saved", "trade_id": trade_id, "review": _JSTORE.reviews[trade_id]}


@router.get("/tags", dependencies=[Depends(require_auth)])
async def list_tags() -> Dict[str, Any]:
    return {"tags": [{"id": k, "name": v} for k, v in _JSTORE.tags.items()]}


@router.post("/tags", dependencies=[Depends(require_auth)])
async def create_tag(payload: TagCreatePayload) -> Dict[str, Any]:
    tid = f"tag-{uuid.uuid4().hex[:6]}"
    _JSTORE.tags[tid] = payload.name
    return {"id": tid, "name": payload.name}


@router.delete("/tags/{tag_id}", dependencies=[Depends(require_auth)])
async def delete_tag(tag_id: str) -> Dict[str, Any]:
    _JSTORE.tags.pop(tag_id, None)
    return {"status": "deleted", "id": tag_id}


@router.get("/strategies", dependencies=[Depends(require_auth)])
async def journal_strategy_analysis(mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$")) -> Dict[str, Any]:
    return {"mode": mode, "strategies": []}


@router.get("/instruments", dependencies=[Depends(require_auth)])
async def journal_instrument_analysis(mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$")) -> Dict[str, Any]:
    return {"mode": mode, "instruments": []}


@router.get("/daily-reviews", dependencies=[Depends(require_auth)])
async def list_daily_reviews() -> Dict[str, Any]:
    return {"reviews": _JSTORE.daily_reviews}


@router.post("/daily-reviews", dependencies=[Depends(require_auth)])
async def create_daily_review(payload: DailyReviewPayload) -> Dict[str, Any]:
    rec = {
        "id": f"DREV-{uuid.uuid4().hex[:6].upper()}",
        "review_date": payload.review_date,
        "notes": payload.notes,
        "goals": payload.goals,
        "created_at": datetime.now(IST).isoformat(),
    }
    _JSTORE.daily_reviews.append(rec)
    return {"status": "created", "review": rec}


@router.get("/weekly-reviews", dependencies=[Depends(require_auth)])
async def list_weekly_reviews() -> Dict[str, Any]:
    return {"reviews": _JSTORE.weekly_reviews}


@router.post("/weekly-reviews", dependencies=[Depends(require_auth)])
async def create_weekly_review(payload: WeeklyReviewPayload) -> Dict[str, Any]:
    rec = {
        "id": f"WREV-{uuid.uuid4().hex[:6].upper()}",
        "week_label": payload.week_label,
        "notes": payload.notes,
        "goals": payload.goals,
        "created_at": datetime.now(IST).isoformat(),
    }
    _JSTORE.weekly_reviews.append(rec)
    return {"status": "created", "review": rec}


@router.get("/export", dependencies=[Depends(require_auth)])
async def export_journal_csv(mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$")) -> Dict[str, Any]:
    trades = _JSTORE.get_trades(mode)
    lines = ["trade_id,mode,symbol,side,quantity,entry_price,net_pnl,reviewed,timestamp"]
    for t in trades:
        lines.append(
            f"{t['trade_id']},{t['mode']},{t['symbol']},{t['side']},{t['quantity']},{t['entry_price']},{t['net_pnl']},{t['reviewed']},{t['timestamp']}"
        )
    return {"mode": mode, "format": "csv", "content": "\n".join(lines)}
