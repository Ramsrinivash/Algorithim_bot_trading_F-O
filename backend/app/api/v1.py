from fastapi import APIRouter, Depends, Query
from app.api.dashboard import require_auth

router = APIRouter(prefix="/api/v1", dependencies=[Depends(require_auth)])


@router.get("/account")
def get_paper_account() -> dict:
    return {
        "trading_mode": "PAPER",
        "initial_capital": "50000.00",
        "available_capital": "50000.00",
        "realized_pnl": "0.00",
        "unrealized_pnl": "0.00",
    }


@router.get("/orders")
def list_orders(
    status: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict:
    return {"items": [], "limit": limit, "offset": offset, "status_filter": status}


@router.get("/positions")
def list_positions(limit: int = Query(default=20, ge=1, le=100), offset: int = Query(default=0, ge=0)) -> dict:
    return {"items": [], "limit": limit, "offset": offset}


@router.get("/notifications")
def list_notifications(limit: int = Query(default=20, ge=1, le=100), offset: int = Query(default=0, ge=0)) -> dict:
    return {"items": [], "limit": limit, "offset": offset}


@router.get("/audit-logs")
def list_audit_logs(limit: int = Query(default=20, ge=1, le=100), offset: int = Query(default=0, ge=0)) -> dict:
    return {"items": [], "limit": limit, "offset": offset}
