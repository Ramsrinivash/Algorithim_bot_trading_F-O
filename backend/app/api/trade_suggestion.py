"""PAPER-only Trade Suggestion Card API (Decimal math, 30s semi-auto approval)."""
from __future__ import annotations

import os
import uuid
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Literal, Optional
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.dashboard import require_auth

IST = ZoneInfo("Asia/Kolkata")
DISCLAIMER = "Scenario only. Not a prediction or guarantee"
AUTO_APPROVE_PAPER_SIGNALS = os.getenv("AUTO_APPROVE_PAPER_SIGNALS", "true").lower() == "true"

router = APIRouter(prefix="/api/v1/trade-suggestions", tags=["trade-suggestions"])


class ChecklistRule(BaseModel):
    name: Literal["breakout", "vwap", "oi_buildup", "liquidity", "spread"]
    passed: bool
    detail: str


class EvaluateSuggestionRequest(BaseModel):
    symbol: str = Field(..., min_length=1)
    option_type: Literal["CE", "PE"]
    strike: Decimal = Field(..., gt=Decimal("0"))
    expiry: str = Field(..., min_length=1)
    entry_price: Decimal = Field(..., gt=Decimal("0"))
    stop_loss: Decimal = Field(..., gt=Decimal("0"))
    target: Decimal = Field(..., gt=Decimal("0"))
    lot_size: int = Field(default=75, gt=0)
    remaining_daily_loss_budget: Decimal = Field(default=Decimal("1000.00"), ge=Decimal("0"))
    slippage_points: Decimal = Field(default=Decimal("0.50"), ge=Decimal("0"))
    rules: List[ChecklistRule] = Field(..., min_length=1)


class ApproveSuggestionRequest(BaseModel):
    lots: Literal[1, 2, 3] = 1


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def compute_lot_charges(
    turnover: Decimal,
    qty: int,
    slippage_points: Decimal,
    instrument_type: Literal["OPTION", "FUTURE"] = "OPTION",
) -> Dict[str, Decimal]:
    brokerage = Decimal("40.00")  # ₹20 entry + ₹20 exit (PAPER estimate)
    stt_rate = Decimal("0.0015") if instrument_type == "OPTION" else Decimal("0.0005")
    stt = _q2(turnover * stt_rate)
    exchange_fees = _q2(turnover * Decimal("0.00053"))
    gst = _q2((brokerage + exchange_fees) * Decimal("0.18"))
    stamp_duty = _q2((turnover / Decimal("2")) * Decimal("0.00003"))
    slippage = _q2(slippage_points * Decimal(qty) * Decimal("2"))
    total_cost = _q2(brokerage + stt + exchange_fees + gst + stamp_duty + slippage)
    return {
        "brokerage": brokerage,
        "stt": stt,
        "exchange_fees": exchange_fees,
        "gst": gst,
        "stamp_duty": stamp_duty,
        "slippage": slippage,
        "total_cost": total_cost,
    }


def build_lot_table(
    entry: Decimal,
    sl: Decimal,
    target: Decimal,
    lot_size: int,
    remaining_budget: Decimal,
    slippage_points: Decimal,
) -> List[Dict[str, Any]]:
    sl_pts = abs(entry - sl)
    tgt_pts = abs(target - entry)
    rows: List[Dict[str, Any]] = []
    for lots in (1, 2, 3):
        qty = lots * lot_size
        turnover = _q2((entry + target) * Decimal(qty))
        charges = compute_lot_charges(turnover, qty, slippage_points)
        gross_loss = _q2(sl_pts * Decimal(qty))
        gross_profit = _q2(tgt_pts * Decimal(qty))
        net_loss = _q2(gross_loss + charges["total_cost"])
        net_profit = _q2(gross_profit - charges["total_cost"])
        rr = _q2(net_profit / net_loss) if net_loss > 0 else Decimal("0.00")
        blocked = net_loss > remaining_budget
        rows.append(
            {
                "lots": lots,
                "quantity": qty,
                "gross_loss_sl": f"{gross_loss:.2f}",
                "gross_profit_target": f"{gross_profit:.2f}",
                "charges": {k: f"{v:.2f}" for k, v in charges.items()},
                "net_loss_sl": f"{net_loss:.2f}",
                "net_profit_target": f"{net_profit:.2f}",
                "risk_reward_ratio": f"{rr:.2f}",
                "status": "BLOCKED" if blocked else "ALLOWED",
                "block_reason": (
                    f"Net loss at SL (₹{net_loss:.2f}) exceeds remaining daily loss budget (₹{remaining_budget:.2f})"
                    if blocked
                    else None
                ),
            }
        )
    return rows


class SuggestionStore:
    def __init__(self) -> None:
        self.items: Dict[str, Dict[str, Any]] = {}
        self.active_id: Optional[str] = None

    def _expire_if_needed(self, item: Dict[str, Any]) -> Dict[str, Any]:
        if item["status"] == "PENDING":
            expires_at = datetime.fromisoformat(item["expires_at"])
            if datetime.now(IST) >= expires_at:
                item["status"] = "SKIPPED"
                item["skip_reason"] = "Not approved within 30 seconds"
        return item

    def create(self, req: EvaluateSuggestionRequest) -> Dict[str, Any]:
        sid = f"SUG-{uuid.uuid4().hex[:8].upper()}"
        now = datetime.now(IST)
        passed = sum(1 for r in req.rules if r.passed)
        total = len(req.rules)
        lot_table = build_lot_table(
            req.entry_price,
            req.stop_loss,
            req.target,
            req.lot_size,
            req.remaining_daily_loss_budget,
            req.slippage_points,
        )
        card = {
            "id": sid,
            "mode": "PAPER",
            "symbol": req.symbol.upper(),
            "option_type": req.option_type,
            "strike": f"{req.strike:.2f}",
            "expiry": req.expiry,
            "entry_price": f"{req.entry_price:.2f}",
            "stop_loss": f"{req.stop_loss:.2f}",
            "target": f"{req.target:.2f}",
            "checklist_score": f"{passed} / {total}",
            "rules": [r.model_dump() for r in req.rules],
            "lot_table": lot_table,
            "disclaimer": DISCLAIMER,
            "status": "PENDING",
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(seconds=30)).isoformat(),
            "approved_lots": None,
            "live_order_placement_enabled": False,
        }
        self.items[sid] = card
        self.active_id = sid
        # Strictly PAPER-only single-lot auto-approval (LIVE remains permanently disabled)
        if AUTO_APPROVE_PAPER_SIGNALS and lot_table and lot_table[0]["status"] == "ALLOWED":
            card["status"] = "APPROVED"
            card["approved_lots"] = 1
        return card

    def get_active(self) -> Optional[Dict[str, Any]]:
        if not self.active_id or self.active_id not in self.items:
            return None
        return self._expire_if_needed(self.items[self.active_id])

    def approve(self, sid: str, lots: int) -> Dict[str, Any]:
        item = self.items.get(sid)
        if not item:
            raise HTTPException(status_code=404, detail=f"Suggestion {sid} not found")
        self._expire_if_needed(item)
        if item["status"] == "SKIPPED":
            raise HTTPException(status_code=409, detail="Suggestion expired and marked SKIPPED")
        if item["status"] != "PENDING":
            raise HTTPException(status_code=409, detail=f"Suggestion already {item['status']}")
        row = next((r for r in item["lot_table"] if r["lots"] == lots), None)
        if not row:
            raise HTTPException(status_code=400, detail="Unsupported lot count")
        if row["status"] == "BLOCKED":
            raise HTTPException(status_code=403, detail=row["block_reason"])
        item["status"] = "APPROVED"
        item["approved_lots"] = lots
        return item


_SUG_STORE = SuggestionStore()


@router.get("/active", dependencies=[Depends(require_auth)])
async def get_active_suggestion() -> Dict[str, Any]:
    return {"suggestion": _SUG_STORE.get_active(), "disclaimer": DISCLAIMER, "mode": "PAPER"}


@router.post("/evaluate", dependencies=[Depends(require_auth)])
async def evaluate_suggestion(req: EvaluateSuggestionRequest) -> Dict[str, Any]:
    return {"suggestion": _SUG_STORE.create(req)}


@router.post("/{suggestion_id}/approve", dependencies=[Depends(require_auth)])
async def approve_suggestion(suggestion_id: str, payload: ApproveSuggestionRequest) -> Dict[str, Any]:
    return {"suggestion": _SUG_STORE.approve(suggestion_id, payload.lots)}
