"""Simulated ownership is an offline treatment, never a routing feature."""

import json
import unittest
from unittest.mock import patch

from loop.ask import JOBS
from loop.types import Series, Source
from public.pwd3.directory import partition
from public.pwd3.people import Directory, features, prior

POOL = {
    "a": Source(
        "a", "Banking alert. Valley ATM 7 will shut on Monday, 2025-01-06 for 6 hours."
    ),
    "b": Source(
        "b", "Banking alert. Valley ATM 7 cash replenishment lifts withdrawals by 40%."
    ),
    "c": Source("c", "Banking alert. A review confirmed the fault at Valley ATM 7."),
    "d": Source("d", "Banking alert. Valley ATM 8 withdrawals will fall by 99%."),
    "e": Source("e", "Concert report for Poppy Hall."),
}
ROSTER = {
    "s": {"job": "banking", "keys": ["a", "b", "c"]},
    "t": {"job": "banking", "keys": ["d"]},
    "u": {"job": "events", "keys": ["e"]},
}
T = Series(
    "Valley ATM 7",
    "number of cash withdrawals",
    "Daily amounts",
    "1 day",
    ("2025-01-04", "2025-01-05"),
    (10.0, 15.0),
    ("2025-01-06",),
)


class PeopleTests(unittest.TestCase):
    def test_partition_is_pure_and_invariant_to_flag_reversal_and_input_order(self):
        flags = {k: k in ("a", "b", "c") for k in POOL}
        mapping, expected = partition(POOL.values(), flags)
        other, inverted = partition(
            reversed(list(POOL.values())), {k: not v for k, v in flags.items()}
        )
        self.assertEqual(mapping, other)
        self.assertEqual(expected, {p: not v for p, v in inverted.items()})
        self.assertCountEqual(
            [k for e in mapping.values() for k in e["keys"]], POOL.keys()
        )
        self.assertEqual(len(mapping), 3)
        for p, entry in mapping.items():
            self.assertEqual(set(entry), {"job", "keys"})
            self.assertEqual({flags[k] for k in entry["keys"]}, {expected[p]})
        d = Directory(mapping, POOL)
        self.assertEqual(d.roster, tuple((p, e["job"]) for p, e in mapping.items()))
        self.assertEqual([j for _, j in d.roster].count("banking"), 2)

    def test_no_shared_ownership_or_label_field(self):
        for extra in ({"keys": ["a"]}, {"flag": True}):
            with self.assertRaises(ValueError):
                Directory({**ROSTER, "u": {**ROSTER["u"], **extra}}, POOL)

    @patch("public.pwd3.people._draw", return_value=0.2)
    def test_missing_field_selects_one_original_document_and_prefers_fresh(self, _):
        for field, key in [("date", "a"), ("size", "b"), ("confirmation", "c")]:
            q = f"{field} Valley ATM 7"
            d = Directory(ROSTER, POOL)
            self.assertIs(d.answer("s", q, set()), POOL[key])
            self.assertIs(d.answer("t", q, {"d"}), POOL["d"])
            self.assertTrue(d.audit[-1]["repeat"])
            self.assertNotEqual(Directory(ROSTER, POOL).answer("s", q, {key}).id, key)
            json.dumps(d.audit, allow_nan=False)
        self.assertIs(Directory(ROSTER, POOL).answer("s", "size 7", set()), POOL["b"])
        self.assertIsNone(Directory(ROSTER, POOL).answer("s", "size 8", set()))

    @patch("public.pwd3.people._draw", return_value=0.12)
    def test_mistake_can_only_return_another_held_source(self, _):
        d = Directory(ROSTER, POOL)
        reply = d.answer("s", "size Valley ATM", set())
        self.assertIn(reply.id, ("a", "c"))
        self.assertIs(reply, POOL[reply.id])
        self.assertTrue(d.audit[0]["mistake"])
        self.assertIsNone(d.answer("t", "size Valley ATM", set()))
        self.assertEqual(d.audit[-1]["status"], "no_alternative")

    @patch("public.pwd3.people._draw", side_effect=[0.119, 0.9])
    def test_abstentions_spend_budget_and_no_double_tap(self, _):
        d = Directory(ROSTER, POOL)
        with self.assertRaises(ValueError):
            d.answer("s", "other question", set())
        with self.assertRaises(ValueError):
            d.answer("v", "date Valley", set())
        self.assertIsNone(d.answer("s", "date Valley", set()))
        with self.assertRaises(ValueError):
            d.answer("s", "size Valley", set())
        self.assertIsNone(d.answer("u", "size Valley", set()))
        with self.assertRaises(ValueError):
            d.answer("t", "date Valley", set())
        self.assertEqual([a["status"] for a in d.audit], ["uncertain", "no_match"])
        self.assertEqual(sum(a["cost_taps"] for a in d.audit), 2)

    def test_noise_and_audit_are_reproducible(self):
        def simulate():
            d = Directory(ROSTER, POOL)
            d.answer("s", "size Valley ATM", {"a"})
            d.answer("u", "confirmation Concert", set())
            return d.audit

        self.assertEqual(simulate(), simulate())

    def test_features_use_the_job_and_requested_field(self):
        for field in ("date", "size", "confirmation"):
            for job in JOBS:
                v = features(T, field, "cash", job)
                self.assertEqual(len(v), 20)
                self.assertTrue(all(isinstance(x, float) for x in v))
        self.assertGreater(
            prior(T, "size", "cash", "banking"), prior(T, "size", "cash", "maintenance")
        )
        self.assertGreater(
            prior(T, "date", "repairs", "maintenance"),
            prior(T, "date", "repairs", "banking"),
        )
