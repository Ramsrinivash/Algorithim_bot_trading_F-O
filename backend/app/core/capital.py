from decimal import Decimal, ROUND_HALF_UP


class PaperCapitalTracker:
    """Tracks paper trading capital and realized P&L using exact Decimal arithmetic."""

    def __init__(self, initial_capital: Decimal = Decimal("50000.00")) -> None:
        self.initial_capital = initial_capital.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        self.realized_pnl = Decimal("0.00")
        self.used_margin = Decimal("0.00")

    @property
    def available_capital(self) -> Decimal:
        return (self.initial_capital + self.realized_pnl - self.used_margin).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    def reserve_margin(self, amount: Decimal) -> bool:
        amt = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if amt <= Decimal("0.00") or amt > self.available_capital:
            return False
        self.used_margin += amt
        return True

    def release_margin_and_apply_pnl(self, margin: Decimal, pnl: Decimal) -> None:
        self.used_margin = max(Decimal("0.00"), self.used_margin - margin.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
        self.realized_pnl += pnl.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
