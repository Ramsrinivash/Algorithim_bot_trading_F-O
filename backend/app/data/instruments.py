from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
import httpx
from app.core.logging import get_logger

IST = ZoneInfo("Asia/Kolkata")
logger = get_logger(__name__)
SCRIP_MASTER_URL = "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"


def _parse_expiry(exp_str: str) -> date | None:
    if not exp_str:
        return None
    for fmt in ("%d%b%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(exp_str.strip().upper(), fmt).date()
        except ValueError:
            continue
    return None


class InstrumentMaster:
    """Loads Angel One's daily scrip master and resolves tokens, expiries, strikes, and lot sizes."""

    def __init__(self) -> None:
        self.instruments: list[dict] = []
        self.last_loaded_date: date | None = None

    def load_from_list(self, items: list[dict]) -> int:
        self.instruments = items
        self.last_loaded_date = datetime.now(IST).date()
        return len(self.instruments)

    def load_daily(self, force: bool = False) -> int:
        today = datetime.now(IST).date()
        if not force and self.last_loaded_date == today and self.instruments:
            return len(self.instruments)
        resp = httpx.get(SCRIP_MASTER_URL, timeout=30.0)
        resp.raise_for_status()
        count = self.load_from_list(resp.json())
        logger.info("Loaded %d instruments from Angel One Scrip Master.", count)
        return count

    def get_nearest_expiry(self, name: str, exch_seg: str, ref_date: date | None = None) -> date | None:
        today = ref_date or datetime.now(IST).date()
        expiries = sorted(
            {
                exp
                for item in self.instruments
                if item.get("name", "").upper() == name.upper()
                and item.get("exch_seg", "").upper() == exch_seg.upper()
                and (exp := _parse_expiry(item.get("expiry", ""))) is not None
                and exp >= today
            }
        )
        return expiries[0] if expiries else None

    def get_nearest_future(self, name: str, exch_seg: str, ref_date: date | None = None) -> dict | None:
        today = ref_date or datetime.now(IST).date()
        futs = []
        for item in self.instruments:
            if (
                item.get("name", "").upper() == name.upper()
                and item.get("exch_seg", "").upper() == exch_seg.upper()
                and item.get("instrumenttype") == "FUTIDX"
            ):
                exp = _parse_expiry(item.get("expiry", ""))
                if exp and exp >= today:
                    futs.append((exp, item))
        futs.sort(key=lambda x: x[0])
        return futs[0][1] if futs else None

    def get_near_atm_options(
        self,
        name: str,
        exch_seg: str,
        spot_price: float,
        num_strikes_each_side: int = 2,
        ref_date: date | None = None,
    ) -> list[dict]:
        expiry = self.get_nearest_expiry(name, exch_seg, ref_date=ref_date)
        if not expiry:
            return []

        options = []
        for item in self.instruments:
            if (
                item.get("name", "").upper() == name.upper()
                and item.get("exch_seg", "").upper() == exch_seg.upper()
                and item.get("instrumenttype") == "OPTIDX"
                and _parse_expiry(item.get("expiry", "")) == expiry
            ):
                try:
                    strike = float(item.get("strike", 0)) / 100.0
                except (TypeError, ValueError):
                    continue
                options.append((strike, item))

        unique_strikes = sorted({s for s, _ in options})
        if not unique_strikes:
            return []

        atm_idx = min(range(len(unique_strikes)), key=lambda i: abs(unique_strikes[i] - spot_price))
        low = max(0, atm_idx - num_strikes_each_side)
        high = min(len(unique_strikes), atm_idx + num_strikes_each_side + 1)
        target_strikes = set(unique_strikes[low:high])

        return [item for strike, item in options if strike in target_strikes]
