from dataclasses import dataclass
from datetime import datetime, time
from zoneinfo import ZoneInfo
from app.core.logging import get_logger

IST = ZoneInfo("Asia/Kolkata")
logger = get_logger(__name__)

RANGE_START = time(9, 15)
RANGE_END = time(9, 30)
ENTRY_CUTOFF = time(14, 30)


@dataclass
class OpeningRange:
    high: float
    low: float
    is_complete: bool = False


@dataclass
class SignalResult:
    signal: str | None  # "CE", "PE", or None
    reason: str


class OpeningRangeStrategy:
    """Computes 9:15-9:30 IST index range and generates CE/PE signals with VWAP confirmation."""

    def __init__(self) -> None:
        self.range_high: float | None = None
        self.range_low: float | None = None

    def update_range(self, candle_ts: datetime, high: float, low: float) -> OpeningRange | None:
        t = candle_ts.astimezone(IST).time()
        if RANGE_START <= t < RANGE_END:
            self.range_high = high if self.range_high is None else max(self.range_high, high)
            self.range_low = low if self.range_low is None else min(self.range_low, low)
            return OpeningRange(high=self.range_high, low=self.range_low, is_complete=False)
        if t >= RANGE_END and self.range_high is not None and self.range_low is not None:
            return OpeningRange(high=self.range_high, low=self.range_low, is_complete=True)
        return None

    def evaluate(
        self,
        candle_ts: datetime,
        index_close: float,
        futures_price: float,
        futures_vwap: float,
    ) -> SignalResult:
        ts_ist = candle_ts.astimezone(IST)
        if ts_ist.time() >= ENTRY_CUTOFF:
            reason = f"Rejected: entry cutoff reached ({ts_ist.strftime('%H:%M')} >= 14:30 IST)."
            logger.info(reason)
            return SignalResult(signal=None, reason=reason)

        if self.range_high is None or self.range_low is None or ts_ist.time() < RANGE_END:
            reason = f"Rejected: 9:15-9:30 opening range not complete at {ts_ist.strftime('%H:%M')}."
            logger.info(reason)
            return SignalResult(signal=None, reason=reason)

        if index_close > self.range_high and futures_price > futures_vwap:
            reason = (
                f"SIGNAL CE: close ({index_close}) > range_high ({self.range_high}) "
                f"and futures ({futures_price}) > VWAP ({futures_vwap})."
            )
            logger.info(reason)
            return SignalResult(signal="CE", reason=reason)

        if index_close < self.range_low and futures_price < futures_vwap:
            reason = (
                f"SIGNAL PE: close ({index_close}) < range_low ({self.range_low}) "
                f"and futures ({futures_price}) < VWAP ({futures_vwap})."
            )
            logger.info(reason)
            return SignalResult(signal="PE", reason=reason)

        reason = (
            f"Rejected: no breakout+VWAP alignment (close={index_close}, "
            f"range=[{self.range_low}, {self.range_high}], fut={futures_price}, vwap={futures_vwap})."
        )
        logger.info(reason)
        return SignalResult(signal=None, reason=reason)
