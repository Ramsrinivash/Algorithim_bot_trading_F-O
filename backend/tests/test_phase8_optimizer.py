from datetime import datetime
from zoneinfo import ZoneInfo
from app.strategy.backtest import BacktestBar
from app.strategy.optimizer import optimize_parameters

IST = ZoneInfo("Asia/Kolkata")


def test_optimizer_in_and_out_of_sample():
    in_bars = [
        BacktestBar(datetime(2026, 12, 15, 9, 15, tzinfo=IST), "NIFTY", 24100, 24000, 24050, 24060, 24040, 100.0, 75),
        BacktestBar(datetime(2026, 12, 15, 9, 30, tzinfo=IST), "NIFTY", 24120, 24090, 24110, 24120, 24050, 105.0, 75),
        BacktestBar(datetime(2026, 12, 15, 9, 35, tzinfo=IST), "NIFTY", 24150, 24110, 24140, 24150, 24060, 130.0, 75),
    ]
    out_bars = [
        BacktestBar(datetime(2026, 12, 16, 9, 15, tzinfo=IST), "NIFTY", 24100, 24000, 24050, 24060, 24040, 100.0, 75),
        BacktestBar(datetime(2026, 12, 16, 9, 30, tzinfo=IST), "NIFTY", 24120, 24090, 24110, 24120, 24050, 105.0, 75),
        BacktestBar(datetime(2026, 12, 16, 9, 35, tzinfo=IST), "NIFTY", 24080, 24040, 24045, 24050, 24060, 90.0, 75),
    ]
    res = optimize_parameters(in_bars, out_bars, "NIFTY", sl_grid=[10.0], target_grid=[20.0])
    assert len(res) == 1
    assert res[0].in_sample.sample_type == "in_sample"
    assert res[0].out_of_sample.sample_type == "out_of_sample"
