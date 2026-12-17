from decimal import Decimal, ROUND_HALF_UP


def calculate_realized_pnl(
    entry_price: Decimal,
    exit_price: Decimal,
    quantity: int,
    charges: Decimal = Decimal("0.00"),
    side: str = "BUY",
) -> Decimal:
    qty = Decimal(quantity)
    gross = (exit_price - entry_price) * qty if side.upper() == "BUY" else (entry_price - exit_price) * qty
    return (gross - charges).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_unrealized_pnl(
    avg_price: Decimal,
    ltp: Decimal,
    quantity: int,
    side: str = "BUY",
) -> Decimal:
    qty = Decimal(quantity)
    diff = (ltp - avg_price) * qty if side.upper() == "BUY" else (avg_price - ltp) * qty
    return diff.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
