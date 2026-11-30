"""Unit tests for the reorder and MOQ logic. Run from the course folder:
    python -m unittest discover -s tests -v
"""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import reorder_analysis as ra  # noqa: E402


def make_product(**overrides):
    product = {
        "product_id": "T001", "product_name": "Test Item", "category": "Test", "supplier": "Test Supplier",
        "stock_on_hand": 10, "min_stock_level": 20, "moq": 24, "lead_time_days": 5,
        "unit_cost": 2.0, "demand_pattern": "steady",
    }
    product.update(overrides)
    return product


class DemandEstimateTests(unittest.TestCase):
    def test_recent_window_uses_only_last_days(self):
        history = [100] * 50 + [4] * 28
        self.assertEqual(ra.estimate_daily_demand(history, window=28), 4)

    def test_baseline_uses_all_history(self):
        self.assertEqual(ra.baseline_daily_demand([0, 10, 20]), 10)

    def test_trend_model_follows_a_straight_line(self):
        # Sales rise by 1 a day: 0..55. The next 28 days are 56..83, which average 69.5.
        history = list(range(56))
        self.assertAlmostEqual(ra.trend_model_estimate(history, 28, fit_days=56), 69.5, places=6)

    def test_trend_model_flat_sales_gives_the_average(self):
        self.assertAlmostEqual(ra.trend_model_estimate([5] * 60, 28), 5.0, places=6)

    def test_trend_model_never_predicts_negative_sales(self):
        falling = list(range(56, 0, -1))  # heading toward zero fast
        self.assertGreaterEqual(ra.trend_model_estimate(falling, 90, fit_days=56), 0.0)

    def test_trend_model_uses_only_the_fit_window(self):
        # Old high sales outside the 56-day window must not affect the estimate.
        history = [100] * 50 + [3] * 56
        self.assertAlmostEqual(ra.trend_model_estimate(history, 28, fit_days=56), 3.0, places=6)

    def test_empty_history_raises(self):
        with self.assertRaises(ValueError):
            ra.estimate_daily_demand([])


class ReorderPointTests(unittest.TestCase):
    def test_never_below_store_minimum(self):
        self.assertEqual(ra.reorder_point(1, 5, 30), 30.0)

    def test_lead_time_demand(self):
        self.assertEqual(ra.reorder_point(10, 5, 0), 50.0)

    def test_target_covers_lead_time_plus_cover_days(self):
        self.assertEqual(ra.target_stock(2, 5, 0), 2 * (5 + ra.COVER_DAYS))

    def test_target_never_below_store_minimum(self):
        self.assertEqual(ra.target_stock(0.1, 5, 40), 40.0)


class MoqAssessmentTests(unittest.TestCase):
    def test_no_order_needed(self):
        qty, _, label = ra.assess_moq(0, 24, 100, 2)
        self.assertEqual((qty, label), (0, "No order needed"))

    def test_moq_raises_small_order_and_fits(self):
        qty, cover, label = ra.assess_moq(10, 24, 6, 1)
        self.assertEqual(qty, 24)
        self.assertEqual(cover, 30)
        self.assertEqual(label, "MOQ is enough")

    def test_moq_flags_excess(self):
        qty, cover, label = ra.assess_moq(10, 144, 0, 1)
        self.assertEqual(qty, 144)
        self.assertGreater(cover, ra.EXCESS_COVER_DAYS)
        self.assertEqual(label, "MOQ likely creates excess")

    def test_need_above_moq(self):
        qty, _, label = ra.assess_moq(100, 24, 0, 5)
        self.assertEqual((qty, label), (100, "Order more than MOQ"))

    def test_zero_demand_cover_is_infinite(self):
        _, cover, label = ra.assess_moq(5, 24, 0, 0)
        self.assertTrue(math.isinf(cover))
        self.assertEqual(label, "MOQ likely creates excess")


class RecommendTests(unittest.TestCase):
    def test_low_stock_is_flagged_and_order_meets_moq(self):
        row = ra.recommend(make_product(stock_on_hand=2), [3] * 60)
        self.assertTrue(row["needs_reorder"])
        self.assertGreaterEqual(row["suggested_order_qty"], row["moq"])

    def test_well_stocked_is_not_flagged(self):
        row = ra.recommend(make_product(stock_on_hand=500), [3] * 60)
        self.assertFalse(row["needs_reorder"])
        self.assertEqual(row["suggested_order_qty"], 0)


class SimulationTests(unittest.TestCase):
    def test_baseline_orders_moq_and_delivery_arrives_after_lead_time(self):
        product = make_product(min_stock_level=5, moq=50, lead_time_days=2)
        history = [0] * 30 + [5] * 6
        result = ra.simulate_policy(product, history, 30, 6, "baseline")
        self.assertEqual(result["orders_placed"], 1)
        # Day 0: 6 -> 1, order placed (arrives day 2). Day 1: 1 sold, 4 short -> 0.
        # Day 2: +50 -> 50, sell 5 -> 45. Days 3-5: 40, 35, 30.
        self.assertEqual(result["units_short"], 4)
        self.assertEqual(result["ending_stock"], 30)

    def test_data_driven_ignores_future_spike(self):
        product = make_product(min_stock_level=0, moq=1, lead_time_days=1)
        # Quiet history, then a big spike on the last day. With 100 units in stock and ~1 unit/day
        # demand, a rule that sees only past days has no reason to order before the spike.
        before_spike = ra.simulate_policy(product, [1] * 40 + [1, 1, 1], 40, 100, "data_driven")
        self.assertEqual(before_spike["orders_placed"], 0)
        # Stock is reviewed at the end of each day, so the spike day itself (now known) can trigger an order.
        # 97 in stock, 96 sold on the spike day -> 1 left, below the new average of about 4.4/day.
        with_spike = ra.simulate_policy(product, [1] * 40 + [1, 1, 1, 96], 40, 100, "data_driven")
        self.assertEqual(with_spike["orders_placed"], 1)
        self.assertEqual(with_spike["ending_stock"], 1)

    def test_unknown_policy_raises(self):
        with self.assertRaises(ValueError):
            ra.simulate_policy(make_product(stock_on_hand=0), [1] * 10, 5, 0, "magic")


def good_raw():
    """Two products, three days of sales: clean data that should pass every check."""
    products = [
        {"product_id": "A", "product_name": "Item A", "category": "C", "supplier": "S", "stock_on_hand": "5",
         "min_stock_level": "10", "moq": "24", "lead_time_days": "4", "unit_cost": "2.50"},
        {"product_id": "B", "product_name": "Item B", "category": "C", "supplier": "S", "stock_on_hand": "50",
         "min_stock_level": "10", "moq": "12", "lead_time_days": "4", "unit_cost": "1.00"},
    ]
    sales = [{"date": d, "product_id": pid, "units_sold": "2"}
             for d in ("2026-08-27", "2026-08-28", "2026-08-29") for pid in ("A", "B")]
    return products, sales


def results(checks):
    return {c["check"]: c["result"] for c in checks}


class DataCheckTests(unittest.TestCase):
    def test_clean_data_has_no_problems(self):
        products, sales = good_raw()
        self.assertNotIn("problem", results(ra.check_data(products, sales, window_days=3)).values())

    def test_blank_value_is_a_problem_not_a_zero(self):
        products, sales = good_raw()
        sales[0]["units_sold"] = ""
        self.assertEqual(results(ra.check_data(products, sales, window_days=3))["Missing values"], "problem")

    def test_negative_and_non_numeric_values(self):
        products, sales = good_raw()
        products[0]["stock_on_hand"] = "-3"
        products[1]["moq"] = "lots"
        checks = ra.check_data(products, sales, window_days=3)
        self.assertEqual(results(checks)["Negative or non-numeric values"], "problem")

    def test_missing_sales_day_is_caught(self):
        products, sales = good_raw()
        sales.pop()  # product B has no row for the last day
        self.assertEqual(results(ra.check_data(products, sales, window_days=3))["Missing sales days"], "problem")

    def test_duplicates_and_unknown_products(self):
        products, sales = good_raw()
        sales.append(dict(sales[0]))
        sales.append({"date": "2026-08-29", "product_id": "Z", "units_sold": "1"})
        r = results(ra.check_data(products, sales, window_days=3))
        self.assertEqual(r["Duplicate sales days"], "problem")
        self.assertEqual(r["Sales for unknown products"], "problem")

    def test_zero_moq_is_a_problem(self):
        products, sales = good_raw()
        products[0]["moq"] = "0"
        self.assertEqual(results(ra.check_data(products, sales, window_days=3))["Zero MOQ or lead time"], "problem")

    def test_no_recent_sales_is_a_note_not_a_problem(self):
        products, sales = good_raw()
        for r in sales:
            if r["product_id"] == "A":
                r["units_sold"] = "0"
        self.assertEqual(results(ra.check_data(products, sales, window_days=3))["Products with no recent sales"], "note")


class SettingsTests(unittest.TestCase):
    def test_settings_change_and_restore(self):
        default = ra.COVER_DAYS
        with ra.settings(COVER_DAYS=14):
            self.assertEqual(ra.target_stock(1, 5, 0), 19)
        self.assertEqual(ra.COVER_DAYS, default)

    def test_window_setting_reaches_the_estimate(self):
        history = [10] * 50 + [2] * 14
        with ra.settings(RECENT_WINDOW_DAYS=14):
            self.assertEqual(ra.estimate_daily_demand(history), 2)


class DeliveryDelayTests(unittest.TestCase):
    def test_late_delivery_arrives_later_and_loses_more_sales(self):
        product = make_product(min_stock_level=5, moq=50, lead_time_days=2)
        history = [0] * 30 + [5] * 6
        on_time = ra.simulate_policy(product, history, 30, 6, "baseline")
        with ra.settings(DELIVERY_DELAY_DAYS=2):
            late = ra.simulate_policy(product, history, 30, 6, "baseline")
        # On time: 4 units short. Two days late: delivery on day 4 instead of day 2, so 2 more days of 5 lost.
        self.assertEqual(on_time["units_short"], 4)
        self.assertEqual(late["units_short"], 14)


class ChangedSettingFairnessTests(unittest.TestCase):
    def test_replay_start_stock_does_not_depend_on_the_sales_window(self):
        product = make_product(min_stock_level=5, moq=24, lead_time_days=3)
        series = {"T001": [2] * 60 + [6] * 56 + [3] * 84}
        def store_rule_short():
            return ra.run_policy_backtest([product], series)[0]["baseline_units_short"]
        default = store_rule_short()
        for window in (14, 56):
            with ra.settings(RECENT_WINDOW_DAYS=window):
                self.assertEqual(store_rule_short(), default)


class MaeTests(unittest.TestCase):
    def test_mae(self):
        self.assertEqual(ra.mean_absolute_error([(1, 2), (3, 1)]), 1.5)


if __name__ == "__main__":
    unittest.main()
