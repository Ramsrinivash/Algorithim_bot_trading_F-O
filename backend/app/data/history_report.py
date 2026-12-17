from datetime import datetime
from zoneinfo import ZoneInfo
from app.broker.angel_one import AngelOneBroker
from app.data.instruments import InstrumentMaster, _parse_expiry

IST = ZoneInfo("Asia/Kolkata")


def report_option_history_availability(
    broker: AngelOneBroker,
    master: InstrumentMaster,
    sample_tokens: list[dict] | None = None,
) -> dict:
    """
    Reports what real option history is available from Angel One SmartAPI,
    including whether expired contracts are present in Scrip Master / getCandleData.
    """
    today = datetime.now(IST).date()
    expired_in_master = [
        item
        for item in master.instruments
        if item.get("instrumenttype") == "OPTIDX"
        and (exp := _parse_expiry(item.get("expiry", ""))) is not None
        and exp < today
    ]
    active_in_master = [
        item
        for item in master.instruments
        if item.get("instrumenttype") == "OPTIDX"
        and (exp := _parse_expiry(item.get("expiry", ""))) is not None
        and exp >= today
    ]

    candle_checks = []
    if broker.is_session_valid() and broker.client and sample_tokens:
        for item in sample_tokens:
            resp = broker.client.getCandleData(
                {
                    "exchange": item["exch_seg"],
                    "symboltoken": item["token"],
                    "interval": "FIVE_MINUTE",
                    "fromdate": (datetime.now(IST).replace(hour=9, minute=15)).strftime("%Y-%m-%d %H:%M"),
                    "todate": datetime.now(IST).strftime("%Y-%m-%d %H:%M"),
                }
            )
            candles = resp.get("data", []) if isinstance(resp, dict) and resp.get("status") else []
            candle_checks.append(
                {
                    "symbol": item.get("symbol"),
                    "expiry": item.get("expiry"),
                    "candles_returned": len(candles),
                }
            )

    return {
        "expired_contracts_in_scrip_master": len(expired_in_master),
        "active_contracts_in_scrip_master": len(active_in_master),
        "candle_checks": candle_checks,
    }
