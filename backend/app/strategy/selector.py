from datetime import date, datetime
from zoneinfo import ZoneInfo
from app.core.logging import get_logger
from app.data.instruments import InstrumentMaster, _parse_expiry

IST = ZoneInfo("Asia/Kolkata")
logger = get_logger(__name__)


def select_underlying(master: InstrumentMaster, today: date | None = None) -> tuple[str, str, str]:
    """
    Returns (name, exch_seg, reason).
    NIFTY (NFO) by default; SENSEX (BFO) on NIFTY expiry days.
    """
    ref = today or datetime.now(IST).date()
    nifty_expiry = master.get_nearest_expiry("NIFTY", "NFO", ref_date=ref)
    if nifty_expiry == ref:
        reason = f"Today ({ref}) is NIFTY expiry; switching underlying to SENSEX (BFO)."
        logger.info(reason)
        return "SENSEX", "BFO", reason
    reason = f"Defaulting underlying to NIFTY (NFO); next NIFTY expiry is {nifty_expiry}."
    logger.info(reason)
    return "NIFTY", "NFO", reason


def select_atm_option(
    master: InstrumentMaster,
    name: str,
    exch_seg: str,
    spot_price: float,
    option_type: str,  # "CE" or "PE"
    today: date | None = None,
) -> tuple[dict | None, str]:
    """
    Selects ATM option for nearest expiry, NEVER same-day expiry (expiry > today).
    """
    ref = today or datetime.now(IST).date()
    valid_expiries = sorted(
        {
            exp
            for item in master.instruments
            if item.get("name", "").upper() == name.upper()
            and item.get("exch_seg", "").upper() == exch_seg.upper()
            and item.get("instrumenttype") == "OPTIDX"
            and (exp := _parse_expiry(item.get("expiry", ""))) is not None
            and exp > ref  # Never same-day expiry
        }
    )
    if not valid_expiries:
        reason = f"Rejected: no future expiry (> {ref}) found for {name} ({exch_seg})."
        logger.info(reason)
        return None, reason

    target_expiry = valid_expiries[0]
    candidates = []
    for item in master.instruments:
        if (
            item.get("name", "").upper() == name.upper()
            and item.get("exch_seg", "").upper() == exch_seg.upper()
            and item.get("instrumenttype") == "OPTIDX"
            and _parse_expiry(item.get("expiry", "")) == target_expiry
            and item.get("symbol", "").upper().endswith(option_type.upper())
        ):
            try:
                strike = float(item.get("strike", 0)) / 100.0
            except (TypeError, ValueError):
                continue
            candidates.append((strike, item))

    if not candidates:
        reason = f"Rejected: no {option_type} contracts found for {name} expiry {target_expiry}."
        logger.info(reason)
        return None, reason

    atm_strike, atm_item = min(candidates, key=lambda x: abs(x[0] - spot_price))
    reason = f"Selected {atm_item.get('symbol')} (ATM={atm_strike}, expiry={target_expiry})."
    logger.info(reason)
    return atm_item, reason
