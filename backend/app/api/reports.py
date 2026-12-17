from fastapi import APIRouter, Depends
from fastapi.responses import Response
from app.api.dashboard import require_auth

router = APIRouter(prefix="/api/v1/reports", dependencies=[Depends(require_auth)])


@router.get("/analytics")
def get_analytics() -> dict:
    return {
        "daily_pnl": "0.00",
        "weekly_pnl": "0.00",
        "monthly_pnl": "0.00",
        "strategy_pnl": {},
        "instrument_pnl": {},
        "win_loss": {"wins": 0, "losses": 0, "win_rate": 0.0},
        "capital_utilization_pct": 0.0,
    }


@router.get("/export.csv")
def export_csv() -> Response:
    csv_content = "order_id,symbol,side,quantity,entry_price,exit_price,charges,net_pnl\n"
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=trades_report.csv"},
    )
