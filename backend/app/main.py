from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.api.backtest import router as backtest_router
from app.api.dashboard import router as dashboard_router
from app.api.health import broker, router as health_router
from app.api.forward_test import router as forward_test_router
from app.api.live_pilot import router as live_pilot_router
from app.api.shadow import router as shadow_router
from app.api.portfolio import router as portfolio_router
from app.api.algo_execution import router as algo_execution_router
from app.api.journal import router as journal_router
from app.api.performance_reports import router as performance_reports_router
from app.api.settings import router as settings_router
from app.api.admin import router as admin_router
from app.api.pipeline import router as pipeline_router
from app.api.trading_mode_v2 import router as trading_mode_v2_router
from app.api.angel_one_live import router as angel_one_live_router
from app.api.candle_cache import router as candle_cache_router
from app.api.trade_suggestion import router as trade_suggestion_router
from app.api.auto_trader import router as auto_trader_router
from app.api.market import router as market_router
from app.api.options import router as options_router
from app.api.orders import router as orders_router
from app.api.reports import router as reports_router
from app.api.risk import router as risk_router
from app.api.strategies import router as strategies_router
from app.api.system import router as system_router
from app.api.trading_mode import router as trading_mode_router
from app.api.v1 import router as v1_router
from app.api.watchlists import router as watchlists_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        broker.login()
    except Exception:
        pass
    yield


app = FastAPI(title="Intraday Options-Buying Bot (PAPER)", lifespan=lifespan)
app.include_router(health_router)
app.include_router(dashboard_router)
app.include_router(v1_router)
app.include_router(market_router)
app.include_router(strategies_router)
app.include_router(reports_router)
app.include_router(forward_test_router)
app.include_router(trading_mode_router)
app.include_router(watchlists_router)
app.include_router(options_router)
app.include_router(backtest_router)
app.include_router(risk_router)
app.include_router(orders_router)
app.include_router(system_router)
app.include_router(live_pilot_router)
app.include_router(shadow_router)
app.include_router(portfolio_router)
app.include_router(algo_execution_router)
app.include_router(journal_router)
app.include_router(performance_reports_router)
app.include_router(settings_router)
app.include_router(admin_router)
app.include_router(pipeline_router)
app.include_router(trading_mode_v2_router)
app.include_router(angel_one_live_router)
app.include_router(candle_cache_router)
app.include_router(trade_suggestion_router)
app.include_router(auto_trader_router)
