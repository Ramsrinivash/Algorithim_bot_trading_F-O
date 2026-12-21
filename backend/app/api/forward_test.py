from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.api.dashboard import require_auth
from app.strategy.forward_test import ForwardTestTracker

IST = ZoneInfo("Asia/Kolkata")
router = APIRouter(prefix="/api/v1/forward-test", dependencies=[Depends(require_auth)])
tracker = ForwardTestTracker()

_TESTS: dict[str, dict] = {}
_SEQ = 0


class ForwardTestCreate(BaseModel):
    strategy_name: str = "ORB + VWAP"
    underlying: str = "NIFTY"
    duration_days: int = Field(default=30, ge=1, le=90)
    initial_capital: Decimal = Field(default=Decimal("50000.00"), gt=Decimal("0"))


@router.get("/summary")
def get_forward_test_summary() -> dict:
    return tracker.get_summary()


@router.get("")
def list_forward_tests() -> dict:
    return {"items": list(_TESTS.values())}


@router.post("")
def create_forward_test(req: ForwardTestCreate) -> dict:
    global _SEQ
    _SEQ += 1
    fid = f"ft-{_SEQ}"
    item = {
        "id": fid,
        "strategy_name": req.strategy_name,
        "underlying": req.underlying.upper(),
        "duration_days": req.duration_days,
        "initial_capital": str(req.initial_capital),
        "current_capital": str(req.initial_capital),
        "status": "CREATED",
        "mode": "PAPER",
        "created_at": datetime.now(IST).isoformat(),
    }
    _TESTS[fid] = item
    return item


@router.post("/{fid}/start")
def start_forward_test(fid: str) -> dict:
    if fid not in _TESTS:
        raise HTTPException(status_code=404, detail="Forward test not found")
    _TESTS[fid]["status"] = "RUNNING"
    return _TESTS[fid]


@router.post("/{fid}/pause")
def pause_forward_test(fid: str) -> dict:
    if fid not in _TESTS:
        raise HTTPException(status_code=404, detail="Forward test not found")
    _TESTS[fid]["status"] = "PAUSED"
    return _TESTS[fid]


@router.post("/{fid}/resume")
def resume_forward_test(fid: str) -> dict:
    if fid not in _TESTS:
        raise HTTPException(status_code=404, detail="Forward test not found")
    _TESTS[fid]["status"] = "RUNNING"
    return _TESTS[fid]


@router.post("/{fid}/stop")
def stop_forward_test(fid: str) -> dict:
    if fid not in _TESTS:
        raise HTTPException(status_code=404, detail="Forward test not found")
    _TESTS[fid]["status"] = "STOPPED"
    return _TESTS[fid]


@router.get("/{fid}/export")
def export_forward_test_csv(fid: str) -> Response:
    if fid not in _TESTS:
        raise HTTPException(status_code=404, detail="Forward test not found")
    t = _TESTS[fid]
    csv_text = (
        "id,strategy,underlying,duration_days,initial_capital,current_capital,status,mode\n"
        f"{t['id']},{t['strategy_name']},{t['underlying']},{t['duration_days']},"
        f"{t['initial_capital']},{t['current_capital']},{t['status']},{t['mode']}\n"
    )
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={fid}.csv"},
    )
