"""The PW2d study: ledgers, the split between decisions, and what must not move."""

import unittest
from dataclasses import replace

import numpy as np

from evaluator import value
from evaluator.value import DECISIONS, KNOWN, NONE, ORACLE, PLANNER, SAID


class Split(unittest.TestCase):
    def test_shares_add_up_to_the_whole_saving(self):
        rng = np.random.default_rng(0)
        cost = {(): 100.0}
        for r in (1, 2, 3):
            for part in value.combinations(DECISIONS, r):
                cost[part] = 100 - rng.uniform(0, 10) * r
        share = value.shapley(cost)
        self.assertAlmostEqual(sum(share.values()), cost[()] - cost[DECISIONS])

    def test_a_decision_that_changes_nothing_gets_nothing(self):
        cost = {
            part: 100.0 - 7 * ("plant" in part) - 3 * ("depots" in part)
            for r in range(4)
            for part in value.combinations(DECISIONS, r)
        }
        share = value.shapley(cost)
        self.assertAlmostEqual(share["buyer"], 0)
        self.assertAlmostEqual(share["plant"], 7)
        self.assertAlmostEqual(share["depots"], 3)

    def test_two_decisions_that_need_each_other_share_equally(self):
        cost = {
            part: 100.0 - 10 * ("plant" in part and "depots" in part)
            for r in range(4)
            for part in value.combinations(DECISIONS, r)
        }
        share = value.shapley(cost)
        self.assertAlmostEqual(share["plant"], 5)
        self.assertAlmostEqual(share["depots"], 5)


class Ledgers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = value.company(1731)
        cls.books, cls.truths = value.ledgers(cls.c)

    def test_every_event_loses_one_answer_at_a_time(self):
        c, books = self.c, self.books
        for e in value.EVENTS:
            own = {f.id for f in c.said if c.labels[f.id] == e}
            hers = {f.id for f in c.planner if c.labels[f.id] == e}
            silent = books[e, "whether"]
            self.assertFalse(own & {f.id for f in silent})
            self.assertEqual(hers, {f.id for f in silent} & hers)
            self.assertEqual(len(silent), len(c.said) - len(own) + len(hers))
            for answer in ("end", "start", "where"):
                if (e, answer) not in books:
                    continue
                changed = [f for f in books[e, answer] if f not in c.said]
                self.assertTrue(all(c.labels[f.id] == e for f in changed))
            self.assertEqual(books[e, "size"], c.said)
            self.assertIn((e, "size"), self.truths)
        self.assertNotIn(("shelf", "end"), books)
        self.assertTrue(all(f.end == value.OPEN for f in books["south", "end"] if c.labels[f.id] == "south"))
        self.assertTrue(all(not f.customers for f in books["south", "where"] if c.labels[f.id] == "south"))

    def test_a_report_with_no_end_has_two_other_readings_for_south_alone(self):
        books = self.books
        for name in value.ROLLING:
            self.assertEqual(books["south", name], books["south", "end"])
        extra = [k for k in books if isinstance(k, tuple) and k[1] in value.ROLLING]
        self.assertEqual({e for e, _ in extra}, {"south"})

    def test_an_end_nobody_gave_moves_on_with_each_close(self):
        from unittest import mock

        c = self.c
        n = int(np.searchsorted(c.archive.days, np.datetime64("2025-03-24")))
        seen = []
        real = value.outlook

        def watch(h, facts=(), **kw):
            seen.append((h.cutoff, [f for f in facts if c.labels[f.id] == "south"]))
            return real(h, facts, **kw)

        with mock.patch.object(value, "outlook", watch):
            value.forecast(
                c,
                value.RULES[value.BASE],
                {"rolled": self.books["south", "end"]},
                first=n,
                rolling={"rolled": 7},
            )
        cutoff, south = seen[0]
        self.assertEqual(cutoff, "2025-03-23")
        self.assertTrue(south)
        for cutoff, facts in seen:
            for f in facts:
                self.assertEqual(f.end, max(f.start, value._shift(cutoff, 7)))

    def test_a_refit_without_its_shops_is_a_drop_somewhere_in_the_depot(self):
        c, books = self.c, self.books
        told = [f for f in c.said if c.labels[f.id] == "renovation"]
        vague = [f for f in books["renovation", "where"] if c.labels[f.id] == "renovation"]
        self.assertEqual({f.fact_type for f in told}, {"closure"})
        self.assertEqual({f.fact_type for f in vague}, {"temporary_drop"})
        self.assertTrue(all(f.depot and not f.customers for f in vague))
        dates = [(f.id, f.start, f.end, f.learned) for f in told]
        self.assertEqual([(f.id, f.start, f.end, f.learned) for f in vague], dates)
        # Every other event keeps its kind when its shops are left out.
        kinds = {f.id: f.fact_type for f in c.said}
        for e in value.EVENTS:
            if e != "renovation" and (e, "where") in books:
                self.assertTrue(all(f.fact_type == kinds[f.id] for f in books[e, "where"]))

    def test_a_size_names_the_reports_it_belongs_to(self):
        c = self.c
        for e in value.EVENTS:
            ((_, first, last, reports),) = self.truths[e, "size"]
            self.assertLess(first, last)
            self.assertEqual(reports, {f.id for f in c.said if c.labels[f.id] == e})

    def test_without_its_start_a_report_waits_for_the_orders(self):
        c = self.c
        shown = {r["event"]: r for r in value.notice(c.seed)}
        for e in value.EVENTS:
            late = [f for f in self.books[e, "start"] if c.labels[f.id] == e]
            if shown[e]["onset_shown"] is None or np.isnan(shown[e]["onset_shown"]):
                self.assertFalse(late)
                continue
            first = value._shift(shown[e]["start"], int(shown[e]["onset_shown"]))
            self.assertTrue(all(f.start == first and f.learned >= first for f in late))

    def test_wrong_and_late_dates_keep_every_report(self):
        c, books = self.c, self.books
        for name in ("A week late", "Ends said a week early", "Ends said a week late"):
            self.assertEqual([f.id for f in books[name]], [f.id for f in c.said])
        early = dict(zip((f.id for f in c.said), books["Ends said a week early"], strict=True))
        for f in c.said:
            if f.end is not None:
                self.assertEqual(early[f.id].end, max(f.start, value._shift(f.end, -7)))
        self.assertTrue(all(f.revision_of is None for f in books["First word only"]))
        self.assertEqual(len(books["First word only"]), len(value.EVENTS))

    def test_each_decision_reads_one_ledger_and_the_buffers_never_change(self):
        setting = value.TUNED[value.BASE]
        paths = value.routes(self.books, setting)
        self.assertEqual(paths[SAID, PLANNER, ("plant",)], value.Path(PLANNER, SAID, PLANNER, setting))
        self.assertEqual(paths[SAID, PLANNER, DECISIONS], value.Path.all(SAID, setting))
        self.assertEqual(paths[SAID, PLANNER, ()], value.Path.all(PLANNER, setting))
        self.assertEqual(
            paths[SAID, ("south", "end"), ("depots",)],
            value.Path(SAID, ("south", "end"), ("south", "end"), setting),
        )
        self.assertEqual(
            paths[("south", "size"), SAID, ("buyer",)], value.Path(SAID, SAID, ("south", "size"), setting)
        )
        self.assertEqual({p.setting for p in paths.values()}, {setting})
        for name in (NONE, PLANNER, SAID, ORACLE, KNOWN):
            self.assertEqual(paths[name, name, ()], value.Path.all(name, setting))
        self.assertEqual(paths[KNOWN, PLANNER, ("buyer",)], value.Path(PLANNER, PLANNER, KNOWN, setting))

    def test_every_order_known_is_an_overlay_and_not_a_report(self):
        self.assertEqual(self.books[KNOWN], ())
        ((mask, first, last),) = self.truths[KNOWN]
        self.assertTrue(mask.all())
        self.assertEqual((first, last), (0, self.c.archive.n))
        basic, _ = value.ledgers(self.c, detail=False)
        self.assertEqual(set(basic), {NONE, PLANNER, SAID, ORACLE, KNOWN})


class Truth(unittest.TestCase):
    def test_an_overlay_touches_only_its_cells_and_days(self):
        c = value.company(1731)
        mask = np.zeros((60, 10), bool)
        mask[:3, :2] = True
        first = value.START + 14
        arms = value.forecast(
            c,
            value.RULES[value.BASE],
            {"plain": (), "told": ()},
            first=value.START,
            truths={"told": [(mask, first, first + 9)]},
        )
        plain, told = arms["plain"], arms["told"]
        np.testing.assert_array_equal(told.stores[:2], plain.stores[:2])
        week = c.archive.orders[first : first + 7]
        np.testing.assert_array_equal(told.stores[2][mask], week.sum(0)[mask])
        np.testing.assert_array_equal(told.stores[2][~mask], plain.stores[2][~mask])
        # Seen from the close before, the overlay starts a week ahead.
        np.testing.assert_array_equal(told.system[1, :7], plain.system[1, :7])
        self.assertFalse(np.array_equal(told.system[1, 7:14], plain.system[1, 7:14]))
        np.testing.assert_array_equal(told.system[1, 24:], plain.system[1, 24:])

    def test_a_size_never_arrives_before_its_report(self):
        c = value.company(1731)
        books, truths = value.ledgers(c)
        name = "south", "size"
        arms = value.forecast(
            c,
            value.RULES[value.BASE],
            {SAID: books[SAID], name: books[name]},
            first=value.START,
            truths=truths,
        )
        learned = min(f.learned for f in c.said if c.labels[f.id] == "south")
        # A close reads everything learned up to its own day.
        closes = c.archive.days[value.START - 1 :: 7][: len(arms[SAID].system)].astype(str)
        before = closes < learned
        self.assertTrue(before.any() and (~before).any())
        np.testing.assert_array_equal(arms[name].system[before], arms[SAID].system[before])
        self.assertFalse(np.array_equal(arms[name].system[~before], arms[SAID].system[~before]))


class Setup(unittest.TestCase):
    def test_tuning_moves_one_buffer_at_a_time(self):
        s = value.Setting()
        self.assertEqual(value.adjust(s, "buffer ambient", 0.5), replace(s, buffer=(2.0, 0.5)))
        self.assertEqual(value.adjust(s, "cover chilled", 3.0), replace(s, cover=(3.0, 7.0)))
        self.assertEqual(value.adjust(s, "materials", 2.0), replace(s, materials=2.0))

    def test_every_start_sits_on_its_grid_and_each_edge_extends_one_step(self):
        s = value.Setting()
        start = {
            "buffer chilled": s.buffer[0],
            "buffer ambient": s.buffer[1],
            "cover chilled": s.cover[0],
            "cover ambient": s.cover[1],
            "materials": s.materials,
        }
        for name, grid in value.GRIDS.items():
            self.assertIn(start[name], grid)
            self.assertEqual(list(grid), sorted(grid))
            low, high = value.BEYOND[name]
            self.assertTrue(low is None or low < grid[0])
            self.assertGreater(high, grid[-1])
        self.assertEqual(len(value.GRIDS["materials"]), 81)
        self.assertIn(0.26, value.GRIDS["materials"])

    def test_the_search_looks_one_step_around_in_every_combination(self):
        grids = {k: list(v) for k, v in value.GRIDS.items()}
        s = value.Setting((5.0, 5.75), (4.0, 4.5), 0.24)
        near = value.around(s, grids)
        self.assertEqual(len(near), 3**5)
        self.assertEqual(len(set(near)), 3**5)
        self.assertIn(s, near)
        self.assertIn(value.Setting((5.25, 5.5), (3.75, 5.0), 0.26), near)
        edge = value.Setting((0.0, 8.0), (1.0, 28.0), 0.0)
        self.assertEqual(len(value.around(edge, grids)), 2**5)

    def test_the_first_close_is_the_earliest_the_records_allow(self):
        from forecast import LEVEL

        self.assertEqual(value.ORIGIN, 7 * LEVEL)
        self.assertEqual(value.START - 7 * value.LEAD_IN - 7 * value.WARM, value.ORIGIN)

    def test_knowing_every_order_must_not_cost_more_than_the_base(self):
        import pandas as pd

        def frame(shift):
            rows = []
            for i, seed in enumerate(value.PANEL):
                noise = (i % 5) - 2
                rows.append({"seed": seed, "arm": "Base, no reports", "cost": 100.0 + i})
                for name in value.CHECKS:
                    rows.append({"seed": seed, "arm": name, "cost": 100.0 + i - shift[name] + noise})
            return pd.DataFrame(rows)

        fine = dict.fromkeys(value.CHECKS, 5.0) | {"buyer alone": -0.2}  # noise around zero is allowed
        self.assertEqual(value.dearer(frame(fine)), [])
        bad = dict.fromkeys(value.CHECKS, 5.0) | {"buyer alone": -4.0}  # reliably dearer is not
        self.assertEqual(value.dearer(frame(bad)), ["buyer alone"])
        worse = dict.fromkeys(value.CHECKS, 5.0) | {"All three": -0.5}  # all three must save on average
        self.assertEqual(value.dearer(frame(worse)), ["All three"])

    def test_the_sunday_clock_counts_closes_from_the_start_week_s_plan(self):
        from datetime import date

        for r in value.notice(1731):
            start = (date.fromisoformat(r["start"]) - date(2024, 1, 1)).days
            heard = (start + r["known"]) // 7 + 1 - start // 7
            self.assertEqual(r["heard_close"], heard)
            # Known in an earlier week than the start means in time for that week's plan.
            self.assertEqual(r["heard_close"] <= 0, (start + r["known"]) // 7 < start // 7)
            if r["onset_shown"] is not None:
                self.assertEqual(r["orders_close"], (start + r["onset_shown"]) // 7 + 1 - start // 7)

    def test_the_sealed_commitment_is_untouched(self):
        from pathlib import Path

        plan = Path("docs/evaluation-plan.md").read_text()
        self.assertIn("6e252bfbdec7055ef39208472429467bce8466320058eeeb9c21f6335cfd5e0c", plan)


class Run(unittest.TestCase):
    """One company through the whole comparison."""

    @classmethod
    def setUpClass(cls):
        cls.frames = value.study((1731, {}))
        cls.cost = cls.frames["paths"].set_index(["full", "less", "part"]).cost

    def test_inert_items_admit_nothing_and_move_nothing(self):
        row = self.frames["specific"].iloc[0]
        self.assertEqual((row.admitted, row.forecast, row.plan), (0, 0, 0))
        self.assertEqual(self.cost["Rejected", "Rejected", ""], self.cost[SAID, SAID, ""])

    def test_a_set_of_ledgers_costs_the_same_however_it_is_labelled(self):
        every = "+".join(DECISIONS)
        self.assertEqual(self.cost[SAID, PLANNER, every], self.cost[SAID, SAID, ""])
        self.assertEqual(self.cost[SAID, PLANNER, ""], self.cost[PLANNER, PLANNER, ""])
        self.assertEqual(self.cost[SAID, "south · end", every], self.cost[SAID, SAID, ""])
        self.assertEqual(self.cost["south · size", SAID, ""], self.cost[SAID, SAID, ""])

    def test_each_answer_s_shares_add_up_to_what_it_is_worth(self):
        for full, less in ((SAID, PLANNER), (SAID, "south · whether"), ("south · size", SAID)):
            cost = {
                part: self.cost[full, less, "+".join(part)]
                for r in range(4)
                for part in value.combinations(DECISIONS, r)
            }
            share = value.shapley(cost)
            self.assertAlmostEqual(sum(share.values()), cost[()] - cost[DECISIONS])

    def test_knowing_every_order_leaves_no_forecast_error_and_no_depot_buffer(self):
        c = value.company(1731)
        books, truths = value.ledgers(c, detail=False)
        arm = value.forecast(c, value.RULES[value.BASE], {KNOWN: books[KNOWN]}, truths=truths)[KNOWN]
        k = value.case(c)
        actual = k.orders[value.ORIGIN :].reshape(-1, 7, 4, 10)
        np.testing.assert_array_equal(arm.depots, actual)
        np.testing.assert_array_equal(value.spreads(k, arm), 0)

    def test_the_year_is_52_weeks_for_every_main_ledger(self):
        weekly = self.frames["weekly"]
        self.assertEqual(set(weekly.method), {NONE, PLANNER, SAID, ORACLE, KNOWN})
        self.assertTrue((weekly.groupby("method").size() == 52).all())
        total = weekly.groupby("method").cost.sum()
        for name in (NONE, PLANNER, SAID, ORACLE, KNOWN):
            self.assertAlmostEqual(total[name], self.cost[name, name, ""])


    def test_the_level_frame_is_the_forecast_each_decision_read(self):
        level, south = self.frames["level"], self.frames["south"]
        self.assertEqual(len(level), 4 * 52)
        said = level[level.method == SAID].set_index("date")
        np.testing.assert_allclose(said.one, south.set_index("date")["forecast with"])
        # Five weeks ahead was forecast four closes earlier, so it cannot equal the week's own forecast.
        self.assertFalse(np.allclose(said.one, said.five))
        self.assertEqual(level.groupby("date").orders.nunique().max(), 1)

    def test_reports_used_around_south_and_apart_from_it_split_every_close(self):
        c = value.company(1731)
        one = value.Arm(*(np.ones((78, *shape)) for shape in ((2, 3), (7, 2, 3), (70, 3))), (), (), ())
        nil = one._replace(stores=0 * one.stores, depots=0 * one.depots, system=0 * one.system)
        mixed = value.spliced(c, {SAID: one, PLANNER: nil})
        near, apart = mixed[value.AROUND], mixed[value.APART]
        for field in ("stores", "depots", "system"):
            np.testing.assert_array_equal(getattr(near, field) + getattr(apart, field), getattr(one, field))
        used = near.stores[:, 0, 0].astype(bool)
        close = c.archive.days[value.ORIGIN + 7 * np.flatnonzero(used)].astype(str)
        # South starts on 12 March 2025 in the tour year and lasts 24 days.
        self.assertEqual((close[0], close[-1]), ("2025-03-10", "2025-04-28"))
        self.assertTrue(used[np.flatnonzero(used)[0] : np.flatnonzero(used)[-1] + 1].all())
        for name in (value.AROUND, value.APART, "south · end, a week more"):
            self.assertIn((name, name, ""), self.cost.index)

    def test_a_year_week_by_week_adds_up_to_the_two_companies_costs(self):
        weeks = value.weeks(1731)
        self.assertEqual(len(weeks), 52)
        for name in (PLANNER, SAID):
            self.assertAlmostEqual(weeks[f"{name}: cost"].sum(), self.cost[name, name, ""])
        # Before anyone has reported South the two forecasts differ only by what Sela does not hear.
        early = weeks.monday < "2025-02-01"
        np.testing.assert_allclose(
            weeks[f"{PLANNER}: forecast over orders"][early], weeks[f"{SAID}: forecast over orders"][early]
        )

    def test_south_s_weeks_add_up_to_its_two_ledgers(self):
        south = self.frames["south"]
        self.assertEqual(len(south), 52)
        self.assertAlmostEqual(south["cost with"].sum(), self.cost[SAID, SAID, ""])
        less = "south · whether"
        self.assertAlmostEqual(south["cost without"].sum(), self.cost[less, less, ""])
        # Before anyone has reported South, the two ledgers forecast the same.
        early = south.date < "2025-03-01"
        np.testing.assert_array_equal(
            south["forecast with"][early], south["forecast without"][early]
        )


class Report(unittest.TestCase):
    """The frozen cost test, applied to a small made-up panel."""

    def frame(self, saving):
        import pandas as pd

        from evaluator.value_report import PANEL

        rows = []
        for i, seed in enumerate(PANEL):
            for name, cost in ((PLANNER, 1000.0 + i), (SAID, 1000.0 + i - saving[i])):
                rows.append({"seed": seed, "full": name, "less": name, "part": "", "cost": cost})
        return pd.DataFrame(rows)

    def test_one_percent_and_significance_are_both_needed(self):
        from evaluator.value_report import PANEL, paired, pick

        steady = np.full(len(PANEL), 12.0) + np.arange(len(PANEL)) % 3
        noisy = np.where(np.arange(len(PANEL)) % 2, 150.0, -120.0)
        small = np.full(len(PANEL), 5.0) + np.arange(len(PANEL)) % 2
        for saving, expected in ((steady, True), (noisy, False), (small, False)):
            paths = self.frame(saving)
            result = paired(pick(paths, PLANNER), pick(paths, SAID))
            self.assertEqual(result["passes"], expected)
            self.assertAlmostEqual(result["saving"], saving.mean())
        self.assertGreater(noisy.mean() / 1007.5, 0.01)  # large on average, but not reliable

    def test_south_s_report_is_split_by_phase_of_the_year(self):
        import pandas as pd

        from evaluator.value_report import PANEL, PHASES, phases

        dates = pd.date_range("2024-12-30", periods=52, freq="W-MON").strftime("%Y-%m-%d")
        frame = pd.DataFrame(
            [
                {
                    "seed": seed,
                    "date": day,
                    "cost with": 10.0,
                    "cost without": 11.0,
                    "lost with": 0,
                    "lost without": 1,
                    "forecast with": 102.0,
                    "forecast without": 100.0,
                }
                for seed in PANEL
                for day in dates
            ]
        )
        # South from Thursday 6 March for 28 days: its last day is Wednesday 2 April.
        notice = pd.DataFrame(
            [{"seed": s, "event": "south", "start": "2025-03-06", "days": 28.0} for s in PANEL]
        )
        rows = [r.split(" | ") for r in phases(frame, notice).replace("| ", "", 1).split("\n")[2:]]
        weeks = {r[0].strip("| "): float(r[1]) for r in rows}
        self.assertEqual([weeks[name] for name in PHASES], [9, 5, 4, 22, 12])
        self.assertEqual(weeks["The whole year"], 52)
        saved = {r[0].strip("| "): r[3] for r in rows}
        self.assertEqual(saved["While South lasts"], "+5.0")
        self.assertEqual(saved["The whole year"], "+52.0")
        self.assertEqual(rows[-1][4], f"{52 * 0.26:+.1f}")  # of it in lost sales
        self.assertEqual(rows[-1][2], "+2.00%")

    def test_each_ledger_is_compared_at_its_own_buffers(self):
        from evaluator.value_report import PANEL, own

        setting = value.TUNED[value.BASE]
        base = [1000.0 + i for i in range(len(PANEL))]
        result = {
            PLANNER: (setting, base),
            SAID: (setting, [x - 2.0 - (i % 2) for i, x in enumerate(base)]),
            ORACLE: (setting, [x + 1.0 + (i % 2) for i, x in enumerate(base)]),
            value.CROSSED: (setting, [x + 1.0 for x in base]),
        }
        paths = self.frame(np.zeros(len(PANEL)))
        import pandas as pd

        extra = paths[paths.full == SAID].assign(full=ORACLE, less=ORACLE)
        first, second = own(result, pd.concat([paths, extra])).split("\n\n")
        said, oracle = (r.split(" | ") for r in first.split("\n")[3:])
        self.assertEqual(said[4], "+2.5")
        self.assertEqual(said[7].strip(" |"), "16–0")
        self.assertEqual(oracle[4], "-1.5")
        self.assertEqual(oracle[7].strip(" |"), "0–16")
        # The same forecasts at each buffer set, and the comparator alone moved between the sets.
        cross = [r.strip("| ").split(" | ") for r in second.split("\n")[2:]]
        self.assertEqual([r[1] for r in cross], ["+0.0", "+3.5", "+2.5", "-1.0"])
        self.assertEqual(cross[3][4], "0–16")

    def test_what_the_test_could_detect_follows_from_the_spread_of_the_years(self):
        import pandas as pd
        from scipy.stats import t

        from evaluator.value_report import PANEL, power

        rows = []
        for i, seed in enumerate(PANEL):
            saving = 30.0 if i % 2 else 10.0
            for name, cost in ((PLANNER, 2000.0), (SAID, 2000.0 - saving)):
                lost = 500.0 + (saving if name == PLANNER else 0.0)
                rows.append(
                    {"seed": seed, "full": name, "less": name, "part": "", "cost": cost,
                     "lost sales": lost, "write-offs": float(i % 3), "finished stock": 700.0 + i % 2,
                     "materials": cost - 700.0 - i % 2 - i % 3 - lost}
                )
        text, parts = power(pd.DataFrame(rows)).split("\n\n")
        error = np.std([10.0, 30.0] * 8, ddof=1) / 4
        self.assertIn(f"standard error of {error:.2f}", text)
        self.assertIn(f"significant is {t.ppf(0.975, 15) * error:.1f} a year", text)
        self.assertIn("The bar is 20.0.", text)
        lost = parts.split("\n")[2].strip("| ").split(" | ")
        self.assertEqual(lost[:2], ["Lost sales", "-20.0"])
        self.assertEqual(lost[3], "16")

    def test_a_scaled_forecast_is_shown_against_the_forecast_as_it_is(self):
        import pandas as pd

        from evaluator.value_report import PANEL, lean

        rows = []
        for i, seed in enumerate(PANEL):
            rows.append({"seed": seed, "reads": "", "factor": 1.0, "cost": 100.0})
            for f in value.FACTORS:
                for who in ("all", *value.DECISIONS):
                    dearer = 100.0 * abs(f - 1) * (2 if who == "buyer" else 1) * (1 if i else -1)
                    rows.append({"seed": seed, "reads": who, "factor": f, "cost": 100.0 + dearer})
        lines = lean(pd.DataFrame(rows)).split("\n")
        self.assertEqual(lines[0].split(" | ")[1:3], ["-3.0%", "-1.0%"])
        buyer = lines[5].strip("| ").split(" | ")
        self.assertEqual(buyer[0], "Purchasing")
        self.assertEqual(buyer[1], "-5.2 (1)")  # 15 years dearer by 6, one cheaper by 6

    def test_a_missing_or_repeated_path_is_an_error(self):
        import pandas as pd

        from evaluator.value_report import pick

        paths = self.frame(np.zeros(16))
        with self.assertRaises(ValueError):
            pick(paths, ORACLE)
        with self.assertRaises(ValueError):
            pick(pd.concat([paths, paths]), SAID)


if __name__ == "__main__":
    unittest.main()
