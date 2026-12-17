from dataclasses import dataclass
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class RiskDecision:
    allowed: bool
    sl_points: float | None = None
    target_points: float | None = None
    lots: int = 1
    reason: str = ""


class RiskManager:
    """Enforces intraday position, trade count, daily P&L stops, and loss-budget rules."""

    def __init__(
        self,
        daily_loss_limit: float = 1000.0,
        daily_profit_target: float = 2000.0,
        max_trades_per_day: int = 2,
        nifty_sl_points: float = 10.0,
        nifty_target_points: float = 20.0,
    ) -> None:
        self.daily_loss_limit = daily_loss_limit
        self.daily_profit_target = daily_profit_target
        self.max_trades_per_day = max_trades_per_day
        self.nifty_sl_points = nifty_sl_points
        self.nifty_target_points = nifty_target_points

        self.trades_taken: int = 0
        self.open_positions: int = 0
        self.realized_pnl: float = 0.0
        self.traded_directions: set[str] = set()  # e.g. {"CE", "PE"} - no re-entry

    def can_enter(
        self,
        underlying: str,
        direction: str,
        lot_size: int,
        estimated_charges: float = 60.0,
        estimated_slippage: float = 50.0,
    ) -> RiskDecision:
        if underlying.upper() == "SENSEX":
            reason = "Rejected: No Sensex trades until SL/target values are configured."
            logger.info(reason)
            return RiskDecision(allowed=False, reason=reason)

        if self.open_positions >= 1:
            reason = "Rejected: 1 open position already active."
            logger.info(reason)
            return RiskDecision(allowed=False, reason=reason)

        if self.trades_taken >= self.max_trades_per_day:
            reason = f"Rejected: max {self.max_trades_per_day} trades/day reached."
            logger.info(reason)
            return RiskDecision(allowed=False, reason=reason)

        if direction.upper() in self.traded_directions:
            reason = f"Rejected: no re-entry allowed for {direction.upper()} today."
            logger.info(reason)
            return RiskDecision(allowed=False, reason=reason)

        if self.realized_pnl <= -self.daily_loss_limit:
            reason = f"Rejected: daily loss stop reached (P&L={self.realized_pnl} <= -{self.daily_loss_limit})."
            logger.info(reason)
            return RiskDecision(allowed=False, reason=reason)

        if self.realized_pnl >= self.daily_profit_target:
            reason = f"Rejected: daily profit stop reached (P&L={self.realized_pnl} >= {self.daily_profit_target})."
            logger.info(reason)
            return RiskDecision(allowed=False, reason=reason)

        sl_pts = self.nifty_sl_points
        tgt_pts = self.nifty_target_points
        max_trade_risk = (sl_pts * lot_size) + estimated_charges + estimated_slippage
        remaining_loss_budget = self.daily_loss_limit + self.realized_pnl

        if max_trade_risk > remaining_loss_budget:
            reason = (
                f"Rejected: SL+charges+slippage ({max_trade_risk:.2f}) exceeds "
                f"remaining loss budget ({remaining_loss_budget:.2f})."
            )
            logger.info(reason)
            return RiskDecision(allowed=False, reason=reason)

        reason = (
            f"Approved: 1 lot {underlying} {direction.upper()} "
            f"(SL={sl_pts} pts, Target={tgt_pts} pts, risk={max_trade_risk:.2f})."
        )
        logger.info(reason)
        return RiskDecision(
            allowed=True,
            sl_points=sl_pts,
            target_points=tgt_pts,
            lots=1,
            reason=reason,
        )

    def record_entry(self, direction: str) -> None:
        self.open_positions += 1
        self.trades_taken += 1
        self.traded_directions.add(direction.upper())

    def record_exit(self, pnl: float) -> None:
        self.open_positions = max(0, self.open_positions - 1)
        self.realized_pnl += pnl
