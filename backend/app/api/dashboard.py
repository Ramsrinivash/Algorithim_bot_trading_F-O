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
    if os.getenv("DEV_BYPASS_AUTH", "false").lower() == "true":
        token = session_manager.create_session()
        return {"authenticated": True, "token": token}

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
    lot_size = dashboard_state["lot_size"]
    clamped_sl = round(min(max(1.0, req.sl_points), 200.0), 1)
    clamped_target = round(min(max(1.0, req.target_points), 200.0), 1)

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
        from datetime import datetime
        from zoneinfo import ZoneInfo
        from app.api.health import broker

        candles = []
        if broker.is_session_valid() and broker.client:
            try:
                now_ist = datetime.now(ZoneInfo("Asia/Kolkata"))
                resp = broker.client.getCandleData(
                    {
                        "exchange": "NSE",
                        "symboltoken": "99926000",
                        "interval": "FIVE_MINUTE",
                        "fromdate": now_ist.replace(hour=9, minute=15).strftime("%Y-%m-%d %H:%M"),
                        "todate": now_ist.strftime("%Y-%m-%d %H:%M"),
                    }
                )
                if isinstance(resp, dict) and resp.get("status") and resp.get("data"):
                    for c in resp["data"]:
                        ts_epoch = int(datetime.fromisoformat(c[0]).timestamp()) + 19800
                        candles.append({"time": ts_epoch, "open": c[1], "high": c[2], "low": c[3], "close": c[4]})
            except Exception:
                pass

        payload = {**dashboard_state, "candles": candles}
        await ws.send_json(payload)
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass


@router.get("/api/v1/dashboard/summary", dependencies=[Depends(require_auth)])
def dashboard_summary() -> dict:
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from app.api.health import broker

    cap = orchestrator.simulator.capital
    loss_limit = orchestrator.risk_engine.config.max_daily_loss
    loss_used_pct = float(
        min(100.0, max(0.0, (float(-cap.realized_pnl) / float(loss_limit)) * 100.0))
    ) if loss_limit > 0 else 0.0

    return {
        "mode": "PAPER",
        "broker_connected": broker.is_session_valid(),
        "initial_capital": str(cap.initial_capital),
        "available_balance": str(cap.available_capital),
        "used_margin": str(cap.used_margin),
        "free_margin": str(cap.available_capital),
        "realized_pnl": str(cap.realized_pnl),
        "unrealized_pnl": "0.00",
        "net_pnl": str(cap.realized_pnl),
        "open_positions": orchestrator.risk_engine.open_positions,
        "daily_loss_utilization_pct": round(loss_used_pct, 2),
        "timestamp": datetime.now(ZoneInfo("Asia/Kolkata")).isoformat(),
    }


@router.get("/api/v1/dashboard/market-overview", dependencies=[Depends(require_auth)])
def dashboard_market_overview() -> dict:
    from app.api.health import broker

    indices = [
        {"name": "NIFTY 50", "exchange": "NSE", "symbol": "Nifty 50", "token": "99926000"},
        {"name": "BANKNIFTY", "exchange": "NSE", "symbol": "Nifty Bank", "token": "99926009"},
        {"name": "FINNIFTY", "exchange": "NSE", "symbol": "Nifty Fin Service", "token": "99926037"},
        {"name": "SENSEX", "exchange": "BSE", "symbol": "SENSEX", "token": "99919000"},
    ]
    cards = []
    for idx in indices:
        ltp = open_p = high_p = low_p = close_p = chg = chg_pct = None
        if broker.is_session_valid() and broker.client:
            try:
                resp = broker.client.ltpData(idx["exchange"], idx["symbol"], idx["token"])
                if isinstance(resp, dict) and resp.get("status") and resp.get("data"):
                    d = resp["data"]
                    ltp = float(d.get("ltp", 0))
                    close_p = float(d.get("close", 0))
                    open_p = d.get("open")
                    high_p = d.get("high")
                    low_p = d.get("low")
                    if close_p > 0:
                        chg = round(ltp - close_p, 2)
                        chg_pct = round((chg / close_p) * 100, 2)
            except Exception:
                pass
        cards.append(
            {
                "name": idx["name"],
                "ltp": ltp,
                "change": chg,
                "change_pct": chg_pct,
                "open": open_p,
                "high": high_p,
                "low": low_p,
                "prev_close": close_p,
            }
        )
    return {"connected": broker.is_session_valid(), "items": cards}


@router.get("/api/v1/dashboard/risk-status", dependencies=[Depends(require_auth)])
def dashboard_risk_status() -> dict:
    cfg = orchestrator.risk_engine.config
    return {
        "daily_loss_limit": str(cfg.max_daily_loss),
        "max_positions": cfg.max_open_positions,
        "current_positions": orchestrator.risk_engine.open_positions,
        "emergency_stop": orchestrator.risk_engine.emergency_stop_active,
        "daily_trading_lock": orchestrator.risk_engine.daily_trading_lock,
    }


@router.get("/api/v1/dashboard/recent-orders", dependencies=[Depends(require_auth)])
def dashboard_recent_orders() -> dict:
    orders = [
        {
            "order_id": o.order_id,
            "symbol": o.symbol,
            "side": o.side,
            "quantity": o.quantity,
            "order_type": o.order_type,
            "status": o.status,
            "avg_fill_price": str(o.avg_fill_price),
        }
        for o in list(orchestrator.simulator.orders.values())[-10:]
    ]
    return {"items": orders}


@router.get("/api/v1/dashboard/positions", dependencies=[Depends(require_auth)])
def dashboard_positions() -> dict:
    return {"items": []}


@router.get("/api/v1/dashboard/performance", dependencies=[Depends(require_auth)])
def dashboard_performance() -> dict:
    return {
        "total_trades": len(orchestrator.trades_log),
        "realized_pnl": str(orchestrator.simulator.capital.realized_pnl),
        "trades": orchestrator.trades_log,
    }
