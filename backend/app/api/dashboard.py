import os
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from app.core.database import check_database_health
from app.core.telegram import send_telegram_alert
from app.risk.manager import RiskManager

router = APIRouter()
risk_manager = RiskManager()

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


class SlTargetRequest(BaseModel):
    sl_points: float
    target_points: float


@router.post("/api/auth/login")
def password_login(req: PasswordLoginRequest) -> dict:
    expected = os.getenv("DASHBOARD_PASSWORD", "admin123")
    if req.password != expected:
        raise HTTPException(status_code=401, detail="Invalid password")
    return {"authenticated": True}


@router.post("/api/risk/sl-target")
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


@router.post("/api/kill-switch")
def trigger_kill_switch() -> dict:
    dashboard_state["kill_switch"] = True
    send_telegram_alert("KILL SWITCH TRIGGERED: All paper positions squared off, new entries blocked.")
    return {"kill_switch": True}


@router.websocket("/ws/dashboard")
async def ws_dashboard(ws: WebSocket):
    await ws.accept()
    try:
        await ws.send_json(dashboard_state)
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
