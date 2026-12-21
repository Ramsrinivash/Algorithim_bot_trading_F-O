"""Phase 3 Execution Safety Guards (PAPER only, zero live broker orders).

Provides:
- TradingScheduleConfig (.env-configurable IST schedule)
- OrderRateLimiter (<10 OPS per exchange)
- CancelThenExitStateMachine (cancel SL -> confirm CANCELLED -> send exit)
- MultiLegSequencer (buy/hedge leg FIRST -> confirm fill -> sell leg -> rollback on failure)
"""
from __future__ import annotations

import os
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Callable, Deque, Dict, List, Optional


@dataclass
class TradingScheduleConfig:
    listener_start: str = field(default_factory=lambda: os.getenv("IST_LISTENER_START", "09:10"))
    analysis_start: str = field(default_factory=lambda: os.getenv("IST_ANALYSIS_START", "09:15"))
    no_new_entry_cutoff: str = field(default_factory=lambda: os.getenv("IST_ENTRY_CUTOFF", "14:40"))
    force_exit_start: str = field(default_factory=lambda: os.getenv("IST_FORCE_EXIT_START", "15:10"))
    force_exit_end: str = field(default_factory=lambda: os.getenv("IST_FORCE_EXIT_END", "15:15"))


class OrderRateLimiter:
    """Enforces per-exchange order rate limit strictly below 10 OPS."""

    def __init__(self, max_ops: int = 8) -> None:
        if max_ops <= 0 or max_ops >= 10:
            raise ValueError("max_ops must be between 1 and 9 (strictly under 10 OPS)")
        self.max_ops = max_ops
        self._hits: Dict[str, Deque[float]] = {}

    def allow(self, exchange: str, now_ts: Optional[float] = None) -> bool:
        now = time.monotonic() if now_ts is None else now_ts
        q = self._hits.setdefault(exchange.upper(), deque())
        while q and (now - q[0]) >= 1.0:
            q.popleft()
        if len(q) >= self.max_ops:
            return False
        q.append(now)
        return True


class CancelThenExitStateMachine:
    """Cancels a pending SL order and confirms cancellation BEFORE sending the exit order."""

    def execute_exit(
        self,
        sl_order_id: Optional[str],
        cancel_fn: Callable[[str], bool],
        confirm_cancelled_fn: Callable[[str], bool],
        exit_fn: Callable[[], Dict[str, object]],
    ) -> Dict[str, object]:
        if sl_order_id:
            if not cancel_fn(sl_order_id):
                return {"status": "BLOCKED", "reason": f"SL cancel request failed for {sl_order_id}"}
            if not confirm_cancelled_fn(sl_order_id):
                return {"status": "BLOCKED", "reason": f"SL cancellation not confirmed for {sl_order_id}"}
        exit_result = exit_fn()
        return {"status": "EXITED", "sl_cancelled": bool(sl_order_id), "exit": exit_result}


class MultiLegSequencer:
    """Places buy/hedge leg FIRST, waits for fill confirmation, then places sell leg.

    If the sell leg fails or is rejected, automatically rolls back (exits) the hedge leg
    so no naked short exposure can remain.
    """

    def execute(
        self,
        buy_leg_fn: Callable[[], Dict[str, object]],
        sell_leg_fn: Callable[[], Dict[str, object]],
        rollback_buy_fn: Callable[[Dict[str, object]], Dict[str, object]],
    ) -> Dict[str, object]:
        buy_res = buy_leg_fn()
        if buy_res.get("status") != "FILLED":
            return {"status": "ABORTED_HEDGE_NOT_FILLED", "buy_leg": buy_res}
        sell_res = sell_leg_fn()
        if sell_res.get("status") != "FILLED":
            rollback_res = rollback_buy_fn(buy_res)
            return {
                "status": "ROLLED_BACK_SELL_FAILED",
                "buy_leg": buy_res,
                "sell_leg": sell_res,
                "rollback": rollback_res,
                "alert": "Sell leg failed; hedge leg rolled back to prevent naked exposure.",
            }
        return {"status": "MULTI_LEG_COMPLETE", "buy_leg": buy_res, "sell_leg": sell_res}
