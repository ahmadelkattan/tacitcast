"""Small physical ledgers and dated forecasts, independent of the company simulator."""

import unittest
from dataclasses import replace

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from facts import Fact
from forecast import predict
from history import History
from plan import (
    DailyErrors,
    Inventory,
    Outlets,
    allocate,
    daily_plan,
    daily_profile,
    ration,
)


def archive():
    # Deliberately reverse customer codes. The last observed week is a surprise.
    n = 53 * 7
    orders = np.ones((n, 30, 2), int)
    orders[-7:] *= 10
    return History(
        customers=[f"{d}{i:02}" for d in "NS" for i in range(15, 0, -1)],
        regions=np.repeat(["North", "South"], 15),
        depots=["North", "South"],
        skus=["J01", "S01"],
        storage=["chilled", "ambient"],
        shortage=[4, 3],
        leftover=[1, 1],
        days=np.datetime64("2024-01-01") + np.arange(n + 7),
        holiday=np.zeros(n + 7, bool),
        planned=np.full((n + 7, 2), 30),
        orders=orders,
        made=np.full((n, 2), 30),
        stock=np.zeros((n, 3, 2), int),
        unfilled=np.zeros((n, 2, 2), int),
    )


class DailyTest(unittest.TestCase):
    def test_only_visible_days_change_and_profiles_tie_to_sunday(self):
        h = archive().through(364)
        stop = Fact(
            "a",
            "closure",
            "retail",
            "2024-12-31",
            "2025-01-01",
            h.cutoff,
            "rep",
            "answered",
            1,
            customers=("N08",),
        )
        base = predict(h)
        for inactive in [
            replace(stop, learned="2024-12-30"),
            stop.withdraw(h.cutoff),
            replace(stop, kind="rejected"),
        ]:
            assert_array_equal(daily_profile(base, [inactive]), daily_profile(base))
        live = [stop.withdraw("2024-12-30")]
        issued = predict(h, live)
        days = daily_profile(issued, live)
        assert_allclose(days.sum(0), issued.stores)
        assert_array_equal(days[1:3, h.customers == "N08"], 0)
        self.assertTrue((days[[0, 3]][:, h.customers == "N08"] > 0).all())
        for different in (replace(stop, customers=("N09",)), replace(stop, end="2025-01-03")):
            with self.assertRaises(ValueError):
                daily_plan(issued, [different])
        sheet = daily_plan(issued, live)
        self.assertEqual(list(sheet.date.unique()), list(h.days[-7:].astype(str)))
        assert_allclose(sheet.forecast.to_numpy().reshape(7, 2, 2).sum(0), issued.depots)
        assert_array_equal(sheet.target, sheet.forecast.round())

    def test_calibration_advances_only_on_complete_observations(self):
        full = archive()
        h = full.through(364)
        outlets = Outlets(h)
        errors = DailyErrors(h, outlets)
        forecast = daily_profile(predict(h))
        actual = full.orders[-7:]
        with self.assertRaises(ValueError):
            errors.service(full)
        with self.assertRaises(ValueError):
            errors.close(forecast[:1], actual[:1])
        assert_allclose(errors.service(h), 0, atol=1e-12)
        errors.close(forecast, actual)
        self.assertEqual(len(errors.errors), 16)
        assert_allclose(errors.errors[-1], 135 / np.sqrt(15))
        assert_allclose(errors.errors, DailyErrors(full, outlets).errors)
        with self.assertRaises(ValueError):
            errors.service(h)

    def test_opening_uses_recent_shares_and_conserves_each_depot(self):
        h = archive()
        orders, stock = h.orders.copy(), h.stock.copy()
        orders[-28:] = 0
        orders[-1, h.customers == "N01", 0] = 3
        orders[-1, h.customers == "N15", 0] = 1
        stock[-1, 1:] = [[11, 3], [4, 9]]
        h = replace(h, orders=orders, stock=stock)
        for job in ("Daily", "Weekly", "Van", "Accounts"):
            pools = Outlets(h, job)
            assert_array_equal(pools.rollup(pools.opening(h)), stock[-1, 1:])
            assert_array_equal(pools.rollup(pools.group(orders)), h.by_depot(orders))
        # Last pool per depot covers 08–15. Zero history splits evenly with stable ties.
        split = Outlets(h, "Accounts").opening(h)[:8]
        assert_array_equal(split[:, 0], [8, 0, 0, 0, 0, 0, 0, 3])
        assert_array_equal(split[:, 1], [1, 1, 1, 0, 0, 0, 0, 0])

    def test_batched_ration_matches_independent_whole_case_ties(self):
        large = np.full((2, 1), 4_000_000_000, dtype=np.int64)
        assert_array_equal(allocate(large, large[0]), large // 2)
        rng = np.random.default_rng(42)
        requests = rng.integers(0, 500, (32, 8, 4), dtype=np.int16)
        caps = rng.integers(0, 2500, (32, 4), dtype=np.int16)
        requests[0], caps[0] = 1, [0, 1, 3, 9]
        assert_array_equal(allocate(requests, caps), [ration(q, c) for q, c in zip(requests, caps)])


class InventoryTest(unittest.TestCase):
    def test_age_survives_transfer_and_oldest_sells_first(self):
        h = archive().through(364)
        inv = Inventory(h, Outlets(h), life=2)
        inv.approve(np.array([[20, 20]]))
        zero = np.zeros((2, 2), int)
        inv.issue(np.array([8, 8]), zero[None])
        assert_array_equal(inv.close(zero).expired, 0)
        # On day 365 South gets five old cases first, North gets three old and two fresh.
        inv.issue(np.array([6, 6]), np.full((1, 2, 2), 5))
        flows = inv.close(np.array([[2, 2], [1, 1]]))
        assert_array_equal(flows.expired[0], [[0, 0], [1, 0], [4, 0]])
        assert_array_equal(flows.kept[0], [[4, 4], [2, 3], [0, 4]])
        inv.issue(np.zeros(2, int), zero[None])
        flows = inv.close(zero)
        assert_array_equal(flows.expired[0], [[4, 0], [2, 0], [0, 0]])
        assert_array_equal(flows.kept[0], [[0, 4], [0, 3], [0, 4]])

    def test_weekly_approval_and_physical_limits_do_not_backfill(self):
        h = archive()
        inv = Inventory(h, Outlets(h, "Weekly"))
        output = np.array([[5.9, 0]])
        target = np.full((1, 2, 2), 9)
        with self.assertRaises(ValueError):
            inv.approve(output, -target)
        with self.assertRaises(ValueError):
            inv.approve(output, target[0])
        inv.approve(output, target)
        for illegal in (
            lambda: inv.approve(output, target),
            lambda: inv.close(target[0]),
            lambda: inv.issue(np.array([2, 0]), target),
        ):
            with self.assertRaises(ValueError):
                illegal()
        sent, _ = inv.issue(np.array([2, 0]))
        assert_array_equal(sent[0], [[1, 0], [1, 0]])
        with self.assertRaises(ValueError):
            inv.issue(np.array([2, 0]))
        assert_array_equal(inv.close(target[0]).lost[0], [[8, 9], [8, 9]])
        sent, _ = inv.issue(np.array([8, 2]))
        assert_array_equal(sent[0], [[2, 0], [1, 0]])
        assert_array_equal(inv.close(np.zeros((2, 2), int)).kept[0], [[5, 2], [2, 0], [1, 0]])

    def test_van_capacity_limits_load_and_returns_remain_available(self):
        h = archive()
        # 17 busy days are under 5% of the year. Counting week 53 would push them over.
        orders = h.orders.copy()
        orders[:17] *= 2
        h = replace(h, orders=orders)
        pools = Outlets(h, "Van")
        assert_array_equal(pools.capacity, [16, 16])
        target = pools.targets(np.full((1, 4, 2), 12), 0)
        assert_array_equal(target[0], [[12, 12], [8, 8], [12, 12], [8, 8]])
        inv = Inventory(h, pools)
        inv.approve(np.array([[60, 60]]))
        with self.assertRaises(ValueError):
            inv.issue(np.array([40, 40]), target + 1)
        inv.issue(np.array([40, 40]), target)
        orders = np.array([[0, 0], [2, 10], [0, 0], [8, 8]])
        first = inv.close(orders)
        assert_array_equal(first.returns[0], [[0, 0], [6, 0], [0, 0], [0, 0]])
        self.assertEqual(first.lost.sum(), 2)
        sent, loaded = inv.issue(np.zeros(2, int), target // 2)
        assert_array_equal(sent, 0)
        assert_array_equal(loaded[0, 1], [4, 0])
        self.assertEqual(inv.close(orders).kept[0, 2, 0], 4)

    def test_every_day_conserves_each_product_across_approval_boundaries(self):
        h = archive()
        rng = np.random.default_rng(114)
        for job in ("Daily", "Van", "Accounts", "Weekly"):
            pools = Outlets(h, job)
            inv = Inventory(h, pools, paths=3, life=3)
            for day in range(14):
                targets = pools.targets(rng.integers(0, 20, inv.stock[:, 1:].shape), 0)
                weekly = job == "Weekly"
                if day % 7 == 0:
                    inv.approve(np.full((3, 2), 400), targets if weekly else None)
                before = inv.stock
                made = rng.integers(0, 60, 2)
                inv.issue(made, None if weekly else targets, ship=day % 3 != 0)
                orders = rng.integers(0, 8, targets.shape[1:])
                f = inv.close(orders)
                assert_array_equal(
                    before[:, 0] + made, f.kept[:, 0] + f.expired[:, 0] + f.sent.sum(1)
                )
                assert_array_equal(
                    before[:, 1:] + f.sent, f.kept[:, 1:] + f.expired[:, 1:] + orders - f.lost
                )
                if day % 3 == 0:
                    assert_array_equal(f.sent, 0)
                self.assertTrue((inv.bins >= 0).all())
                assert_array_equal(f.expired[..., 1], 0)

    def test_receipt_at_close_is_first_available_tomorrow_and_already_aged(self):
        h = archive()
        state = Inventory(h, Outlets(h), life=2)
        state.approve(np.array([[10, 10]]))
        target = np.array([[[10, 10], [0, 0]]])
        state.issue(np.zeros(2, int), target)
        first = state.close(target[0], receipt=np.array([10, 10]))
        assert_array_equal(first.lost, target)
        assert_array_equal(first.sent, 0)
        state.issue(np.zeros(2, int), target)
        second = state.close(np.zeros((2, 2), int))
        assert_array_equal(second.sent, target)
        assert_array_equal(second.expired[0, 1], [10, 0])

    def test_shorter_life_can_avoid_shipping_nearly_expired_stock(self):
        h = archive()
        for life, expected in ((5, 0), (7, 10)):
            inv = Inventory(h, Outlets(h, "Weekly"), life=life)
            for day in range(11):
                if day % 7 == 0:
                    approval = np.array([[[10 if day else 0, 0], [0, 0]]])
                    inv.approve(np.array([[10, 0]]), approval)
                inv.issue(np.array([10 if day in (2, 7) else 0, 0]))
                f = inv.close(np.array([[10 if day == 10 else 0, 0], [0, 0]]))
            self.assertEqual(f.lost.sum(), expected)


class PanelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from unittest.mock import patch

        from evaluator.development import fixture
        from evaluator.replenishment import compare

        company = fixture(1731)
        cls.tables, cls.said, *_ = company

        def bounded(prediction, ledger=(), **kwargs):
            if any(
                f.learned > prediction.snapshot.cutoff or f.ended_on is not None for f in ledger
            ):
                raise AssertionError("Future ledger reached the day splitter")
            return daily_profile(prediction, ledger, **kwargs)

        with (
            patch("evaluator.measure.fixture", return_value=company),
            patch("evaluator.replenishment.daily_profile", side_effect=bounded),
        ):
            cls.scores = compare(1731)

    def test_scored_days_match_the_operational_worksheet_and_stock_path(self):
        from evaluator.measure import SAID
        from replay import _issue, origins

        panel = self.scores["operations"]
        rows = panel[(panel.job == "Daily") & (panel.method == SAID)]
        stock = None
        corrections = {}
        for (h, pool, archive), week in zip(origins(self.tables), rows.itertuples(), strict=True):
            pred = _issue(h, self.said, pool, corrections)
            if pred.direct_ids:
                with self.assertRaises(ValueError):
                    daily_profile(pred)
            ledger = tuple(corrections.get(f.id, f) for f in self.said)
            sheet = daily_plan(pred, ledger)
            if stock is None:
                stock = Inventory(h, Outlets(h))
            stock.approve(pred.output[None])
            total = 0
            for t, target in enumerate(sheet.target.to_numpy().reshape(7, 1, 4, 10), h.n):
                stock.issue(archive.made[t], target)
                day = stock.close(h.by_depot(archive.orders[t]))
                total += (
                    day.lost.sum() * 0.26
                    + day.expired.sum() * 0.74
                    + day.kept.sum() * 0.74 * 0.0737 / 365
                )
            self.assertAlmostEqual(week.cost, total, places=8)
            self.assertEqual(week.closing, stock.stock.sum())

    def test_no_dropped_decisions_or_ineligible_changes(self):
        from evaluator.replenishment import JOBS, SAID, check

        check(self.scores, (1731,))
        for name in ("operations", "omissions", "movement", "stress"):
            frame = self.scores[name]
            for invalid in (frame.iloc[1:], frame.iloc[[0, *range(len(frame))]]):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    check(self.scores | {name: invalid}, (1731,))
        rows = self.scores["operations"]
        for job in JOBS:
            by_week = rows[rows.job == job].pivot(index="date", columns="method", values="cost")
            assert_array_equal(by_week[SAID], by_week.Rejected)
            effects = self.scores["omissions"]
            south = effects[
                (effects.job == job) & (effects.id == "south") & (effects.method == SAID)
            ]
            assert_allclose(south.system, by_week["Without South"] - by_week[SAID], atol=1e-10)

    def test_tour_cannot_vote_on_specificity(self):
        import pandas as pd

        from evaluator.decision_report import development_probes

        rows = pd.DataFrame(
            {
                "seed": [1731, 12001, 12001],
                "method": ["Rejected", "Rejected", "Planner"],
                "admitted": [1, 0, 2],
            }
        )
        self.assertEqual(development_probes(rows).admitted.tolist(), [0])
