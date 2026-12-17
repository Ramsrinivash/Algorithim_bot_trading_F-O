from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from app.core.logging import get_logger
from app.data.candles import CandleAndVWAPBuilder
from app.orders.simulator import PaperTradingSimulator
from app.risk.engine import ComprehensiveRiskEngine
from app.strategy.signals import OpeningRangeStrategy

IST = ZoneInfo("Asia/Kolkata")
logger = get_logger(__name__)


class PaperTradingOrchestrator:
    """
    End-to-end PAPER trading pipeline:
    Ticks -> CandleAndVWAPBuilder -> OpeningRangeStrategy -> ComprehensiveRiskEngine -> PaperTradingSimulator.
    Never invokes live broker order APIs.
    """

    def __init__(self) -> None:
        self.candle_builder = CandleAndVWAPBuilder()
        self.strategy = OpeningRangeStrategy()
        self.risk_engine = ComprehensiveRiskEngine()
        self.simulator = PaperTradingSimulator(initial_capital=Decimal("50000.00"))
        self.seen_ticks: set[tuple[str, str]] = set()
        self.last_signal: str | None = None
        self.last_signal_reason: str = "Waiting for 9:15-9:30 range"
        self.latest_ltp: dict[str, float] = {}
        self.trades_log: list[dict] = []

    def process_market_tick(
        self,
        token: str,
        symbol: str,
        exchange: str,
        price: float,
        volume_delta: int,
        ts: datetime,
        bid: float,
        ask: float,
        lot_size: int = 75,
        is_future: bool = False,
    ) -> dict:
        ts_ist = ts.astimezone(IST)
        tick_key = (token, ts_ist.isoformat())
        if tick_key in self.seen_ticks:
            return {"status": "duplicate_tick_ignored"}
        self.seen_ticks.add(tick_key)
        self.latest_ltp[token] = price

        completed = self.candle_builder.process_tick(
            token=token,
            symbol=symbol,
            exchange=exchange,
            price=price,
            volume_delta=volume_delta,
            ts=ts_ist,
            is_future=is_future,
        )

        if completed is None:
            return {"status": "tick_recorded", "ltp": price}

        self.strategy.update_range(completed.timestamp, completed.high, completed.low)
        vwap = completed.vwap if completed.vwap is not None else completed.close
        sig = self.strategy.evaluate(completed.timestamp, completed.close, completed.close, vwap)
        self.last_signal = sig.signal
        self.last_signal_reason = sig.reason

        if not sig.signal:
            return {"status": "no_signal", "reason": sig.reason}

        order_id = f"e2e-{symbol}-{completed.timestamp.strftime('%H%M')}"
        order_val = Decimal(str(ask)) * Decimal(lot_size)
        allowed, risk_reason = self.risk_engine.validate_order(order_id, order_val, now=ts_ist)
        if not allowed:
            return {"status": "risk_rejected", "reason": risk_reason}

        sim_order = self.simulator.place_order(
            symbol=f"{symbol}_{sig.signal}",
            side="BUY",
            order_type="MARKET",
            quantity=lot_size,
            lot_size=lot_size,
            bid=Decimal(str(bid)),
            ask=Decimal(str(ask)),
            now=ts_ist,
        )
        if sim_order.status == "FILLED":
            self.risk_engine.open_positions += 1
            self.trades_log.append(
                {
                    "symbol": sim_order.symbol,
                    "side": sim_order.side,
                    "entry": float(sim_order.avg_fill_price),
                    "exit": 0.0,
                    "pnl": 0.0,
                }
            )
        return {"status": sim_order.status, "order_id": sim_order.order_id, "signal": sig.signal}

    def trigger_emergency_stop(self) -> None:
        self.risk_engine.trigger_emergency_stop()
        logger.warning("PaperTradingOrchestrator emergency stop activated.")
