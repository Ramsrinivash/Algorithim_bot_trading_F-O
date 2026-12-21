from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dashboard import require_auth
from app.api.health import broker
from app.core.database import SessionLocal
from app.db.schema import PriceAlert, Watchlist, WatchlistInstrument

IST = ZoneInfo("Asia/Kolkata")
router = APIRouter(prefix="/api/v1/watchlists", dependencies=[Depends(require_auth)])


def _get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class WatchlistCreate(BaseModel):
    name: str
    is_default: bool = False


class WatchlistRename(BaseModel):
    name: str


class InstrumentAdd(BaseModel):
    symbol: str
    token: str
    exchange: str
    instrument_type: str = "OPTIDX"
    expiry: str = ""
    strike: Decimal = Decimal("0.00")
    option_type: str = ""
    lot_size: int = 1
    tick_size: Decimal = Decimal("0.05")


class ReorderRequest(BaseModel):
    tokens: list[str]


class AlertCreate(BaseModel):
    token: str
    symbol: str
    condition: str
    threshold: Decimal


@router.get("")
def list_watchlists(db: Session = Depends(_get_db)) -> dict:
    rows = db.execute(select(Watchlist).order_by(Watchlist.id)).scalars().all()
    if not rows:
        default_wl = Watchlist(name="Default Watchlist", is_default=True, created_at=datetime.now(IST))
        db.add(default_wl)
        db.commit()
        db.refresh(default_wl)
        rows = [default_wl]
    return {"items": [{"id": w.id, "name": w.name, "is_default": w.is_default} for w in rows]}


@router.post("")
def create_watchlist(req: WatchlistCreate, db: Session = Depends(_get_db)) -> dict:
    existing = db.execute(select(Watchlist).where(Watchlist.name == req.name)).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail="Watchlist name already exists")
    wl = Watchlist(name=req.name, is_default=req.is_default, created_at=datetime.now(IST))
    db.add(wl)
    db.commit()
    db.refresh(wl)
    return {"id": wl.id, "name": wl.name, "is_default": wl.is_default}


@router.patch("/{wl_id}")
def rename_watchlist(wl_id: int, req: WatchlistRename, db: Session = Depends(_get_db)) -> dict:
    wl = db.get(Watchlist, wl_id)
    if not wl:
        raise HTTPException(status_code=404, detail="Watchlist not found")
    wl.name = req.name
    db.commit()
    return {"id": wl.id, "name": wl.name}


@router.delete("/{wl_id}")
def delete_watchlist(wl_id: int, db: Session = Depends(_get_db)) -> dict:
    wl = db.get(Watchlist, wl_id)
    if not wl:
        raise HTTPException(status_code=404, detail="Watchlist not found")
    if wl.is_default:
        raise HTTPException(status_code=400, detail="Cannot delete default watchlist")
    db.delete(wl)
    db.commit()
    return {"deleted": True}


@router.post("/{wl_id}/instruments")
def add_instrument(wl_id: int, req: InstrumentAdd, db: Session = Depends(_get_db)) -> dict:
    dup = db.execute(
        select(WatchlistInstrument).where(
            WatchlistInstrument.watchlist_id == wl_id,
            WatchlistInstrument.token == req.token,
        )
    ).scalar_one_or_none()
    if dup:
        raise HTTPException(status_code=400, detail="Instrument already in watchlist")

    count = len(db.execute(select(WatchlistInstrument).where(WatchlistInstrument.watchlist_id == wl_id)).scalars().all())
    item = WatchlistInstrument(
        watchlist_id=wl_id,
        symbol=req.symbol,
        token=req.token,
        exchange=req.exchange,
        instrument_type=req.instrument_type,
        expiry=req.expiry,
        strike=req.strike,
        option_type=req.option_type,
        lot_size=req.lot_size,
        tick_size=req.tick_size,
        position=count,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "token": item.token, "symbol": item.symbol}


@router.delete("/{wl_id}/instruments/{token}")
def remove_instrument(wl_id: int, token: str, db: Session = Depends(_get_db)) -> dict:
    item = db.execute(
        select(WatchlistInstrument).where(
            WatchlistInstrument.watchlist_id == wl_id,
            WatchlistInstrument.token == token,
        )
    ).scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Instrument not found")
    db.delete(item)
    db.commit()
    return {"removed": token}


@router.patch("/{wl_id}/instruments/reorder")
def reorder_instruments(wl_id: int, req: ReorderRequest, db: Session = Depends(_get_db)) -> dict:
    items = db.execute(
        select(WatchlistInstrument).where(WatchlistInstrument.watchlist_id == wl_id)
    ).scalars().all()
    pos_map = {tok: idx for idx, tok in enumerate(req.tokens)}
    for item in items:
        if item.token in pos_map:
            item.position = pos_map[item.token]
    db.commit()
    return {"reordered": True}


@router.get("/{wl_id}/market-data")
def get_watchlist_market_data(wl_id: int, db: Session = Depends(_get_db)) -> dict:
    items = db.execute(
        select(WatchlistInstrument)
        .where(WatchlistInstrument.watchlist_id == wl_id)
        .order_by(WatchlistInstrument.position)
    ).scalars().all()

    rows = []
    now_str = datetime.now(IST).strftime("%H:%M:%S IST")
    for it in items:
        ltp = open_p = high_p = low_p = close_p = chg = chg_pct = None
        if broker.is_session_valid() and broker.client:
            try:
                resp = broker.client.ltpData(it.exchange, it.symbol, it.token)
                if isinstance(resp, dict) and resp.get("status") and resp.get("data"):
                    d = resp["data"]
                    ltp = float(d.get("ltp", 0))
                    close_p = float(d.get("close", 0))
                    open_p = d.get("open")
                    high_p = d.get("high")
                    low_p = d.get("low")
                    if close_p > 0:
                        chg = round(ltp - close_p, 2)
                        chg_pct = round((chg / close_p) * 100, 2)
            except Exception:
                pass
        rows.append(
            {
                "id": it.id,
                "symbol": it.symbol,
                "token": it.token,
                "exchange": it.exchange,
                "instrument_type": it.instrument_type,
                "expiry": it.expiry,
                "strike": float(it.strike),
                "option_type": it.option_type,
                "lot_size": it.lot_size,
                "tick_size": float(it.tick_size),
                "ltp": ltp,
                "change": chg,
                "change_pct": chg_pct,
                "open": open_p,
                "high": high_p,
                "low": low_p,
                "prev_close": close_p,
                "timestamp": now_str if ltp is not None else "N/A",
            }
        )
    return {"watchlist_id": wl_id, "connected": broker.is_session_valid(), "items": rows}


@router.post("/alerts")
def create_alert(req: AlertCreate, db: Session = Depends(_get_db)) -> dict:
    alert = PriceAlert(
        token=req.token,
        symbol=req.symbol,
        condition=req.condition,
        threshold=req.threshold,
        triggered=False,
        created_at=datetime.now(IST),
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return {"id": alert.id, "symbol": alert.symbol, "condition": alert.condition}
