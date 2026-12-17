"""Invented cases for trust, time, event identity and history. No task fixtures."""

import unittest
from dataclasses import replace
from datetime import datetime, timedelta

import numpy as np

from loop.pwd5 import Ledger, form, when
from tests.test_ledger import WINDOW, feed, flat, forward, hourly, note, past, weekly


def window(a, b):
    return {"start_words": f"2024-03-18 {a:02d}:00:00", "end_words": f"2024-03-18 {b:02d}:00:00"}


def record(kind="stops", **kw):
    book = Ledger(hourly())
    feed(book, "ab", what=kind, **WINDOW, **kw)
    return book


def answer(book, **fields):
    (q,) = book.questions()
    return book.respond("person", form.Note(answers=q["id"], **fields))


class RecordTest(unittest.TestCase):
    def test_form_has_exits_and_keeps_scope(self):
        for kind in ("gradual", "unchanged", "other", "point"):
            with self.subTest(kind=kind):
                schema = form.tool()["input_schema"]["properties"]
                self.assertIn(kind, schema["what"]["enum"])
                self.assertIn("topic_words", schema)
                n = form.parse({"what": kind, "claim_words": "Direct statement", "status": "scheduled"})
                self.assertEqual(n.what, kind)

    def test_other_is_no_licence_to_infer_an_effect(self):
        for words in ("Nearby hall shuts", "A rival launches", "Pump replaced"):
            with self.subTest(words=words):
                b = record("other", claim_words=words)
                self.assertTrue((b.forecast(flat) == 10).all())
                self.assertTrue(b.questions() or b.aside)

    def test_explicit_unchanged_contests_effect(self):
        for words in ("No impact on this unit", "No change", "This depot is unaffected"):
            with self.subTest(words=words):
                b = record()
                feed(b, "c", what="unchanged", claim_words=words, **WINDOW)
                self.assertTrue((b.forecast(flat) == 10).all())
                self.assertTrue(b.questions())

    def test_one_point_cannot_expand(self):
        for i in (0, 7, 23):
            with self.subTest(i=i):
                b = Ledger(hourly())
                for origin in "ab":
                    b.add(
                        note(
                            b,
                            origin,
                            what="level",
                            size_words="19",
                            size_means="level",
                            claim_words=f"19 at {i:02}:00",
                            start_words=window(i, 1)["start_words"],
                        ),
                        source=origin,
                    )
                (e,) = forward(b)
                self.assertEqual(set(e.weights), {i})
                self.assertFalse(any(q["missing"] == "end" for q in b.questions()))
                self.assertEqual(np.count_nonzero(b.forecast(flat).mean(0) != 10), 1)

    def test_one_voice_is_one_vote(self):
        for who in ("Lee", "Wire", "Ops"):
            with self.subTest(who=who):
                b = Ledger(hourly())
                for i in range(4):
                    b.add(note(b, str(i), what="stops", claim_words=f"closed, update {i}", **WINDOW), source=who)
                self.assertEqual(forward(b)[0].support, 1)
                self.assertTrue((b.forecast(flat) == 10).all())
                b.add(note(b, "c", what="stops", **WINDOW), source="independent")
                self.assertEqual(forward(b)[0].support, 2)

    def test_verbatim_forwards_without_metadata(self):
        for words in ("No visitors allowed", "Counter shuts at nine", "All service stops"):
            with self.subTest(words=words):
                b = record(claim_words=words)
                self.assertEqual(forward(b)[0].support, 1)

    def test_untrusted_call_cannot_appoint_itself_as_person(self):
        for sender in ("person", "assistant", "someone_else"):
            with self.subTest(sender=sender):
                b = Ledger(hourly())
                feed(b, "a", what="stops", **WINDOW)
                key = b.questions()[0]["id"]
                b.add(form.Note(origin=sender, answers=key, reply="yes"))
                b.respond("other", form.Note(answers=key, reply="yes"))
                self.assertEqual(forward(b)[0].status, "unconfirmed")
                b.respond("person", form.Note(answers=key, reply="yes"))
                self.assertEqual(forward(b)[0].status, "applied")
                self.assertIsNotNone(b.respond("person", form.Note(answers=key, reply="no")))

    def test_conflict_reopens_and_trust_is_personal(self):
        for who in ("ara", "ben", "kim"):
            with self.subTest(who=who):
                b = Ledger(hourly(), person=who)
                feed(b, "abcd", what="stops", **WINDOW)
                (q,) = b.questions()
                b.respond(who, form.Note(answers=q["id"], reply="no"))
                self.assertTrue(b.questions())
                for _ in range(4):
                    b.feedback(who, False)
                self.assertLess(b.reliability(who), b.reliability("unseen"))
                self.assertEqual(forward(b)[0].status, "applied")

    def test_confirmed_is_still_uncertain(self):
        for n in (2, 4, 12):
            with self.subTest(n=n):
                b = Ledger(hourly())
                feed(b, map(str, range(n)), what="stops", **WINDOW)
                x = b.forecast(lambda h, k: np.full((100, k), 10.0))
                self.assertEqual(set(x[:, 9]), {0.0, 10.0})
                self.assertTrue((x[:, 9] == x[:, 11]).all())
                self.assertTrue((x[:, 12] == 10).all())
                self.assertAlmostEqual(forward(b)[0].belief, (x[:, 9] == 0).mean(), delta=0.01)

    def test_equivalent_restatements(self):
        for words in ("twice as many", "200 percent of usual", "100% more"):
            with self.subTest(words=words):
                b = record("higher", size_words="2 times", size_means="times_usual")
                answer(b, reply="partly", what="level", size_words=words, size_means="times_usual", **WINDOW)
                (e,) = forward(b)
                self.assertEqual((e.status, e.factor), ("applied", 2))

    def test_hour_corrections(self):
        for a, end in ((10, 11), (9, 10), (11, 12)):
            with self.subTest(a=a):
                b = record()
                answer(b, reply="partly", what="stops", **window(a, end))
                self.assertEqual(set(forward(b)[0].weights), set(range(a, end)))

    def test_true_long_fault_does_not_flatten_cycles(self):
        for length in (48, 60, 72):
            with self.subTest(length=length):
                h = [12 + i % 24 for i in range(168)]
                broken = h.copy()
                broken[48 : 48 + length] = [300.0] * length
                b = Ledger(hourly(broken))
                feed(
                    b, "ab", what="readings_wrong", start_words=b.series.past[48], end_words=b.series.past[48 + length]
                )
                self.assertEqual(past(b)[0].status, "applied")
                np.testing.assert_allclose(b.mend(b.events()), h)

    def test_false_drift_does_not_edit_history(self):
        for rate in ("1 per hour", "2 per hour", "0.5 per hour"):
            with self.subTest(rate=rate):
                b = Ledger(hourly())
                feed(
                    b,
                    "ab",
                    what="readings_drift_up",
                    size_words=rate,
                    start_words=b.series.past[24],
                    end_words=b.series.past[32],
                )
                self.assertTrue((b.mend(b.events()) == 10).all())

    def test_week_end_clocks_are_explicit(self):
        for delta in (0, 1, 4):
            with self.subTest(delta=delta):
                s = weekly()

                def move(dates, delta=delta):
                    return tuple(str(datetime.fromisoformat(x) + timedelta(days=delta)) for x in dates)

                b = Ledger(replace(s, past=move(s.past), future=move(s.future)), week_end=True)
                self.assertEqual(b.cut, datetime(2024, 3, 12) + timedelta(days=delta))

    def test_date_words_and_day_boundary(self):
        for raw, expected in (
            ("2024-04-30 24:00", "2024-05-01"),
            ("may 7, 2025", "2025-05-07"),
            ("Boxing Day 2025", "2025-12-26"),
            ("2024-12-31 24:00", "2025-01-01"),
            ("2024-02-29 24:00", "2024-03-01"),
            ("july 9, 2027", "2027-07-09"),
        ):
            with self.subTest(raw=raw):
                self.assertEqual(when.bounds(when.read(raw)[0])[0], datetime.fromisoformat(expected))

    def test_zone_not_dropped(self):
        for zone in (" UTC", " GMT", "+02:00"):
            with self.subTest(zone=zone):
                b = Ledger(hourly())
                feed(b, "ab", what="stops", start_words=WINDOW["start_words"] + zone, end_words=WINDOW["end_words"])
                self.assertTrue((b.forecast(flat) == 10).all())
