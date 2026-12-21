"""Instant candle cache API (in-memory + disk persistence for zero-lag chart loads)."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.api.dashboard import require_auth

IST = ZoneInfo("Asia/Kolkata")
CACHE_FILE = Path(__file__).resolve().parents[2] / "candle_cache.json"

router = APIRouter(prefix="/api/v1/market/candles", tags=["candle-cache"])


class CandleCachePayload(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=32)
    timeframe: str = Field(default="5m", pattern="^(1m|3m|5m|15m|1h|1d)$")
    candles: List[Dict[str, Any]] = Field(default_factory=list)


class CandleCacheStore:
    def __init__(self) -> None:
        self._data: Dict[str, Dict[str, Any]] = {}
        self._load()

    def _key(self, symbol: str, timeframe: str) -> str:
        return f"{symbol.upper()}:{timeframe}"

    def _load(self) -> None:
        try:
            if CACHE_FILE.exists():
                self._data = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except Exception:
            self._data = {}

    def _save(self) -> None:
        try:
            CACHE_FILE.write_text(json.dumps(self._data), encoding="utf-8")
        except Exception:
            pass

    def get(self, symbol: str, timeframe: str) -> Dict[str, Any]:
        entry = self._data.get(self._key(symbol, timeframe))
        if not entry:
            return {
                "symbol": symbol.upper(),
                "timeframe": timeframe,
                "candles": [],
                "cached": False,
                "updated_at": None,
            }
        return {
            "symbol": symbol.upper(),
            "timeframe": timeframe,
            "candles": entry.get("candles", []),
            "cached": True,
            "updated_at": entry.get("updated_at"),
        }

    def put(self, symbol: str, timeframe: str, candles: List[Dict[str, Any]]) -> Dict[str, Any]:
        now = datetime.now(IST).isoformat()
        self._data[self._key(symbol, timeframe)] = {
            "candles": candles[-500:],
            "updated_at": now,
        }
        self._save()
        return self.get(symbol, timeframe)


_CANDLE_CACHE = CandleCacheStore()


@router.get("/cached", dependencies=[Depends(require_auth)])
async def get_cached_candles(
    symbol: str = Query(default="NIFTY"),
    timeframe: str = Query(default="5m"),
) -> Dict[str, Any]:
    return _CANDLE_CACHE.get(symbol, timeframe)


@router.post("/cached", dependencies=[Depends(require_auth)])
async def save_cached_candles(payload: CandleCachePayload) -> Dict[str, Any]:
    return _CANDLE_CACHE.put(payload.symbol, payload.timeframe, payload.candles)
