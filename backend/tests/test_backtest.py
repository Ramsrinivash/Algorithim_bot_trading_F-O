from datetime import datetime
from zoneinfo import ZoneInfo

from app.strategy.backtest import BacktestBar, compute_metrics, run_split_backtest

IST = ZoneInfo("Asia/Kolkata")


def test_compute_metrics():
    m = compute_metrics([1000.0, -500.0, -500.0, 2000.0], underlying="NIFTY", sample_type="in_sample")
    assert m.trades == 4
    assert m.win_rate == 50.0
    assert m.avg_win == 1500.0
    assert m.avg_loss == -500.0
    assert m.max_drawdown == 1000.0
    assert m.profit_factor == 3.0
    assert m.max_losing_streak == 2
    assert m.net_pnl == 2000.0


def test_split_backtest_nifty_and_sensex_apart():
    in_sample = [
        BacktestBar(datetime(2026, 12, 15, 9, 15, tzinfo=IST), "NIFTY", 24100, 24000, 24050, 24060, 24040, 100.0, 75),
        BacktestBar(datetime(2026, 12, 15, 9, 30, tzinfo=IST), "NIFTY", 24120, 24090, 24110, 24120, 24050, 105.0, 75),
        BacktestBar(datetime(2026, 12, 15, 9, 35, tzinfo=IST), "NIFTY", 24150, 24110, 24140, 24150, 24060, 130.0, 75),
    ]
    out_sample = [
        BacktestBar(datetime(2026, 12, 16, 9, 15, tzinfo=IST), "NIFTY", 24100, 24000, 24050, 24060, 24040, 100.0, 75),
        BacktestBar(datetime(2026, 12, 16, 9, 30, tzinfo=IST), "NIFTY", 24120, 24090, 24110, 24120, 24050, 105.0, 75),
        BacktestBar(datetime(2026, 12, 16, 9, 35, tzinfo=IST), "NIFTY", 24080, 24040, 24045, 24050, 24060, 90.0, 75),
    ]

    report = run_split_backtest(in_sample, out_sample)
    assert report["NIFTY"]["in_sample"].trades == 1
    assert report["NIFTY"]["in_sample"].net_pnl > 0
    assert report["NIFTY"]["out_of_sample"].trades == 1
    assert report["NIFTY"]["out_of_sample"].net_pnl < 0
    # SENSEX is blocked by RiskManager until SL/target values are configured
    assert report["SENSEX"]["in_sample"].trades == 0
    assert report["SENSEX"]["out_of_sample"].trades == 0
