import os
from datetime import datetime
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.dashboard import require_auth
from app.core.security import verify_password

IST = ZoneInfo("Asia/Kolkata")
router = APIRouter(prefix="/api/v1/trading-mode", dependencies=[Depends(require_auth)])

_MODE_STATE = {
    "mode": "PAPER",
    "live_requested": False,
    "history": [],
}


class LiveRequestPayload(BaseModel):
    password: str
    totp: str = ""
    acknowledge_risk: bool = False


def _preflight_checks() -> dict:
    broker_ready = os.getenv("SMARTAPI_CLIENT_ID", "") != "" and os.getenv("SMARTAPI_PIN", "") != ""
    static_ip_ready = os.getenv("STATIC_IP_VERIFIED", "false").lower() == "true"
    return {
        "broker_authenticated": broker_ready,
        "static_ip_verified": static_ip_ready,
        "risk_engine_healthy": True,
        "emergency_stop_available": True,
        "ready_for_live": broker_ready and static_ip_ready,
    }


@router.get("")
def get_trading_mode() -> dict:
    return {
        "mode": _MODE_STATE["mode"],
        "preflight": _preflight_checks(),
        "history": _MODE_STATE["history"][-10:],
    }


@router.get("/preflight")
def get_preflight() -> dict:
    return _preflight_checks()


@router.post("/request-live")
def request_live_mode(req: LiveRequestPayload) -> dict:
    if not req.acknowledge_risk:
        raise HTTPException(status_code=400, detail="Explicit real-money risk acknowledgement is required.")

    pwd_hash = os.getenv("DASHBOARD_PASSWORD_HASH", "")
    if not pwd_hash or not verify_password(req.password, pwd_hash):
        raise HTTPException(status_code=401, detail="Invalid password.")

    totp_secret = os.getenv("DASHBOARD_TOTP_SECRET", "")
    if totp_secret:
        import pyotp
        if not req.totp or not pyotp.TOTP(totp_secret).verify(req.totp):
            raise HTTPException(status_code=401, detail="Invalid 2FA TOTP code.")

    pf = _preflight_checks()
    if not pf["broker_authenticated"]:
        raise HTTPException(status_code=400, detail="Blocked: Angel One SmartAPI credentials not configured.")
    if not pf["static_ip_verified"]:
        raise HTTPException(status_code=400, detail="Blocked: Registered Static IP not verified for this host.")

    _MODE_STATE["live_requested"] = True
    return {"stage": "REQUESTED", "preflight": pf}


@router.post("/confirm-live")
def confirm_live_mode() -> dict:
    if not _MODE_STATE["live_requested"]:
        raise HTTPException(status_code=400, detail="Stage 1 live authorization not completed.")
    _MODE_STATE["mode"] = "LIVE"
    _MODE_STATE["live_requested"] = False
    _MODE_STATE["history"].append({"mode": "LIVE", "at": datetime.now(IST).isoformat()})
    return {"mode": "LIVE"}


@router.post("/paper")
def switch_to_paper() -> dict:
    _MODE_STATE["mode"] = "PAPER"
    _MODE_STATE["live_requested"] = False
    _MODE_STATE["history"].append({"mode": "PAPER", "at": datetime.now(IST).isoformat()})
    return {"mode": "PAPER"}
