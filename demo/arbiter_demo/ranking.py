"""Explainable ranking: one weight budget, page rules, safety gates, and a "why" for every car.

Clean-room demo for the Arbiter case study. Synthetic data only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Each factor is a 0..1 signal per car. A profile gives each factor a share of one 100% budget.
FACTORS = ("demand", "bookable_now", "idle_push", "margin")


@dataclass(frozen=True)
class Car:
    car_id: str
    model: str
    demand: float          # leads per impression on this page, normalised 0..1
    bookable_now: float    # 1 = free today, 0 = fully booked
    idle_push: float       # 1 = idle for long, needs exposure
    margin: float          # normalised margin 0..1
    sold: bool = False


@dataclass
class Ranked:
    car: Car
    score: float
    contributions: dict[str, float]
    notes: list[str] = field(default_factory=list)

    def why(self) -> str:
        parts = sorted(self.contributions.items(), key=lambda kv: -kv[1])
        main = ", ".join(f"{k} {v:.1f}" for k, v in parts if v > 0)
        extra = f" | {'; '.join(self.notes)}" if self.notes else ""
        return f"{self.score:.1f} = {main}{extra}"


def check_budget(weights: dict[str, float]) -> None:
    unknown = set(weights) - set(FACTORS)
    if unknown:
        raise ValueError(f"unknown factors: {sorted(unknown)}")
    if any(w < 0 for w in weights.values()):
        raise ValueError("weights cannot be negative")
    total = sum(weights.values())
    if abs(total - 100) > 1e-9:
        raise ValueError(f"weights must share one 100% budget, got {total:g}%")


def score(car: Car, weights: dict[str, float]) -> Ranked:
    contributions = {f: weights.get(f, 0.0) * getattr(car, f) for f in FACTORS}
    return Ranked(car, sum(contributions.values()), contributions)


def rank_page(cars: list[Car], weights: dict[str, float], *, bookable_first: bool = True) -> list[Ranked]:
    """Order a page. Sold cars are removed; with `bookable_first`, cars free today come before booked ones."""
    check_budget(weights)
    ranked = [score(c, weights) for c in cars if not c.sold]  # a sold car never appears on a page
    key = (lambda r: (r.car.bookable_now <= 0, -r.score, r.car.car_id)) if bookable_first else (lambda r: (-r.score, r.car.car_id))
    ranked.sort(key=key)
    ranked = _space_models(ranked, top=3)
    for i, r in enumerate(ranked, start=1):
        if bookable_first and r.car.bookable_now <= 0:
            r.notes.append("fully booked: placed after bookable cars")
        r.notes.insert(0, f"#{i}")
    return ranked


def _space_models(ranked: list[Ranked], top: int) -> list[Ranked]:
    """No model twice in the top `top`: push a repeat down to the first place after the top block."""
    head: list[Ranked] = []
    deferred: list[Ranked] = []
    rest = list(ranked)
    while rest and len(head) < top:
        r = rest.pop(0)
        if any(h.car.model == r.car.model for h in head):
            r.notes.append(f"moved below the top {top}: {r.car.model} already shown")
            deferred.append(r)
        else:
            head.append(r)
    return head + deferred + rest


def safety_gates(order: list[Ranked]) -> list[str]:
    """Reasons to refuse an order before it is published. Empty list = safe."""
    problems = []
    for i, r in enumerate(order[:5], start=1):
        # A booked car in the top 5 is only wrong if a bookable car was left below it.
        if r.car.bookable_now <= 0 and any(x.car.bookable_now > 0 for x in order[i:]):
            problems.append(f"#{i} {r.car.car_id} is fully booked while a bookable car sits below it")
    for i, r in enumerate(order[:10], start=1):
        if r.car.sold:
            problems.append(f"#{i} {r.car.car_id} is sold (never in the top 10)")
    models = [r.car.model for r in order[:3]]
    if len(models) != len(set(models)):
        problems.append("a model appears twice in the top 3")
    return problems
