"""FreshRetailNet stockout checks use generated histories unless the cache is present."""

import unittest
from dataclasses import replace
from datetime import timedelta
from importlib.util import find_spec
from unittest.mock import patch

import numpy as np

from public import retail


class StockoutsTest(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(42)
        self.hours = rng.integers(0, 3, size=(5, 42, 16)).astype(float)
        self.hours[0, -1, 8:] = 0
        self.mask = rng.random(self.hours.shape) < 0.1
        self.mask[0, -1] = False
        self.mask[1, 0, :] = True
        pairs = tuple((1, i) for i in range(len(self.hours)))
        daily = self.hours.sum(axis=2) + 1  # Retain this sale outside business hours.
        train = retail.Panel(pairs, daily, np.zeros_like(daily), rng.integers(2, size=daily.shape))
        self.history = retail.StockHistory(train, self.hours, np.zeros((len(pairs), 7)))
        self.keeper = retail.StockKeeper(pairs, self.mask)
        self.at = retail.CLOSE.isoformat()
        self.question = {"kind": "stockout", "product": 0, "on": self.at}

    def test_only_unlikely_terminal_runs_and_only_prior_hourly_sales(self):
        hours = np.ones((2, 40, 16))
        hours[0, 0:7, 0:4] = 0
        hours[0, 6:8, -1] = 0
        hours[1, :, -1] = 0
        mask = retail.infer_stockouts(hours)
        self.assertFalse(mask.any())  # Final hour quiet on 1/7 prior days, above 0.1.
        hours[0, 7, -3:] = 0
        hours[0, 7, 2:5] = 0
        mask = retail.infer_stockouts(hours)
        self.assertEqual(int(mask.sum()), 3)
        self.assertTrue(mask[0, 7, -3:].all())
        hours[:, 8:] = 0
        np.testing.assert_array_equal(retail.infer_stockouts(hours)[:, :8], mask[:, :8])

    def test_causal_mean_matches_direct_masks_and_preserves_partial_sales(self):
        expected = self.history.train.sales.copy()
        for row, day, hour in zip(*self.mask.nonzero()):
            key = row, slice(max(0, day - 28), day), hour
            donors = self.hours[key][~self.mask[key]]
            if donors.size:
                expected[row, day] += max(0, donors.mean() - self.hours[row, day, hour])
        actual = retail.rebuild(self.history, self.mask)
        np.testing.assert_allclose(actual.sales, expected)
        self.assertTrue((actual.sales >= self.history.train.sales).all())
        changed = self.mask.copy()
        changed[:, -7:] = ~changed[:, -7:]
        np.testing.assert_array_equal(
            actual.sales[:, :-7], retail.rebuild(self.history, changed).sales[:, :-7]
        )
        with self.assertRaises(ValueError):
            retail.rebuild(self.history, self.mask.astype(int))

    def test_one_date_per_reply_including_no_stockout_and_clock_boundaries(self):
        query = self.question
        ask = self.keeper.answer
        reply = ask(1, query, [], self.at)
        self.assertEqual(reply["source"], ("train", 1, 0, self.at, "hours_stock_status"))
        self.assertEqual(reply["hours"], ())
        on = str(retail.CLOSE - timedelta(days=41))
        first = ask(1, dict(query, product=1, on=on), [], self.at)
        self.assertEqual(first["hours"], tuple(range(6, 22)))
        for bad in [
            dict(query, on="2024-06-26"),
            dict(query, on="2024-05-14"),
            dict(query, product=10),
            dict(query, product=False),
            dict(query, kind="sales"),
            dict(query, on="20240625"),
            dict(query, extra=True),
        ]:
            self.assertIsNone(ask(1, bad, [], self.at))
        self.assertIsNone(ask(True, query, [], self.at))
        self.assertIsNone(ask(1, query, [], "2024-06-26"))

    def test_budget_counts_invalid_attempts_and_policy_cannot_rewrite_receipts(self):
        def policy(history, answer):
            with self.assertRaises(ValueError):
                history.hourly[0, 0, 0] = 100
            self.assertIsNone(answer(999, self.question, [], self.at))
            answer(1, self.question, [], self.at)["hours"] = (21,)

        with self.assertRaisesRegex(ValueError, "exhausted"):
            retail.stock_acquire(self.history, self.keeper, policy, budget=1)
        forecast, replies = retail.stock_acquire(self.history, self.keeper, policy, budget=2)
        self.assertEqual(len(replies), 2)
        self.assertEqual(replies[1]["hours"], ())
        np.testing.assert_array_equal(forecast, retail.stock_forecast(self.history, replies))
        self.assertFalse(np.allclose(forecast, retail.stock_forecast(self.history)))
        with self.assertRaises(ValueError):
            retail.stock_forecast(self.history, [dict(replies[1], hours=(22,))])

    def test_all_taps_reconstruct_annotated_arm_and_no_taps_reproduce_inference(self):
        def policy(history, answer):
            for store, product in history.train.pairs:
                for lag in range(history.train.sales.shape[1]):
                    on = str(history.issue - timedelta(days=lag))
                    answer(store, dict(self.question, on=on, product=product), [], self.at)

        for budget, mask in [
            (self.mask.shape[0] * self.mask.shape[1], self.mask),
            (0, retail.infer_stockouts(self.hours)),
        ]:
            pred, replies = retail.stock_acquire(
                self.history, self.keeper, policy if budget else lambda *_: None, budget
            )
            daily = retail.rebuild(self.history, mask)
            np.testing.assert_array_equal(
                pred, retail.predict(daily, self.history.calendar)["past_activity"]
            )
            self.assertEqual(len(replies), budget)

    def test_target_stock_changes_only_evaluator_selection(self):
        predicted = np.array([[2.0, 5], [2, 3]])
        observed = np.array([[1.0, 3], [2, 5]])
        keep = np.array([[True, False], [True, True]])
        scores = retail.stock_scores(observed, predicted, keep)
        self.assertEqual(scores["wape"], 3 / 8)
        self.assertEqual(scores["wpe"], -1 / 8)
        self.assertAlmostEqual(scores["equal_date_wape"], (1 / 3 + 2 / 5) / 2)
        out = np.zeros((2, 2, 16), bool)
        out[0, 1, 0] = True
        with patch.object(retail, "_stock_target", return_value=(observed, out)):
            result = retail.score_stock_forecast(self.history, predicted)
            self.assertEqual(result["in_stock"], scores)
            self.assertAlmostEqual(result["all"]["wpe"], 1 / 11)
        with self.assertRaises(ValueError):
            retail.stock_scores(observed, predicted, np.zeros_like(keep))

    def test_rolling_is_independent_of_later_changes(self):
        def rolling(hourly, mask):
            train = replace(
                self.history.train,
                sales=hourly.sum(axis=2),
                activity=np.zeros(hourly.shape[:2]),
                holiday=np.zeros(hourly.shape[:2]),
            )
            history = replace(self.history, train=train, hourly=hourly)
            with patch.object(
                retail, "stock_history", return_value=(history, replace(self.keeper, out=mask))
            ):
                return retail.evaluate_stockouts(rolling=True)["issues"]

        hours = np.tile(self.hours, (1, 3, 1))[:, :90].copy()
        mask = np.tile(self.mask, (1, 3, 1))[:, :90].copy()
        mask[0] = False
        before = rolling(hours, mask)
        hours[:, -7:] += 1
        mask[1:, -7:] = ~mask[1:, -7:]
        after = rolling(hours, mask)
        self.assertEqual(list(before.values())[:3], list(after.values())[:3])
        self.assertNotEqual(before["2024-06-18"], after["2024-06-18"])

    @unittest.skipUnless(
        find_spec("pyarrow")
        and all((retail.ROOT / f"{s}.parquet").is_file() for s in retail.SHA256),
        "Optional FreshRetailNet-50K files and pyarrow required",
    )
    def test_pinned_stockout_replay(self):
        report = retail.evaluate_stockouts()
        self.assertEqual(report["annotated_hours"], 14311536)
        self.assertEqual(report["inferred_hours"], 7006217)
        self.assertEqual(report["overlap_hours"], 5153671)
        result = report["issues"]["2024-06-25"]
        self.assertEqual(result["in_stock"]["pair_days"], 206562)
        self.assertEqual(result["all"]["pair_days"], 350000)
        for arm, wape, wpe in [
            ("raw", 0.31005682, -0.00252764),
            ("inferred", 0.31469032, 0.07741481),
            ("annotated", 0.31805833, 0.11771256),
        ]:
            scores = result["in_stock"]["scores"][arm]
            self.assertAlmostEqual(scores["wape"], wape, places=7)
            self.assertAlmostEqual(scores["wpe"], wpe, places=7)
