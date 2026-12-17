from fastapi import APIRouter, Depends, Query
from app.api.dashboard import require_auth

router = APIRouter(prefix="/api/v1/market", dependencies=[Depends(require_auth)])


@router.get("/watch")
def get_market_watch(segment: str = Query(default="INDEX")) -> dict:
    # Returns empty items with explicit data_source until SmartAPI WebSocket is streaming
    return {
        "segment": segment.upper(),
        "data_source": "LIVE_FEED_REQUIRED",
        "items": [],
    }


@router.get("/options-chain")
def get_options_chain(
    underlying: str = Query(default="NIFTY"),
    expiry: str | None = Query(default=None),
) -> dict:
    # PCR methodology: total_put_oi / total_call_oi when live OI is available
    return {
        "underlying": underlying.upper(),
        "expiry": expiry,
        "atm_strike": None,
        "pcr": None,
        "pcr_methodology": "total_put_oi / total_call_oi",
        "data_source": "LIVE_FEED_REQUIRED",
        "rows": [],
    }
