"""The several-weeks forecaster: plain rules, and what a report may change."""

import unittest

import numpy as np

from facts import Fact
from forecast import _calendar, predict
from history import History
from outlook import (
    ADAPTIVE,
    ADJUSTED4,
    CALENDAR,
    Rule,
    _context,
    _level,
    _weekly,
    calendar,
    outlook,
)

STORES, SKUS = ("A1", "A2", "B1"), ("J1", "S1")
DAY0 = np.datetime64("2024-01-01")


def toy(orders):
    """A flat little company: three stores in two depots, two products, no holidays."""
    n = len(orders)
    return History(
        customers=np.array(STORES),
        regions=np.array(["A", "A", "B"]),
        depots=np.array(["A", "B"]),
        skus=np.array(SKUS),
        storage=np.array(["chilled", "ambient"]),
        shortage=np.ones(2),
        leftover=np.ones(2),
        days=DAY0 + np.arange(n + 7),
        holiday=np.zeros(n + 7, bool),
        planned=np.full((n + 7, 2), 60),
        orders=orders,
        made=np.full((n, 2), 60),
        stock=np.full((n, 3, 2), 100),
        unfilled=np.zeros((n, 2, 2), dtype=int),
    )


def flat(weeks=40, level=20):
    return np.full((weeks * 7, len(STORES), len(SKUS)), level, dtype=int)


def day(i):
    return str(DAY0 + i)


def fact(kind, start, end, **scope):
    return Fact(
        id=f"{kind}-{start}",
        fact_type=kind,
        stage="retail",
        start=day(start),
        end=None if end is None else day(end),
        learned=day(min(start, 250)),
        source="rep",
        kind="answered",
        confidence=1.0,
        **scope,
    )


class Rules(unittest.TestCase):
    def test_flat_orders_give_the_level_under_every_rule(self):
        h = toy(flat())
        for rule in (CALENDAR, ADAPTIVE, ADJUSTED4, Rule("blend", 2, 0.4, 0.7)):
            out = outlook(h, rule=rule, weeks=3)
            self.assertEqual(out.stores.shape, (21, 3, 2))
            np.testing.assert_allclose(out.stores, 20, rtol=1e-9)

    def test_decay_keeps_the_first_week_and_returns_to_calendar_later(self):
        orders = flat()
        orders[-14:] = 30  # a recent rise in every cell
        h = toy(orders)
        plain = outlook(h, rule=CALENDAR, weeks=4).stores
        kept = outlook(h, rule=Rule("blend", 2, 0.4), weeks=4).stores
        faded = outlook(h, rule=Rule("blend", 2, 0.4, 0.5), weeks=4).stores
        np.testing.assert_array_equal(faded[:7], kept[:7])
        gap = (kept - plain)[[0, 7, 14, 21]].mean((1, 2))
        np.testing.assert_allclose(
            (faded - plain)[[0, 7, 14, 21]].mean((1, 2)), gap * [1, 0.5, 0.25, 0.125]
        )
        self.assertTrue((gap > 1).all())

    def test_the_level_correction_removes_the_trimmed_mean_s_low_reading(self):
        rng = np.random.default_rng(5)
        # Skewed orders: most weeks low, a few high, so a trimmed mean reads low.
        orders = rng.poisson(20, (40 * 7, 3, 2))
        for week in (15, 19, 24, 30, 36):
            orders[week * 7 : week * 7 + 7] *= 3
        h = toy(orders.astype(int))
        exposure, _ = calendar(h)
        clean = h.orders.astype(float)
        cases, weight = _weekly(clean, exposure, h.n, 26)
        seen = h.by_depot(cases.sum(0))
        trimmed, _ = _level(CALENDAR, h, clean, exposure)
        levelled, _ = _level(Rule("calendar", level=True), h, clean, exposure)
        # Over the 26 weeks it learns from, the corrected rate adds up to the cases ordered.
        np.testing.assert_allclose(h.by_depot(levelled * weight.sum(0)), seen)
        self.assertTrue((h.by_depot(trimmed * weight.sum(0)) < 0.97 * seen).all())
        for name in ("calendar", "blend"):
            plain = outlook(h, rule=Rule(name, 2, 0.4)).depots
            level = outlook(h, rule=Rule(name, 2, 0.4, level=True)).depots
            self.assertTrue((level > plain).all())
        # Each shop keeps its share of its depot under the correction.
        low = outlook(h, rule=CALENDAR).stores[0]
        high = outlook(h, rule=Rule("calendar", level=True)).stores[0]
        np.testing.assert_allclose(high[0] / high[1], low[0] / low[1])
        # Flat orders have nothing to correct.
        flat_h = toy(flat())
        np.testing.assert_allclose(
            outlook(flat_h, rule=Rule("calendar", level=True)).stores, 20, rtol=1e-9
        )

    def test_invalid_rules_are_refused(self):
        for bad in (
            {"name": "median"},
            {"name": "blend", "weeks": 0},
            {"name": "blend", "share": 1.2},
            {"name": "blend", "decay": 1.1},
        ):
            with self.assertRaises(ValueError):
                Rule(**bad)

    def test_the_horizon_needs_its_own_calendar(self):
        h = toy(flat())
        with self.assertRaises(ValueError):
            outlook(h, weeks=3, fitted=calendar(h, 2))
        with self.assertRaises(ValueError):
            calendar(h, 2, holiday=np.zeros(7, bool))


class Reports(unittest.TestCase):
    def setUp(self):
        self.n = 280

    def test_a_finished_event_is_rescaled_so_the_rate_returns_to_normal(self):
        orders = flat()
        orders[self.n - 10 : self.n - 3, 0, 0] = 30
        h = toy(orders)
        report = fact("borrowed_demand", self.n - 10, self.n - 4, customers=("A1",), products=("J1",))
        blind = outlook(h, rule=ADJUSTED4).stores[:, 0, 0]
        for recover in (True, False):
            told = outlook(h, [report], rule=ADJUSTED4, recover=recover)
            self.assertFalse(told.conflicts)
            np.testing.assert_allclose(told.stores[:, 0, 0], 20, rtol=0.03)
            # Every other cell is exactly what it was without the report.
            np.testing.assert_array_equal(
                told.stores[:, 1:], outlook(h, rule=ADJUSTED4).stores[:, 1:]
            )
        self.assertTrue((blind > 22).all())

    def test_rescaling_restores_each_week_to_its_normal_total(self):
        orders = flat()
        orders[self.n - 10 : self.n - 3, 0, 0] = 30
        h = toy(orders)
        report = fact("borrowed_demand", self.n - 10, self.n - 4, customers=("A1",), products=("J1",))
        exposure, lift = calendar(h)
        clean, factor, *_ = _context(h, [report], exposure, lift, 7, True)
        np.testing.assert_allclose(clean[self.n - 10 : self.n - 3, 0, 0], 20, rtol=0.03)
        np.testing.assert_array_equal(factor, 1)
        left_out = _context(h, [report], exposure, lift, 7, False)[0]
        self.assertTrue(np.isnan(left_out[self.n - 10 : self.n - 3, 0, 0]).all())
        self.assertEqual(np.isnan(left_out).sum(), 7)

    def test_a_running_event_keeps_its_observed_size_until_the_stated_end(self):
        orders = flat()
        orders[self.n - 5 :, 0, 0] = 30
        h = toy(orders)
        report = fact("borrowed_demand", self.n - 5, self.n + 7, customers=("A1",), products=("J1",))
        told = outlook(h, [report], rule=CALENDAR, weeks=3).stores
        np.testing.assert_allclose(told[:8, 0, 0], 30, rtol=0.03)
        np.testing.assert_allclose(told[8:, 0, 0], 20, rtol=0.03)
        np.testing.assert_array_equal(told[:, 1:], outlook(h, rule=CALENDAR, weeks=3).stores[:, 1:])

    def test_a_lasting_change_keeps_the_new_level(self):
        orders = flat()
        orders[self.n - 21 :, 2, 1] = 10
        h = toy(orders)
        report = fact(
            "lasting_change", self.n - 21, None, customers=("B1",), products=("S1",), direction="down"
        )
        # Three weeks after the drop the 26-week rule has barely moved.
        self.assertGreater(outlook(h, rule=CALENDAR).stores[0, 2, 1], 15)
        for rule in (CALENDAR, ADJUSTED4):
            for recover in (True, False):
                told = outlook(h, [report], rule=rule, weeks=2, recover=recover).stores
                # The toy's one-store depot bends the seasonal fit, hence the width.
                np.testing.assert_allclose(told[:, 2, 1], 10, rtol=0.12)

    def test_a_shut_shop_is_forecast_at_zero_then_at_its_old_rate(self):
        orders = flat()
        orders[self.n - 3 :, 1] = 0
        h = toy(orders)
        report = fact("closure", self.n - 3, self.n + 3, customers=("A2",))
        told = outlook(h, [report], rule=ADJUSTED4, weeks=2).stores
        np.testing.assert_array_equal(told[:4, 1], 0)
        np.testing.assert_allclose(told[4:, 1], 20, rtol=0.03)
        self.assertLess(outlook(h, rule=ADJUSTED4, weeks=2).stores[5, 1, 0], 18.5)

    def test_a_report_the_orders_contradict_is_withdrawn(self):
        orders = flat()
        orders[self.n - 7 :, 0, 0] = 10
        h = toy(orders)
        report = fact("promotion", self.n - 7, self.n + 6, customers=("A1",), products=("J1",))
        told = outlook(h, [report], rule=ADJUSTED4)
        self.assertEqual([f.id for f in told.withdrawn], [report.id])
        self.assertIn(report.id, told.conflicts)
        np.testing.assert_array_equal(told.stores, outlook(h, rule=ADJUSTED4).stores)

    def test_a_report_the_orders_do_not_show_changes_nothing(self):
        h = toy(flat())
        report = fact("promotion", self.n - 7, self.n + 6, customers=("A1",), products=("J1",))
        told = outlook(h, [report])
        self.assertFalse(told.withdrawn)
        self.assertIn("Insufficient", told.conflicts[report.id])
        np.testing.assert_array_equal(told.stores, outlook(h).stores)

    def test_only_usable_reports_are_read(self):
        orders = flat()
        orders[self.n - 5 :, 0, 0] = 30
        h = toy(orders)
        good = fact("borrowed_demand", self.n - 5, self.n + 7, customers=("A1",), products=("J1",))
        blind = outlook(h).stores
        from dataclasses import replace

        for unusable in (
            replace(good, kind="rejected"),
            replace(good, source="assistant"),
            replace(good, learned=day(self.n + 1)),
            replace(good, fact_type="none"),
        ):
            np.testing.assert_array_equal(outlook(h, [unusable]).stores, blind)
        self.assertGreater(outlook(h, [good]).stores[0, 0, 0], 28)


class Released(unittest.TestCase):
    """Without reports the new forecaster is the released rules, week one."""

    @classmethod
    def setUpClass(cls):
        from evaluator.value import START, company

        cls.c = company(1731)
        cls.snapshots = [cls.c.archive.through(n) for n in (START, START + 140, START + 357)]

    def test_calendar_and_rules_match_the_released_ones(self):
        from evaluator.measure import adaptive

        for h in self.snapshots:
            old = _calendar(h)
            new = calendar(h)
            np.testing.assert_array_equal(new[0], old[0])
            self.assertEqual(new[1], old[1])
            flags = self.c.holiday[h.n : h.n + 35]
            far = outlook(h, weeks=5, holiday=flags)
            released = predict(h, residuals=np.empty(0)).stores
            np.testing.assert_allclose(outlook(h).week, released, rtol=1e-12)
            np.testing.assert_allclose(far.week, released, rtol=1e-12)
            np.testing.assert_allclose(
                outlook(h, rule=ADAPTIVE).week, adaptive(h, old[0]), rtol=1e-12
            )
            weekly = h.orders.reshape(-1, 7, *h.orders.shape[1:]).sum(1)
            adjusted = weekly[-4:].sum(0) / old[0][-35:-7].sum(0) * old[0][-7:].sum(0)
            np.testing.assert_allclose(outlook(h, rule=ADJUSTED4).week, adjusted, rtol=1e-12)


if __name__ == "__main__":
    unittest.main()
