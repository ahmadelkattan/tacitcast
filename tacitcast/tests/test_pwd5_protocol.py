"""Role separation, identical answer handling, scoring arithmetic and a local-only draft."""

import json
import subprocess
import sys
import unittest
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from loop.pwd5 import Ledger, form
from loop.pwd5.needs import better, review
from public.pwd5 import evaluate, oracle
from public.pwd5.forecast import general
from public.pwd5.review import intake
from tests.test_ledger import WINDOW, feed, flat, hourly, note


class ProtocolTest(unittest.TestCase):
    def test_prediction_boundary(self):
        subprocess.run(
            [
                sys.executable,
                "-c",
                """
from public.pwd5.guard import guard
guard("pwd5/inputs/tasks.json",desks=True)
for path in ("build/Dr-CiK_public.tar.gz","build/pwd5/full/inputs/known.json","build/pwd5/slice/inputs/known.json",
             "build/pwd4/inputs/known.json","build/pwd3/history.json","public/pwd5/results/tasks.json",
             "build/pwd5/inputs/cards.json","build/pwd4/inputs/true.json"):
    try:
        open(path).close()
    except PermissionError:
        continue
    raise AssertionError(path)
for name in ("public.pwd5.evaluate","public.pwd5.prepare","public.data","public.metrics"):
    try:
        __import__(name)
    except PermissionError:
        continue
    raise AssertionError(name)
""",
            ],
            check=True,
        )

    def test_identical_firsthand_accounts(self):
        for kind, size, treatment in (
            ("stops", "", ""),
            ("higher", "x2", "times_usual"),
            ("level", "15 units", "level"),
        ):
            with self.subTest(kind=kind):
                one = Ledger(hourly())
                two = Ledger(hourly())
                feed(two, "a", what="event", **WINDOW)
                detail = asdict(note(one, "news", what=kind, size_words=size, size_means=treatment, **WINDOW))
                chat = {"relay": {"reply": "partly", "notes": [detail]}}
                for book, q in ((one, general(one.series)), (two, two.questions()[0])):
                    oracle.accept(book, q, chat)
                    self.assertEqual(book.events()[0].support, 1)
                np.testing.assert_array_equal(one.forecast(flat), two.forecast(flat))

    def test_answer_without_record_is_not_a_free_confirmation(self):
        b = Ledger(hourly())
        for reply in ("yes", "partly", None, ["yes"]):
            oracle.accept(b, general(b.series), {"relay": {"reply": reply}})
            self.assertFalse(b.events())

    def test_empty_status_and_document_answer(self):
        b = Ledger(hourly())
        n = note(b, "x", what="stops", **WINDOW)
        calls = [asdict(replace(n, status="")), asdict(replace(n, answers="spoof", reply="yes")), {"x": False}]
        notes, unread = intake({"notes": calls}, "doc")
        self.assertEqual((len(notes), unread), (1, 2))
        self.assertEqual((notes[0].status, notes[0].origin), ("possible", "doc"))

    def test_reviewer_is_accountable_for_every_filing(self):
        b = Ledger(hourly())
        filings = [note(b, s, what="stops", **WINDOW) for s in "abc"]
        filings.extend(
            [
                replace(filings[0], origin="d", subject_words="alien"),
                note(b, "e", what="higher", start_words=b.series.future[14], end_words=b.series.future[16]),
            ]
        )
        new, log = review(b.series, filings, better(b.series, {}))
        self.assertEqual([x["decision"] for x in log], ["keep"] * 3 + ["aside", "ask"])
        self.assertTrue(all(x["reason"] for x in log))
        self.assertEqual(len(new.events()), 2)

    def test_reference_denominator(self):
        rows = [
            (None, None, {"block": [i], "scores": {"timesfm": 1.0, "stack": v}}) for i, v in enumerate((0.0, 2.0, 0.5))
        ]
        table = evaluate.summarize(rows, [0, 1, 2], {"arm": [0.75, 1, 1]})
        self.assertAlmostEqual(table["arms"]["arm"]["share"], 50)
        self.assertEqual(table["arms"]["arm"]["omissions_without_positive_gain"], 2)
        self.assertIsNone(evaluate.summarize(rows, [0, 1], {"arm": [1.0, 1.0]})["arms"]["arm"]["share"])

    def test_rotation_when_prepared(self):
        path = Path("build/pwd5/inputs/cards.json")
        if not path.exists():
            self.skipTest("Prepare the development rotation first")
        schedule = json.loads(path.read_bytes())
        self.assertEqual(len({r["i"] for r in schedule}), 20)
        for k in range(1, 5):
            self.assertEqual(sorted(r["fold"] for r in schedule if r["round"] == k), list(range(5)))
        for r in schedule:
            self.assertNotIn("priority_change", r["cards"]["better"])
            self.assertIn("priority_change", r["cards"]["diagnostic"])

    def test_one_relay_cannot_create_a_second_conflicting_copy_of_its_correction(self):
        for start, end in ((10, 11), (9, 11), (10, 12)):
            with self.subTest(start=start, end=end):
                b = Ledger(hourly())
                feed(b, "ab", what="stops", **WINDOW)
                q = b.questions()[0]
                n = note(b, "reply", what="stops", start_words=b.series.future[start], end_words=b.series.future[end])
                oracle.accept(b, q, {"relay": {"reply": "partly", "notes": [asdict(n)]}})
                (e,) = b.events()
                self.assertEqual(list(e.weights), list(range(start, end)))

    def test_missing_status_is_not_a_witness(self):
        for status in ("", "perhaps", "unverified"):
            with self.subTest(status=status):
                b = Ledger(hourly())
                for origin in "ab":
                    n = form.parse(asdict(note(b, origin, what="stops", status=status, **WINDOW)), origin)
                    b.add(n)
                self.assertEqual(b.events()[0].support, 0)
                self.assertTrue(b.questions())

    def test_statement_of_magnitude_alone_is_no_corroboration(self):
        for size in ("double", "2 times", "200 percent of usual"):
            with self.subTest(size=size):
                b = Ledger(hourly())
                feed(b, "a", what="higher", **WINDOW)
                b.respond(
                    "person",
                    form.Note(
                        answers=b.questions()[0]["id"],
                        reply="yes",
                        what="higher",
                        size_words=size,
                        size_means="times_usual",
                    ),
                )
                self.assertFalse(b.events()[0].weights)

    def test_fragment_does_not_inherit_decision_from_neighbor_in_one_filing(self):
        for kind in ("event", "other", "limit"):
            b = Ledger(hourly())
            claims = [note(b, s, what="stops", **WINDOW) for s in "ab"]
            claims.append(note(b, "a", what=kind, **WINDOW))
            _, log = review(b.series, claims, better(b.series, {}))
            self.assertEqual([x["decision"] for x in log], ["keep", "keep", "aside"])

    def test_review_compares_wall_times_in_one_offset(self):
        s = hourly()
        for suffix in ("+01:00", "-04:00", "Z"):
            t = replace(s, past=tuple(x + suffix for x in s.past), future=tuple(x + suffix for x in s.future))
            b = Ledger(t)
            _, log = review(t, [note(b, "a", what="stops", **WINDOW)], better(t, {}))
            self.assertEqual(log[0]["decision"], "ask")
