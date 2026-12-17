from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo
from app.orders.charges import ChargesConfig, calculate_charges
from app.risk.manager import RiskManager
from app.strategy.signals import OpeningRangeStrategy

IST = ZoneInfo("Asia/Kolkata")


@dataclass
class BacktestBar:
    ts: datetime
    underlying: str       # "NIFTY" or "SENSEX"
    index_high: float
    index_low: float
    index_close: float
    futures_price: float
    futures_vwap: float
    option_price: float   # Real option close/ltp for the bar
    lot_size: int


@dataclass
class BacktestMetrics:
    underlying: str
    sample_type: str      # "in_sample" or "out_of_sample"
    trades: int
    win_rate: float
    avg_win: float
    avg_loss: float
    max_drawdown: float
    profit_factor: float
    max_losing_streak: int
    net_pnl: float


def compute_metrics(pnls: list[float], underlying: str, sample_type: str) -> BacktestMetrics:
    trades = len(pnls)
    if trades == 0:
        return BacktestMetrics(underlying, sample_type, 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0, 0.0)

    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p <= 0]
    win_rate = round((len(wins) / trades) * 100.0, 2)
    avg_win = round(sum(wins) / len(wins), 2) if wins else 0.0
    avg_loss = round(sum(losses) / len(losses), 2) if losses else 0.0

    gross_profit = sum(wins)
    gross_loss = abs(sum(losses))
    profit_factor = round(gross_profit / gross_loss, 2) if gross_loss > 0 else float("inf")

    equity = 0.0
    peak = 0.0
    max_dd = 0.0
    streak = 0
    max_streak = 0
    for p in pnls:
        equity += p
        peak = max(peak, equity)
        max_dd = max(max_dd, peak - equity)
        if p <= 0:
            streak += 1
            max_streak = max(max_streak, streak)
        else:
            streak = 0

    return BacktestMetrics(
        underlying=underlying,
        sample_type=sample_type,
        trades=trades,
        win_rate=win_rate,
        avg_win=avg_win,
        avg_loss=avg_loss,
        max_drawdown=round(max_dd, 2),
        profit_factor=profit_factor,
        max_losing_streak=max_streak,
        net_pnl=round(sum(pnls), 2),
    )


def run_backtest(
    bars: list[BacktestBar],
    underlying: str,
    sample_type: str,
    slippage_points: float = 1.5,
    charges_cfg: ChargesConfig | None = None,
) -> BacktestMetrics:
    """
    Chronological (no look-ahead) backtest using Phase 3 strategy/risk and Phase 4 charges.
    """
    sorted_bars = sorted((b for b in bars if b.underlying.upper() == underlying.upper()), key=lambda b: b.ts)
    strat = OpeningRangeStrategy()
    rm = RiskManager()
    pnls: list[float] = []

    open_trade: dict | None = None
    current_day = None

    for bar in sorted_bars:
        bar_day = bar.ts.astimezone(IST).date()
        if current_day != bar_day:
            current_day = bar_day
            strat = OpeningRangeStrategy()
            rm = RiskManager()
            open_trade = None

        strat.update_range(bar.ts, bar.index_high, bar.index_low)

        if open_trade is not None:
            exit_price: float | None = None
            if bar.option_price <= open_trade["sl_price"]:
                exit_price = bar.option_price - slippage_points
            elif bar.option_price >= open_trade["target_price"]:
                exit_price = bar.option_price - slippage_points
            elif bar.ts.astimezone(IST).time().hour >= 14 and bar.ts.astimezone(IST).time().minute >= 30:
                exit_price = bar.option_price - slippage_points

            if exit_price is not None:
                qty = open_trade["qty"]
                gross = (exit_price - open_trade["entry_price"]) * qty
                c_in = calculate_charges("BUY", open_trade["entry_price"], qty, charges_cfg)
                c_out = calculate_charges("SELL", exit_price, qty, charges_cfg)
                net = round(gross - c_in - c_out, 2)
                pnls.append(net)
                rm.record_exit(net)
                open_trade = None
            continue

        sig = strat.evaluate(bar.ts, bar.index_close, bar.futures_price, bar.futures_vwap)
        if sig.signal:
            dec = rm.can_enter(underlying, sig.signal, bar.lot_size)
            if dec.allowed and dec.sl_points and dec.target_points:
                entry_price = bar.option_price + slippage_points
                rm.record_entry(sig.signal)
                open_trade = {
                    "entry_price": entry_price,
                    "sl_price": entry_price - dec.sl_points,
                    "target_price": entry_price + dec.target_points,
                    "qty": bar.lot_size,
                }

    return compute_metrics(pnls, underlying=underlying.upper(), sample_type=sample_type)


def run_split_backtest(
    in_sample_bars: list[BacktestBar],
    out_of_sample_bars: list[BacktestBar],
) -> dict[str, dict[str, BacktestMetrics]]:
    return {
        "NIFTY": {
            "in_sample": run_backtest(in_sample_bars, "NIFTY", "in_sample"),
            "out_of_sample": run_backtest(out_of_sample_bars, "NIFTY", "out_of_sample"),
        },
        "SENSEX": {
            "in_sample": run_backtest(in_sample_bars, "SENSEX", "in_sample"),
            "out_of_sample": run_backtest(out_of_sample_bars, "SENSEX", "out_of_sample"),
        },
    }
