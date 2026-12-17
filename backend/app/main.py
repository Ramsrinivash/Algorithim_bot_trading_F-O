from fastapi import FastAPI
from app.api.dashboard import router as dashboard_router
from app.api.health import router as health_router
from app.api.market import router as market_router
from app.api.reports import router as reports_router
from app.api.strategies import router as strategies_router
from app.api.v1 import router as v1_router

app = FastAPI(title="Intraday Options-Buying Bot (PAPER)")
app.include_router(health_router)
app.include_router(dashboard_router)
app.include_router(v1_router)
app.include_router(market_router)
app.include_router(strategies_router)
app.include_router(reports_router)
