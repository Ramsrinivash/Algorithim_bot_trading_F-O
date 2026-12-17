from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo
from sqlalchemy.orm import Session
from app.data.models import Candle5m

IST = ZoneInfo("Asia/Kolkata")


def floor_to_5min(dt: datetime) -> datetime:
    dt_ist = dt.astimezone(IST)
    return dt_ist.replace(minute=(dt_ist.minute // 5) * 5, second=0, microsecond=0)


@dataclass
class ActiveCandle:
    symbol: str
    token: str
    exchange: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int = 0
    vwap: float | None = None


class CandleAndVWAPBuilder:
    """Aggregates live ticks into 5-min OHLCV candles and computes daily futures VWAP."""

    def __init__(self) -> None:
        self._active: dict[str, ActiveCandle] = {}
        self._vwap_pv: dict[str, float] = {}
        self._vwap_vol: dict[str, int] = {}
        self._vwap_date: dict[str, object] = {}

    def process_tick(
        self,
        token: str,
        symbol: str,
        exchange: str,
        price: float,
        volume_delta: int,
        ts: datetime,
        is_future: bool = False,
    ) -> ActiveCandle | None:
        bucket = floor_to_5min(ts)
        tick_date = bucket.date()

        vwap_val: float | None = None
        if is_future:
            if self._vwap_date.get(token) != tick_date:
                self._vwap_pv[token] = 0.0
                self._vwap_vol[token] = 0
                self._vwap_date[token] = tick_date
            if volume_delta > 0:
                self._vwap_pv[token] += price * volume_delta
                self._vwap_vol[token] += volume_delta
            if self._vwap_vol.get(token, 0) > 0:
                vwap_val = round(self._vwap_pv[token] / self._vwap_vol[token], 2)

        completed: ActiveCandle | None = None
        cur = self._active.get(token)
        if cur and cur.timestamp != bucket:
            completed = cur
            cur = None

        if cur is None:
            self._active[token] = ActiveCandle(
                symbol=symbol,
                token=token,
                exchange=exchange,
                timestamp=bucket,
                open=price,
                high=price,
                low=price,
                close=price,
                volume=max(0, volume_delta),
                vwap=vwap_val,
            )
        else:
            cur.high = max(cur.high, price)
            cur.low = min(cur.low, price)
            cur.close = price
            cur.volume += max(0, volume_delta)
            if vwap_val is not None:
                cur.vwap = vwap_val

        return completed


def save_candle(db: Session, candle: ActiveCandle) -> Candle5m:
    row = Candle5m(
        symbol=candle.symbol,
        token=candle.token,
        exchange=candle.exchange,
        timestamp=candle.timestamp,
        open=candle.open,
        high=candle.high,
        low=candle.low,
        close=candle.close,
        volume=candle.volume,
        vwap=candle.vwap,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row
