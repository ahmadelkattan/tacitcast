"""Synthetic claim regressions on a week of hourly readings and a one-day horizon."""

import unittest

import numpy as np

from loop.pwd5 import Ledger, amount, form, named
from tests.test_ledger import WINDOW, flat, forward, hourly, note, past


def feed(ledger, origins, **fields):
    for origin in origins:
        ledger.add(note(ledger, origin, **fields), source=origin)


def assert_effect(paths, expected):
    # A change affects some paths. The others must retain the baseline.
    assert set(np.unique(paths)) == {10.0, expected}


UP = {"what": "higher", "size_words": "twice the usual level", "size_means": "times_usual"}
DOWN = {"what": "lower", "size_words": "half the usual level", "size_means": "times_usual"}
STOP = {"what": "stops"}
LEVEL = {"what": "level", "size_words": "14 units", "size_means": "level"}


class ForecastClaims(unittest.TestCase):
    def assert_unchanged(self, ledger):
        self.assertFalse([e for e in forward(ledger) if e.status == "applied"])
        np.testing.assert_array_equal(ledger.forecast(flat), flat(None, 24))

    def test_a_gradual_fall_filed_as_a_stop_takes_time(self):
        for start, end, words in (
            (0, 7, "The line slows steadily to rest over seven hours."),
            (4, 12, "Output gradually falls to zero over eight hours."),
            (13, 17, "Flow tapers off to zero over four hours."),
        ):
            with self.subTest(words=words):
                ledger = Ledger(hourly())
                hours = ledger.series.future
                feed(ledger, "ab", what="stops", claim_words=words, start_words=hours[start], end_words=hours[end])
                path = ledger.forecast(flat).mean(axis=0)
                fall = path[start:end]
                self.assertGreater(fall[0], 5)
                self.assertLess(fall[-1], 5)
                self.assertTrue(np.all(np.diff(fall) <= 0))
                self.assertGreater(len(np.unique(fall)), 2)
                np.testing.assert_array_equal(path[:start], 10)
                np.testing.assert_array_equal(path[end:], 10)

    def test_a_stop_for_the_whole_window_is_immediate(self):
        ledger = Ledger(hourly())
        feed(ledger, "ab", what="stops", claim_words="The site closes for three hours.", **WINDOW)
        assert_effect(ledger.forecast(flat)[:, 9:12], 0)

    def test_normal_conditions_do_not_set_a_level_even_in_an_answer(self):
        for words, size in (
            ("Nothing changes. The usual level is 12 units.", "12 units"),
            ("It is back to normal at 8 units.", "8 units"),
            ("Sales return to the normal 9 to 15 units.", "9 to 15 units"),
        ):
            fields = dict(what="level", claim_words=words, size_words=size, size_means="level", **WINDOW)
            with self.subTest(source="texts", words=words):
                ledger = Ledger(hourly())
                feed(ledger, "ab", **fields)
                self.assert_unchanged(ledger)
            with self.subTest(source="person", words=words):
                ledger = Ledger(hourly())
                feed(ledger, "ab", what="lower", **WINDOW)
                (q,) = ledger.questions()
                self.assertEqual(q["missing"], "size")
                ledger.respond("person", form.Note(origin="person", answers=q["id"], reply="no", **fields))
                self.assert_unchanged(ledger)

    def test_a_real_change_can_mention_normal(self):
        ledger = Ledger(hourly())
        feed(ledger, "ab", claim_words="Traffic doubles from its normal level.", **UP, **WINDOW)
        assert_effect(ledger.forecast(flat)[:, 9:12], 20)

    def test_an_unrelated_duration_does_not_supply_a_missing_end(self):
        for claim, length, words in (
            (STOP, "six hours", "The inspection will take six hours."),
            (DOWN, "90 minutes", "The meeting lasts 90 minutes."),
            (UP, "a 4-hour window", "Staff will check the readings over a 4-hour window."),
        ):
            with self.subTest(claim=claim, length=length):
                ledger = Ledger(hourly())
                feed(ledger, "ab", start_words=WINDOW["start_words"], **claim)
                ledger.add(note(ledger, "c", what="event", length_words=length, claim_words=words))
                (event,) = forward(ledger)
                self.assertIn("end", event.missing)
                self.assert_unchanged(ledger)

    def test_the_duration_of_the_claim_itself_is_used(self):
        ledger = Ledger(hourly())
        feed(ledger, "ab", what="stops", start_words=WINDOW["start_words"], length_words="three hours")
        (event,) = forward(ledger)
        self.assertEqual(set(event.weights), {9, 10, 11})

    def test_an_untimed_claim_is_not_about_every_event_for_the_subject(self):
        for claim in (UP, DOWN, STOP):
            with self.subTest(claim=claim):
                ledger = Ledger(hourly())
                feed(ledger, "ab", what="event", **WINDOW)
                ledger.add(note(ledger, "c", **claim))
                (event,) = forward(ledger)
                self.assertIn("kind", event.missing)
                self.assert_unchanged(ledger)

    def test_an_unlinked_size_does_not_complete_a_different_event(self):
        for claim in (UP, DOWN, LEVEL):
            with self.subTest(claim=claim):
                ledger = Ledger(hourly())
                feed(ledger, "ab", what=claim["what"], topic_words="north hall repairs", **WINDOW)
                ledger.add(note(ledger, "c", topic_words="south hall festival", **claim))
                (event,) = forward(ledger)
                self.assertIn("size", event.missing)
                self.assert_unchanged(ledger)

    def test_a_majority_does_not_resolve_a_conflict_about_kind(self):
        for majority, other in ((STOP, DOWN), (DOWN, STOP), (UP, DOWN), (LEVEL, STOP)):
            with self.subTest(majority=majority, other=other):
                ledger = Ledger(hourly())
                feed(ledger, "abc", **majority, **WINDOW)
                ledger.add(note(ledger, "d", **other, **WINDOW))
                self.assert_unchanged(ledger)
                self.assertTrue(ledger.questions())

    def test_agreement_on_the_start_alone_is_not_support(self):
        for claim in (STOP, UP, DOWN):
            with self.subTest(claim=claim):
                ledger = Ledger(hourly())
                ledger.add(note(ledger, "a", **claim, **WINDOW))
                feed(ledger, "bc", what="event", start_words=WINDOW["start_words"])
                (event,) = forward(ledger)
                self.assertEqual(event.support, 1)
                self.assert_unchanged(ledger)
                ledger.add(note(ledger, "d", **claim, **WINDOW))
                (event,) = forward(ledger)
                self.assertEqual((event.support, event.status), (2, "applied"))

    def test_two_day_only_reports_of_other_kinds_do_not_confirm_an_hourly_claim(self):
        for claim, others in ((STOP, ("higher", "lower")), (UP, ("stops", "lower")), (DOWN, ("higher", "stops"))):
            with self.subTest(claim=claim, others=others):
                ledger = Ledger(hourly())
                ledger.add(note(ledger, "a", **claim, **WINDOW))
                for origin, kind in zip("bc", others):
                    ledger.add(note(ledger, origin, what=kind, start_words="March 18, 2024"))
                (event,) = forward(ledger)
                self.assertLessEqual(event.support, 1)
                self.assert_unchanged(ledger)

    def test_a_question_presents_both_tied_ends_together(self):
        for claim, first, second in ((STOP, 12, 18), (UP, 16, 11), (DOWN, 13, 21)):
            with self.subTest(claim=claim, ends=(first, second)):
                ledger = Ledger(hourly())
                for origin, hour in (("a", first), ("b", second)):
                    ledger.add(
                        note(
                            ledger,
                            origin,
                            start_words=WINDOW["start_words"],
                            end_words=ledger.series.future[hour],
                            **claim,
                        )
                    )
                questions = [q["question"] for q in ledger.questions()]
                self.assertTrue(any(f"{first}:00" in q and f"{second}:00" in q for q in questions), questions)


def fault(history, start, end, origins):
    ledger = Ledger(hourly(history))
    times = ledger.series.past
    feed(ledger, origins, what="readings_wrong", start_words=times[start], end_words=times[end])
    return ledger


class HistoryClaims(unittest.TestCase):
    def test_even_an_obvious_anomaly_needs_a_second_report_of_a_fault(self):
        for start, end, value in ((20, 28, 90), (50, 62, 0), (105, 129, 100)):
            with self.subTest(window=(start, end), value=value):
                history = [10.0] * 168
                history[start:end] = [value] * (end - start)
                ledger = fault(history, start, end, "a")
                (event,) = past(ledger)
                self.assertNotEqual(event.status, "applied")
                self.assertFalse(event.weights)
                np.testing.assert_array_equal(ledger.mend(ledger.events()), history)
            with self.subTest(window=(start, end), witnesses=2):
                ledger = fault(history, start, end, "ab")
                (event,) = past(ledger)
                self.assertEqual(event.status, "applied")
                np.testing.assert_allclose(ledger.mend(ledger.events()), 10)

    def test_two_texts_cannot_justify_replacing_ordinary_readings(self):
        for shape, history in (
            ("flat", [10.0] * 168),
            ("alternating", [9.0, 11.0] * 84),
            ("daily", [10 + 3 * np.sin(2 * np.pi * i / 24) for i in range(168)]),
        ):
            with self.subTest(shape=shape):
                ledger = fault(history, 24, 96, "ab")
                self.assertFalse([e for e in past(ledger) if e.status == "applied"])
                np.testing.assert_array_equal(ledger.mend(ledger.events()), history)

    def test_ongoing_changes_must_already_show_in_the_readings(self):
        for claim, shown, opposite in ((UP, 20, 5), (DOWN, 5, 20)):
            for hours, observed in ((24, 10), (12, opposite), (36, 10), (24, shown)):
                with self.subTest(claim=claim, hours=hours, observed=observed):
                    history = [10.0] * (168 - hours) + [observed] * hours
                    ledger = Ledger(hourly(history))
                    feed(
                        ledger,
                        "ab",
                        start_words=ledger.series.past[-hours],
                        end_words=ledger.series.future[12],
                        **claim,
                    )
                    if observed == shown:
                        assert_effect(ledger.forecast(flat)[:, :12], shown)
                    else:
                        self.assertFalse([e for e in forward(ledger) if e.status == "applied" or e.mask])
                        np.testing.assert_array_equal(ledger.mend(ledger.events()), history)
                        np.testing.assert_array_equal(ledger.forecast(flat), flat(None, 24))


class ClaimWords(unittest.TestCase):
    def test_a_token_prefix_is_not_a_name_match(self):
        for entity, other in (
            ("Beacon-P42", "Beacon-P42B"),
            ("Port Carra", "Port Carradine"),
            ("Ash Mill", "Ash Millbrook"),
        ):
            with self.subTest(entity=entity, other=other):
                self.assertTrue(named(entity, f"at the {entity}"))
                self.assertFalse(named(entity, other))

    def test_padding_does_not_change_a_numeric_id(self):
        for entity, words in (
            ("Station-Fern-04", "Station Fern 4"),
            ("Redwood 17", "Redwood-0017"),
            ("Canal-G003", "Canal G3"),
        ):
            with self.subTest(entity=entity, words=words):
                self.assertFalse(named(entity, words + "0"))
                self.assertTrue(named(entity, words))

    def test_a_range_is_applied_at_its_midpoint(self):
        for what, words, means, expected in (
            ("lower", "between 30 and 60 percent of usual", "percent_of_usual", 4.5),
            ("lower", "20-40% lower", "percent_less", 7),
            ("level", "12 to 18 units", "level", 15),
        ):
            with self.subTest(words=words):
                ledger = Ledger(hourly())
                feed(ledger, "ab", what=what, size_words=words, size_means=means, **WINDOW)
                assert_effect(ledger.forecast(flat)[:, 9:12], expected)

    def test_a_leading_x_states_a_multiple(self):
        for words, value, what in (("x2", 2, "higher"), ("X3.5", 3.5, "higher"), ("x0.4", 0.4, "lower")):
            with self.subTest(words=words):
                self.assertEqual([(a.means, a.value) for a in amount.read(words)], [("times", value)])
                ledger = Ledger(hourly())
                feed(ledger, "ab", what=what, size_words=words, size_means="times_usual", **WINDOW)
                assert_effect(ledger.forecast(flat)[:, 9:12], value * 10)
        self.assertEqual(amount.read("Box2"), [])


if __name__ == "__main__":
    unittest.main()
