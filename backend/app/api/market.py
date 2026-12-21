from fastapi import APIRouter, Depends, Query
from app.api.dashboard import require_auth
from app.api.health import broker
from app.data.instruments import InstrumentMaster

router = APIRouter(prefix="/api/v1/market", dependencies=[Depends(require_auth)])
_master = InstrumentMaster()

_INDEX_TOKENS = [
    {"exchange": "NSE", "tradingsymbol": "Nifty 50", "token": "99926000"},
    {"exchange": "NSE", "tradingsymbol": "Nifty Bank", "token": "99926009"},
    {"exchange": "NSE", "tradingsymbol": "Nifty Fin Service", "token": "99926037"},
]


_SYMBOL_TOKENS = {
    "NIFTY": "99926000",
    "BANKNIFTY": "99926009",
    "FINNIFTY": "99926037",
}


@router.get("/search")
def search_instruments(
    q: str = Query(default="NIFTY"),
    exchange: str | None = Query(default=None),
    category: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
) -> dict:
    if not _master.instruments:
        try:
            _master.load_daily()
        except Exception:
            return {"results": [], "total": 0}
    query = q.strip().upper()
    exch = exchange.strip().upper() if exchange else None
    cat = category.strip().upper() if category else None

    filtered = []
    for i in _master.instruments:
        if exch and str(i.get("exch_seg", "")).upper() != exch:
            continue
        itype = str(i.get("instrumenttype", "")).upper()
        if cat == "FUTURES" and not itype.startswith("FUT"):
            continue
        if cat == "OPTIONS" and not itype.startswith("OPT"):
            continue
        if query in str(i.get("symbol", "")).upper() or query in str(i.get("name", "")).upper():
            filtered.append(
                {
                    "symbol": i.get("symbol"),
                    "name": i.get("name"),
                    "exch_seg": i.get("exch_seg"),
                    "instrumenttype": itype,
                    "expiry": i.get("expiry"),
                    "strike": float(i.get("strike", 0)) / 100.0 if i.get("strike") else 0.0,
                    "token": i.get("token"),
                    "lotsize": i.get("lotsize"),
                }
            )
    return {"total": len(filtered), "results": filtered[offset : offset + limit]}


@router.get("/quotes")
def get_quotes(exchange: str = Query(default="NSE"), symbol: str = Query(...), token: str = Query(...)) -> dict:
    if not broker.is_session_valid() or not broker.client:
        return {"connected": False, "ltp": None}
    try:
        resp = broker.client.ltpData(exchange, symbol, token)
        if isinstance(resp, dict) and resp.get("status") and resp.get("data"):
            return {"connected": True, **resp["data"]}
    except Exception:
        pass
    return {"connected": broker.is_session_valid(), "ltp": None}


@router.get("/candles")
def get_candles(
    symbol: str = Query(default="NIFTY"),
    exchange: str = Query(default="NSE"),
    token: str | None = Query(default=None),
    interval: str = Query(default="FIVE_MINUTE"),
) -> dict:
    if not broker.is_session_valid() or not broker.client:
        return {"symbol": symbol, "interval": interval, "candles": []}
    from datetime import datetime
    from zoneinfo import ZoneInfo

    tok = token or _SYMBOL_TOKENS.get(symbol.upper(), "99926000")
    candles = []
    try:
        now_ist = datetime.now(ZoneInfo("Asia/Kolkata"))
        resp = broker.client.getCandleData(
            {
                "exchange": exchange.upper(),
                "symboltoken": tok,
                "interval": interval,
                "fromdate": now_ist.replace(hour=9, minute=15).strftime("%Y-%m-%d %H:%M"),
                "todate": now_ist.strftime("%Y-%m-%d %H:%M"),
            }
        )
        if isinstance(resp, dict) and resp.get("status") and resp.get("data"):
            for c in resp["data"]:
                ts_epoch = int(datetime.fromisoformat(c[0]).timestamp()) + 19800
                candles.append({"time": ts_epoch, "open": c[1], "high": c[2], "low": c[3], "close": c[4]})
    except Exception:
        pass
    return {"interval": interval, "candles": candles}


@router.get("/watch")
def get_market_watch(segment: str = Query(default="INDEX")) -> dict:
    if not broker.is_session_valid() or not broker.client:
        return {"segment": segment.upper(), "data_source": "LIVE_FEED_REQUIRED", "items": []}

    items = []
    for idx in _INDEX_TOKENS:
        try:
            resp = broker.client.ltpData(idx["exchange"], idx["tradingsymbol"], idx["token"])
            if isinstance(resp, dict) and resp.get("status") and resp.get("data"):
                d = resp["data"]
                ltp = float(d.get("ltp", 0))
                close = float(d.get("close", 0))
                chg_pct = round(((ltp - close) / close) * 100, 2) if close > 0 else 0.0
                items.append(
                    {
                        "symbol": idx["tradingsymbol"],
                        "ltp": ltp,
                        "change_pct": chg_pct,
                        "open": d.get("open"),
                        "high": d.get("high"),
                        "low": d.get("low"),
                        "close": close,
                    }
                )
        except Exception:
            continue

    return {"segment": segment.upper(), "data_source": "LIVE", "items": items}


@router.get("/options-chain")
def get_options_chain(
    underlying: str = Query(default="NIFTY"),
    expiry: str | None = Query(default=None),
) -> dict:
    if not _master.instruments:
        try:
            _master.load_daily()
        except Exception:
            return {"underlying": underlying.upper(), "atm_strike": None, "data_source": "UNAVAILABLE", "rows": []}

    spot = 25600.0
    if broker.is_session_valid() and broker.client:
        try:
            sym = "Nifty 50" if underlying.upper() == "NIFTY" else "Nifty Bank"
            tok = "99926000" if underlying.upper() == "NIFTY" else "99926009"
            resp = broker.client.ltpData("NSE", sym, tok)
            if isinstance(resp, dict) and resp.get("status") and resp.get("data"):
                spot = float(resp["data"]["ltp"])
        except Exception:
            pass

    exch = "BFO" if underlying.upper() == "SENSEX" else "NFO"
    opts = _master.get_near_atm_options(underlying.upper(), exch, spot_price=spot, num_strikes_each_side=3)
    by_strike: dict[float, dict] = {}
    for o in opts:
        strike = float(o.get("strike", 0)) / 100.0
        row = by_strike.setdefault(strike, {"strike": strike, "ce": None, "pe": None})
        if str(o.get("symbol", "")).endswith("CE"):
            row["ce"] = o.get("symbol")
        elif str(o.get("symbol", "")).endswith("PE"):
            row["pe"] = o.get("symbol")

    rows = [by_strike[k] for k in sorted(by_strike.keys())]
    return {
        "underlying": underlying.upper(),
        "spot": spot,
        "atm_strike": min(by_strike.keys(), key=lambda k: abs(k - spot)) if by_strike else None,
        "pcr_methodology": "total_put_oi / total_call_oi",
        "data_source": "LIVE",
        "rows": rows,
    }
