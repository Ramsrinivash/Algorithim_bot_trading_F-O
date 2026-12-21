from decimal import Decimal
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.api.dashboard import orchestrator, require_auth

router = APIRouter(prefix="/api/v1", dependencies=[Depends(require_auth)])
_IDEMPOTENCY_MAP: dict[str, dict] = {}


class PaperOrderCreate(BaseModel):
    client_order_id: str = Field(min_length=2, max_length=64)
    symbol: str
    side: Literal["BUY", "SELL"]
    order_type: Literal["MARKET", "LIMIT", "SL", "SL-M"] = "MARKET"
    quantity: int = Field(gt=0)
    lot_size: int = Field(gt=0)
    bid: Decimal = Field(gt=Decimal("0"))
    ask: Decimal = Field(gt=Decimal("0"))
    limit_price: Decimal | None = None
    trigger_price: Decimal | None = None


class PaperOrderModify(BaseModel):
    limit_price: Decimal | None = None
    trigger_price: Decimal | None = None


def _serialize_order(o) -> dict:
    return {
        "order_id": o.order_id,
        "symbol": o.symbol,
        "side": o.side,
        "order_type": o.order_type,
        "quantity": o.quantity,
        "lot_size": o.lot_size,
        "limit_price": str(o.limit_price) if o.limit_price is not None else None,
        "trigger_price": str(o.trigger_price) if o.trigger_price is not None else None,
        "status": o.status,
        "filled_qty": o.filled_qty,
        "avg_fill_price": str(o.avg_fill_price),
        "charges": str(o.charges),
        "reason": o.reason,
        "timestamp": o.timestamp.isoformat() if o.timestamp else None,
    }


@router.get("/orders/summary")
def orders_summary() -> dict:
    all_orders = list(orchestrator.simulator.orders.values())
    return {
        "mode": "PAPER",
        "total": len(all_orders),
        "filled": sum(1 for o in all_orders if o.status == "FILLED"),
        "cancelled": sum(1 for o in all_orders if o.status == "CANCELLED"),
        "rejected": sum(1 for o in all_orders if o.status == "REJECTED"),
    }


@router.post("/orders")
def create_paper_order(req: PaperOrderCreate) -> dict:
    if req.client_order_id in _IDEMPOTENCY_MAP:
        return _IDEMPOTENCY_MAP[req.client_order_id]

    order_val = (req.ask if req.side == "BUY" else req.bid) * Decimal(req.quantity)
    allowed, risk_reason = orchestrator.risk_engine.validate_order(req.client_order_id, order_val)
    if not allowed:
        raise HTTPException(status_code=400, detail=f"Risk rejected: {risk_reason}")

    sim_order = orchestrator.simulator.place_order(
        symbol=req.symbol,
        side=req.side,
        order_type=req.order_type,
        quantity=req.quantity,
        lot_size=req.lot_size,
        bid=req.bid,
        ask=req.ask,
        limit_price=req.limit_price,
        trigger_price=req.trigger_price,
    )
    res = _serialize_order(sim_order)
    _IDEMPOTENCY_MAP[req.client_order_id] = res
    return res


@router.get("/orders/{oid}")
def get_paper_order(oid: str) -> dict:
    if oid not in orchestrator.simulator.orders:
        raise HTTPException(status_code=404, detail="Order not found")
    return _serialize_order(orchestrator.simulator.orders[oid])


@router.put("/orders/{oid}/modify")
def modify_paper_order(oid: str, req: PaperOrderModify) -> dict:
    if oid not in orchestrator.simulator.orders:
        raise HTTPException(status_code=404, detail="Order not found")
    try:
        updated = orchestrator.simulator.modify_order(oid, req.limit_price, req.trigger_price)
        return _serialize_order(updated)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/orders/{oid}/cancel")
def cancel_paper_order(oid: str) -> dict:
    if oid not in orchestrator.simulator.orders:
        raise HTTPException(status_code=404, detail="Order not found")
    try:
        cancelled = orchestrator.simulator.cancel_order(oid)
        return _serialize_order(cancelled)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/trades")
def list_paper_trades(limit: int = Query(default=20, ge=1, le=100)) -> dict:
    return {"mode": "PAPER", "items": orchestrator.trades_log[-limit:]}
