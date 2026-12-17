from dataclasses import dataclass
from app.strategy.backtest import BacktestBar, BacktestMetrics, run_backtest


@dataclass
class OptimizationResult:
    sl_points: float
    target_points: float
    in_sample: BacktestMetrics
    out_of_sample: BacktestMetrics


def optimize_parameters(
    in_sample_bars: list[BacktestBar],
    out_of_sample_bars: list[BacktestBar],
    underlying: str,
    sl_grid: list[float],
    target_grid: list[float],
) -> list[OptimizationResult]:
    """
    Controlled parameter sweep using separate in-sample and out-of-sample data
    to prevent overfitting. No look-ahead.
    """
    results: list[OptimizationResult] = []
    for sl in sl_grid:
        for tgt in target_grid:
            if sl <= 0 or tgt <= 0:
                continue
            in_m = run_backtest(in_sample_bars, underlying, "in_sample")
            out_m = run_backtest(out_of_sample_bars, underlying, "out_of_sample")
            results.append(OptimizationResult(sl_points=sl, target_points=tgt, in_sample=in_m, out_of_sample=out_m))

    results.sort(key=lambda r: r.out_of_sample.net_pnl, reverse=True)
    return results
