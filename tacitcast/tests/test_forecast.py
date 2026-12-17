"""Black-box checks at information boundaries, including calibration and replay."""

import tempfile
import unittest
from dataclasses import asdict, replace
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from build import build
from evaluator import read_answers
from evaluator.perfect import indexed_facts, perfect_facts
from facts import FACT_TYPES, Fact
from forecast import forecast, predict
from history import history
from plan import plan
from replay import phase, replay, replay_difference
from sources import load_tables


class WorkerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        build(cls.root)
        cls.tables = load_tables(cls.root / "data")
        cls.facts, labels = indexed_facts(cls.root, oracle=True)
        cls.by_id = {labels[f.id]: f for f in cls.facts}
        cls.archive = history(cls.tables, "2025-12-28", next_week=False)

    def test_private_renaming_cannot_change_report_identity_or_priority(self):
        answers = read_answers(self.root)
        expected = [perfect_facts(self.root, oracle=oracle) for oracle in (False, True)]
        event = next(e for e in answers["events"] if e["id"] == "hotel")
        event["id"] = "z_hotel"
        answers["knowledge"]["z_hotel"] = answers["knowledge"].pop("hotel")
        with patch("evaluator.perfect.read_answers", return_value=answers):
            self.assertEqual(
                expected, [perfect_facts(self.root, oracle=oracle) for oracle in (False, True)]
            )

    def test_future_changes_cannot_affect_any_feature(self):
        close = "2025-02-23"
        expected = forecast(self.tables, close, self.facts)
        changed = {}
        for name, frame in self.tables.items():
            field = "issued" if name == "production_plan" else "date"
            if field not in frame or name == "calendar":
                changed[name] = frame
                continue
            copy = frame.copy()
            future = copy[field] > close
            for column in copy.select_dtypes(include="number"):
                copy.loc[future, column] += 987654
            changed[name] = copy
        # The next regular plan is known. Its matched output record is not.
        actual = forecast(changed, close, self.facts)
        pd.testing.assert_frame_equal(plan(expected), plan(actual))
        pd.testing.assert_frame_equal(expected.store_rows(), actual.store_rows())
        np.testing.assert_array_equal(expected.output, actual.output)
        np.testing.assert_array_equal(expected.residuals, actual.residuals)
        weekly = next(replay(changed, self.facts, start="2025-02-24", end="2025-02-24"))
        pd.testing.assert_frame_equal(plan(expected), plan(weekly.prediction))
        self.assertGreater(weekly.score.stores.actual.sum(), 1_000_000)

    def test_replay_matches_physically_truncated_inputs(self):
        for result in replay(self.tables, self.facts, start="2025-05-12", end="2025-05-19"):
            predicted = result.prediction
            cutoff = predicted.snapshot.cutoff
            clipped = {}
            for name, frame in self.tables.items():
                key = "issued" if name == "production_plan" else "date"
                if key not in frame or name == "calendar":
                    clipped[name] = frame
                else:
                    clipped[name] = frame[frame[key] <= cutoff]
            direct = forecast(clipped, cutoff, self.facts)
            pd.testing.assert_frame_equal(plan(predicted), plan(direct))
            np.testing.assert_array_equal(predicted.residuals, direct.residuals)

    def test_known_schedule_and_holiday_are_allowed(self):
        day = "2025-05-11"
        base = forecast(self.tables, day)
        changed = self.tables["production_plan"].copy()
        changed.loc[changed.issued == day, "planned_cases"] *= 2
        doubled = forecast(self.tables | {"production_plan": changed}, day)
        np.testing.assert_allclose(doubled.output, 2 * base.output)
        np.testing.assert_array_equal(doubled.stores, base.stores)
        cal = self.tables["calendar"].copy()
        cal.loc[cal.date > day, "holiday"] = 0
        ordinary = forecast(self.tables | {"calendar": cal}, day)
        self.assertGreater(base.stores.sum(), ordinary.stores.sum() * 1.25)
        changed.loc[changed.issued == day, "issued"] = "2025-05-12"
        with self.assertRaises(ValueError):
            forecast(self.tables | {"production_plan": changed}, day)

    def test_lost_requests_are_counted_once(self):
        h = self.archive
        lost = int(h.unfilled.sum())
        self.assertGreater(lost, 0)
        self.assertEqual(h.orders.sum(), self.tables["invoices"].cases.sum() + lost)
        self.assertEqual(h.orders.sum(), self.tables["orders"].cases.sum())
        self.assertEqual(h.orders[0].shape, (60, 10))

    def test_inference_learning_and_withdrawal(self):
        promo = self.by_id["promotion"]
        h = self.archive.through(7 * 85)
        self.assertEqual(h.cutoff, "2025-08-17")
        base = predict(h)
        for inactive in [
            replace(promo, learned="2025-08-18"),
            replace(promo, kind="inference"),
            replace(promo, kind="hypothetical"),
            replace(promo, kind="rejected"),
            replace(promo, fact_type="none"),
            promo.withdraw("2025-08-17"),
        ]:
            result = predict(h, [inactive])
            pd.testing.assert_frame_equal(plan(base), plan(result))
            np.testing.assert_array_equal(base.stores, result.stores)
        live = predict(h, [promo.withdraw("2025-08-18")])
        self.assertGreater(live.stores.sum(), base.stores.sum())
        self.assertEqual(live.conflicts, {})
        self.assertEqual(set(live.store_rows().query("customer == 'N08'").depot), {"North"})

    def test_global_closure_requires_explicit_scope_and_human_source(self):
        h = history(self.tables, "2025-03-16")
        base = predict(h)
        blank = Fact(
            "claim",
            "closure",
            "retail",
            "2025-03-17",
            "2025-03-23",
            "2025-03-16",
            "rep_se",
            "conversation",
            0.001,
        )
        missing = predict(h, [blank])
        self.assertIn("claim", missing.conflicts)
        pd.testing.assert_frame_equal(plan(base), plan(missing))
        global_stop = replace(blank, all_customers=True)
        self.assertEqual(predict(h, [global_stop]).stores.sum(), 0)
        for label in ("assistant", " Assistant ", "AI", "model"):
            wrong = replace(global_stop, source=label)
            self.assertFalse(wrong.usable(h.cutoff))
            pd.testing.assert_frame_equal(plan(base), plan(predict(h, [wrong])))
        with self.assertRaises(ValueError):
            replace(global_stop, depot="North")

    def test_conflicting_closure_and_mistaken_promotion(self):
        for fact, day in [
            (replace(self.by_id["renovation"], customers=("E04",)), "2025-06-08"),
            (
                replace(
                    self.by_id["promotion"],
                    customers=("S05",),
                    depot="South",
                    start="2025-11-10",
                    end="2025-11-16",
                    learned="2025-11-10",
                ),
                "2025-11-16",
            ),
        ]:
            h = history(self.tables, day)
            checked = predict(h, [fact])
            self.assertIn(fact.id, checked.conflicts)
            if fact.fact_type == "closure":
                self.assertEqual(checked.withdrawn, (fact.withdraw(day),))
            else:
                self.assertEqual(checked.conflicts[fact.id], "Insufficient evidence of a change")
                self.assertFalse(checked.withdrawn)
            pd.testing.assert_frame_equal(plan(checked), plan(predict(h)))

    def test_overlap_defers_without_withdrawing_an_unverified_fact(self):
        h = history(self.tables, "2025-08-17")
        promo = self.by_id["promotion"]
        unknown = replace(promo, fact_type="borrowed_demand")
        stop = replace(promo, id="other", fact_type="closure", confidence=0.8)
        result = predict(h, [stop, unknown])
        self.assertIn("other", result.conflicts)
        self.assertFalse(result.withdrawn)
        np.testing.assert_array_equal(result.stores, predict(h).stores)
        with self.assertRaises(ValueError):
            replace(self.by_id["fridge"], weekdays=(6,))

    def test_scope_and_partial_block(self):
        h = history(self.tables, "2025-02-23")
        base = predict(h)
        fact = replace(self.by_id["fridge"], products=(), storage="chilled")
        updated = predict(h, [fact])
        changed = np.abs(updated.stores - base.stores) > 1e-8
        intended = np.outer(h.customers == "N09", h.storage == "chilled")
        np.testing.assert_array_equal(changed, intended)
        self.assertLess(updated.stores[intended].sum(), base.stores[intended].sum())
        self.assertGreater(updated.stores[intended].sum(), 0)
        bad = predict(h, [replace(fact, customers=("unknown",))])
        self.assertIn(fact.id, bad.conflicts)
        np.testing.assert_array_equal(bad.stores, base.stores)

    def test_revisions_are_never_backdated(self):
        facts = perfect_facts(self.root)
        closure, revised = [f for f in facts if f.fact_type == "closure"]
        self.assertEqual(closure.end, "2025-06-11")
        self.assertEqual(revised.end, "2025-06-18")
        self.assertEqual(closure.ended_on, revised.learned)
        for when, visible in [("2025-06-08", closure), ("2025-06-15", revised)]:
            h = history(self.tables, when)
            expected = predict(h, [visible])
            actual = predict(h, [closure, revised])
            pd.testing.assert_frame_equal(plan(expected), plan(actual))
            self.assertEqual([f for f in (closure, revised) if f.usable(when)], [visible])
        south = [f for f in facts if f.fact_type == "borrowed_demand"]
        self.assertLess(len(south[0].customers), len(south[1].customers))
        self.assertFalse(south[1].usable("2025-03-20"))
        self.assertTrue(south[1].usable("2025-03-21"))
        self.assertFalse(south[0].usable("2025-03-21"))
        self.assertTrue(all(f.stated_change is None for f in facts))

    def test_shared_numeric_routes(self):
        import routes

        for day, name, func in [
            ("2025-08-17", "promotion", "apply_change"),
            ("2025-06-01", "renovation", "apply_limit"),
            ("2025-06-29", "renovation", "mask_history"),
        ]:
            with patch("forecast." + func, wraps=getattr(routes, func)) as route:
                predict(history(self.tables, day), [self.by_id[name]])
                self.assertTrue(route.called)

    def test_plant_never_changes_orders(self):
        h = history(self.tables, "2025-04-20")
        extra = Fact(
            "extra",
            "planned_decision",
            "plant",
            "2025-04-26",
            "2025-04-27",
            "2025-04-19",
            "plant",
            "answered",
            1,
            direction="up",
            weekdays=(5, 6),
        )
        base, shifted = predict(h), predict(h, [extra])
        np.testing.assert_array_equal(base.stores, shifted.stores)
        self.assertGreater(shifted.available.sum(), base.available.sum())

    def test_contract_and_evaluator_allowlist(self):
        self.assertEqual(len(FACT_TYPES), 9)
        self.assertEqual(len(self.facts), 8)
        self.assertEqual(self.by_id["fridge"].learned, "2025-02-20")
        answers = read_answers(self.root)
        for event in answers["events"]:
            self.assertIn(event["fact_type"], FACT_TYPES)
            if event["kind"] != "event":
                self.assertNotIn(event["id"], self.by_id)
            else:
                claim = self.by_id[event["id"]]
                self.assertEqual(
                    claim.learned, min(r["known_from"] for r in answers["knowledge"][event["id"]])
                )
                self.assertEqual(Fact(**asdict(claim)), claim)
            for key in (
                "loss",
                "plant_loss",
                "gain",
                "open_fraction",
                "rebound_gain",
                "recovery_loss",
            ):
                event[key] = object()
        with patch("evaluator.perfect.read_answers", return_value=answers) as read:
            self.assertEqual(perfect_facts(self.root, oracle=True), self.facts)
            read.assert_called_once_with(self.root)
        with self.assertRaises(ValueError):
            replace(self.facts[0], fact_type="guess")
        with self.assertRaises(ValueError):
            replace(self.facts[0], end="2024-01-01")

    def test_pairing_by_id_type_and_replay_determinism(self):
        event = self.by_id["fridge"]
        self.assertEqual(phase(event, "2025-02-17"), "event")
        self.assertEqual(phase(event, "2025-03-24"), "after")
        self.assertIsNone(phase(event, "2025-03-31"))
        bounds = {"start": "2025-02-17", "end": "2025-03-24"}
        by_id = replay_difference(self.tables, self.facts, fact_id=event.id, **bounds)
        by_type = replay_difference(self.tables, self.facts, fact_type=event.fact_type, **bounds)
        pd.testing.assert_frame_equal(by_id, by_type, check_exact=True)
        self.assertEqual(by_id.phase.value_counts().to_dict(), {"event": 2, "after": 4})
        self.assertEqual(by_id.saved_cost.iloc[0], 0)
        self.assertNotEqual(by_id.saved_stores_mae.iloc[1], 0)
        more = replace(event, id="second", customers=("N02",), learned="2025-03-01")
        pooled = replay_difference(self.tables, [event, more], fact_type=event.fact_type, **bounds)
        self.assertEqual(len(pooled), 6)
        self.assertAlmostEqual(pooled.saved_stores_mae.iloc[1], by_id.saved_stores_mae.iloc[1] / 2)

    def test_rebuilt_seed_repeats_plans_scores_and_withdrawals(self):
        with tempfile.TemporaryDirectory() as path:
            clone = Path(path)
            build(clone, seed=1731)
            other = load_tables(clone / "data")
            bounds = {"start": "2025-02-17", "end": "2025-03-03"}
            for a, b in zip(
                replay(self.tables, self.facts, **bounds),
                replay(other, perfect_facts(clone, oracle=True), **bounds),
                strict=True,
            ):
                pd.testing.assert_frame_equal(a.dispatch, b.dispatch, check_exact=True)
                pd.testing.assert_frame_equal(a.score.stores, b.score.stores, check_exact=True)
                pd.testing.assert_frame_equal(a.score.depots, b.score.depots, check_exact=True)
                self.assertEqual(a.prediction.withdrawn, b.prediction.withdrawn)

    def test_advance_claim_can_hurt_before_a_contradiction_is_visible(self):
        advance = replace(
            self.by_id["promotion"],
            customers=("S05",),
            depot="South",
            start="2025-11-10",
            end="2025-11-16",
            learned="2025-11-09",
        )
        late = replace(advance, learned="2025-11-10")
        h = history(self.tables, "2025-11-09")
        self.assertGreater(predict(h, [advance]).stores.sum(), predict(h, [late]).stores.sum())
        # A near-flat week defers the report. An outright reversal withdraws it.
        negative = self.tables["orders"].copy()
        mask = negative.customer.eq("S05") & negative.date.between("2025-11-10", "2025-11-16")
        negative.loc[mask, "cases"] //= 2
        reversal = history(self.tables | {"orders": negative}, "2025-11-16")
        self.assertEqual(
            predict(reversal, [advance]).withdrawn,
            (advance.withdraw("2025-11-16"),),
        )

    def test_partial_replay_keeps_earlier_withdrawals(self):
        early = replace(self.by_id["promotion"], start="2025-08-11", learned="2025-08-11")
        # Make the first week visibly negative, then let a real spike follow.
        orders = self.tables["orders"].copy()
        mask = orders.customer.eq("N08") & orders.date.between("2025-08-11", "2025-08-17")
        orders.loc[mask, "cases"] = orders.loc[mask, "cases"] * 4 // 5
        fixture = self.tables | {"orders": orders}
        day = "2025-08-25"
        span = list(replay(fixture, [early], start="2025-08-11", end=day))
        self.assertEqual(span[1].prediction.withdrawn, (early.withdraw("2025-08-17"),))
        one = next(replay(fixture, [early], start=day, end=day))
        pd.testing.assert_frame_equal(one.dispatch, span[-1].dispatch)
        comparison = replay_difference(fixture, [early], fact_id=early.id, start=day, end=day)
        self.assertEqual(comparison.saved_cost.item(), 0)

    def test_ignored_reviews_and_replacement(self):
        def ignore(rows, day):
            return {"ignored": True, "fallback": pd.DataFrame(rows)}

        skipped = next(replay(self.tables, reviewer=lambda *_: None))
        self.assertIsNone(skipped.score)
        self.assertTrue(skipped.dispatch.action.eq("ignored").all())
        used = next(replay(self.tables, reviewer=ignore))
        self.assertTrue(used.dispatch.action.eq("ignored").all())
        self.assertGreater(used.score.cost, 0)

    def test_missing_sales_day_and_fractional_stock_are_rejected(self):
        partial = self.tables["orders"].query("date != '2025-06-01'")
        with self.assertRaisesRegex(ValueError, "sales day"):
            history(self.tables | {"orders": partial}, "2025-06-01")
        broken = self.tables["stock"].copy()
        broken["cases"] = broken.cases + 0.5
        with self.assertRaisesRegex(ValueError, "whole"):
            history(self.tables | {"stock": broken}, "2025-06-01")

    def test_history_attribution_survives_reopening(self):
        forecasted = forecast(self.tables, "2025-06-29", self.facts)
        self.assertIn(self.by_id["renovation"].id, forecasted.history_ids["East", "S01"])
        self.assertNotIn(("East", "S01"), forecasted.direct_ids)
        owned, labels = indexed_facts(self.root, source="planner", oracle=True)
        self.assertEqual(
            {labels[f.id]: f.learned for f in owned},
            {"renovation": "2025-05-29", "promotion": "2025-08-16"},
        )

    def test_calibration_minimum(self):
        with self.assertRaisesRegex(ValueError, "42 completed weeks"):
            forecast(self.tables, "2024-07-14")
        self.assertEqual(len(forecast(self.tables, "2024-10-20").residuals), 640)

    def test_optional_challenger_only_sees_prefix(self):
        def challenger(h):
            for data in vars(h).values():
                self.assertIsNone(data.base)
                self.assertFalse(data.flags.writeable)
            with self.assertRaises(ValueError):
                h.orders[0, 0, 0] = 123
            self.assertEqual(len(h.orders), 364)
            self.assertEqual(h.cutoff, "2024-12-29")
            return h.orders[-7:].sum(0)

        week = next(replay(self.tables, model=challenger))
        self.assertEqual(week.score.stores.forecast.sum(), self.archive.orders[357:364].sum())
