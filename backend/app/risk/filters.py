from app.core.logging import get_logger

logger = get_logger(__name__)


def check_liquidity_and_spread(
    bid: float,
    ask: float,
    volume: int,
    oi: int,
    min_volume: int = 1000,
    min_oi: int = 5000,
    max_spread_pct: float = 0.02,
) -> tuple[bool, str]:
    """Rejects contracts with low liquidity or wide bid-ask spread."""
    if volume < min_volume or oi < min_oi:
        reason = f"Rejected: low liquidity (volume={volume} < {min_volume} or oi={oi} < {min_oi})."
        logger.info(reason)
        return False, reason

    if bid <= 0 or ask <= 0 or ask < bid:
        reason = f"Rejected: invalid bid/ask quotes (bid={bid}, ask={ask})."
        logger.info(reason)
        return False, reason

    mid = (bid + ask) / 2.0
    spread_pct = (ask - bid) / mid
    if spread_pct > max_spread_pct:
        reason = f"Rejected: wide bid-ask spread ({spread_pct:.2%} > {max_spread_pct:.2%})."
        logger.info(reason)
        return False, reason

    return True, "Liquidity and spread OK."
