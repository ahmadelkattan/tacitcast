"""Synthetic probes from and after the independent break tests."""

import unittest
from dataclasses import replace

import numpy as np

from loop.pwd5 import Ledger, form, when
from loop.pwd5.needs import Gap, Memory, review
from tests.test_ledger import WINDOW, feed, flat, hourly, note
from tests.test_pwd5_record import window


class Audit(unittest.TestCase):
    def test_denial_is_not_a_vote(self):
        for fields in ({"what": "stops"}, {"start_words": window(10, 12)["start_words"]}, {"claim_words": "No"}):
            with self.subTest(fields=fields):
                b = Ledger(hourly())
                feed(b, "a", what="stops", **WINDOW)
                b.respond("person", form.Note(answers=b.questions()[0]["id"], reply="no", **fields))
                self.assertFalse(b.events()[0].weights)
                self.assertTrue(b.questions())

    def test_no_double_count(self):
        b = Ledger(hourly())
        for line in ("new statement", "the same report, updated"):
            feed(b, "a", what="stops", claim_words=line, **WINDOW)
        self.assertEqual(b.events()[0].support, 1)
        b = Ledger(hourly())
        b.add(note(b, "a", what="stops", **WINDOW), source="person")
        b.respond("person", form.Note(answers=b.questions()[0]["id"], reply="yes"))
        self.assertFalse(b.events()[0].weights)

    def test_different_topics(self):
        b = Ledger(hourly())
        for source in ("north", "west", "south"):
            feed(b, [source], what="stops", topic_words=source + " side", **WINDOW)
        self.assertFalse(b.events()[0].weights)

    def test_explicit_scope_and_retraction(self):
        for other in ("unchanged", "higher", "lower"):
            with self.subTest(other=other):
                b = Ledger(hourly())
                feed(b, "ab", what="stops", **WINDOW)
                q = b.questions()[0]
                feed(b, "c", what=other, **window(10, 11))
                self.assertIsNotNone(b.respond("person", form.Note(answers=q["id"], reply="yes")))
                self.assertTrue((b.forecast(flat) == 10).all())

    def test_ramp_and_point_words(self):
        b = Ledger(hourly())
        for s in "ab":
            b.add(
                note(
                    b,
                    s,
                    what="gradual",
                    claim_words="Gradually falls to 0.5 times",
                    size_words="0.5 times",
                    size_means="times_usual",
                    **WINDOW,
                ),
                source=s,
            )
        self.assertEqual(b.events()[0].factor, 0.5)
        for word in ("9 am", "9:00", "09:00"):
            b = Ledger(hourly())
            for s in "ab":
                b.add(
                    note(
                        b,
                        s,
                        what="level",
                        claim_words=f"One reading at {word}",
                        size_words="8 units",
                        size_means="level",
                        start_words=WINDOW["start_words"],
                    ),
                    source=s,
                )
            self.assertEqual(list(b.events()[0].weights), [9])

    def test_unclear_time(self):
        for tail in (" JST", " IST", " Asia/Tokyo", " or 10:00"):
            with self.subTest(tail=tail):
                b = Ledger(hourly())
                feed(b, "ab", what="stops", start_words=WINDOW["start_words"] + tail, end_words=WINDOW["end_words"])
                self.assertFalse(b.events())
        self.assertEqual(when.periods("2024 Q2 2025"), [])

    def test_history_challenges_partial_and_ended_changes(self):
        b = Ledger(hourly([10.0] * 162 + [20.0] * 4 + [10.0] * 2))
        feed(b, "ab", what="higher", size_words="2 times", start_words=b.series.past[-6], end_words=b.series.future[6])
        self.assertFalse(b.events()[0].weights)
        h = [10.0] * 168
        h[1] = 80.0
        b = Ledger(hourly(h))
        feed(b, "ab", what="readings_wrong", start_words=b.series.past[1], end_words="2024-03-11 01:01:00")
        self.assertFalse(b.events()[0].weights)

    def test_memory_boundaries(self):
        gap = Gap("staffing", ("Jan", "Mar"), "depot 6", "repairs", "generator down")
        memory = Memory()
        memory.remember(gap, False)
        self.assertFalse(memory.retry(gap))
        for change in ({"window": ("Apr", "Jul")}, {"scope": "depot 3"}, {"cause": "fire"}):
            self.assertTrue(memory.retry(replace(gap, **change)))
        memory.remember(gap, True)
        self.assertTrue(memory.retry(gap))

    def test_reviewer_does_not_apply_set_aside_material(self):
        b = Ledger(hourly())
        filings = [note(b, s, what="stops", topic_words="repair", **WINDOW) for s in "ab"]
        memory = Memory()
        feed(b, "ab", what="stops", topic_words="repair", **WINDOW)
        c = b.pieces[0]
        memory.remember(Gap(b.series.variable, (c.start, c.end), b.series.entity, c.topic, ""), False)
        new, log = review(b.series, filings, {"name": b.series.entity}, memory)
        self.assertEqual([x["decision"] for x in log], ["aside", "aside"])
        np.testing.assert_array_equal(new.forecast(flat), flat(None, 24))


class Integration(unittest.TestCase):
    def test_topic_word_order_and_punctuation_are_not_evidence_of_disagreement(self):
        for first, second in (
            ("The West-Dock repair", "repair of west dock"),
            ("Elevator B, inspection", "Inspection of Elevator B"),
            ("Depot fire", "fire at the depot"),
        ):
            with self.subTest(topic=first):
                b = Ledger(hourly())
                for source, topic in zip("ab", (first, second)):
                    feed(b, source, what="stops", topic_words=topic, **WINDOW)
                self.assertEqual(b.events()[0].support, 2)

    def test_month_boundary(self):
        for m, last in ((2, 28), (3, 31), (4, 30)):
            for day in (1, last):
                with self.subTest(m=m, stamp=day):
                    import calendar

                    def stamp(y, k, end=day > 1):
                        return f"{y}-{k:02d}-{calendar.monthrange(y, k)[1] if end else 1:02d}"

                    b = Ledger(
                        replace(
                            hourly(),
                            past=tuple(stamp(2025, i) for i in range(1, 13)),
                            future=tuple(stamp(2026, i) for i in range(1, m + 1)),
                            history=(10.0,) * 12,
                            frequency="1 month",
                        )
                    )
                    feed(b, "ab", what="stops", start_words=f"{calendar.month_name[m]} 2026")
                    self.assertEqual(b.events()[0].weights, {m - 1: 1.0})

    def test_do_not_compound_disjoint_fractions(self):
        b = Ledger(hourly())
        feed(b, "ab", what="stops", start_words=WINDOW["start_words"], end_words="2024-03-18 09:30:00")
        feed(b, "cd", what="stops", start_words="2024-03-18 09:30:00", end_words="2024-03-18 10:00:00")
        self.assertIn(0, b.forecast(flat)[:, 9])

    def test_disputed_rate_and_end(self):
        b = Ledger(hourly())
        for s, rate in zip("ab", (1, 2)):
            feed(
                b,
                s,
                what="readings_drift_up",
                size_words=f"{rate} per hour",
                start_words=b.series.past[0],
                end_words=b.series.past[4],
            )
        q = b.questions()[0]["question"]
        for rate in (1, 2):
            self.assertIn(f"{rate} per reading", q)

    def test_firsthand_scope(self):
        for who in ("", "intruder", "person"):
            b = Ledger(hourly())
            b.supply(who, note(b, "reply", what="stops", **WINDOW))
            self.assertEqual(bool(b.events()), who == "person")
            if who == "person":
                (e,) = b.events()
                self.assertEqual((e.support, e.belief), (1, 2 / 3))
                b.feedback(who, False)
                self.assertFalse(b.events()[0].weights)

    def test_firsthand_does_not_authorize_fault_or_hedge(self):
        b = Ledger(hourly())
        b.supply(
            "person", note(b, "reply", what="readings_wrong", start_words=b.series.past[1], end_words=b.series.past[3])
        )
        b.supply("person", note(b, "reply", what="stops", status="possible", **WINDOW))
        self.assertFalse(any(e.weights for e in b.events()))
