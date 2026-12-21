"""Phase 14F — Settings & User Configuration Management API."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.api.dashboard import require_auth

IST = ZoneInfo("Asia/Kolkata")

router = APIRouter(prefix="/api/v1/settings", tags=["settings"])


class GeneralSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    app_name: str = Field(default="F&O Algo Trader", min_length=1, max_length=60)
    timezone: Literal["Asia/Kolkata"] = "Asia/Kolkata"
    date_format: Literal["DD-MM-YYYY", "YYYY-MM-DD"] = "DD-MM-YYYY"
    time_format: Literal["24h", "12h"] = "24h"
    default_landing_page: str = Field(default="Dashboard", min_length=1, max_length=40)
    confirm_destructive_actions: bool = True
    dashboard_refresh_seconds: int = Field(default=5, ge=2, le=60)


class TradingSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    default_execution_mode: Literal["PAPER"] = "PAPER"
    default_product_type: Literal["MIS", "NRML"] = "MIS"
    default_order_variety: Literal["MARKET", "LIMIT"] = "LIMIT"
    confirm_orders: bool = True
    default_chart_timeframe: Literal["1m", "3m", "5m", "15m"] = "5m"


class MarketDataSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    default_exchange: Literal["NSE", "BSE", "NFO", "BFO"] = "NFO"
    default_market_watch: str = "NIFTY"
    chart_timeframe: Literal["1m", "3m", "5m", "15m"] = "5m"
    refresh_interval_ms: int = Field(default=1000, ge=500, le=10000)
    stale_data_warning: bool = True


class NotificationSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order_updates: bool = True
    trade_fills: bool = True
    strategy_signals: bool = True
    risk_warnings: bool = True
    daily_loss_warnings: bool = True
    drawdown_warnings: bool = True
    kill_switch_alerts: bool = True
    broker_connectivity: bool = True
    market_feed_warnings: bool = True
    system_errors: bool = True
    sound_enabled: bool = False
    browser_notifications: bool = False


class DisplaySettings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    theme: Literal["dark", "light", "system"] = "dark"
    density: Literal["compact", "comfortable"] = "comfortable"
    table_page_size: int = Field(default=25, ge=10, le=100)


class SecuritySettings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_timeout_minutes: int = Field(default=720, ge=15, le=1440)
    auto_logout: bool = False
    confirm_sensitive_actions: bool = True


class ResetDefaultsPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirm: bool = False


class SettingsStore:
    def __init__(self) -> None:
        self.reset()
        self.history: List[Dict[str, Any]] = []

    def reset(self) -> None:
        self.general = GeneralSettings()
        self.trading = TradingSettings()
        self.market_data = MarketDataSettings()
        self.notifications = NotificationSettings()
        self.display = DisplaySettings()
        self.security = SecuritySettings()

    def record_change(self, category: str, prev: Dict[str, Any], new: Dict[str, Any]) -> None:
        now = datetime.now(IST).isoformat()
        for k, v in new.items():
            if prev.get(k) != v:
                self.history.append(
                    {
                        "category": category,
                        "setting": k,
                        "previous_value": str(prev.get(k)),
                        "new_value": str(v),
                        "changed_at": now,
                    }
                )


_SETTINGS = SettingsStore()


@router.get("/", dependencies=[Depends(require_auth)])
async def get_all_settings() -> Dict[str, Any]:
    return {
        "general": _SETTINGS.general.model_dump(),
        "trading": _SETTINGS.trading.model_dump(),
        "market_data": _SETTINGS.market_data.model_dump(),
        "notifications": _SETTINGS.notifications.model_dump(),
        "display": _SETTINGS.display.model_dump(),
        "security": _SETTINGS.security.model_dump(),
        "live_trading_enabled": False,
        "timezone": "Asia/Kolkata",
    }


@router.get("/general", dependencies=[Depends(require_auth)])
async def get_general() -> Dict[str, Any]:
    return _SETTINGS.general.model_dump()


@router.put("/general", dependencies=[Depends(require_auth)])
async def put_general(payload: GeneralSettings) -> Dict[str, Any]:
    prev = _SETTINGS.general.model_dump()
    _SETTINGS.general = payload
    _SETTINGS.record_change("general", prev, payload.model_dump())
    return payload.model_dump()


@router.get("/trading", dependencies=[Depends(require_auth)])
async def get_trading() -> Dict[str, Any]:
    return _SETTINGS.trading.model_dump()


@router.put("/trading", dependencies=[Depends(require_auth)])
async def put_trading(payload: TradingSettings) -> Dict[str, Any]:
    prev = _SETTINGS.trading.model_dump()
    _SETTINGS.trading = payload
    _SETTINGS.record_change("trading", prev, payload.model_dump())
    return payload.model_dump()


@router.get("/market-data", dependencies=[Depends(require_auth)])
async def get_market_data() -> Dict[str, Any]:
    return _SETTINGS.market_data.model_dump()


@router.put("/market-data", dependencies=[Depends(require_auth)])
async def put_market_data(payload: MarketDataSettings) -> Dict[str, Any]:
    prev = _SETTINGS.market_data.model_dump()
    _SETTINGS.market_data = payload
    _SETTINGS.record_change("market_data", prev, payload.model_dump())
    return payload.model_dump()


@router.get("/notifications", dependencies=[Depends(require_auth)])
async def get_notifications() -> Dict[str, Any]:
    return _SETTINGS.notifications.model_dump()


@router.put("/notifications", dependencies=[Depends(require_auth)])
async def put_notifications(payload: NotificationSettings) -> Dict[str, Any]:
    prev = _SETTINGS.notifications.model_dump()
    _SETTINGS.notifications = payload
    _SETTINGS.record_change("notifications", prev, payload.model_dump())
    return payload.model_dump()


@router.get("/display", dependencies=[Depends(require_auth)])
async def get_display() -> Dict[str, Any]:
    return _SETTINGS.display.model_dump()


@router.put("/display", dependencies=[Depends(require_auth)])
async def put_display(payload: DisplaySettings) -> Dict[str, Any]:
    prev = _SETTINGS.display.model_dump()
    _SETTINGS.display = payload
    _SETTINGS.record_change("display", prev, payload.model_dump())
    return payload.model_dump()


@router.get("/security", dependencies=[Depends(require_auth)])
async def get_security() -> Dict[str, Any]:
    return {**_SETTINGS.security.model_dump(), "authenticated": True}


@router.put("/security", dependencies=[Depends(require_auth)])
async def put_security(payload: SecuritySettings) -> Dict[str, Any]:
    prev = _SETTINGS.security.model_dump()
    _SETTINGS.security = payload
    _SETTINGS.record_change("security", prev, payload.model_dump())
    return {**payload.model_dump(), "authenticated": True}


@router.get("/history", dependencies=[Depends(require_auth)])
async def get_settings_history() -> Dict[str, Any]:
    return {"history": _SETTINGS.history[-100:]}


@router.post("/reset-defaults", dependencies=[Depends(require_auth)])
async def reset_defaults(payload: ResetDefaultsPayload) -> Dict[str, Any]:
    if not payload.confirm:
        raise HTTPException(status_code=400, detail="Explicit confirmation required to reset defaults")
    _SETTINGS.reset()
    _SETTINGS.history.append(
        {
            "category": "system",
            "setting": "reset_defaults",
            "previous_value": "custom",
            "new_value": "defaults",
            "changed_at": datetime.now(IST).isoformat(),
        }
    )
    return {"status": "reset", "default_execution_mode": "PAPER", "live_trading_enabled": False}
