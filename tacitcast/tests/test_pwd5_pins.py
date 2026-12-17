"""The 16 PWD4 wanted behaviours, on the same fixtures, now required of PWD5."""

import unittest

import numpy as np

from loop.pwd5 import Ledger, form, named, when
from tests.test_ledger import WINDOW, forward, hourly, note, past

START = "2024-03-18 00:00:00"
EVENING = {"start_words": "2024-03-18 18:00:00", "end_words": "2024-03-18 21:00:00"}
MORNING = {"start_words": "2024-03-18 06:00:00", "end_words": "2024-03-18 12:00:00"}
LATER_END = {"start_words": "2024-03-18 09:00:00", "end_words": "2024-03-18 18:00:00"}


def tens(history, n):
    return np.full((5, n), 10.0)


def fifties(history, n):
    return np.full((5, n), 50.0)


def feed(ledger, origins, **fields):
    for origin in origins:
        ledger.add(note(ledger, origin, **fields), source=origin)


class LockedSet(unittest.TestCase):
    """The causes of the locked tasks that lost a point or more."""

    # 1. A gradual change has no place on the form.

    def slowing(self):
        ledger = Ledger(hourly())
        feed(
            ledger,
            "ab",
            what="stops",
            claim_words="slows steadily to rest over six hours",
            start_words=START,
            end_words="2024-03-18 06:00:00",
        )
        return ledger

    def test_wanted_a_change_described_as_gradual_reaches_its_level_gradually(self):
        paths = self.slowing().forecast(tens)
        self.assertGreater(paths[:, 0].mean(), 5.0)  # the first reading is nearer the usual level than zero
        self.assertLess(paths[:, 5].mean(), paths[:, 0].mean())

    # 2. A missing field is borrowed from a text that never made the claim.

    def stop_with_no_end(self):
        """Two texts say the series stops from a moment and give no end. A third names no kind and no start, only
        "the upcoming 6-hour window". On the locked set such a text said the series would stay well above zero."""
        ledger = Ledger(hourly())
        feed(ledger, "ab", what="stops", start_words=START)
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.missing), ("open", ("end",)))
        ledger.add(note(ledger, "c", what="event", status="scheduled", length_words="the upcoming 6-hour window"))
        return ledger

    def test_wanted_a_length_from_a_text_that_makes_no_claim_does_not_complete_another_texts_claim(self):
        ledger = self.stop_with_no_end()
        (event,) = forward(ledger)
        self.assertEqual(event.status, "open")
        self.assertIn("end", event.missing)
        self.assertTrue(np.all(ledger.forecast(tens) == 10.0))

    # 3. An answer that is neither a plain yes nor a plain no is misread.

    def restated(self):
        """Four texts agree on five times the usual level for three hours, and the record applies it. Asked to
        check, the person says "No. It was exactly 5 times the normally recorded amount, not higher than that."
        The assistant relays that as a stated level of five times usual."""
        ledger = Ledger(hourly())
        feed(ledger, "abcd", what="higher", size_words="5 times the usual level", size_means="times_usual", **EVENING)
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.factor), ("applied", 5.0))
        (question,) = ledger.questions()
        self.assertEqual(question["missing"], "check")
        answer = {"what": "level", "size_words": "5 times the normally recorded amount", "size_means": "times_usual"}
        ledger.respond("person", form.Note(answers=event.key, reply="partly", origin="person", **answer, **EVENING))
        return ledger

    def test_wanted_an_answer_that_restates_the_claim_in_other_words_does_not_withdraw_it(self):
        (event,) = forward(self.restated())
        self.assertEqual((event.status, event.factor), ("applied", 5.0))
        self.assertEqual(sorted(event.weights), [18, 19, 20])

    def other_hours(self):
        """Two texts say the series stops from 09:00 to 12:00. The person answers: partly, it stops from 10:00."""
        ledger = Ledger(hourly())
        feed(ledger, "ab", what="stops", **WINDOW)
        (event,) = forward(ledger)
        ledger.questions()
        ledger.respond(
            "person",
            form.Note(
                what="stops",
                start_words="2024-03-18 10:00:00",
                end_words="2024-03-18 12:00:00",
                answers=event.key,
                reply="partly",
                origin="person",
            ),
        )
        return ledger

    def test_wanted_an_answer_that_corrects_the_hours_moves_the_claim(self):
        applied = [sorted(e.weights) for e in forward(self.other_hours()) if e.status == "applied"]
        self.assertEqual(applied, [[10, 11]])

    # 4. Mending a long stretch of stated bad readings can hurt.

    # 5. One text is enough to call past readings faulty.

    def one_text_fault(self):
        ledger = Ledger(hourly())
        ledger.add(
            note(ledger, "a", what="readings_wrong", start_words="2024-03-13 00:00:00", end_words="2024-03-16 00:00:00")
        )
        return ledger

    def test_wanted_one_text_is_not_enough_to_call_past_readings_faulty(self):
        """`Rules(past_alone=False)` is the switch. It was two points better on both sets and is not the default."""
        (event,) = past(self.one_text_fault())
        self.assertEqual(event.status, "unconfirmed")
        self.assertEqual(event.weights, {})

    # 6. "Back to normal" is treated as an event.

    def back_to_normal(self):
        """Two texts say the series is lower for six hours and give no size. The record asks how much. The
        person answers that it is back at its normal 45 to 55 units, which says that nothing changes."""
        ledger = Ledger(hourly([50.0 + i % 24 for i in range(168)]))
        feed(ledger, "ab", what="lower", **MORNING)
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.missing), ("open", ("size",)))
        ledger.questions()
        answer = {
            "what": "level",
            "size_words": "45 to 55 units",
            "size_means": "level",
            "claim_words": "Sales return to the normal 45 to 55 units.",
        }
        ledger.respond("person", form.Note(answers=event.key, reply="no", origin="person", **answer, **MORNING))
        return ledger

    def test_wanted_back_to_normal_changes_nothing(self):
        self.assertTrue(np.all(self.back_to_normal().forecast(fifties) == 50.0))

    # 7. Texts that disagree about the kind are settled by a count, and every one of them counts as support.

    def closure_or_share(self):
        """Three texts say the series stops. Two say it falls to 40 percent of usual, in the same hours. On the
        locked set the count went to the stop, and the stated share was the reference change."""
        ledger = Ledger(hourly())
        feed(ledger, "abc", what="stops", **WINDOW)
        feed(ledger, "de", what="lower", size_words="40 percent of usual", size_means="percent_of_usual", **WINDOW)
        return ledger

    def test_wanted_only_texts_that_state_the_winning_kind_count_as_its_support(self):
        (event,) = forward(self.closure_or_share())
        self.assertEqual(event.support, 3.0)


class Draft(unittest.TestCase):
    """Found on the 80 tasks with no public outcome, which tick weekly, monthly and yearly."""

    def test_wanted_a_period_named_the_way_slow_series_name_them_is_read_when_it_stands_in_a_time_field(self):
        """47 of the 64 notes set aside for their time on those tasks gave it in words like these."""
        for words in (
            "February",
            "August, October, and November",
            "second and third weeks of April",
            "Q3",
            "this winter",
        ):
            with self.subTest(words=words):
                self.assertTrue(when.read(words), words)


class ColdReview(unittest.TestCase):
    """Found by outside readers of the code after the locked scoring. None was seen on a task."""

    # A text that names only the day adds half a vote, whatever it says happens.

    def day_only(self):
        ledger = Ledger(hourly())
        ledger.add(note(ledger, "a", what="stops", **WINDOW))
        (event,) = forward(ledger)
        self.assertEqual(event.status, "unconfirmed")  # one text is not enough
        ledger.add(note(ledger, "b", what="higher", start_words="18 March 2024"))
        ledger.add(note(ledger, "c", what="lower", start_words="18 March 2024"))
        return ledger

    def test_wanted_a_text_that_states_another_kind_does_not_confirm_a_claim(self):
        (event,) = forward(self.day_only())
        self.assertEqual(event.status, "unconfirmed")

    # An answer is bound to its question by the id alone.

    def answer_from_a_text(self):
        ledger = Ledger(hourly())
        ledger.add(note(ledger, "a", what="stops", **WINDOW))
        (question,) = ledger.questions()
        ledger.add(
            form.Note(subject_words="Sentinel-P12", origin="news-article-7", answers=question["id"], reply="yes")
        )
        return ledger

    def test_wanted_only_the_person_can_answer_a_question(self):
        (event,) = forward(self.answer_from_a_text())
        self.assertEqual(event.status, "unconfirmed")

    # Ends that disagree.

    def two_ends(self):
        ledger = Ledger(hourly())
        ledger.add(note(ledger, "a", what="stops", **WINDOW))
        ledger.add(note(ledger, "b", what="stops", **LATER_END))
        return ledger

    def test_wanted_two_ends_that_tie_are_put_to_the_person(self):
        self.assertTrue(any("18:00" in q["question"] for q in self.two_ends().questions()))

    # The subject check compares the first tokens of two names.

    def test_wanted_another_unit_with_a_longer_name_is_another_subject(self):
        self.assertFalse(named("Sentinel-P12", "Sentinel-P12B"))

    def test_wanted_a_number_written_without_its_leading_zero_is_the_same_subject(self):
        self.assertTrue(named("Point-Omega-01", "Point Omega 1"))

    # Sizes and times that the readers do not take as written.

    def sized(self, kind, words, means):
        ledger = Ledger(hourly())
        feed(ledger, "ab", what=kind, size_words=words, size_means=means, **WINDOW)
        (event,) = forward(ledger)
        return event

    def test_wanted_a_size_given_as_a_range_is_read_as_its_middle(self):
        self.assertEqual(self.sized("lower", "between 40 and 60 percent", "percent_of_usual").factor, 0.5)
        self.assertEqual(self.sized("lower", "30-50% lower", "percent_less").factor, 0.6)

    def test_wanted_common_ways_to_write_a_time_are_read(self):
        for words in ("24:00", "may 3, 2024", "the first week of April", "Labour Day 2024", "Boxing Day 2024"):
            with self.subTest(words=words):
                self.assertTrue(when.read(words), words)

    # A change said to have begun before the forecast is tested against the latest readings only when it is a stop.

    def ongoing_rise(self):
        ledger = Ledger(hourly())  # a flat history: the last day shows the usual level
        feed(
            ledger,
            ("a", "b"),
            what="higher",
            size_words="twice the usual level",
            size_means="times_usual",
            start_words="2024-03-17 00:00:00",
            end_words="2024-03-18 12:00:00",
        )
        (event,) = forward(ledger)
        return event

    def test_wanted_a_rise_the_latest_readings_do_not_show_is_not_applied(self):
        self.assertNotEqual(self.ongoing_rise().status, "applied")


if __name__ == "__main__":
    unittest.main()
