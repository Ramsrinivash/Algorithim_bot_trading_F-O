from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


@dataclass
class DailyForwardReport:
    trade_date: date
    starting_capital: Decimal
    available_capital: Decimal
    gross_pnl: Decimal
    net_pnl: Decimal
    trades: int
    wins: int
    losses: int
    risk_violations: int = 0
    data_interruptions: int = 0
    non_trading_day: bool = False


class ForwardTestTracker:
    """Tracks 30-day live-market PAPER forward testing without fabricating missing days."""

    def __init__(self, initial_capital: Decimal = Decimal("50000.00"), target_days: int = 30) -> None:
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.target_days = target_days
        self.start_date: date = datetime.now(IST).date()
        self.daily_reports: list[DailyForwardReport] = []

    def record_day(
        self,
        trade_date: date,
        gross_pnl: Decimal,
        charges: Decimal,
        trades: int,
        wins: int,
        losses: int,
        risk_violations: int = 0,
        data_interruptions: int = 0,
        non_trading_day: bool = False,
    ) -> DailyForwardReport:
        start_cap = self.current_capital
        net_pnl = Decimal("0.00") if non_trading_day else (gross_pnl - charges)
        self.current_capital = start_cap + net_pnl
        rep = DailyForwardReport(
            trade_date=trade_date,
            starting_capital=start_cap,
            available_capital=self.current_capital,
            gross_pnl=gross_pnl,
            net_pnl=net_pnl,
            trades=trades,
            wins=wins,
            losses=losses,
            risk_violations=risk_violations,
            data_interruptions=data_interruptions,
            non_trading_day=non_trading_day,
        )
        self.daily_reports.append(rep)
        return rep

    def get_summary(self) -> dict:
        trading_days = sum(1 for r in self.daily_reports if not r.non_trading_day)
        total_trades = sum(r.trades for r in self.daily_reports)
        cum_net_pnl = sum((r.net_pnl for r in self.daily_reports), Decimal("0.00"))
        return {
            "target_days": self.target_days,
            "trading_days_completed": trading_days,
            "total_paper_trades": total_trades,
            "initial_capital": str(self.initial_capital),
            "current_capital": str(self.current_capital),
            "cumulative_net_pnl": str(cum_net_pnl),
            "risk_violations": sum(r.risk_violations for r in self.daily_reports),
            "data_interruptions": sum(r.data_interruptions for r in self.daily_reports),
        }
