# Demo — explainable ranking, holding prices, honest verdicts

A clean-room, standard-library-only Python re-implementation of three ideas from Arbiter, written for this case study.
All data is synthetic; nothing comes from a real company, website or customer.

```bash
python -m unittest -v    # 16 tests, Python 3.10+, no install
python run_demo.py
```

## 1. Explainable ranking (`arbiter_demo/ranking.py`)

- Every factor shares **one 100% budget**; a profile that sums to 99% or names an unknown factor is refused.
- Every car's score is the sum of its factor contributions, so `why()` prints exactly where the number came from.
- **Page rules:** sold cars never appear; bookable cars come before fully booked ones; a model is not shown twice in
  the top three (the repeat moves down and says why).
- **Safety gates** check an order before it may be published.

```
SUV-02  74.5 = demand 35.2, bookable_now 25.0, margin 8.2, idle_push 6.0 | #1
SED-01  70.2 = bookable_now 25.0, demand 24.0, idle_push 16.0, margin 5.2 | #2
ECO-01  56.0 = bookable_now 25.0, demand 16.0, idle_push 12.0, margin 3.0 | #3
SUV-01  72.1 = demand 36.8, bookable_now 25.0, margin 8.2, idle_push 2.0 | #4; moved below the top 3: Compact SUV already shown
LUX-01  53.0 = demand 38.8, margin 14.2 | #5; fully booked: placed after bookable cars
```

## 2. Hold, never invent (`arbiter_demo/pricing.py`)

`decide_price` anchors on the median of verified comparable listings and returns CHANGE or HOLD with a reason:
too few comparables → **hold**; a move under 2% → hold (not worth a publish); a move over 15% → capped.

```
LUX-01  HOLD   1200 -> 1200  (thin market: 2 verified comparables, need 5)
ECO-01  CHANGE 120 -> 102    (market median 90 x 1; capped at 15% (target 90))
```

## 3. Did it help? (`arbiter_demo/verdict.py`)

`judge` compares leads per 1,000 impressions after a publish with what the page would have done had it simply
followed the whole site, and calls BETTER or WORSE only when the change is at least 10% **and** a Poisson z-test says
it is unlikely to be noise (|z| ≥ 1.64). Otherwise: NO_CHANGE, TOO_EARLY or NO_DATA. A busy week for the whole site is
not credited to the page.
