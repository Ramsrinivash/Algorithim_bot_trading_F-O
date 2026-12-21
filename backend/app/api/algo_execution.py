"""Phase 14C — Algo Execution Control Center & Strategy Orchestration API."""
from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

_STATE_FILE = Path(__file__).resolve().parents[2] / "algo_strategies_state.json"

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.dashboard import require_auth
from app.api.shadow import _STORE as SHADOW_STORE

IST = ZoneInfo("Asia/Kolkata")

router = APIRouter(prefix="/api/v1/algo-execution", tags=["algo-execution"])


class AlgoOrchestratorStore:
    """Authoritative strategy orchestration state (PAPER / SHADOW only, LIVE disabled)."""

    def __init__(self) -> None:
        now = datetime.now(IST).isoformat()
        def _entry(
            sid: str, name: str, stype: str, instruments: List[str], status: str = "DISABLED"
        ) -> Dict[str, Any]:
            return {
                "strategy_id": sid,
                "name": name,
                "strategy_type": stype,
                "instruments": instruments,
                "mode": "PAPER",
                "status": status,
                "last_signal": None,
                "signals_today": 0,
                "approved_signals": 0,
                "rejected_signals": 0,
                "active_orders": 0,
                "open_positions": 0,
                "today_pnl": "0.00",
                "updated_at": now,
            }

        self.strategies: Dict[str, Dict[str, Any]] = {
            # Technical
            "orb_vwap": _entry("orb_vwap", "ORB + VWAP Intraday", "FUTURES_INTRADAY", ["NIFTY"], "ENABLED"),
            "ema_9_21": _entry("ema_9_21", "EMA 9 / 21 Crossover", "TECHNICAL", ["NIFTY"]),
            "ema_20_50": _entry("ema_20_50", "EMA 20 / 50 Trend Pullback", "TECHNICAL", ["NIFTY"]),
            "supertrend_vwap": _entry("supertrend_vwap", "Supertrend + VWAP", "TECHNICAL", ["NIFTY"]),
            "rsi_mean_rev": _entry("rsi_mean_rev", "RSI Mean Reversion", "TECHNICAL", ["NIFTY"]),
            "macd_crossover": _entry("macd_crossover", "MACD Signal Crossover", "TECHNICAL", ["NIFTY"]),
            "bb_breakout": _entry("bb_breakout", "Bollinger Bands Breakout", "TECHNICAL", ["NIFTY"]),
            "pdh_pdl_breakout": _entry("pdh_pdl_breakout", "Previous Day High / Low Breakout", "TECHNICAL", ["NIFTY"]),
            # Futures
            "nifty_fut_trend": _entry("nifty_fut_trend", "NIFTY Futures Trend Following", "FUTURES", ["NIFTY"]),
            "banknifty_fut_mom": _entry("banknifty_fut_mom", "BANKNIFTY Futures Momentum", "FUTURES", ["BANKNIFTY"]),
            "idx_fut_vwap_reclaim": _entry("idx_fut_vwap_reclaim", "Index Futures VWAP Reclaim", "FUTURES", ["NIFTY"]),
            # Options Buying
            "nifty_momentum": _entry("nifty_momentum", "NIFTY Options Momentum", "OPTIONS_BUYING", ["NIFTY"]),
            "banknifty_atm_brk": _entry("banknifty_atm_brk", "BANKNIFTY ATM Call/Put Breakout", "OPTIONS_BUYING", ["BANKNIFTY"]),
            "finnifty_scalper": _entry("finnifty_scalper", "FINNIFTY Intraday Option Scalper", "OPTIONS_BUYING", ["FINNIFTY"]),
            "expiry_gamma_brk": _entry("expiry_gamma_brk", "Expiry-Day Gamma Breakout", "OPTIONS_BUYING", ["NIFTY"]),
            # Options Selling / Hedged Spreads
            "short_straddle_atm": _entry("short_straddle_atm", "Short Straddle (ATM)", "OPTIONS_SELLING", ["NIFTY"]),
            "short_strangle_otm": _entry("short_strangle_otm", "Short Strangle (OTM)", "OPTIONS_SELLING", ["NIFTY"]),
            "iron_condor": _entry("iron_condor", "Iron Condor", "OPTIONS_SELLING", ["NIFTY"]),
            "bull_put_spread": _entry("bull_put_spread", "Bull Put Spread", "OPTIONS_SELLING", ["NIFTY"]),
            "bear_call_spread": _entry("bear_call_spread", "Bear Call Spread", "OPTIONS_SELLING", ["NIFTY"]),
        }
        self.instances: Dict[str, Dict[str, Any]] = {}
        self.signals: List[Dict[str, Any]] = []
        self.events: List[Dict[str, Any]] = []
        self._load_state()

    def _load_state(self) -> None:
        try:
            if not _STATE_FILE.exists():
                return
            data = json.loads(_STATE_FILE.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return
            for sid, saved in data.items():
                if sid in self.strategies and isinstance(saved, dict):
                    status = saved.get("status")
                    if status in ("DISABLED", "ENABLED", "RUNNING", "PAUSED", "STOPPED"):
                        self.strategies[sid]["status"] = status
                    if saved.get("updated_at"):
                        self.strategies[sid]["updated_at"] = saved["updated_at"]
        except Exception:
            pass

    def _save_state(self) -> None:
        try:
            payload = {
                sid: {"status": s["status"], "updated_at": s["updated_at"]}
                for sid, s in self.strategies.items()
            }
            _STATE_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception:
            pass

    def record_event(self, strategy_id: str, event: str, detail: str) -> None:
        self._save_state()
        self.events.append(
            {
                "event_id": f"AEVT-{uuid.uuid4().hex[:8].upper()}",
                "strategy_id": strategy_id,
                "event": event,
                "detail": detail,
                "timestamp": datetime.now(IST).isoformat(),
            }
        )


_ORCH = AlgoOrchestratorStore()


def _get_strategy_or_404(strategy_id: str) -> Dict[str, Any]:
    strat = _ORCH.strategies.get(strategy_id)
    if not strat:
        raise HTTPException(status_code=404, detail=f"Strategy {strategy_id} not found")
    return strat


@router.get("/summary", dependencies=[Depends(require_auth)])
async def get_execution_summary(
    mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$"),
) -> Dict[str, Any]:
    strats = [s for s in _ORCH.strategies.values() if s["mode"] == mode]
    return {
        "mode": mode,
        "live_trading_enabled": False,
        "total_strategies": len(strats),
        "enabled_strategies": sum(1 for s in strats if s["status"] in ("ENABLED", "RUNNING", "PAUSED")),
        "running_strategies": sum(1 for s in strats if s["status"] == "RUNNING"),
        "paused_strategies": sum(1 for s in strats if s["status"] == "PAUSED"),
        "signals_today": sum(s["signals_today"] for s in strats),
        "approved_signals": sum(s["approved_signals"] for s in strats),
        "rejected_signals": sum(s["rejected_signals"] for s in strats),
        "orders_executed": len(SHADOW_STORE.execution_records) if mode == "SHADOW" else 0,
        "open_positions": sum(s["open_positions"] for s in strats),
        "today_pnl": "0.00",
        "timezone": "Asia/Kolkata",
    }


@router.get("/strategies", dependencies=[Depends(require_auth)])
async def list_strategies(mode: Optional[str] = Query(default=None)) -> Dict[str, Any]:
    items = list(_ORCH.strategies.values())
    if mode:
        items = [s for s in items if s["mode"] == mode]
    return {"strategies": items, "live_trading_enabled": False}


@router.get("/strategies/{strategy_id}", dependencies=[Depends(require_auth)])
async def get_strategy(strategy_id: str) -> Dict[str, Any]:
    return {"strategy": _get_strategy_or_404(strategy_id)}


@router.post("/strategies/{strategy_id}/enable", dependencies=[Depends(require_auth)])
async def enable_strategy(strategy_id: str) -> Dict[str, Any]:
    s = _get_strategy_or_404(strategy_id)
    if s["status"] == "RUNNING":
        raise HTTPException(status_code=400, detail="Strategy is already RUNNING")
    s["status"] = "ENABLED"
    s["updated_at"] = datetime.now(IST).isoformat()
    _ORCH.record_event(strategy_id, "STRATEGY_ENABLED", f"{s['name']} enabled")
    return {"status": "enabled", "strategy": s}


@router.post("/strategies/{strategy_id}/disable", dependencies=[Depends(require_auth)])
async def disable_strategy(strategy_id: str) -> Dict[str, Any]:
    s = _get_strategy_or_404(strategy_id)
    if s["status"] == "RUNNING":
        raise HTTPException(status_code=400, detail="Stop the running strategy before disabling")
    s["status"] = "DISABLED"
    s["updated_at"] = datetime.now(IST).isoformat()
    _ORCH.record_event(strategy_id, "STRATEGY_DISABLED", f"{s['name']} disabled")
    return {"status": "disabled", "strategy": s}


@router.post("/strategies/{strategy_id}/start", dependencies=[Depends(require_auth)])
async def start_strategy(strategy_id: str) -> Dict[str, Any]:
    s = _get_strategy_or_404(strategy_id)
    if s["status"] == "RUNNING":
        raise HTTPException(status_code=409, detail="Strategy is already RUNNING")
    if s["status"] == "DISABLED":
        raise HTTPException(status_code=400, detail="Cannot start a DISABLED strategy")
    if SHADOW_STORE.emergency_stop:
        raise HTTPException(status_code=403, detail="Emergency stop is active — execution blocked")

    inst_id = f"INST-{uuid.uuid4().hex[:8].upper()}"
    s["status"] = "RUNNING"
    s["updated_at"] = datetime.now(IST).isoformat()
    _ORCH.instances[inst_id] = {
        "instance_id": inst_id,
        "strategy_id": strategy_id,
        "mode": s["mode"],
        "status": "RUNNING",
        "snapshot": dict(s),
        "started_at": s["updated_at"],
    }
    _ORCH.record_event(strategy_id, "STRATEGY_STARTED", f"Instance {inst_id} started in {s['mode']} mode")
    return {"status": "started", "instance_id": inst_id, "strategy": s}


@router.post("/strategies/{strategy_id}/pause", dependencies=[Depends(require_auth)])
async def pause_strategy(strategy_id: str) -> Dict[str, Any]:
    s = _get_strategy_or_404(strategy_id)
    if s["status"] != "RUNNING":
        raise HTTPException(status_code=400, detail="Only RUNNING strategies can be paused")
    s["status"] = "PAUSED"
    s["updated_at"] = datetime.now(IST).isoformat()
    _ORCH.record_event(strategy_id, "STRATEGY_PAUSED", f"{s['name']} paused")
    return {"status": "paused", "strategy": s}


@router.post("/strategies/{strategy_id}/resume", dependencies=[Depends(require_auth)])
async def resume_strategy(strategy_id: str) -> Dict[str, Any]:
    s = _get_strategy_or_404(strategy_id)
    if s["status"] != "PAUSED":
        raise HTTPException(status_code=400, detail="Only PAUSED strategies can be resumed")
    if SHADOW_STORE.emergency_stop:
        raise HTTPException(status_code=403, detail="Emergency stop is active — cannot resume")
    s["status"] = "RUNNING"
    s["updated_at"] = datetime.now(IST).isoformat()
    _ORCH.record_event(strategy_id, "STRATEGY_RESUMED", f"{s['name']} resumed")
    return {"status": "resumed", "strategy": s}


@router.post("/strategies/{strategy_id}/stop", dependencies=[Depends(require_auth)])
async def stop_strategy(strategy_id: str) -> Dict[str, Any]:
    s = _get_strategy_or_404(strategy_id)
    if s["status"] not in ("RUNNING", "PAUSED"):
        raise HTTPException(status_code=400, detail="Strategy is not active")
    s["status"] = "STOPPED"
    s["updated_at"] = datetime.now(IST).isoformat()
    _ORCH.record_event(strategy_id, "STRATEGY_STOPPED", f"{s['name']} stopped")
    return {"status": "stopped", "strategy": s}


@router.get("/instances", dependencies=[Depends(require_auth)])
async def list_instances() -> Dict[str, Any]:
    return {"instances": list(_ORCH.instances.values())}


@router.get("/signals", dependencies=[Depends(require_auth)])
async def list_signals() -> Dict[str, Any]:
    return {"signals": _ORCH.signals}


@router.get("/executions", dependencies=[Depends(require_auth)])
async def list_executions(mode: str = Query(default="PAPER", pattern="^(PAPER|SHADOW)$")) -> Dict[str, Any]:
    if mode == "SHADOW":
        return {"mode": "SHADOW", "executions": SHADOW_STORE.execution_records}
    return {"mode": "PAPER", "executions": []}


@router.get("/health", dependencies=[Depends(require_auth)])
async def get_strategy_health() -> Dict[str, Any]:
    return {
        "feed_connected": True,
        "live_trading_enabled": False,
        "strategies": [
            {
                "strategy_id": s["strategy_id"],
                "name": s["name"],
                "health_status": "HEALTHY" if s["status"] == "RUNNING" else "STOPPED",
                "position_count": s["open_positions"],
            }
            for s in _ORCH.strategies.values()
        ],
    }


@router.get("/events", dependencies=[Depends(require_auth)])
async def list_events() -> Dict[str, Any]:
    return {"events": _ORCH.events[-100:]}
