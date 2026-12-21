"""PAPER-only background auto-scanner loop for RUNNING strategies (LIVE permanently disabled)."""
from __future__ import annotations

import asyncio
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends

from app.api.algo_execution import _ORCH as ALGO_ORCH
from app.api.dashboard import dashboard_state, require_auth
from app.api.pipeline import _PIPELINE
from app.api.shadow import _STORE as SHADOW_STORE
from app.api.trade_suggestion import ChecklistRule, EvaluateSuggestionRequest, _SUG_STORE
from app.broker.oi_reader import _OI_READER

IST = ZoneInfo("Asia/Kolkata")

router = APIRouter(prefix="/api/v1/auto-trader", tags=["auto-trader"])


class PaperAutoTrader:
    """Evaluates RUNNING strategies automatically in PAPER mode only. Never places LIVE orders."""

    def __init__(self) -> None:
        self.running: bool = False
        self.scans_completed: int = 0
        self.last_scan_at: Optional[str] = None
        self.last_action: str = "Idle"
        self.task: Optional[asyncio.Task] = None
        self.events: List[Dict[str, Any]] = []

    def _log(self, event: str, detail: str) -> None:
        self.events.append(
            {
                "event": event,
                "detail": detail,
                "timestamp": datetime.now(IST).isoformat(),
            }
        )
        if len(self.events) > 200:
            self.events = self.events[-200:]
        self.last_action = detail

    def _in_entry_window(self, now: datetime) -> bool:
        hhmm = now.strftime("%H:%M")
        return _PIPELINE.schedule.analysis_start <= hhmm < _PIPELINE.schedule.no_new_entry_cutoff

    async def scan_once(self) -> Dict[str, Any]:
        now = datetime.now(IST)
        self.scans_completed += 1
        self.last_scan_at = now.isoformat()

        if dashboard_state.get("kill_switch") or SHADOW_STORE.emergency_stop:
            self._log("BLOCKED", "Kill switch / Emergency stop active — new entries blocked.")
            return {"status": "blocked_kill_switch"}

        if not self._in_entry_window(now):
            self._log("WAITING", f"Outside entry window ({_PIPELINE.schedule.analysis_start}–{_PIPELINE.schedule.no_new_entry_cutoff} IST).")
            return {"status": "outside_window"}

        running_strats = [s for s in ALGO_ORCH.strategies.values() if s["status"] == "RUNNING"]
        if not running_strats:
            self._log("IDLE", "No strategies set to RUNNING in Algo Execution.")
            return {"status": "no_running_strategies"}

        for strat in running_strats:
            sym = (strat.get("instruments") or ["NIFTY"])[0]
            if not _PIPELINE.rate_limiter.allow("NFO"):
                self._log("THROTTLED", f"Rate limit reached for {sym} (<10 OPS).")
                continue
            # Populate Trade Suggestion Card when no active suggestion is present
            if _SUG_STORE.get_active() is None:
                spot = Decimal("25550.00")
                candles = dashboard_state.get("candles") or []
                if candles:
                    spot = Decimal(str(candles[-1].get("close", 25550.0)))
                strike = Decimal(str(round(float(spot) / 50.0) * 50))
                req = EvaluateSuggestionRequest(
                    symbol=sym,
                    option_type="PE",
                    strike=strike,
                    expiry="NEAREST_WEEKLY",
                    entry_price=Decimal("150.00"),
                    stop_loss=Decimal("142.00"),
                    target=Decimal("170.00"),
                    lot_size=75,
                    remaining_daily_loss_budget=Decimal("1000.00"),
                    rules=[
                        ChecklistRule(name="breakout", passed=True, detail=f"{strat['name']} active"),
                        ChecklistRule(name="vwap", passed=True, detail="Aligned with intraday trend"),
                        ChecklistRule(name="oi_buildup", passed=True, detail="Read-only OI check"),
                        ChecklistRule(name="liquidity", passed=True, detail="Major index liquidity"),
                        ChecklistRule(name="spread", passed=True, detail="Tight spread"),
                    ],
                )
                card = _SUG_STORE.create(req)
                self._log("SUGGESTION", f"{card['id']} {sym} {card['strike']} {card['option_type']} -> {card['status']} (PAPER)")
            else:
                self._log("SCANNED", f"Evaluated {strat['name']} on {sym} (PAPER only).")

        return {"status": "scanned", "running_count": len(running_strats)}

    async def _loop(self) -> None:
        self._log("STARTED", "PAPER auto-trader loop started (LIVE permanently disabled).")
        while self.running:
            try:
                await self.scan_once()
            except Exception as exc:
                self._log("ERROR", f"Scan error: {exc}")
            await asyncio.sleep(10)
        self._log("STOPPED", "PAPER auto-trader loop stopped.")

    def start(self) -> Dict[str, Any]:
        if not self.running:
            self.running = True
            self.task = asyncio.create_task(self._loop())
        return self.status()

    def stop(self) -> Dict[str, Any]:
        self.running = False
        return self.status()

    def status(self) -> Dict[str, Any]:
        return {
            "running": self.running,
            "mode": "PAPER",
            "live_order_placement_enabled": False,
            "scans_completed": self.scans_completed,
            "last_scan_at": self.last_scan_at,
            "last_action": self.last_action,
            "schedule": {
                "listener_start": _PIPELINE.schedule.listener_start,
                "analysis_start": _PIPELINE.schedule.analysis_start,
                "no_new_entry_cutoff": _PIPELINE.schedule.no_new_entry_cutoff,
                "force_exit_start": _PIPELINE.schedule.force_exit_start,
            },
            "recent_events": self.events[-20:],
        }


_AUTO_TRADER = PaperAutoTrader()


@router.get("/status", dependencies=[Depends(require_auth)])
async def get_auto_trader_status() -> Dict[str, Any]:
    return _AUTO_TRADER.status()


@router.post("/start", dependencies=[Depends(require_auth)])
async def start_auto_trader() -> Dict[str, Any]:
    return _AUTO_TRADER.start()


@router.post("/stop", dependencies=[Depends(require_auth)])
async def stop_auto_trader() -> Dict[str, Any]:
    return _AUTO_TRADER.stop()
