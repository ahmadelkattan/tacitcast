"""Audit agreement with an executable reference using only recorded responses."""

import json
import unittest
from dataclasses import asdict

from loop.extract import bind, fields
from loop.types import Series, Source
from public.pwd3.attempts import inspect_trace

T = Series(
    "Shop 901",
    "sales",
    "Daily purchases",
    "1 day",
    ("2025-01-01", "2025-01-02"),
    (12.0, 10.0),
    ("2025-01-03", "2025-01-04"),
)
POOL = {
    "size": "Shop 901 sales increase by 20%.",
    "date": "Beginning 2025-01-03 for 2 days.",
}
ROW = {
    "kind": "excursion",
    "unit": "percent",
    "direction": "up",
    "value": 20,
    "source": "A",
    "window": {"source": "B", "start": T.future[0], "duration": "2 days"},
}
BAD = {**ROW, "window": {**ROW["window"], "duration": "3 days"}}
E = bind(T, ROW, {"A": Source("size", POOL["size"]), "B": Source("date", POOL["date"])})
OP = {"status": "applied", "effect": asdict(E), "steps": [0, 1]}
GOLD = {"operations": [{**OP, "effect": {**asdict(E), "source": "other"}}]}
BALLOT = [{"source": "size", "fields": fields(T, E)}]


def turn(ballots, *, n_errors=0, apply=False):
    return {
        "checks": {"date": "selected", "size": "selected"},
        "edge": {"to": ["size", "date"]},
        "evidence": ["size", "date", "extra_drift_witness"],
        "extraction": {
            "ballots": ballots,
            "samples": len(ballots),
            "errors": ["1 Unsupported clock token", "0 Unsupported clock token"][
                :n_errors
            ],
        },
        "operations": [OP] if apply else [],
    }


def receipt(stage, key):
    rows = {"first": [ROW], "mixed": [ROW, BAD], "attempt": [BAD], "empty": []}
    return json.dumps({"effects": rows[key]})


def log(*pairs):
    calls, rounds = [], []
    for r, samples in pairs:
        rounds.append(r)
        calls.append(("search", "search", 0))
        calls.extend((stage, key, 0) for stage, key in samples)
    return {"rounds": rounds, "calls": calls}


class Pwd3AttemptTests(unittest.TestCase):
    def test_pre_repair_matches_and_failed_clocks_keep_both_pointers(self):
        trace = log(
            (turn([[]], n_errors=2), [("extract", "mixed"), ("repair", "attempt")])
        )
        detail = inspect_trace(T, trace, GOLD, receipt, POOL)
        self.assertEqual(detail["matched"], 1)
        self.assertEqual(detail["ballot_matches"], 0)
        self.assertEqual(detail["rejected"], 1)
        self.assertEqual(detail["attempts"], 3)
        self.assertEqual(detail["unsupported"], 2)
        self.assertEqual(detail["unique_clocks"], 1)
        for c in detail["clocks"]:
            self.assertEqual((c["source"], c["timing"]), ("size", "date"))
            self.assertEqual(c["pointers"], {"A": "size", "B": "date"})
            self.assertEqual(c["window"], BAD["window"])
            self.assertEqual(c["row"], BAD)

    def test_veto_and_later_loss_are_different(self):
        yes = (turn([BALLOT], apply=True), [("extract", "first")])
        no = (
            turn([BALLOT, [], []]),
            [("extract", "first"), ("extract", "empty"), ("extract", "empty")],
        )
        trace = json.loads(json.dumps(log(yes, no)))
        detail = inspect_trace(T, trace, GOLD, receipt, POOL)
        self.assertEqual(detail["matched"], 1)
        self.assertEqual(detail["applied"], 1)
        self.assertEqual(detail["lost"], 1)
        self.assertEqual(detail["final"], 0)
        self.assertEqual(detail["rounds"][1]["vote_matches"], 0)
        self.assertEqual(detail["rounds"][1]["rejected"], 1)
        restored = inspect_trace(T, log(yes, no, yes), GOLD, receipt, POOL)
        self.assertEqual(restored["lost"], 0)
        self.assertEqual(restored["final"], 1)
        self.assertEqual(restored["rejected"], 1)

    def test_missing_reference_unknown_and_tick_mismatch_is_not_agreement(self):
        trace = log((turn([BALLOT]), [("extract", "first")]))
        unknown = inspect_trace(T, trace, {"operations": []}, receipt, POOL)
        self.assertIsNone(unknown["matched"])
        self.assertIsNone(unknown["rounds"][0]["rejected"])
        other = {"operations": [{**OP, "steps": [0]}]}
        self.assertEqual(inspect_trace(T, trace, other, receipt, POOL)["matched"], 0)
        self.assertEqual(inspect_trace(T, log(), GOLD, receipt, POOL)["final"], 0)

    def test_replay_rejects_misaligned_calls_and_ballots(self):
        trace = log((turn([BALLOT]), [("extract", "empty")]))
        with self.assertRaisesRegex(ValueError, "ballots"):
            inspect_trace(T, trace, GOLD, receipt, POOL)
        trace["calls"].clear()
        with self.assertRaises(ValueError):
            inspect_trace(T, trace, GOLD, receipt, POOL)
