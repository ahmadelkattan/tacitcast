"""Small dispatch examples with independently checkable case counts and costs."""

import unittest
from dataclasses import replace

import numpy as np
import pandas as pd

from forecast import Forecast
from history import History
from plan import plan, ration, record_action
from scoring import score


class RationTest(unittest.TestCase):
    def test_tied_remainders_follow_depot_order(self):
        requests = np.array([[1, 0, 3], [1, 2, 1], [1, 2, 1]])
        issued = ration(requests, [2, 1, 0])
        np.testing.assert_array_equal(issued, [[1, 0, 0], [1, 1, 0], [0, 0, 0]])

    def test_small_input_dtypes_cannot_overflow_quota_products(self):
        requests = np.array([[300], [200]], dtype=np.int16)
        np.testing.assert_array_equal(
            ration(requests, np.array([299], dtype=np.int16)), [[179], [120]]
        )

    def test_random_integer_quotas_and_conservation(self):
        rng = np.random.default_rng(42)
        for _ in range(100):
            requests = rng.integers(0, 100, size=(4, 10))
            requests[:, 0] = 0
            available = rng.integers(0, 400, size=10)
            delivered = ration(requests, available)
            self.assertTrue(np.issubdtype(delivered.dtype, np.integer))
            self.assertTrue(((0 <= delivered) & (delivered <= requests)).all())
            total = requests.sum(axis=0)
            released = np.minimum(total, available)
            np.testing.assert_array_equal(delivered.sum(axis=0), released)
            proportional = requests * released / np.maximum(total, 1)
            self.assertTrue((abs(delivered - proportional) < 1).all())

    def test_no_negative_or_fractional_cases(self):
        for requests, available in (([[-1]], [1]), ([[2]], [-1]), ([[0.2]], [1]), ([[2]], [0.5])):
            with self.assertRaises(ValueError):
                ration(requests, available)


class DispatchTest(unittest.TestCase):
    def setUp(self):
        # A week of history and a single target week. Two shops share East.
        orders = np.zeros((14, 3, 2), dtype=int)
        orders[7] = [[8, 3], [6, 0], [6, 11]]
        stock = np.zeros((14, 3, 2), dtype=int)
        stock[6] = [[2, 3], [2, 1], [1, 1]]
        made = np.zeros((14, 2), dtype=int)
        made[7] = [14, 20]
        self.actual = History(
            customers=np.array(["E1", "E2", "W1"]),
            regions=np.array(["East", "East", "West"]),
            depots=np.array(["East", "West"]),
            skus=np.array(["A", "B"]),
            storage=np.array(["chilled", "ambient"]),
            shortage=np.array([9.0, 6.0]),
            leftover=np.array([4.0, 1.0]),
            days=np.datetime64("2025-01-06") + np.arange(14),
            holiday=np.zeros(14, dtype=bool),
            planned=np.zeros_like(made),
            orders=orders,
            made=made,
            stock=stock,
            unfilled=np.zeros((14, 2, 2), dtype=int),
        )
        self.forecast = Forecast(
            snapshot=self.actual.through(7),
            stores=np.array([[4, 3], [6, 1], [9, 9]], dtype=float),
            output=np.array([14.0, 10.0]),
            residuals=np.zeros(8),
            conflicts={},
            covered={},
        )
        self.proposal = plan(self.forecast)
        self.accepted = record_action(self.proposal, {"accepted": True, "edits": []})
        self.edit = {"depot": "East", "sku": "A", "before": 8, "cases": 24, "why": "Extra drop"}

    def test_buffer_uses_pooled_residuals_and_item_costs(self):
        proposal = plan(replace(self.forecast, residuals=np.array([-1.0, 0.0, 1.0])))
        scale = np.sqrt([10, 4, 9, 9])
        # Linear quantile of [-1, 0, 1] at p equals 2p - 1.
        np.testing.assert_allclose(proposal.buffer, scale * np.array([5 / 13, 5 / 7] * 2))
        np.testing.assert_allclose(proposal.upper - proposal.lower, 1.6 * scale)

    def test_accepted_releases_and_costs_use_opening_stock_once(self):
        self.assertEqual(self.proposal.requested.tolist(), [8, 3, 8, 8])
        self.assertEqual(self.accepted.central_available.tolist(), [16, 13, 16, 13])
        self.assertTrue(self.accepted.action.eq("accepted").all())
        self.assertTrue(self.accepted.cases.eq(self.proposal.proposed).all())
        result = score(self.forecast, self.accepted.iloc[::-1], self.actual)
        self.assertEqual(result.stores.error.tolist(), [-4, 0, 0, 1, 3, -2])
        self.assertEqual(result.depots.error.tolist(), [-4, 1, 3, -2])
        self.assertEqual(result.depots.short_cost.tolist(), [36, 0, 0, 12])
        self.assertEqual(result.depots.left_cost.tolist(), [0, 1, 12, 0])
        self.assertEqual(result.cost, 61)

    def test_edit_preserves_request_and_explanation_then_rations(self):
        edited = record_action(self.proposal, {"accepted": False, "edits": [self.edit]})
        self.assertTrue(edited.action.eq("edited").all())
        self.assertEqual(edited.why.tolist(), ["Extra drop", "", "", ""])
        self.assertEqual(edited.proposed.tolist(), [8, 3, 8, 8])
        self.assertEqual(edited.review_cases.tolist(), [24, 3, 8, 8])
        self.assertEqual(edited.cases.tolist(), [12, 3, 4, 8])
        before = score(self.forecast, self.accepted, self.actual)
        after = score(self.forecast, edited, self.actual)
        pd.testing.assert_frame_equal(before.stores, after.stores)
        pd.testing.assert_series_equal(before.depots.error, after.depots.error)
        self.assertEqual(after.cost, 22)
        with self.assertRaises(ValueError):
            record_action(edited, {"accepted": True, "edits": []})

    def test_edit_requires_one_reason_and_matching_original(self):
        for change in ({"why": "  "}, {"why": "one\ntwo"}, {"before": 9}, {"cases": -1}):
            with self.assertRaises(ValueError):
                record_action(self.proposal, {"accepted": False, "edits": [self.edit | change]})
        with self.assertRaises(ValueError):
            record_action(self.proposal, {"accepted": False, "edits": [self.edit, self.edit]})

    def test_ignored_requires_replacement_to_score(self):
        ignored = record_action(self.proposal, None)
        self.assertTrue(ignored.action.eq("ignored").all())
        self.assertTrue(ignored.cases.isna().all())
        for unscorable in (self.proposal, ignored):
            with self.assertRaises(ValueError):
                score(self.forecast, unscorable, self.actual)
        fallback = self.proposal.assign(cases=[24, 1, 8, 2]).iloc[::-1]
        replacement = record_action(self.proposal, None, fallback=fallback)
        self.assertTrue(replacement.action.eq("ignored").all())
        self.assertEqual(replacement.cases.tolist(), [12, 1, 4, 2])
        self.assertEqual(score(self.forecast, replacement, self.actual).cost, 63)
        ties = fallback.assign(cases=20)
        reversed_plan = record_action(self.proposal.iloc[::-1], None, fallback=ties)
        self.assertEqual(reversed_plan.iloc[::-1].cases.tolist(), [8, 7, 8, 6])
        for wrong in (fallback.assign(date="2025-01-20"), fallback.iloc[:-1]):
            with self.assertRaises(ValueError):
                record_action(self.proposal, None, fallback=wrong)

    def test_mismatched_review_cannot_supply_errors_or_coverage(self):
        for bad in (
            self.accepted.assign(upper=1e6),
            self.accepted.assign(action="other"),
            self.accepted.assign(cases=1),
            self.accepted.assign(review_cases=0),
        ):
            with self.assertRaises(ValueError):
                score(self.forecast, bad, self.actual)
        other = replace(self.forecast, stores=self.forecast.stores + 1)
        with self.assertRaises(ValueError):
            score(other, self.accepted, self.actual)

    def test_settlement_checks_history_costs_and_all_edit_reasons(self):
        for field in ("shortage", "stock", "orders", "planned", "unfilled"):
            modified = getattr(self.actual, field).copy()
            modified.flat[0] += 1
            with self.assertRaisesRegex(ValueError, "snapshot"):
                score(self.forecast, self.accepted, replace(self.actual, **{field: modified}))
        edited = record_action(self.proposal, {"accepted": False, "edits": [self.edit]})
        for why in (None, " ", "line one\nline two"):
            with self.assertRaises(ValueError):
                record_action(
                    self.proposal, {"accepted": False, "edits": [self.edit | {"why": why}]}
                )
            with self.assertRaises(ValueError):
                score(self.forecast, edited.assign(why=why), self.actual)

    def test_later_production_never_recovers_a_lost_order(self):
        later = self.actual.made.copy()
        later[8], later[7] = later[7].copy(), 0
        result = score(self.forecast, self.accepted, replace(self.actual, made=later))
        self.assertEqual(result.depots.delivered.tolist(), [8, 3, 8, 8])
        self.assertEqual(result.depots.short.tolist(), [11, 1, 4, 8])
        self.assertEqual(result.depots.left.tolist(), [7, 2, 7, 6])

    def test_supply_limits_both_proposals_and_physical_delivery(self):
        # Central opens with 2 cases of A. Four more means only 3 per depot.
        predicted_shortage = replace(self.forecast, output=np.array([4.0, 10.0]))
        limited = record_action(plan(predicted_shortage), {"accepted": True, "edits": []})
        self.assertEqual(limited.cases.tolist(), [3, 3, 3, 8])
        # If the shortage is unexpected, the proposal remains unchanged.
        made = self.actual.made.copy()
        made[7, 0] = 4
        surprise = score(self.forecast, self.accepted, replace(self.actual, made=made))
        self.assertEqual(surprise.supply.actual.tolist(), [6, 23])
        self.assertEqual(surprise.depots.cases.tolist(), [8, 3, 8, 8])
        # Spare B cannot fill a shortfall of A. Extra A after a conservative
        # proposal cannot be dispatched in hindsight either.
        recovered = score(predicted_shortage, limited, self.actual)
        self.assertEqual(recovered.supply.binding.tolist(), [True, False])
        for result in (surprise, recovered):
            self.assertEqual(result.depots.delivered.tolist(), [3, 3, 3, 8])
            self.assertEqual(result.depots.short.tolist(), [9, 0, 2, 2])
            self.assertEqual(result.cost, 112)
        pd.testing.assert_frame_equal(surprise.stores, recovered.stores)
