"""Read-only Angel One OI data helper & 15-minute rolling buffer (PAPER only, zero order calls)."""
from __future__ import annotations

import logging
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Deque, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

from app.strategy.oi_filters import (
    DecisionAuditLog,
    OIFilterConfig,
    OptionStrikeRow,
    evaluate_entry_with_oi_filters,
)

IST = ZoneInfo("Asia/Kolkata")
logger = logging.getLogger(__name__)


@dataclass
class FuturesPoint:
    ts: datetime
    price: float
    oi: int


class RollingOIBuffer:
    """In-memory rolling 15-minute (futures_price, futures_oi) buffer per index."""

    def __init__(self, window_minutes: int = 15) -> None:
        self.window_minutes = window_minutes
        self._buf: Dict[str, Deque[FuturesPoint]] = {}

    def record(self, symbol: str, price: float, oi: int, ts: Optional[datetime] = None) -> None:
        now = (ts or datetime.now(IST)).astimezone(IST)
        q = self._buf.setdefault(symbol.upper(), deque())
        q.append(FuturesPoint(ts=now, price=price, oi=oi))
        cutoff = now - timedelta(minutes=self.window_minutes)
        while q and q[0].ts < cutoff:
            q.popleft()

    def get_change(self, symbol: str) -> Tuple[float, int]:
        q = self._buf.get(symbol.upper())
        if not q or len(q) < 2:
            return 0.0, 0
        return round(q[-1].price - q[0].price, 2), int(q[-1].oi - q[0].oi)


def parse_full_quote_oi(response: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Safely extracts LTP, OI, volume, bid/ask from SmartAPI getMarketData(FULL) payload."""
    if not response or not isinstance(response, dict):
        return []
    data = response.get("data") or {}
    fetched = data.get("fetched") or []
    out: List[Dict[str, Any]] = []
    for row in fetched:
        try:
            ltp = float(row.get("ltp") or 0.0)
            oi = int(row.get("opnInterest") or row.get("openInterest") or 0)
            vol = int(row.get("tradeVolume") or row.get("volume") or 0)
            depth = row.get("depth") or {}
            buys = depth.get("buy") or []
            sells = depth.get("sell") or []
            bid = float(buys[0].get("price", 0.0)) if buys else 0.0
            ask = float(sells[0].get("price", 0.0)) if sells else 0.0
            out.append(
                {
                    "symbolToken": str(row.get("symbolToken", "")),
                    "tradingSymbol": str(row.get("tradingSymbol", "")),
                    "ltp": ltp,
                    "oi": oi,
                    "volume": vol,
                    "bid": bid,
                    "ask": ask,
                }
            )
        except Exception as exc:
            logger.warning("Skipping malformed FULL quote row: %s", exc)
    return out


class ReadOnlyOIReader:
    """Read-only wrapper around SmartConnect OI methods. Never places orders."""

    def __init__(self, smart_connect: Any = None, window_minutes: int = 15) -> None:
        self._client = smart_connect
        self.buffer = RollingOIBuffer(window_minutes=window_minutes)
        self.chains: Dict[str, List[OptionStrikeRow]] = {}

    def fetch_full_quotes(self, exchange_tokens: Dict[str, List[str]]) -> List[Dict[str, Any]]:
        if self._client is None:
            return []
        try:
            resp = self._client.getMarketData("FULL", exchange_tokens)
            return parse_full_quote_oi(resp)
        except Exception as exc:
            logger.warning("getMarketData(FULL) failed safely: %s", exc)
            return []

    def fetch_pcr(self) -> Optional[Any]:
        if self._client is None:
            return None
        try:
            return self._client.putCallRatio()
        except Exception as exc:
            logger.warning("putCallRatio() failed safely: %s", exc)
            return None

    def fetch_oi_buildup(self, params: Dict[str, Any]) -> Optional[Any]:
        if self._client is None:
            return None
        try:
            return self._client.oIBuildup(params)
        except Exception as exc:
            logger.warning("oIBuildup() failed safely: %s", exc)
            return None

    def evaluate_paper_entry(
        self,
        symbol: str,
        direction: str,
        strike: float,
        spot: float,
        config: OIFilterConfig,
    ) -> DecisionAuditLog:
        price_chg, oi_chg = self.buffer.get_change(symbol)
        chain = self.chains.get(symbol.upper(), [])
        log = evaluate_entry_with_oi_filters(
            symbol=symbol,
            direction=direction,  # type: ignore[arg-type]
            strike=strike,
            spot=spot,
            price_change=price_chg,
            oi_change=oi_chg,
            chain=chain,
            config=config,
        )
        logger.info("OI DecisionAuditLog: %s | allowed=%s | %s", symbol, log.allowed, log.reason)
        return log


_OI_READER = ReadOnlyOIReader()
