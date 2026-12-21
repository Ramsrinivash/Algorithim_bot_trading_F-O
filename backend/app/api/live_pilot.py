from datetime import datetime
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, HTTPException

from app.api.dashboard import require_auth

IST = ZoneInfo("Asia/Kolkata")
router = APIRouter(prefix="/api/v1/live-pilot", dependencies=[Depends(require_auth)])

_PILOT_STATE = {
    "state": "PAPER_ONLY",
    "external_approvals": {
        "SEBI": "PENDING",
        "NSE_BSE": "PENDING",
        "ANGEL_ONE_API": "PENDING",
        "STATIC_IP": "PENDING",
    },
    "audit": [],
}


@router.get("/status")
def get_pilot_status() -> dict:
    return {
        "state": _PILOT_STATE["state"],
        "live_enabled": False,
        "external_approvals": _PILOT_STATE["external_approvals"],
    }


@router.get("/readiness")
def get_pilot_readiness() -> dict:
    approvals = _PILOT_STATE["external_approvals"]
    all_verified = all(v == "VERIFIED" for v in approvals.values())
    return {"all_external_verified": all_verified, "external_approvals": approvals}


@router.post("/authorize")
def authorize_pilot() -> dict:
    approvals = _PILOT_STATE["external_approvals"]
    pending = [k for k, v in approvals.items() if v != "VERIFIED"]
    if pending:
        _PILOT_STATE["audit"].append(
            {"event": "AUTHORIZE_BLOCKED", "pending": pending, "at": datetime.now(IST).isoformat()}
        )
        raise HTTPException(
            status_code=400,
            detail=f"Blocked: pending external approvals ({', '.join(pending)}).",
        )
    _PILOT_STATE["state"] = "LIVE_PILOT_APPROVED"
    _PILOT_STATE["audit"].append({"event": "LIVE_PILOT_APPROVED", "at": datetime.now(IST).isoformat()})
    return {"state": _PILOT_STATE["state"]}


@router.post("/revoke")
def revoke_pilot() -> dict:
    _PILOT_STATE["state"] = "LIVE_REVOKED"
    _PILOT_STATE["audit"].append({"event": "LIVE_REVOKED", "at": datetime.now(IST).isoformat()})
    return {"state": _PILOT_STATE["state"]}


@router.post("/emergency-stop")
def pilot_emergency_stop() -> dict:
    _PILOT_STATE["state"] = "LIVE_SUSPENDED"
    _PILOT_STATE["audit"].append({"event": "LIVE_EMERGENCY_STOP", "at": datetime.now(IST).isoformat()})
    return {"state": _PILOT_STATE["state"]}


@router.get("/reconciliation")
def pilot_reconciliation() -> dict:
    return {"discrepancies": [], "status": "NO_LIVE_ORDERS"}


@router.get("/audit")
def pilot_audit() -> dict:
    return {"events": _PILOT_STATE["audit"][-50:]}
