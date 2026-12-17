from decimal import Decimal
import pytest
from app.strategy.builder import StrategyConfig, StrategyRegistry


def test_strategy_create_duplicate_toggle_and_validation():
    reg = StrategyRegistry()
    cfg = StrategyConfig(
        name="NIFTY ORB",
        category="TECHNICAL",
        template="Opening Range Breakout",
        stop_loss_points=Decimal("10"),
        target_points=Decimal("20"),
        quantity=75,
    )
    saved = reg.create(cfg)
    assert saved.id == "strat-1"
    assert saved.enabled is False

    dup = reg.duplicate("strat-1")
    assert dup.id == "strat-2"
    assert "(Copy)" in dup.name

    enabled = reg.toggle("strat-1", True)
    assert enabled.enabled is True

    # Invalid time window
    bad = StrategyConfig(
        name="Bad Window",
        category="FUTURES",
        template="Momentum",
        stop_loss_points=Decimal("10"),
        target_points=Decimal("20"),
        quantity=75,
        start_time="15:00",
        end_time="09:15",
    )
    with pytest.raises(ValueError, match="start_time"):
        reg.create(bad)
