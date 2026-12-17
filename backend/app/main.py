from fastapi import FastAPI
from app.api.dashboard import router as dashboard_router
from app.api.health import router as health_router

app = FastAPI(title="Intraday Options-Buying Bot (PAPER)")
app.include_router(health_router)
app.include_router(dashboard_router)
