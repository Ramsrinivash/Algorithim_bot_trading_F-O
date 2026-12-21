"""Phase 16 — Unified PAPER / LIVE Trading Mode Manager & Environment Isolation."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.dashboard import require_auth
from app.api.pipeline import _PIPELINE

IST = ZoneInfo("Asia/Kolkata")

router = APIRouter(prefix="/api/v1/trading-mode", tags=["trading-mode-v2"])


class ModeSwitchRequest(BaseModel):
    target_mode: str
    confirm: bool = False
    active_order_in_progress: bool = False


class TradingModeManager:
    def __init__(self) -> None:
        self.current_mode: str = "PAPER"
        self.live_authorized: bool = False
        self.live_order_placement_enabled: bool = False
        self.audit_log: List[Dict[str, Any]] = []

    def record_audit(self, action: str, detail: str) -> None:
        self.audit_log.append(
            {
                "action": action,
                "detail": detail,
                "timestamp": datetime.now(IST).isoformat(),
            }
        )


_MANAGER = TradingModeManager()


@router.get("/manager", dependencies=[Depends(require_auth)])
async def get_mode_manager_state() -> Dict[str, Any]:
    return {
        "current_mode": _MANAGER.current_mode,
        "live_authorized": _MANAGER.live_authorized,
        "live_order_placement_enabled": _MANAGER.live_order_placement_enabled,
        "audit_count": len(_MANAGER.audit_log),
        "timezone": "Asia/Kolkata",
    }


@router.get("/environment-summary", dependencies=[Depends(require_auth)])
async def get_environment_summary() -> Dict[str, Any]:
    if _MANAGER.current_mode == "PAPER":
        return {
            "environment": "PAPER",
            "initial_capital": "50000.00",
            "available_balance": f"{_PIPELINE.paper_capital:.2f}",
            "trades_count": len(_PIPELINE.paper_trades),
            "live_order_placement_enabled": False,
        }
    return {
        "environment": "LIVE",
        "available_balance": "0.00",
        "trades_count": 0,
        "live_order_placement_enabled": False,
    }


@router.post("/switch", dependencies=[Depends(require_auth)])
async def switch_trading_mode(payload: ModeSwitchRequest) -> Dict[str, Any]:
    if payload.target_mode not in ("PAPER", "LIVE"):
        raise HTTPException(status_code=400, detail="Unsupported trading mode")
    if payload.active_order_in_progress:
        raise HTTPException(status_code=409, detail="Cannot switch modes during an active order submission")
    if not payload.confirm:
        raise HTTPException(status_code=400, detail="Explicit confirmation required to switch modes")
    if payload.target_mode == "LIVE" and not _MANAGER.live_authorized:
        _MANAGER.record_audit("LIVE_SWITCH_BLOCKED", "Pending broker/regulatory approvals")
        raise HTTPException(status_code=403, detail="LIVE mode blocked: external approvals and authorization required")
    _MANAGER.current_mode = payload.target_mode
    _MANAGER.record_audit("MODE_SWITCHED", f"Switched to {payload.target_mode}")
    return {"current_mode": _MANAGER.current_mode, "live_order_placement_enabled": False}


@router.get("/audit", dependencies=[Depends(require_auth)])
async def get_mode_audit() -> Dict[str, Any]:
    return {"audit_log": _MANAGER.audit_log[-100:]}
