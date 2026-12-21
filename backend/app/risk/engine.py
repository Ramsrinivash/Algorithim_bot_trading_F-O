from dataclasses import dataclass
from datetime import datetime, time
from decimal import Decimal
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


@dataclass
class RiskConfig:
    simulation_capital: Decimal = Decimal("50000.00")
    max_daily_loss: Decimal = Decimal("1000.00")
    max_open_positions: int = 3
    max_order_value: Decimal = Decimal("10000.00")
    max_consecutive_losses: int = 3
    max_portfolio_drawdown_pct: Decimal = Decimal("5.0")
    max_capital_utilization_pct: Decimal = Decimal("70.0")
    trading_start: time = time(9, 15)
    trading_end: time = time(14, 30)


class ComprehensiveRiskEngine:
    """Validates every order before execution; emergency stop blocks new entries while preserving exits."""

    def __init__(self, config: RiskConfig | None = None) -> None:
        self.config = config or RiskConfig()
        self.daily_pnl = Decimal("0.00")
        self.open_positions = 0
        self.consecutive_losses = 0
        self.daily_trading_lock = False
        self.emergency_stop_active = False
        self.seen_order_ids: set[str] = set()
        self.risk_events: list[str] = []

    def _reject(self, reason: str) -> tuple[bool, str]:
        self.risk_events.append(reason)
        return False, reason

    def validate_order(
        self,
        client_order_id: str,
        order_value: Decimal,
        is_exit: bool = False,
        now: datetime | None = None,
    ) -> tuple[bool, str]:
        # Exits are always allowed so existing positions can be managed safely
        if is_exit:
            return True, "Exit order allowed."

        if self.emergency_stop_active:
            return self._reject("Emergency stop active: new entries blocked (existing positions preserved).")
        if self.daily_trading_lock:
            return self._reject("Daily trading lock active.")
        if client_order_id in self.seen_order_ids:
            return self._reject(f"Duplicate order prevented: {client_order_id}")

        ts = (now or datetime.now(IST)).astimezone(IST).time()
        if not (self.config.trading_start <= ts < self.config.trading_end):
            return self._reject(f"Outside trading window ({ts.strftime('%H:%M')} IST).")

        if self.daily_pnl <= -self.config.max_daily_loss:
            self.daily_trading_lock = True
            return self._reject(f"Max daily loss reached ({self.daily_pnl} <= -{self.config.max_daily_loss}).")

        if self.open_positions >= self.config.max_open_positions:
            return self._reject(f"Max simultaneous open positions ({self.config.max_open_positions}) reached.")

        if order_value > self.config.max_order_value:
            return self._reject(f"Order value ₹{order_value} exceeds max ₹{self.config.max_order_value}.")

        if self.consecutive_losses >= self.config.max_consecutive_losses:
            self.daily_trading_lock = True
            return self._reject(f"Max consecutive losses ({self.config.max_consecutive_losses}) reached.")

        self.seen_order_ids.add(client_order_id)
        return True, "Risk checks passed."

    def trigger_emergency_stop(self) -> None:
        self.emergency_stop_active = True
        self.risk_events.append("EMERGENCY_STOP: New entries blocked; open positions must be explicitly closed.")

    def reset_emergency_stop(self) -> None:
        self.emergency_stop_active = False
        self.daily_trading_lock = False
        self.risk_events.append("EMERGENCY_STOP_RESET: Explicitly reset by authorized user.")

    def get_overview(self) -> dict:
        dd_pct = (
            float(min(Decimal("100.0"), max(Decimal("0.0"), (-self.daily_pnl / self.config.simulation_capital) * Decimal("100"))))
            if self.config.simulation_capital > 0
            else 0.0
        )
        return {
            "simulation_capital": str(self.config.simulation_capital),
            "daily_pnl": str(self.daily_pnl),
            "max_daily_loss": str(self.config.max_daily_loss),
            "max_order_value": str(self.config.max_order_value),
            "max_open_positions": self.config.max_open_positions,
            "open_positions": self.open_positions,
            "drawdown_pct": round(dd_pct, 2),
            "max_drawdown_pct": str(self.config.max_portfolio_drawdown_pct),
            "emergency_stop_active": self.emergency_stop_active,
            "daily_trading_lock": self.daily_trading_lock,
            "risk_events": self.risk_events[-20:],
        }

    def run_stress_test(self, price_shock_pct: Decimal) -> dict:
        est_impact = (self.config.simulation_capital * (price_shock_pct / Decimal("100"))).quantize(Decimal("0.01"))
        return {
            "label": "SCENARIO_ESTIMATE_NOT_GUARANTEED",
            "price_shock_pct": str(price_shock_pct),
            "estimated_portfolio_impact": str(est_impact),
        }
