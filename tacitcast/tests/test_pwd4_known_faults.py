"""Open faults in the frozen loop, each reproduced on a made-up series. Nothing here uses a benchmark task.

Three groups:

* `LockedSet`: the causes of every loss of a point or more on the locked check set, found after its one scoring;
* `Draft`: one fault found on the 80 tasks with no public outcome;
* `ColdReview`: faults that four outside readers found by reading the code after the scoring. None of these
  was seen on a task.

Today's behaviour stays pinned against PWD4. The original wanted tests now run
against the successor in test_pwd5_pins.py.

`docs/loop-core.md` ("The largest single-task losses" and "PWD4. What is still weak") says where each one
showed and what it cost.
"""

import math
import unittest

import numpy as np

from loop import amount, form, when
from loop.ledger import Ledger, named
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
        ledger.add(note(ledger, origin, **fields))


class LockedSet(unittest.TestCase):
    """The causes of the locked tasks that lost a point or more."""

    # 1. A gradual change has no place on the form.

    def slowing(self):
        ledger = Ledger(hourly())
        feed(ledger, "ab", what="stops", claim_words="slows steadily to rest over six hours", start_words=START, end_words="2024-03-18 06:00:00")
        return ledger

    def test_today_a_change_described_as_gradual_is_applied_as_a_step(self):
        """Every kind on the form is a step. Two texts say the series slows steadily to rest. The nearest kind is
        "stops", and code applies a stop from the first reading."""
        words = " ".join(form.WHAT.values()).lower()
        self.assertFalse(any(word in words for word in ("gradual", "ramp", "taper", "eases", "slows")))
        paths = self.slowing().forecast(tens)
        self.assertTrue(np.all(paths[:, :6] == 0.0))
        self.assertTrue(np.all(paths[:, 6:] == 10.0))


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

    def test_today_a_length_from_a_text_that_makes_no_claim_completes_another_texts_claim(self):
        ledger = self.stop_with_no_end()
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.support, event.missing), ("applied", 2.0, ()))
        self.assertTrue(np.all(ledger.forecast(tens)[:, :6] == 0.0))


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
        ledger.add(form.Note(answers=event.key, reply="partly", origin="person", **answer, **EVENING))
        return ledger

    def test_today_an_answer_that_restates_the_claim_in_other_words_withdraws_it(self):
        ledger = self.restated()
        (event,) = forward(ledger)
        self.assertEqual((event.what, event.status, event.missing, event.said), ("level", "open", ("size",), "corrected"))
        self.assertTrue(np.all(ledger.forecast(tens) == 10.0))


    def other_hours(self):
        """Two texts say the series stops from 09:00 to 12:00. The person answers: partly, it stops from 10:00."""
        ledger = Ledger(hourly())
        feed(ledger, "ab", what="stops", **WINDOW)
        (event,) = forward(ledger)
        ledger.questions()
        ledger.add(form.Note(what="stops", start_words="2024-03-18 10:00:00", end_words="2024-03-18 12:00:00", answers=event.key, reply="partly", origin="person"))
        return ledger

    def test_today_an_answer_that_corrects_the_hours_removes_the_claim(self):
        ledger = self.other_hours()
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.said), ("denied by the person", "no"))
        self.assertTrue(np.all(ledger.forecast(tens) == 10.0))


    # 4. Mending a long stretch of stated bad readings can hurt.

    def test_today_a_mended_stretch_loses_the_shape_the_readings_had(self):
        """Two texts state three days of bad readings in a week of hourly ones. The claim can be true and read
        correctly, and the mend still replaces 72 of 168 readings with a near-straight bridge. A forecaster that
        was using the daily swing no longer sees it there. Three locked tasks lost this way, and the supplied
        stack lost on two of them. No wanted test is stated: a fill that follows the series' own shape was tried
        in round 2 and again on the locked set, and was no better on either."""
        swing = [10 + 5 * math.sin(2 * math.pi * i / 24) for i in range(168)]
        ledger = Ledger(hourly(swing))
        feed(ledger, "ab", what="readings_wrong", start_words="2024-03-13 00:00:00", end_words="2024-03-16 00:00:00")
        (event,) = past(ledger)
        self.assertEqual((event.status, len(event.weights)), ("applied", 72))
        seen = []
        ledger.forecast(lambda history, n: (seen.append(np.array(history, dtype=float)), tens(history, n))[1])
        (mended,) = seen
        self.assertEqual(np.ptp(np.array(swing)[48:120]).round(1), 10.0)
        self.assertLess(np.ptp(mended[48:120]), 2.0)
        self.assertTrue(np.allclose(mended[:48], swing[:48]) and np.allclose(mended[120:], swing[120:]))

    # 5. One text is enough to call past readings faulty.

    def one_text_fault(self):
        ledger = Ledger(hourly())
        ledger.add(note(ledger, "a", what="readings_wrong", start_words="2024-03-13 00:00:00", end_words="2024-03-16 00:00:00"))
        return ledger

    def test_today_one_text_is_enough_to_call_past_readings_faulty(self):
        """A forward claim waits for a second text. A fault in past readings stands on one. The readings do not
        test it: on a flat history, with nothing unusual in the three days, the mend is applied all the same."""
        (event,) = past(self.one_text_fault())
        self.assertEqual((event.status, event.support, len(event.weights)), ("applied", 1.0, 72))


    # 6. "Back to normal" is treated as an event.

    def back_to_normal(self):
        """Two texts say the series is lower for six hours and give no size. The record asks how much. The
        person answers that it is back at its normal 45 to 55 units, which says that nothing changes."""
        ledger = Ledger(hourly([50.0 + i % 24 for i in range(168)]))
        feed(ledger, "ab", what="lower", **MORNING)
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.missing), ("open", ("size",)))
        ledger.questions()
        answer = {"what": "level", "size_words": "45 to 55 units", "size_means": "level", "claim_words": "Sales return to the normal 45 to 55 units."}
        ledger.add(form.Note(answers=event.key, reply="no", origin="person", **answer, **MORNING))
        return ledger

    def test_today_back_to_normal_is_applied_as_a_level(self):
        ledger = self.back_to_normal()
        (event,) = forward(ledger)
        self.assertEqual((event.what, event.status, event.level, event.said), ("level", "applied", 45.0, "corrected"))
        self.assertTrue(np.all(ledger.forecast(fifties)[:, 6:12] == 45.0))


    # 7. Texts that disagree about the kind are settled by a count, and every one of them counts as support.

    def closure_or_share(self):
        """Three texts say the series stops. Two say it falls to 40 percent of usual, in the same hours. On the
        locked set the count went to the stop, and the stated share was the reference change."""
        ledger = Ledger(hourly())
        feed(ledger, "abc", what="stops", **WINDOW)
        feed(ledger, "de", what="lower", size_words="40 percent of usual", size_means="percent_of_usual", **WINDOW)
        return ledger

    def test_today_texts_that_state_another_kind_count_as_support_for_the_kind_that_wins(self):
        ledger = self.closure_or_share()
        (event,) = forward(ledger)
        self.assertEqual((event.what, event.status, event.support), ("stops", "applied", 5.0))
        (question,) = ledger.questions()
        self.assertEqual(question["missing"], "check")  # the record asks, and the person can correct it


class Draft(unittest.TestCase):
    """Found on the 80 tasks with no public outcome, which tick weekly, monthly and yearly."""

    def test_today_a_month_is_read_only_with_a_preposition_or_a_year(self):
        for words in ("in February", "February 2023"):
            self.assertTrue(when.read(words), words)
        for words in ("February", "August, October, and November", "second and third weeks of April", "Q3", "this winter"):
            self.assertFalse(when.read(words), words)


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

    def test_today_two_texts_that_name_the_day_and_another_kind_confirm_a_one_text_claim(self):
        (event,) = forward(self.day_only())
        self.assertEqual((event.what, event.status, event.support, event.texts), ("stops", "applied", 2.0, ("a",)))


    def test_today_kind_and_size_come_from_a_text_that_gives_no_time(self):
        """By design: the benchmark splits one fact over several texts, and the record joins them by subject. The
        risk is that nothing ties the untimed text to this event except that both are about the series."""
        ledger = Ledger(hourly())
        feed(ledger, "ab", what="event", **WINDOW)
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.missing), ("open", ("kind",)))
        ledger.add(note(ledger, "c", what="higher", size_words="doubled", size_means="times_usual"))
        (event,) = forward(ledger)
        self.assertEqual((event.what, event.status, event.factor, event.support), ("higher", "applied", 2.0, 2.0))

    # An answer is bound to its question by the id alone.

    def answer_from_a_text(self):
        ledger = Ledger(hourly())
        ledger.add(note(ledger, "a", what="stops", **WINDOW))
        (question,) = ledger.questions()
        ledger.add(form.Note(subject_words="Sentinel-P12", origin="news-article-7", answers=question["id"], reply="yes"))
        return ledger

    def test_today_a_note_from_a_text_that_names_a_question_is_taken_as_the_persons_answer(self):
        """The record does not ask which tool a note came through or who wrote it. The id of an open question is
        on the card that every assistant reads."""
        (event,) = forward(self.answer_from_a_text())
        self.assertEqual((event.status, event.support, event.said), ("applied", 3.0, "yes"))


    def test_today_the_same_words_under_two_ids_are_two_texts(self):
        """What counts as one text is the caller's choice of id. A report forwarded once is two witnesses. No
        wanted test is stated: the record is not given who wrote a text."""
        ledger = Ledger(hourly())
        feed(ledger, ("message-1", "message-1-forwarded"), what="stops", claim_words="The car park closes from 09:00 to 12:00 on 18 March.", **WINDOW)
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.support), ("applied", 2.0))

    # Ends that disagree.

    def two_ends(self):
        ledger = Ledger(hourly())
        ledger.add(note(ledger, "a", what="stops", **WINDOW))
        ledger.add(note(ledger, "b", what="stops", **LATER_END))
        return ledger

    def test_today_two_ends_that_tie_are_settled_to_the_earlier_and_the_other_is_not_asked_about(self):
        ledger = self.two_ends()
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.support, event.end.hour), ("applied", 2.0, 12))
        (question,) = ledger.questions()
        self.assertEqual(question["missing"], "check")
        self.assertNotIn("18:00", question["question"])


    def test_today_a_later_single_text_claim_bounds_the_end_the_person_gives(self):
        """Two texts: stops 09:00 to 12:00. One other text: higher from 14:00 to 16:00, unconfirmed. The person
        answers that the stop lasts until 18:00. The record says "corrected" and keeps 12:00."""
        ledger = Ledger(hourly())
        feed(ledger, "ab", what="stops", **WINDOW)
        ledger.add(note(ledger, "c", what="higher", size_words="twice the usual level", size_means="times_usual", start_words="2024-03-18 14:00:00", end_words="2024-03-18 16:00:00"))
        ledger.questions()
        key = next(e.key for e in forward(ledger) if e.what == "stops")
        ledger.add(form.Note(subject_words="Sentinel-P12", origin="person", answers=key, reply="partly", what="stops", end_words="2024-03-18 18:00:00"))
        stop = next(e for e in forward(ledger) if e.what == "stops")
        self.assertEqual((stop.status, stop.said, stop.end.hour), ("applied", "corrected", 12))

    def test_today_two_claims_that_lose_to_a_third_are_shown_as_tied_with_each_other(self):
        """Three texts: 09:00 to 12:00. Two: 11:00 to 14:00. Two: 13:00 to 16:00. The first stands. The second
        overlaps it and lost the count, and is still put to the person as a tie with the third."""
        ledger = Ledger(hourly())
        feed(ledger, "abc", what="stops", **WINDOW)
        feed(ledger, "de", what="stops", start_words="2024-03-18 11:00:00", end_words="2024-03-18 14:00:00")
        feed(ledger, "fg", what="stops", start_words="2024-03-18 13:00:00", end_words="2024-03-18 16:00:00")
        self.assertEqual([(e.start.hour, e.status, e.support) for e in forward(ledger)], [(9, "applied", 3.0), (11, "tied", 2.0), (13, "tied", 2.0)])

    # The subject check compares the first tokens of two names.

    def test_today_a_longer_name_passes_as_the_subject_and_a_respelt_one_does_not(self):
        self.assertTrue(named("Sentinel-P12", "Sentinel-P12B"))
        self.assertTrue(named("Port Solas", "Port Solastria"))
        self.assertFalse(named("Point-Omega-01", "Point Omega 1"))


    # Sizes and times that the readers do not take as written.

    def sized(self, kind, words, means):
        ledger = Ledger(hourly())
        feed(ledger, "ab", what=kind, size_words=words, size_means=means, **WINDOW)
        (event,) = forward(ledger)
        return event

    def test_today_a_size_given_as_a_range_is_read_as_one_of_its_ends(self):
        self.assertEqual([(a.value, a.means) for a in amount.read("45 to 55 units")], [(45.0, "plain"), (55.0, "plain")])
        self.assertEqual(self.sized("lower", "between 40 and 60 percent", "percent_of_usual").factor, 0.6)
        self.assertEqual(self.sized("lower", "30-50% lower", "percent_less").factor, 0.5)


    def test_today_a_multiple_written_with_a_leading_x_is_not_read(self):
        self.assertEqual(amount.read("x2"), [])
        event = self.sized("higher", "x2", "times_usual")
        self.assertEqual((event.status, event.missing), ("open", ("size",)))  # it becomes a question, not a wrong change

    def test_today_some_common_ways_to_write_a_time_are_not_read(self):
        for words in ("24:00", "may 3, 2024", "the first week of April", "Labour Day 2024", "Boxing Day 2024"):
            self.assertFalse(when.read(words), words)
        for words in ("May 3, 2024", "labor day 2024"):
            self.assertTrue(when.read(words), words)
        (stated,) = when.read("14:00 UTC")  # read as 14:00 on the series' own clock: the zone is dropped
        self.assertFalse(stated.has_date)


    # A change said to have begun before the forecast is tested against the latest readings only when it is a stop.

    def ongoing_rise(self):
        ledger = Ledger(hourly())  # a flat history: the last day shows the usual level
        feed(ledger, ("a", "b"), what="higher", size_words="twice the usual level", size_means="times_usual", start_words="2024-03-17 00:00:00", end_words="2024-03-18 12:00:00")
        (event,) = forward(ledger)
        return event

    def test_today_a_rise_said_to_have_begun_yesterday_stands_though_the_readings_do_not_show_it(self):
        event = self.ongoing_rise()
        self.assertEqual((event.status, event.factor, event.summary()["ticks"]), ("applied", 2.0, 12))
        self.assertEqual(len(event.mask), 24)  # and a day of readings at the usual level is kept from the forecaster


if __name__ == "__main__":
    unittest.main()
