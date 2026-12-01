import unittest

from arbiter_demo.pricing import decide_price
from arbiter_demo.ranking import Car, rank_page, safety_gates
from arbiter_demo.verdict import Window, judge

W = {"demand": 40, "bookable_now": 25, "idle_push": 20, "margin": 15}


def cars():
    return [
        Car("A1", "Model A", demand=0.9, bookable_now=1, idle_push=0.1, margin=0.6),
        Car("A2", "Model A", demand=0.85, bookable_now=1, idle_push=0.2, margin=0.6),
        Car("B1", "Model B", demand=0.5, bookable_now=1, idle_push=0.9, margin=0.4),
        Car("C1", "Model C", demand=0.95, bookable_now=0, idle_push=0.0, margin=0.9),  # fully booked
        Car("D1", "Model D", demand=0.3, bookable_now=1, idle_push=0.3, margin=0.2),
        Car("E1", "Model E", demand=0.99, bookable_now=1, idle_push=0.0, margin=0.9, sold=True),
    ]


class Ranking(unittest.TestCase):
    def test_budget_must_be_exactly_100(self):
        with self.assertRaises(ValueError):
            rank_page(cars(), {"demand": 60, "margin": 30})
        with self.assertRaises(ValueError):
            rank_page(cars(), {"demand": 100, "luck": 0})

    def test_sold_cars_never_appear(self):
        self.assertNotIn("E1", [r.car.car_id for r in rank_page(cars(), W)])

    def test_bookable_first_even_against_a_higher_score(self):
        order = [r.car.car_id for r in rank_page(cars(), W)]
        self.assertEqual(order[-1], "C1")

    def test_no_model_twice_in_top_three(self):
        order = rank_page(cars(), W)
        top = [r.car.model for r in order[:3]]
        self.assertEqual(len(top), len(set(top)))
        moved = next(r for r in order if r.car.car_id == "A2")
        self.assertTrue(any("already shown" in n for n in moved.notes))

    def test_every_car_explains_its_score(self):
        for r in rank_page(cars(), W):
            self.assertAlmostEqual(sum(r.contributions.values()), r.score)
            self.assertTrue(r.why().startswith(f"{r.score:.1f} = "))

    def test_safety_gates_refuse_a_bad_order(self):
        bad = rank_page(cars(), W, bookable_first=False)  # C1 (booked) climbs into the top 5
        self.assertTrue(any("fully booked" in p for p in safety_gates(bad)))
        self.assertEqual(safety_gates(rank_page(cars(), W)), [])


class Pricing(unittest.TestCase):
    def test_thin_market_holds(self):
        d = decide_price(300, [280, 310, 0, None])
        self.assertEqual((d.action, d.price), ("HOLD", 300))
        self.assertIn("thin market", d.reason)

    def test_moves_to_the_median(self):
        d = decide_price(300, [320, 330, 340, 350, 360])
        self.assertEqual((d.action, d.price), ("CHANGE", 340))

    def test_large_moves_are_capped(self):
        d = decide_price(200, [400, 410, 420, 430, 440])
        self.assertEqual(d.price, 230)  # +15% only
        self.assertIn("capped", d.reason)

    def test_tiny_moves_are_not_worth_a_publish(self):
        self.assertEqual(decide_price(340, [335, 338, 340, 345, 350]).action, "HOLD")


class Verdicts(unittest.TestCase):
    site_before = Window(leads=2_000, impressions=1_000_000)

    def test_better(self):
        v = judge(Window(100, 50_000), Window(150, 50_000), self.site_before, Window(2_000, 1_000_000))
        self.assertEqual(v.call, "BETTER")

    def test_a_busy_site_week_is_not_credited_to_the_page(self):
        # The page rose 30%, but the whole site rose 30% too: no change.
        v = judge(Window(100, 50_000), Window(130, 50_000), self.site_before, Window(2_600, 1_000_000))
        self.assertEqual(v.call, "NO_CHANGE")

    def test_worse(self):
        v = judge(Window(100, 50_000), Window(60, 50_000), self.site_before, Window(2_000, 1_000_000))
        self.assertEqual(v.call, "WORSE")

    def test_small_samples_are_too_early(self):
        v = judge(Window(10, 5_000), Window(16, 5_000), self.site_before, Window(2_000, 1_000_000))
        self.assertEqual(v.call, "TOO_EARLY")

    def test_noise_is_not_a_story(self):
        v = judge(Window(100, 50_000), Window(108, 50_000), self.site_before, Window(2_000, 1_000_000))
        self.assertEqual(v.call, "NO_CHANGE")

    def test_empty_windows(self):
        self.assertEqual(judge(Window(0, 0), Window(5, 100), self.site_before, self.site_before).call, "NO_DATA")


if __name__ == "__main__":
    unittest.main()
