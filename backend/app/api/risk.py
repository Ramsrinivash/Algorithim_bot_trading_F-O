from decimal import Decimal
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.dashboard import orchestrator, require_auth

router = APIRouter(prefix="/api/v1/risk", dependencies=[Depends(require_auth)])


class RiskLimitsUpdate(BaseModel):
    max_daily_loss: Decimal = Field(gt=Decimal("0"))
    max_order_value: Decimal = Field(gt=Decimal("0"))
    max_open_positions: int = Field(ge=1, le=20)


class StressTestRequest(BaseModel):
    price_shock_pct: Decimal = Field(ge=Decimal("-50"), le=Decimal("50"))


@router.get("/overview")
def get_risk_overview() -> dict:
    return orchestrator.risk_engine.get_overview()


@router.get("/limits")
def get_risk_limits() -> dict:
    cfg = orchestrator.risk_engine.config
    return {
        "simulation_capital": str(cfg.simulation_capital),
        "max_daily_loss": str(cfg.max_daily_loss),
        "max_order_value": str(cfg.max_order_value),
        "max_open_positions": cfg.max_open_positions,
    }


@router.put("/limits")
def update_risk_limits(req: RiskLimitsUpdate) -> dict:
    cfg = orchestrator.risk_engine.config
    cfg.max_daily_loss = req.max_daily_loss
    cfg.max_order_value = req.max_order_value
    cfg.max_open_positions = req.max_open_positions
    orchestrator.risk_engine.risk_events.append(
        f"LIMITS_UPDATED: daily_loss={req.max_daily_loss}, order_val={req.max_order_value}, max_pos={req.max_open_positions}"
    )
    return get_risk_limits()


@router.get("/history")
def get_risk_history() -> dict:
    return {"events": orchestrator.risk_engine.risk_events[-50:]}


@router.post("/kill-switch/activate")
def activate_kill_switch() -> dict:
    orchestrator.trigger_emergency_stop()
    return {"emergency_stop_active": True}


@router.post("/kill-switch/reset")
def reset_kill_switch() -> dict:
    orchestrator.risk_engine.reset_emergency_stop()
    return {"emergency_stop_active": False}


@router.post("/stress-test")
def run_stress_test(req: StressTestRequest) -> dict:
    return orchestrator.risk_engine.run_stress_test(req.price_shock_pct)
