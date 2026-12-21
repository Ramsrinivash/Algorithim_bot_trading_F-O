from math import sqrt
from typing import Literal

Operator = Literal[">", "<", ">=", "<=", "==", "CROSSES_ABOVE", "CROSSES_BELOW"]


def compute_sma(prices: list[float], period: int) -> float | None:
    if period <= 0 or len(prices) < period:
        return None
    return round(sum(prices[-period:]) / period, 4)


def compute_ema(prices: list[float], period: int) -> float | None:
    if period <= 0 or len(prices) < period:
        return None
    k = 2.0 / (period + 1)
    ema = sum(prices[:period]) / period
    for p in prices[period:]:
        ema = (p * k) + (ema * (1 - k))
    return round(ema, 4)


def compute_rsi(prices: list[float], period: int = 14) -> float | None:
    if period <= 0 or len(prices) < period + 1:
        return None
    deltas = [prices[i] - prices[i - 1] for i in range(1, len(prices))]
    gains = [max(0.0, d) for d in deltas[-period:]]
    losses = [abs(min(0.0, d)) for d in deltas[-period:]]
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return round(100.0 - (100.0 / (1.0 + rs)), 2)


def compute_macd(prices: list[float], fast: int = 12, slow: int = 26) -> float | None:
    ema_fast = compute_ema(prices, fast)
    ema_slow = compute_ema(prices, slow)
    if ema_fast is None or ema_slow is None:
        return None
    return round(ema_fast - ema_slow, 4)


def compute_bollinger(prices: list[float], period: int = 20, num_std: float = 2.0) -> tuple[float, float, float] | None:
    mid = compute_sma(prices, period)
    if mid is None:
        return None
    window = prices[-period:]
    variance = sum((x - mid) ** 2 for x in window) / period
    sd = sqrt(variance)
    return round(mid + num_std * sd, 4), mid, round(mid - num_std * sd, 4)


def compute_atr(highs: list[float], lows: list[float], closes: list[float], period: int = 14) -> float | None:
    if len(highs) < period + 1 or len(lows) < period + 1 or len(closes) < period + 1:
        return None
    trs = []
    for i in range(1, len(closes)):
        tr = max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1]))
        trs.append(tr)
    return round(sum(trs[-period:]) / period, 4)


def evaluate_condition(
    lhs: float,
    op: Operator,
    rhs: float,
    prev_lhs: float | None = None,
    prev_rhs: float | None = None,
) -> bool:
    if op == ">":
        return lhs > rhs
    if op == "<":
        return lhs < rhs
    if op == ">=":
        return lhs >= rhs
    if op == "<=":
        return lhs <= rhs
    if op == "==":
        return lhs == rhs
    if op == "CROSSES_ABOVE":
        return prev_lhs is not None and prev_rhs is not None and prev_lhs <= prev_rhs and lhs > rhs
    if op == "CROSSES_BELOW":
        return prev_lhs is not None and prev_rhs is not None and prev_lhs >= prev_rhs and lhs < rhs
    return False


def evaluate_group(results: list[bool], logic: Literal["AND", "OR"] = "AND") -> bool:
    if not results:
        return False
    return all(results) if logic == "AND" else any(results)
