"""Print a ranked page with its reasons, a price decision and a publish verdict. Synthetic data only."""
from arbiter_demo.pricing import decide_price
from arbiter_demo.ranking import Car, rank_page, safety_gates
from arbiter_demo.verdict import Window, judge

weights = {"demand": 40, "bookable_now": 25, "idle_push": 20, "margin": 15}
page = [
    Car("SUV-01", "Compact SUV", demand=0.92, bookable_now=1, idle_push=0.1, margin=0.55),
    Car("SUV-02", "Compact SUV", demand=0.88, bookable_now=1, idle_push=0.3, margin=0.55),
    Car("SED-01", "Mid sedan", demand=0.60, bookable_now=1, idle_push=0.8, margin=0.35),
    Car("LUX-01", "Luxury coupe", demand=0.97, bookable_now=0, idle_push=0.0, margin=0.95),
    Car("ECO-01", "City car", demand=0.40, bookable_now=1, idle_push=0.6, margin=0.20),
]

print("Ranked page (weights:", weights, ")")
order = rank_page(page, weights)
for r in order:
    print(f"  {r.car.car_id:<7} {r.why()}")
print("  safety gates:", safety_gates(order) or "pass")

print("\nPrice decisions")
for name, current, market in [
    ("SUV-01", 260, [280, 290, 295, 300, 310, 320]),
    ("LUX-01", 1200, [1500, 1650]),
    ("ECO-01", 120, [80, 85, 90, 92, 95]),
]:
    d = decide_price(current, market)
    print(f"  {name:<7} {d.action:<6} {current} -> {d.price:.0f}  ({d.reason})")

print("\nPublish verdict (14 days before vs 14 days after)")
v = judge(Window(120, 60_000), Window(165, 61_000), Window(2_100, 1_050_000), Window(2_200, 1_060_000))
print(f"  {v.call}: {v.reason}")
