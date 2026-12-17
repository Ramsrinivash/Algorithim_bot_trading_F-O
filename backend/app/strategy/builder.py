from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field


StrategyCategory = Literal["TECHNICAL", "FUTURES", "OPTIONS_BUYING", "OPTIONS_SELLING"]


class StrategyConfig(BaseModel):
    id: str | None = None
    name: str = Field(min_length=2, max_length=64)
    category: StrategyCategory
    template: str  # e.g. "Opening Range Breakout", "Short Straddle", "Iron Condor"
    underlying: str = "NIFTY"
    instrument_type: Literal["OPTIDX", "OPTSTK", "FUTIDX", "FUTSTK"] = "OPTIDX"
    expiry: str = "NEAREST_WEEKLY"
    strike_selection: Literal["ATM", "ITM", "OTM"] = "ATM"
    entry_condition: str = "CLOSE > RANGE_HIGH AND FUT > VWAP"
    exit_condition: str = "SL OR TARGET OR 14:30_SQUARE_OFF"
    stop_loss_points: Decimal = Field(gt=Decimal("0"))
    target_points: Decimal = Field(gt=Decimal("0"))
    trailing_sl_points: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    quantity: int = Field(gt=0)
    start_time: str = "09:15"
    end_time: str = "14:30"
    max_trades_per_day: int = Field(default=2, ge=1, le=10)
    enabled: bool = False


class StrategyRegistry:
    """Manages structured strategy configs with validation before activation."""

    def __init__(self) -> None:
        self._store: dict[str, StrategyConfig] = {}
        self._counter = 0

    def validate_before_activation(self, cfg: StrategyConfig) -> None:
        if cfg.start_time >= cfg.end_time:
            raise ValueError("start_time must be earlier than end_time")
        if cfg.stop_loss_points <= Decimal("0") or cfg.target_points <= Decimal("0"):
            raise ValueError("stop_loss_points and target_points must be > 0")

    def create(self, cfg: StrategyConfig) -> StrategyConfig:
        self.validate_before_activation(cfg)
        self._counter += 1
        sid = f"strat-{self._counter}"
        saved = cfg.model_copy(update={"id": sid})
        self._store[sid] = saved
        return saved

    def duplicate(self, sid: str) -> StrategyConfig:
        orig = self._store[sid]
        copy_cfg = orig.model_copy(update={"id": None, "name": f"{orig.name} (Copy)", "enabled": False})
        return self.create(copy_cfg)

    def toggle(self, sid: str, enabled: bool) -> StrategyConfig:
        cur = self._store[sid]
        if enabled:
            self.validate_before_activation(cur)
        updated = cur.model_copy(update={"enabled": enabled})
        self._store[sid] = updated
        return updated

    def list_all(self) -> list[StrategyConfig]:
        return list(self._store.values())
