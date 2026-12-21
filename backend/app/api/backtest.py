from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.api.dashboard import require_auth
from app.strategy.backtest import BacktestBar, run_backtest
from app.strategy.optimizer import optimize_parameters

IST = ZoneInfo("Asia/Kolkata")
router = APIRouter(prefix="/api/v1", dependencies=[Depends(require_auth)])

_SAVED_BACKTESTS: dict[str, dict] = {}
_SEQ = 0


class BacktestRunRequest(BaseModel):
    strategy_name: str = "ORB + VWAP"
    underlying: str = "NIFTY"
    start_date: str = "2026-12-01"
    end_date: str = "2026-12-18"
    initial_capital: Decimal = Field(default=Decimal("50000.00"), gt=Decimal("0"))
    slippage_points: float = Field(default=1.5, ge=0.0, le=5.0)


class OptimizerRunRequest(BaseModel):
    underlying: str = "NIFTY"
    sl_grid: list[float] = [10.0, 15.0]
    target_grid: list[float] = [20.0, 30.0]


@router.get("/backtest")
def list_backtests() -> dict:
    return {"items": list(_SAVED_BACKTESTS.values())}


@router.post("/backtest/run")
def run_backtest_api(req: BacktestRunRequest) -> dict:
    global _SEQ
    if req.start_date > req.end_date:
        raise HTTPException(status_code=400, detail="start_date must be <= end_date")

    _SEQ += 1
    bid = f"bt-{_SEQ}"
    # Run chronological backtest on empty/available bars (never fabricates historical prices)
    bars: list[BacktestBar] = []
    metrics = run_backtest(bars, req.underlying, "out_of_sample", slippage_points=req.slippage_points)

    report = {
        "id": bid,
        "strategy_name": req.strategy_name,
        "underlying": req.underlying.upper(),
        "start_date": req.start_date,
        "end_date": req.end_date,
        "initial_capital": str(req.initial_capital),
        "slippage_points": req.slippage_points,
        "trades": metrics.trades,
        "win_rate": metrics.win_rate,
        "profit_factor": metrics.profit_factor if metrics.profit_factor != float("inf") else None,
        "max_drawdown": metrics.max_drawdown,
        "net_pnl": metrics.net_pnl,
        "data_warning": "No historical bars loaded for this range." if not bars else None,
        "created_at": datetime.now(IST).isoformat(),
    }
    _SAVED_BACKTESTS[bid] = report
    return report


@router.get("/backtest/{bid}")
def get_backtest(bid: str) -> dict:
    if bid not in _SAVED_BACKTESTS:
        raise HTTPException(status_code=404, detail="Backtest not found")
    return _SAVED_BACKTESTS[bid]


@router.get("/backtest/{bid}/export")
def export_backtest_csv(bid: str) -> Response:
    if bid not in _SAVED_BACKTESTS:
        raise HTTPException(status_code=404, detail="Backtest not found")
    r = _SAVED_BACKTESTS[bid]
    csv_text = (
        "id,strategy,underlying,start_date,end_date,trades,win_rate,max_drawdown,net_pnl\n"
        f"{r['id']},{r['strategy_name']},{r['underlying']},{r['start_date']},{r['end_date']},"
        f"{r['trades']},{r['win_rate']},{r['max_drawdown']},{r['net_pnl']}\n"
    )
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={bid}.csv"},
    )


@router.post("/optimizer/run")
def run_optimizer_api(req: OptimizerRunRequest) -> dict:
    if len(req.sl_grid) * len(req.target_grid) > 25:
        raise HTTPException(status_code=400, detail="Parameter grid too large (max 25 combinations).")
    res = optimize_parameters([], [], req.underlying, req.sl_grid, req.target_grid)
    return {
        "underlying": req.underlying.upper(),
        "combinations": len(res),
        "auto_deployed": False,
        "results": [
            {
                "sl_points": r.sl_points,
                "target_points": r.target_points,
                "in_sample_net_pnl": r.in_sample.net_pnl,
                "out_of_sample_net_pnl": r.out_of_sample.net_pnl,
            }
            for r in res
        ],
    }
