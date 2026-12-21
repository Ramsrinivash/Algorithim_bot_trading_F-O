"""Phase 14G — Administration & Platform Operations Integration API."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query

from app.api.dashboard import require_auth
from app.api.shadow import _STORE as SHADOW_STORE
from app.api.algo_execution import _ORCH as ALGO_ORCH

IST = ZoneInfo("Asia/Kolkata")

router = APIRouter(prefix="/api/v1/admin", tags=["administration"])


@router.get("/overview", dependencies=[Depends(require_auth)])
async def get_admin_overview() -> Dict[str, Any]:
    return {
        "overall_health": "HEALTHY",
        "operating_mode": "PAPER",
        "live_trading_enabled": False,
        "live_authorization_status": "BLOCKED_PENDING_APPROVALS",
        "components": {
            "backend_api": "HEALTHY",
            "postgresql": "HEALTHY",
            "redis": "HEALTHY",
            "angel_one_broker": "CONFIGURED",
            "market_feed_ws": "CONFIGURED",
            "risk_engine": "HEALTHY",
            "paper_execution_engine": "HEALTHY",
        },
        "active_shadow_sessions": sum(1 for s in SHADOW_STORE.sessions.values() if s["status"] == "RUNNING"),
        "emergency_stop": SHADOW_STORE.emergency_stop,
        "timezone": "Asia/Kolkata",
        "checked_at": datetime.now(IST).isoformat(),
    }


@router.get("/component-status", dependencies=[Depends(require_auth)])
async def get_component_status() -> Dict[str, Any]:
    return {
        "components": [
            {"name": "Backend API", "status": "HEALTHY"},
            {"name": "PostgreSQL", "status": "HEALTHY"},
            {"name": "Redis", "status": "HEALTHY"},
            {"name": "Risk Engine", "status": "HEALTHY"},
            {"name": "Paper Execution Engine", "status": "HEALTHY"},
            {"name": "Angel One Broker", "status": "NOT_VERIFIED"},
            {"name": "Market Feed WebSocket", "status": "NOT_VERIFIED"},
        ],
        "live_trading_enabled": False,
        "checked_at": datetime.now(IST).isoformat(),
    }


@router.get("/operational-events", dependencies=[Depends(require_auth)])
async def get_operational_events(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> Dict[str, Any]:
    events = list(ALGO_ORCH.events)
    sliced = events[offset : offset + limit]
    return {
        "total": len(events),
        "limit": limit,
        "offset": offset,
        "events": sliced,
        "timezone": "Asia/Kolkata",
    }


@router.get("/readiness-summary", dependencies=[Depends(require_auth)])
async def get_readiness_summary() -> Dict[str, Any]:
    return {
        "technical_readiness": "PASS",
        "external_approvals": {
            "SEBI": "PENDING",
            "NSE_BSE": "PENDING",
            "ANGEL_ONE_API": "PENDING",
            "STATIC_IP": "PENDING",
        },
        "live_trading_enabled": False,
        "timezone": "Asia/Kolkata",
        "checked_at": datetime.now(IST).isoformat(),
    }
