import os
import secrets
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, Header, HTTPException, Query, WebSocket, WebSocketDisconnect

load_dotenv()
from pydantic import BaseModel
from app.core.database import check_database_health
from app.core.telegram import send_telegram_alert
from app.risk.manager import RiskManager
from app.services.orchestrator import PaperTradingOrchestrator

router = APIRouter()
risk_manager = RiskManager()
orchestrator = PaperTradingOrchestrator()
_ACTIVE_TOKENS: set[str] = set()

# Live dashboard state (PAPER mode only)
dashboard_state = {
    "mode": "PAPER",
    "connected": True,
    "daily_pnl": risk_manager.realized_pnl,
    "kill_switch": False,
    "sl_points": risk_manager.nifty_sl_points,
    "target_points": risk_manager.nifty_target_points,
    "lot_size": 75,
    "daily_loss_limit": risk_manager.daily_loss_limit,
    "signal": None,
    "signal_reason": "Waiting for 9:15-9:30 range",
    "strike": None,
    "range_high": None,
    "range_low": None,
    "vwap": None,
    "trades": [],
}


class PasswordLoginRequest(BaseModel):
    password: str
    totp: str = ""


class SlTargetRequest(BaseModel):
    sl_points: float
    target_points: float


def require_auth(authorization: str | None = Header(default=None)) -> None:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    token = authorization.removeprefix("Bearer ").strip()
    if token not in _ACTIVE_TOKENS:
        raise HTTPException(status_code=401, detail="Invalid or expired session token")


@router.post("/api/auth/login")
def password_login(req: PasswordLoginRequest) -> dict:
    expected = os.getenv("DASHBOARD_PASSWORD", "admin123")
    if req.password != expected:
        raise HTTPException(status_code=401, detail="Invalid password")
    totp_secret = os.getenv("DASHBOARD_TOTP_SECRET", "")
    if totp_secret:
        import pyotp
        if not req.totp or not pyotp.TOTP(totp_secret).verify(req.totp):
            raise HTTPException(status_code=401, detail="Invalid 2FA code")
    token = secrets.token_urlsafe(32)
    _ACTIVE_TOKENS.add(token)
    return {"authenticated": True, "token": token}


@router.post("/api/risk/sl-target", dependencies=[Depends(require_auth)])
def update_sl_target(req: SlTargetRequest) -> dict:
    # Clamp SL so (SL * lot_size + charges + slippage) cannot bypass daily loss limit
    lot_size = dashboard_state["lot_size"]
    max_sl = max(1.0, (dashboard_state["daily_loss_limit"] - 110.0) / lot_size)
    clamped_sl = round(min(max(1.0, req.sl_points), max_sl), 1)
    clamped_target = round(max(1.0, req.target_points), 1)

    dashboard_state["sl_points"] = clamped_sl
    dashboard_state["target_points"] = clamped_target
    return {
        "sl_points": clamped_sl,
        "target_points": clamped_target,
        "expected_loss": round(clamped_sl * lot_size, 2),
        "expected_profit": round(clamped_target * lot_size, 2),
    }


@router.post("/api/kill-switch", dependencies=[Depends(require_auth)])
def trigger_kill_switch() -> dict:
    dashboard_state["kill_switch"] = True
    orchestrator.trigger_emergency_stop()
    send_telegram_alert("KILL SWITCH TRIGGERED: All paper positions squared off, new entries blocked.")
    return {"kill_switch": True}


@router.websocket("/ws/dashboard")
async def ws_dashboard(ws: WebSocket, token: str = Query(default="")):
    if token not in _ACTIVE_TOKENS:
        await ws.close(code=1008)
        return
    await ws.accept()
    try:
        await ws.send_json(dashboard_state)
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
