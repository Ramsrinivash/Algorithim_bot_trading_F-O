from fastapi import FastAPI
from app.api.health import router as health_router

app = FastAPI(title="Intraday Options-Buying Bot (Phase 1)")
app.include_router(health_router)
