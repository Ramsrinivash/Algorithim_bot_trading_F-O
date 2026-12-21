from datetime import datetime
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, Query

from app.api.dashboard import require_auth
from app.api.health import broker
from app.api.market import _master
from app.data.instruments import _parse_expiry

IST = ZoneInfo("Asia/Kolkata")
router = APIRouter(prefix="/api/v1/options", dependencies=[Depends(require_auth)])


def _ensure_master() -> None:
    if not _master.instruments:
        try:
            _master.load_daily()
        except Exception:
            pass


def compute_max_pain(rows: list[dict]) -> float | None:
    """
    Max Pain: strike price that minimizes total intrinsic payout to option buyers
    using actual available Call/Put OI. Returns None if no OI data is available.
    """
    strikes = [r["strike"] for r in rows]
    if not strikes:
        return None
    total_oi = sum((r.get("ce_oi") or 0) + (r.get("pe_oi") or 0) for r in rows)
    if total_oi == 0:
        return None

    best_strike = None
    min_payout = None
    for s_exp in strikes:
        payout = 0.0
        for r in rows:
            k = r["strike"]
            ce_oi = r.get("ce_oi") or 0
            pe_oi = r.get("pe_oi") or 0
            if s_exp > k:
                payout += (s_exp - k) * ce_oi
            elif s_exp < k:
                payout += (k - s_exp) * pe_oi
        if min_payout is None or payout < min_payout:
            min_payout = payout
            best_strike = s_exp
    return best_strike


@router.get("/underlyings")
def get_underlyings() -> dict:
    _ensure_master()
    indices = ["NIFTY", "BANKNIFTY", "FINNIFTY", "SENSEX"]
    stocks = sorted(
        {
            str(i.get("name", "")).upper()
            for i in _master.instruments
            if i.get("instrumenttype") == "OPTSTK" and i.get("name")
        }
    )[:30]
    return {"indices": indices, "stocks": stocks}


@router.get("/expiries")
def get_expiries(underlying: str = Query(default="NIFTY")) -> dict:
    _ensure_master()
    today = datetime.now(IST).date()
    exch = "BFO" if underlying.upper() == "SENSEX" else "NFO"
    expiries = sorted(
        {
            exp.isoformat()
            for i in _master.instruments
            if str(i.get("name", "")).upper() == underlying.upper()
            and str(i.get("exch_seg", "")).upper() == exch
            and i.get("instrumenttype") in ("OPTIDX", "OPTSTK")
            and (exp := _parse_expiry(i.get("expiry", ""))) is not None
            and exp >= today
        }
    )
    return {"underlying": underlying.upper(), "expiries": expiries}


@router.get("/chain")
def get_options_chain_v2(
    underlying: str = Query(default="NIFTY"),
    expiry: str | None = Query(default=None),
    strikes_each_side: int = Query(default=5, ge=1, le=20),
) -> dict:
    _ensure_master()
    exch = "BFO" if underlying.upper() == "SENSEX" else "NFO"

    spot = 25600.0 if underlying.upper() == "NIFTY" else 63800.0
    if broker.is_session_valid() and broker.client:
        try:
            sym = "Nifty 50" if underlying.upper() == "NIFTY" else "Nifty Bank"
            tok = "99926000" if underlying.upper() == "NIFTY" else "99926009"
            resp = broker.client.ltpData("NSE", sym, tok)
            if isinstance(resp, dict) and resp.get("status") and resp.get("data"):
                spot = float(resp["data"]["ltp"])
        except Exception:
            pass

    opts = _master.get_near_atm_options(
        underlying.upper(), exch, spot_price=spot, num_strikes_each_side=strikes_each_side
    )
    by_strike: dict[float, dict] = {}
    for o in opts:
        strike = float(o.get("strike", 0)) / 100.0
        row = by_strike.setdefault(
            strike,
            {
                "strike": strike,
                "ce_symbol": None,
                "ce_token": None,
                "ce_ltp": None,
                "ce_oi": None,
                "ce_itm": strike < spot,
                "pe_symbol": None,
                "pe_token": None,
                "pe_ltp": None,
                "pe_oi": None,
                "pe_itm": strike > spot,
                "lot_size": int(o.get("lotsize") or 1),
            },
        )
        if str(o.get("symbol", "")).endswith("CE"):
            row["ce_symbol"] = o.get("symbol")
            row["ce_token"] = o.get("token")
        elif str(o.get("symbol", "")).endswith("PE"):
            row["pe_symbol"] = o.get("symbol")
            row["pe_token"] = o.get("token")

    rows = [by_strike[k] for k in sorted(by_strike.keys())]
    atm = min(by_strike.keys(), key=lambda k: abs(k - spot)) if by_strike else None
    total_ce_oi = sum(r["ce_oi"] or 0 for r in rows)
    total_pe_oi = sum(r["pe_oi"] or 0 for r in rows)
    pcr = round(total_pe_oi / total_ce_oi, 2) if total_ce_oi > 0 else None

    return {
        "underlying": underlying.upper(),
        "exchange": exch,
        "spot": spot,
        "atm_strike": atm,
        "pcr": pcr,
        "max_pain": compute_max_pain(rows),
        "rows": rows,
    }
