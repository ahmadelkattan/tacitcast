"""The plant, the buyer and the depots: timing, limits and what a policy may read."""

import unittest
from dataclasses import replace

import numpy as np

import supply
from supply import Plant, _age, _serve, _spare, _within, schedule

CHILLED = np.array([True, False])
FACTORY = Plant(
    names=("Fill", "Pack"),
    line=np.array([0, 1]),
    capacity=np.full((7, 2), 100, dtype=np.int64),
    materials=("Juice", "Grain"),
    bom=np.eye(2, dtype=int),
    kits=np.array([1000, 1000]),
)


def bins(chilled=0, ambient=0, age=supply.LIFE - 1):
    out = np.zeros((1, 2, supply.LIFE))
    out[0, 0, age], out[0, 1, age] = chilled, ambient
    return out


def flat(level, days=40):
    return np.full((1, days, 2), float(level))


def missed(plan, demand, start=None):
    """Cases the plan itself expects to lose, by product, over its days."""
    state = bins() if start is None else start.copy()
    lost = np.zeros(2)
    for d in range(plan.shape[1]):
        state[..., -1] += plan[:, d]
        lost += _serve(state, demand[:, d])[0]
        _age(state, CHILLED)
    return lost


class Stock(unittest.TestCase):
    def test_orders_take_the_oldest_cases_first(self):
        state = np.array([[3.0, 4.0, 5.0]])
        short = _serve(state, np.array([5.0]))
        np.testing.assert_array_equal(state, [[0, 2, 5]])
        self.assertEqual(short[0], 0)
        self.assertEqual(_serve(state, np.array([9.0]))[0], 2)
        np.testing.assert_array_equal(state, [[0, 0, 0]])

    def test_chilled_cases_expire_and_ambient_ones_carry_over(self):
        state = np.zeros((1, 2, 3))
        state[0, :, 0] = 5
        state[0, :, 1] = 7
        _age(state, CHILLED)
        np.testing.assert_array_equal(state[0, 0], [7, 0, 0])
        np.testing.assert_array_equal(state[0, 1], [12, 0, 0])

    def test_a_line_over_capacity_is_shared_in_proportion(self):
        cases = np.array([[90, 30, 50], [10, 20, 50]])
        out = _within(cases, np.array([60, 40]), np.array([0, 0, 1]))
        np.testing.assert_array_equal(out, [[45, 15, 40], [10, 20, 40]])

    def test_extra_work_takes_only_the_room_a_line_has_left(self):
        made = np.array([[50, 30, 10], [10, 10, 10]])
        more = np.array([[40, 20, 5], [5, 5, 5]])
        out = _spare(more, made, np.array([100, 40]), np.array([0, 0, 1]))
        np.testing.assert_array_equal(out, [[63, 37, 15], [15, 15, 15]])


class Schedule(unittest.TestCase):
    def test_enough_stock_means_no_output(self):
        plan = schedule(bins(0, 500), flat(10), np.array([[2.0, 3.0]]), CHILLED, FACTORY)
        np.testing.assert_array_equal(plan[0, :, 1], 0)

    def test_an_empty_system_is_filled_to_cover_then_follows_the_forecast(self):
        plan = schedule(bins(), flat(10), np.array([[2.0, 3.5]]), CHILLED, FACTORY)
        np.testing.assert_array_equal(plan[0, :, 0], [20, 10, 10, 10, 10, 10, 10])
        np.testing.assert_array_equal(plan[0, :, 1], [35, 10, 10, 10, 10, 10, 10])

    def test_stock_that_will_expire_first_is_left_out_of_the_position(self):
        # Thirty chilled cases on their last day serve one day of ten. Twenty expire.
        cover = np.array([[3.0, 3.0]])
        old = schedule(bins(30, 30, age=0), flat(10), cover, CHILLED, FACTORY)
        fresh = schedule(bins(30, 30), flat(10), cover, CHILLED, FACTORY)
        self.assertEqual(old[0, 0, 0], 20)
        self.assertEqual(fresh[0, 0, 0], 0)
        self.assertEqual(old[0, 0, 1], 0)  # ambient cases do not expire

    def test_a_line_makes_what_it_can_and_missed_sales_are_not_owed(self):
        demand = flat(10)
        demand[0, 3] = 250
        one = np.array([[1.0, 1.0]])
        plan = schedule(bins(), demand, one, CHILLED, FACTORY)
        # With one day of cover the peak is seen on the day. Sales it misses are lost.
        np.testing.assert_array_equal(plan[0, :5, 0], [10, 10, 10, 100, 10])
        # With three days of cover the line fills up as the peak enters the window.
        wide = schedule(bins(), demand, np.array([[3.0, 3.0]]), CHILLED, FACTORY)
        np.testing.assert_array_equal(wide[0, :5, 0], [30, 100, 100, 70, 10])
        ahead = schedule(bins(), demand, one, CHILLED, FACTORY, prebuild=True)
        np.testing.assert_array_equal(ahead[0, :5, 0], [10, 70, 100, 100, 10])
        self.assertEqual(ahead[0, :4, 0].sum(), 10 + 10 + 10 + 250)

    def test_building_ahead_never_displaces_a_need_or_loses_more(self):
        # The reviewer's case: 80 a day, 300 on Tuesday, two days of cover, 100 a day of room.
        demand = flat(80)
        demand[0, 1] = 300
        two = np.array([[2.0, 2.0]])
        plain = schedule(bins(), demand, two, CHILLED, FACTORY)
        ahead = schedule(bins(), demand, two, CHILLED, FACTORY, prebuild=True)
        np.testing.assert_array_equal(plain[0, :, 0], [100, 100, 100, 100, 100, 100, 80])
        self.assertTrue((missed(ahead, demand) <= missed(plain, demand)).all())
        self.assertTrue((ahead[0] >= 80).all())  # work that could not be built early is still made
        rng = np.random.default_rng(3)
        gained = 0
        for _ in range(40):
            demand = rng.integers(20, 90, (1, 40, 2)).astype(float)
            demand[0, rng.integers(2, 7), rng.integers(0, 2)] = rng.integers(150, 400)
            cover = rng.choice([1.0, 1.5, 2.0, 3.0], (1, 2))
            start = bins(*rng.integers(0, 150, 2))
            plain = schedule(start, demand, cover, CHILLED, FACTORY)
            ahead = schedule(start, demand, cover, CHILLED, FACTORY, prebuild=True)
            before, after = missed(plain, demand, start), missed(ahead, demand, start)
            self.assertTrue((after <= before + 1e-9).all())
            self.assertTrue((ahead.sum(2) <= 200).all())
            gained += before.sum() - after.sum()
        self.assertGreater(gained, 0)

    def test_output_ready_the_next_day_is_planned_a_day_earlier(self):
        one = np.array([[1.0, 1.0]])
        same = schedule(bins(10, 10), flat(10), one, CHILLED, FACTORY)
        later = schedule(bins(10, 10), flat(10), one, CHILLED, FACTORY, delay=1)
        np.testing.assert_array_equal(same[0, :3, 0], [0, 10, 10])
        np.testing.assert_array_equal(later[0, :3, 0], [10, 10, 10])
        with self.assertRaises(ValueError):
            schedule(bins(), flat(10), one, CHILLED, FACTORY, delay=2)

    def test_a_schedule_already_fixed_is_kept(self):
        fixed = np.full((1, 7, 2), 7, dtype=np.int64)
        plan = schedule(
            bins(), flat(10), np.array([[1.0, 1.0]]), CHILLED, FACTORY, fixed=fixed, days=14
        )
        np.testing.assert_array_equal(plan[0, :7], 7)
        self.assertEqual(plan[0, 7, 0], 10)  # sales the fixed week missed are not owed

    def test_the_forecast_must_reach_the_cover(self):
        with self.assertRaises(ValueError):
            schedule(bins(), flat(10, days=8), np.array([[2.0, 3.0]]), CHILLED, FACTORY)


class Year(unittest.TestCase):
    """One real company, without reports."""

    @classmethod
    def setUpClass(cls):
        from evaluator import value

        cls.value = value
        cls.rule = value.RULES[value.BASE]
        cls.case, cls.plain = value.base_case(1731, cls.rule)
        cls.row = (cls.case.start.n - value.ORIGIN) // 7
        cls.paths = [
            value.Path.all("None", value.Setting((0.5, 0.5), (2.0, 5.0), 0.5)),
            value.Path.all("None", value.Setting((3.0, 3.0), (4.0, 5.0), 0.5)),
        ]
        cls.result = value.simulate(cls.case, {"None": cls.plain}, cls.paths)

    def first_week(self, firm, lead=4, system=1, materials=0.0):
        ahead = np.broadcast_to(self.plain.system[self.row], (1, 70, 10))
        buy = ahead[:, : 7 * (lead + 1)].reshape(1, lead + 1, 7, 10).sum(2)
        order = firm.plan(
            self.plain.depots[self.row][None],
            ahead * system,
            buy,
            np.zeros((1, 4, 10)),
            np.full((1, 10), 3.0),
            np.full(1, materials),
        )
        return order, buy

    def test_only_the_charged_year_is_costed_and_every_charge_is_counted_once(self):
        r, value = self.result, self.value
        self.assertEqual(self.case.start.n, value.START - 7 * value.LEAD_IN)
        self.assertEqual(r["cost"].shape, (52, 2))
        parts = (
            supply.MARGIN * r["lost"].sum((2, 3))
            + supply.WASTE * r["waste"].sum((2, 3))
            + supply.NIGHT * r["nights"].sum((2, 3))
            + supply.KIT * supply.NIGHT * r["kit_nights"].sum(2)
        )
        np.testing.assert_allclose(r["cost"], parts)
        self.assertTrue((r["lost"] >= 0).all() and (r["waste"] >= 0).all())
        # Stock inherited from the historical plant expires before the year, uncharged.
        self.assertTrue((r["waste before"] > r["waste"].sum((0, 2, 3))).all())
        self.assertTrue((r["cost before"] > 0).all())
        # Started at the year itself, the same policy pays for that stock inside the year.
        late = value.case(value.company(1731), lead_in=0)
        cold = value.simulate(late, {"None": self.plain}, self.paths)
        self.assertEqual(cold["cost"].shape, (52, 2))
        self.assertTrue((cold["waste before"] == 0).all())
        self.assertTrue((cold["waste"][0].sum((1, 2)) > r["waste"][0].sum((1, 2))).all())

    def test_larger_buffers_lose_fewer_sales(self):
        lost = self.result["lost"].sum((0, 2, 3))
        self.assertLess(lost[1], lost[0])

    def test_a_depot_buffer_follows_the_spread_of_its_own_ledger(self):
        value, k = self.value, self.case
        spread = value.spreads(k, self.plain)
        self.assertEqual(spread.shape, (len(self.plain.depots) - value.WARM + 1, 4, 10))
        actual = k.orders[value.ORIGIN :].reshape(-1, 7, 4, 10)
        error = (actual - self.plain.depots) / np.sqrt(np.maximum(self.plain.depots, 1))
        np.testing.assert_allclose(
            spread[3], np.sqrt((error[3 : 3 + value.WARM] ** 2).mean((0, 1)))
        )
        # A ledger that knows every order has no error, so it holds no buffer.
        exact = self.plain._replace(depots=actual.astype(float))
        np.testing.assert_allclose(value.spreads(k, exact), 0)
        arms = {"None": self.plain, "Exact": exact}
        path = [value.Path("Exact", "None", "None", self.paths[1].setting)]
        daily = []
        value.simulate(k, arms, path, daily=daily)
        np.testing.assert_array_equal(daily[0]["target"][0], np.rint(exact.depots[-52, 0]))
        shared = []
        value.simulate(k, arms, path, shared="None", daily=shared)
        self.assertTrue((shared[0]["target"][0] > daily[0]["target"][0]).any())

    def test_output_never_exceeds_line_capacity_or_materials(self):
        f, k = self.case.factory, self.case
        firm = supply.Company(k.start, f, 1)
        self.first_week(firm, system=3)  # a plant asked for three times the forecast
        n = k.start.n
        made = np.stack([firm.step(k.orders[n + t], k.yields[n + t])[0] for t in range(7)])
        by_line = np.stack([made[:, f.line == i].sum(1) for i in range(len(f.names))], axis=1)
        self.assertTrue((by_line <= f.capacity).all())
        self.assertTrue((firm.kits >= 0).all())
        self.assertGreater(firm.week["over_capacity"].sum() + firm.week["no_materials"].sum(), 0)
        self.assertTrue((firm.week["full"] >= 5).all())  # days the schedule filled each line

    def test_output_held_to_the_next_day_cannot_be_sent_today(self):
        f, k = self.case.factory, self.case
        n = k.start.n
        for next_day in (False, True):
            firm = supply.Company(k.start, f, 1, next_day=next_day)
            firm.stock.bins[:] = 0  # nothing anywhere: today's output is all there is to send
            firm.opening = firm.stock.stock.sum(1)
            self.first_week(firm)
            made = firm.step(k.orders[n], k.yields[n])
            sent = firm.last["sent"][0].sum()
            self.assertGreater(made.sum(), 0)
            if next_day:
                self.assertEqual(sent, 0)
            else:
                self.assertGreater(sent, 0)
            firm.step(k.orders[n + 1], k.yields[n + 1])
            self.assertGreater(firm.last["sent"][0].sum(), 0)  # yesterday's output goes out
            for t in range(2, 7):
                firm.step(k.orders[n + t], k.yields[n + t])
            firm.settle()  # every case is still accounted for

    def test_no_policy_reads_what_the_historical_plant_made(self):
        """Doubling output and plan from warm-up onward leaves yields and capacity alone."""
        value = self.value
        c = value.company(1731)
        a = c.archive

        def doubled(since):
            made, planned = a.made.copy(), a.planned.copy()
            made[since:] *= 2
            planned[since:] *= 2
            other = type(c)(**{**vars(c), "archive": replace(a, made=made, planned=planned)})
            plain = value.forecast(other, self.rule, {"None": ()})["None"]
            np.testing.assert_array_equal(plain.stores, self.plain.stores)
            return value.case(other), plain

        case, plain = doubled(self.case.start.n)
        self.assertEqual(self.case.start.n, 294)
        np.testing.assert_array_equal(case.factory.capacity, self.case.factory.capacity)
        np.testing.assert_array_equal(case.yields, self.case.yields)
        np.testing.assert_array_equal(case.factory.kits, self.case.factory.kits)
        again = value.simulate(case, {"None": plain}, self.paths)
        for key, values in self.result.items():
            np.testing.assert_array_equal(again[key], values, err_msg=key)

    def test_only_the_archived_replay_uses_the_full_year_for_capacity(self):
        c = self.value.company(1731)
        f = self.case.factory
        old = self.value.case(c, replay_pw2d=True).factory
        for factory, weeks in ((f, 42), (old, 52)):
            first = c.archive.made[:7 * weeks]
            for i, name in enumerate(factory.names):
                daily = first[:, factory.line == i].sum(1).reshape(weeks, 7).mean(0)
                expected = np.floor(daily / supply.UTILISATION[name])
                np.testing.assert_array_equal(factory.capacity[:, i], expected)
        self.assertFalse(np.array_equal(f.capacity, old.capacity))
        looser = supply.plant(c.tables, c.archive, self.case.start, {"Fill A": 0.633})
        self.assertTrue((looser.capacity[:, 0] > f.capacity[:, 0]).all())
        np.testing.assert_array_equal(looser.capacity[:, 1:], f.capacity[:, 1:])

    def test_a_dearer_lost_sale_changes_that_charge_alone(self):
        week = {
            "lost": np.array([[[3.0, 1.0]], [[0.0, 0.0]]]),
            "waste": np.array([[[2.0, 0.0]], [[1.0, 0.0]]]),
            "nights": np.array([[[50.0, 10.0]], [[70.0, 10.0]]]),
            "kit_nights": np.array([[400.0, 100.0], [500.0, 100.0]]),
        }
        plain, dear = supply.cost(week), supply.cost(week, margin=3 * supply.MARGIN)
        np.testing.assert_allclose(dear - plain, [2 * supply.MARGIN * 4.0, 0.0])

    def test_a_kit_is_carried_at_the_cited_share_of_a_case(self):
        self.assertAlmostEqual(supply.MATERIALS, 0.6113, places=4)
        self.assertAlmostEqual(2 * supply.KIT * supply.WASTE, supply.MATERIALS)

    def test_purchases_arrive_after_the_lead_and_not_before(self):
        f = self.case.factory
        for lead in (2, 4):
            firm = supply.Company(self.case.start, f, 1, lead=lead)
            # Six weeks of cover forces a large first order.
            order, buy = self.first_week(firm, lead=lead, materials=6.0)
            self.assertTrue((order > 0).all())
            self.assertEqual(firm.due.shape, (1, lead + 1, 4))
            np.testing.assert_array_equal(firm.due[:, -1], order)
            np.testing.assert_array_equal(firm.due[:, 0], np.rint(buy[:, 0] @ f.bom))


if __name__ == "__main__":
    unittest.main()
