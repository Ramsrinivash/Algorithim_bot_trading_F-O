from dataclasses import dataclass


@dataclass
class ChargesConfig:
    brokerage_per_order: float = 20.0
    stt_sell_pct: float = 0.000625       # 0.0625% on sell side for options
    exchange_txn_pct: float = 0.0005     # 0.05%
    sebi_pct: float = 0.000001           # ₹10 per crore
    stamp_duty_buy_pct: float = 0.00003  # 0.003% on buy side
    gst_pct: float = 0.18                # 18% on brokerage + exchange + sebi


def calculate_charges(
    side: str,
    price: float,
    quantity: int,
    cfg: ChargesConfig | None = None,
) -> float:
    c = cfg or ChargesConfig()
    turnover = price * quantity
    brokerage = c.brokerage_per_order
    exchange_txn = turnover * c.exchange_txn_pct
    sebi = turnover * c.sebi_pct
    stt = turnover * c.stt_sell_pct if side.upper() == "SELL" else 0.0
    stamp = turnover * c.stamp_duty_buy_pct if side.upper() == "BUY" else 0.0
    gst = (brokerage + exchange_txn + sebi) * c.gst_pct
    return round(brokerage + exchange_txn + sebi + stt + stamp + gst, 2)
