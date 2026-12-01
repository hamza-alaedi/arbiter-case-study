"""Did a publish help? A verdict that says "too early" instead of telling a story.

Leads per 1,000 card impressions after a change are compared with what we would expect if the page had simply moved
with the whole site. The difference must be both large enough (>= 10%) and unlikely to be noise (Poisson z-test,
|z| >= 1.64, about 90% two-sided) before it is called better or worse.

Clean-room demo for the Arbiter case study. Synthetic data only.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import sqrt


@dataclass(frozen=True)
class Window:
    leads: int
    impressions: int

    @property
    def rate_per_1000(self) -> float:
        return 1000 * self.leads / self.impressions if self.impressions else 0.0


@dataclass(frozen=True)
class Verdict:
    call: str              # BETTER, WORSE, NO_CHANGE, TOO_EARLY, NO_DATA
    change: float | None   # relative change vs expectation
    z: float | None
    reason: str


def judge(
    page_before: Window,
    page_after: Window,
    site_before: Window,
    site_after: Window,
    *,
    min_expected_leads: float = 20,
    min_change: float = 0.10,
    z_crit: float = 1.64,
) -> Verdict:
    if not page_before.impressions or not page_after.impressions or not site_before.impressions or not site_after.impressions:
        return Verdict("NO_DATA", None, None, "an impressions window is empty")
    if site_before.rate_per_1000 == 0 or page_before.leads == 0:
        return Verdict("NO_DATA", None, None, "no leads before the change to compare with")

    # What the page would have done after, had it only followed the site-wide trend.
    site_factor = site_after.rate_per_1000 / site_before.rate_per_1000
    expected_rate = page_before.rate_per_1000 * site_factor
    expected_leads = expected_rate * page_after.impressions / 1000

    if expected_leads < min_expected_leads:
        return Verdict("TOO_EARLY", None, None, f"only {expected_leads:.1f} leads expected; need {min_expected_leads:g}")

    observed = page_after.leads
    z = (observed - expected_leads) / sqrt(expected_leads)   # Poisson: variance = mean
    change = observed / expected_leads - 1

    if abs(change) >= min_change and abs(z) >= z_crit:
        call = "BETTER" if change > 0 else "WORSE"
        return Verdict(call, change, z, f"{change:+.0%} vs site-adjusted expectation, z = {z:+.2f}")
    return Verdict("NO_CHANGE", change, z, f"{change:+.0%}, z = {z:+.2f}: inside the noise")
