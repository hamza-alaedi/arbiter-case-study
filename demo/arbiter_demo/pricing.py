"""A market-anchored price that holds instead of guessing.

Clean-room demo for the Arbiter case study. Synthetic data only.
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import median


@dataclass(frozen=True)
class Decision:
    action: str            # "CHANGE" or "HOLD"
    price: float
    reason: str
    market_median: float | None = None
    comparables: int = 0


def decide_price(
    current: float,
    comparable_prices: list[float],
    *,
    position: float = 1.0,       # where we want to sit vs the market median (1.0 = at the median)
    min_comparables: int = 5,
    max_step: float = 0.15,      # never move more than 15% in one publish
    min_step: float = 0.02,      # changes under 2% are noise, not worth a publish
) -> Decision:
    """Suggest a daily price from verified comparable listings, or hold and say why."""
    prices = [p for p in comparable_prices if p and p > 0]
    if len(prices) < min_comparables:
        return Decision("HOLD", current, f"thin market: {len(prices)} verified comparables, need {min_comparables}",
                        None, len(prices))

    mid = median(prices)
    target = mid * position
    change = (target - current) / current
    if abs(change) < min_step:
        return Decision("HOLD", current, f"within {min_step:.0%} of target ({target:.0f})", mid, len(prices))

    capped = max(-max_step, min(max_step, change))
    new_price = round(current * (1 + capped))
    note = f"capped at {max_step:.0%} (target {target:.0f})" if capped != change else f"to target {target:.0f}"
    return Decision("CHANGE", new_price, f"market median {mid:.0f} x {position:g}; {note}", mid, len(prices))
