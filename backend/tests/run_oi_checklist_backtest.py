"""Checklist Score & OI Filter-by-Filter Backtest (PAPER / deterministic TEST DATA only)."""
from decimal import Decimal

from app.api.trade_suggestion import compute_lot_charges
from app.strategy.oi_filters import (
    OIFilterConfig,
    OptionStrikeRow,
    evaluate_entry_with_oi_filters,
)

# Deterministic test trade scenarios (NOT real exchange history)
SCENARIOS = [
    # (score, direction, spot, price_chg, oi_chg, call_wall, put_wall, entry, exit, lot_size)
    (5, "CE", 25600, 20.0, 1200, 25750, 25450, Decimal("150"), Decimal("172"), 75),
    (5, "PE", 25600, -18.0, 1500, 25750, 25450, Decimal("145"), Decimal("165"), 75),
    (4, "CE", 25610, 12.0, 800, 25720, 25450, Decimal("140"), Decimal("156"), 75),
    (4, "CE", 25680, 10.0, 600, 25700, 25450, Decimal("135"), Decimal("125"), 75),  # near call wall -> loss
    (3, "CE", 25670, -5.0, 400, 25700, 25450, Decimal("130"), Decimal("118"), 75),  # bearish OI + near wall -> loss
    (3, "PE", 25470, 5.0, -300, 25750, 25450, Decimal("128"), Decimal("116"), 75),  # near put wall -> loss
    (2, "CE", 25690, -12.0, 900, 25700, 25450, Decimal("120"), Decimal("108"), 75), # bearish OI + near wall -> loss
    (2, "PE", 25460, 15.0, 800, 25750, 25450, Decimal("118"), Decimal("105"), 75),  # bullish OI + near wall -> loss
]


def _net_pnl(entry: Decimal, exit_p: Decimal, qty: int) -> Decimal:
    gross = (exit_p - entry) * Decimal(qty)
    turnover = (entry + exit_p) * Decimal(qty)
    cost = compute_lot_charges(turnover, qty, Decimal("0.50"))["total_cost"]
    return gross - cost


def main() -> None:
    print("=== 1. CHECKLIST SCORE TIER BACKTEST (TEST DATA, 1 LOT = 75 QTY, NET OF CHARGES) ===")
    tiers: dict[int, list[Decimal]] = {}
    for s in SCENARIOS:
        pnl = _net_pnl(s[7], s[8], s[9])
        tiers.setdefault(s[0], []).append(pnl)
    print(f"{'Tier':<8} {'Trades':<8} {'Wins':<6} {'WinRate':<10} {'Net P&L (Rs.)':<15}")
    for tier in sorted(tiers.keys(), reverse=True):
        pnls = tiers[tier]
        wins = sum(1 for p in pnls if p > 0)
        wr = (wins / len(pnls)) * 100
        print(f"{tier}/5{'':<5} {len(pnls):<8} {wins:<6} {wr:>5.1f}%{'':<4} {sum(pnls):>10.2f}")

    print("\n=== 2. OI FILTER-BY-FILTER BACKTEST (ON vs OFF, TEST DATA) ===")
    configs = {
        "ALL OFF (Baseline)": OIFilterConfig(),
        "enable_oi_buildup_filter": OIFilterConfig(enable_oi_buildup_filter=True),
        "enable_pcr_filter": OIFilterConfig(enable_pcr_filter=True),
        "enable_wall_proximity_block": OIFilterConfig(enable_wall_proximity_block=True),
        "ALL ON": OIFilterConfig(
            enable_oi_buildup_filter=True,
            enable_pcr_filter=True,
            enable_wall_proximity_block=True,
        ),
    }
    print(f"{'Config':<30} {'Trades':<8} {'Skipped':<8} {'Net P&L (Rs.)':<15}")
    for name, cfg in configs.items():
        taken = 0
        skipped = 0
        total_net = Decimal("0.00")
        for _, direction, spot, p_chg, oi_chg, c_wall, p_wall, entry, exit_p, qty in SCENARIOS:
            chain = [
                OptionStrikeRow(strike=p_wall, call_oi=1000, put_oi=9000),
                OptionStrikeRow(strike=c_wall, call_oi=10000, put_oi=1000),
            ]
            log = evaluate_entry_with_oi_filters("NIFTY", direction, c_wall, spot, p_chg, oi_chg, chain, cfg)
            if log.allowed:
                taken += 1
                total_net += _net_pnl(entry, exit_p, qty)
            else:
                skipped += 1
        print(f"{name:<30} {taken:<8} {skipped:<8} {total_net:>10.2f}")


if __name__ == "__main__":
    main()
