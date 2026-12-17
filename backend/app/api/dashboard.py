import os
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, WebSocket, WebSocketDisconnect

load_dotenv()
from pydantic import BaseModel
from app.core.security import LoginRateLimiter, SessionManager, verify_password
from app.core.telegram import send_telegram_alert
from app.risk.manager import RiskManager
from app.services.orchestrator import PaperTradingOrchestrator

router = APIRouter()
risk_manager = RiskManager()
orchestrator = PaperTradingOrchestrator()
session_manager = SessionManager()
rate_limiter = LoginRateLimiter()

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


def require_auth(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    token = authorization.removeprefix("Bearer ").strip()
    if not session_manager.validate_session(token):
        raise HTTPException(status_code=401, detail="Invalid or expired session token")
    return token


@router.post("/api/auth/login")
def password_login(req: PasswordLoginRequest, request: Request) -> dict:
    client_ip = request.client.host if request.client else "unknown"
    if rate_limiter.is_locked(client_ip):
        raise HTTPException(status_code=429, detail="Too many failed login attempts. Try again later.")

    pwd_hash = os.getenv("DASHBOARD_PASSWORD_HASH", "")
    if not pwd_hash or not verify_password(req.password, pwd_hash):
        rate_limiter.record_failure(client_ip)
        raise HTTPException(status_code=401, detail="Invalid credentials")

    totp_secret = os.getenv("DASHBOARD_TOTP_SECRET", "")
    if totp_secret:
        import pyotp
        if not req.totp or not pyotp.TOTP(totp_secret).verify(req.totp):
            rate_limiter.record_failure(client_ip)
            raise HTTPException(status_code=401, detail="Invalid credentials")

    rate_limiter.reset(client_ip)
    token = session_manager.create_session()
    return {"authenticated": True, "token": token}


@router.post("/api/auth/logout")
def logout(token: str = Depends(require_auth)) -> dict:
    session_manager.revoke_session(token)
    return {"logged_out": True}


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
    if not session_manager.validate_session(token):
        await ws.close(code=1008)
        return
    await ws.accept()
    try:
        await ws.send_json(dashboard_state)
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
