"""Fresh synthetic counterexamples from the closing review."""

import unittest
from dataclasses import replace

from loop.pwd5 import Ledger, form
from tests.test_ledger import WINDOW, hourly, note


def level(size):
    book = Ledger(hourly())
    reading = note(
        book,
        "first",
        what="level",
        size_words=f"{size} units",
        size_means="level",
        topic_words="maintenance",
        claim_words="maintenance sets the level",
        **WINDOW,
    )
    book.add(reading)
    return book, reading


class Closing(unittest.TestCase):
    def test_denial_of_a_number_is_not_a_vote(self):
        for size in (2, 4, 17):
            with self.subTest(size=size):
                book, n = level(size)
                book.respond("person", replace(n, answers=book.questions()[0]["id"], reply="no"))
                self.assertFalse(book.events()[0].weights)
                self.assertTrue(book.questions())

    def test_nonaffirmative_status_cannot_be_overwritten(self):
        for status in ("possible", "cancelled", "unknown"):
            with self.subTest(status=status):
                book, n = level(4)
                book.respond("person", replace(n, answers=book.questions()[0]["id"], reply="yes", status=status))
                self.assertFalse(book.events()[0].weights)
                self.assertTrue(book.questions())

    def test_another_topic_is_not_a_shorter_interval(self):
        for topic in ("weather", "construction", "visitors"):
            with self.subTest(topic=topic):
                book, n = level(4)
                book.respond("person", replace(n, answers=book.questions()[0]["id"], reply="partly", topic_words=topic))
                self.assertFalse(book.events()[0].weights)
                self.assertTrue(book.questions())

    def test_a_known_origin_can_forward_another_origins_words(self):
        for other in ("warehouse", "school", "theatre"):
            with self.subTest(other=other):
                book, n = level(4)
                book.add(
                    replace(
                        n,
                        origin=other,
                        claim_words="Other news",
                        start_words=book.series.future[14],
                        end_words=book.series.future[16],
                    )
                )
                book.add(replace(n, origin=other))
                self.assertEqual(book.events()[0].support, 1)
                self.assertFalse(book.events()[0].weights)

    def test_a_low_reliability_account_cannot_corroborate_an_ordinary_report(self):
        for size in (2, 4, 17):
            with self.subTest(size=size):
                book, n = level(size)
                book.supply("person", replace(n, origin="account"))
                self.assertTrue(book.events()[0].weights)
                book.feedback("person", False)
                book.feedback("person", False)
                self.assertFalse(book.events()[0].weights)
                self.assertTrue(book.questions())
                book.respond("person", form.Note(answers=book.questions()[0]["id"], reply="yes"))
                self.assertFalse(book.events()[0].weights)

    def test_denial_survives_an_incomplete_extra_version(self):
        for size in (2, 4, 17):
            with self.subTest(size=size):
                book, n = level(size)
                book.add(replace(n, origin="second"), source="second")
                book.respond("person", form.Note(answers=book.questions()[0]["id"], reply="no"))
                self.assertFalse(book.events()[0].weights)
                book.add(replace(n, origin="third", end_words=""), source="third")
                self.assertFalse(book.events()[0].weights)
                self.assertTrue(book.questions())

    def test_partial_agreement_about_kind_cannot_confirm_all_fields(self):
        for size in (2, 4, 17):
            with self.subTest(size=size):
                book, n = level(size)
                book.respond("person", form.Note(answers=book.questions()[0]["id"], reply="partly", what=n.what))
                self.assertFalse(book.events()[0].weights)

    def test_competing_or_compound_durations_are_not_a_single_duration(self):
        for words in ("2 or 4 hours", "2 hours and 30 minutes", "3 hours or 6 hours"):
            with self.subTest(words=words):
                b = Ledger(hourly())
                for origin in "ab":
                    b.add(note(b, origin, what="stops", start_words=WINDOW["start_words"], length_words=words))
                self.assertFalse(any(e.weights for e in b.events()))

    def test_from_to_does_not_pick_the_initial_level(self):
        for words in ("from 2 to 4 units", "from 20 to 40 units", "from 3 to 5"):
            with self.subTest(words=words):
                b = Ledger(hourly())
                for origin in "ab":
                    b.add(note(b, origin, what="level", size_words=words, size_means="level", **WINDOW))
                self.assertFalse(any(e.weights for e in b.events()))

    def test_historical_stop_must_not_erase_a_counterexample(self):
        for value in (15, 18, 24):
            with self.subTest(value=value):
                b = Ledger(hourly([10.0] * 165 + [0.0, 0.0, value]))
                for origin in "ab":
                    b.add(note(b, origin, what="stops", start_words=b.series.past[-3], end_words=b.series.future[0]))
                self.assertFalse(any(e.weights for e in b.events()))

    def test_history_check_agrees_with_forecast_direction_on_negative_values(self):
        for value in (-10.0, -5.0, -12.0):
            with self.subTest(value=value):
                b = Ledger(hourly([value] * 165 + [value * 2] * 3))
                for origin in "ab":
                    b.add(
                        note(
                            b,
                            origin,
                            what="higher",
                            size_words="2 times",
                            size_means="times_usual",
                            start_words=b.series.past[-3],
                            end_words=b.series.future[3],
                        )
                    )
                self.assertFalse(any(e.weights for e in b.events()))

    def test_denial_by_the_witness_withdraws_their_account(self):
        for size in (2, 4, 17):
            with self.subTest(size=size):
                book, n = level(size)
                book.supply("person", replace(n, origin="account"))
                self.assertTrue(book.events()[0].weights)
                book.respond("person", form.Note(answers=book.questions()[0]["id"], reply="no"))
                self.assertFalse(book.events()[0].weights)
                self.assertTrue(book.questions())

    def test_directional_or_ambiguous_measurements_are_not_absolute_levels(self):
        for words in ("approximately 2 to 4 units", "2 / 4 units", "up 3 units", "down 4 units"):
            with self.subTest(words=words):
                b = Ledger(hourly())
                for origin in "ab":
                    b.add(note(b, origin, what="level", size_words=words, size_means="level", **WINDOW))
                self.assertFalse(any(e.weights for e in b.events()))

    def test_duration_ranges_are_not_a_single_duration(self):
        for words in ("between 2 and 4 hours", "2 to 4 hours", "2–4 hours"):
            with self.subTest(words=words):
                b = Ledger(hourly())
                for origin in "ab":
                    b.add(note(b, origin, what="stops", start_words=WINDOW["start_words"], length_words=words))
                self.assertFalse(any(e.weights for e in b.events()))

    def test_privileged_sentinel_is_only_for_diagnostic_filing(self):
        from unittest.mock import Mock

        from public.pwd5.collect import file
        from public.pwd5.review import review_card

        marker = "HINT_ONLY_FOR_DIAGNOSTIC"
        cards = {
            "base": {"name": "First"},
            "better": {"name": "Second"},
            "diagnostic": {"name": "First", "priority_change": [marker]},
        }
        for name, card in cards.items():
            with self.subTest(name=name):
                tape = Mock()
                file(tape, "shared text", "source", card, "eager", 1)
                self.assertEqual(marker in str(tape.request.call_args), name == "diagnostic")
                self.assertNotIn(marker, str(review_card(cards, name)))
        with self.assertRaises(ValueError):
            review_card({"base": cards["diagnostic"]}, "base")

    def test_relay_does_not_confirm_a_different_topic_or_uncertain_account(self):
        from dataclasses import asdict

        from public.pwd5.oracle import accept

        for changes in ({"topic_words": "school"}, {"status": "possible"}, {"status": "cancelled"}):
            with self.subTest(changes=changes):
                book, n = level(4)
                accept(
                    book, book.questions()[0], {"relay": {"reply": "partly", "notes": [asdict(replace(n, **changes))]}}
                )
                self.assertNotEqual(book.events()[0].said, "confirmed")
                self.assertFalse(any(e.weights for e in book.events()))
