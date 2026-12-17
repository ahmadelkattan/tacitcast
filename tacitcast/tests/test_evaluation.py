"""Cross-check the fast accept-all path against the reviewed operating interface."""

import unittest
from dataclasses import replace
from unittest.mock import patch

import numpy as np
import pandas as pd

from evaluator.development import fixture
from evaluator.measure import ORACLE, SAID, _delayed, measure, probes, scales, validate
from forecast import predict
from history import history
from plan import plan
from replay import replay, replay_difference


class EvaluationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        inputs = fixture(1731)
        cls.tables, cls.said, cls.items, cls.owned, cls.oracle, cls.labels = inputs
        with patch("evaluator.measure.fixture", return_value=inputs):
            cls.scores = measure(1731)

    def test_complete_replay_required(self):
        validate(self.scores, (1731,))
        plans = self.scores["plans"]
        variants = [
            ("plans", pd.concat([plans, plans.iloc[:1]])),
            ("plans", plans[plans.method != SAID]),
            ("plans", plans.assign(cost=np.nan)),
            ("accuracy", self.scores["accuracy"].iloc[1:]),
            ("windows", self.scores["windows"].query("window != 'after'")),
            ("effects", self.scores["effects"].iloc[:-1]),
            ("controls", self.scores["controls"].iloc[:-1]),
        ]
        for key, frame in variants:
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate(self.scores | {key: frame}, (1731,))

    def test_accelerated_comparison_matches_actual_replay(self):
        for name, facts in (
            ("Calendar", ()),
            ("Planner", self.owned),
            (SAID, self.said),
            (ORACLE, self.oracle),
        ):
            with self.subTest(method=name):
                weeks = replay(self.tables, facts)
                costs = {str(w.prediction.snapshot.days[-7]): w.score.cost for w in weeks}
                rows = self.scores["plans"].query("method == @name")
                self.assertEqual(list(costs), rows.date.tolist())
                np.testing.assert_allclose(list(costs.values()), rows.cost, rtol=0, atol=1e-8)

    def test_overlap_omissions_use_union_and_all_vintages(self):
        rows = self.scores["effects"]
        for group, key, options in [
            ("type", "temporary_drop", {"fact_type": "temporary_drop"}),
            (
                "event",
                "south",
                {"fact_id": next(f.id for f in self.oracle if self.labels[f.id] == "south")},
            ),
        ]:
            expected = replay_difference(self.tables, self.oracle, **options)
            cells = rows[(rows.group == group) & (rows.id == key) & (rows.method == ORACLE)]
            self.assertEqual(cells.date.tolist(), expected.date.tolist())
            np.testing.assert_allclose(cells.saved, expected.saved_cost, rtol=0, atol=1e-8)
        revision = next(f for f in self.said if f.revision_of and self.labels[f.id] == "south")
        first = replay_difference(
            self.tables, self.said, fact_id=revision.revision_of, end="2025-04-28"
        )
        later = replay_difference(self.tables, self.said, fact_id=revision.id, end="2025-04-28")
        pd.testing.assert_frame_equal(first, later)
        self.assertTrue((first.saved_cost.abs() > 0).any())

    def test_scoped_windows_ignore_belief_errors(self):
        windows = self.scores["windows"]
        by_week = windows.groupby(["date", "window"])
        self.assertEqual(by_week.cells.nunique().max(), 1)
        self.assertEqual(by_week.valid.nunique().max(), 1)
        # March 17 scores twelve customers even though only ten were reported.
        row = windows.query("date == '2025-03-17' and window == 'event' and method == @SAID")
        self.assertEqual(row.cells.item(), 12 * 6)
        self.assertEqual(row.valid.item(), 12 * 6)
        self.assertTrue((windows.query("date < '2025-02-24'").valid == 0).all())

    def test_controls_and_untrusted_claims_have_no_direct_effect(self):
        non_events = {row["id"] for row in self.items if row["kind"] != "event"}
        self.assertEqual(set(self.scores["controls"].id), non_events)
        for ledger in (self.owned, self.said, self.oracle):
            self.assertTrue(non_events.isdisjoint(self.labels[f.id] for f in ledger))
        wrong, rejected = probes(self.items)
        self.assertEqual(len(rejected), len(non_events))
        self.assertEqual(wrong.customers, ("S05",))
        self.assertEqual(set(wrong.products), set(self.tables["items"].sku))
        self.assertEqual(wrong.learned, "2025-11-10")
        rows = self.scores["plans"].query("method == 'Rejected'")
        self.assertTrue(rows[["admitted", "release_change", "forecast_change"]].eq(0).all().all())
        # A rejected false promotion can change neither a plan nor history.
        template = next(f for f in self.oracle if f.fact_type == "promotion")
        for day in ("2025-11-09", "2025-11-23"):
            h = history(self.tables, day)
            before = predict(h, self.said)
            for kind in ("inference", "hypothetical", "rejected"):
                wrong = replace(
                    template,
                    id="false_claim",
                    customers=("S05",),
                    depot="South",
                    kind=kind,
                    start="2025-11-10",
                    end="2025-11-16",
                    learned="2025-11-09",
                )
                after = predict(h, (*self.said, wrong))
                np.testing.assert_array_equal(before.stores, after.stores)
                pd.testing.assert_frame_equal(plan(before), plan(after))

    def test_worker_sees_no_incident_names_or_future_corrections(self):
        h = history(self.tables, "2025-03-16")
        from replay import _issue

        with patch("replay.predict", wraps=predict) as worker:
            _issue(h, self.said, np.zeros(2), {})
        visible = worker.call_args.args[1]
        self.assertEqual(len(visible), 2)
        for f in visible:
            self.assertIsNone(f.ended_on)
            self.assertEqual(f.status, "active")
            self.assertLessEqual(f.learned, h.cutoff)
            self.assertNotIn(self.labels[f.id], f.id)
        self.assertEqual(
            len(next(f for f in visible if f.fact_type == "borrowed_demand").customers), 10
        )

    def test_delay_moves_entire_vintage(self):
        closure, revision = [f for f in _delayed(self.said) if f.fact_type == "closure"]
        self.assertEqual(closure.ended_on, revision.learned)
        self.assertEqual(revision.learned, "2025-06-20")
        self.assertTrue(closure.usable("2025-06-15"))
        self.assertFalse(revision.usable("2025-06-15"))

    def test_lag_scale_has_no_target(self):
        training = np.column_stack([np.arange(60), np.ones(60)])
        self.assertTrue(np.isnan(scales(training[:59])).all())
        np.testing.assert_equal(scales(training), np.array([52.0, np.nan]))


if __name__ == "__main__":
    unittest.main()
