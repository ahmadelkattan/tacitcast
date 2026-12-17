"""One unambiguous size per claim, checked with synthetic hourly reports."""

import unittest

import numpy as np

from loop.pwd5 import Ledger, amount
from tests.test_ledger import WINDOW, feed, flat, forward, hourly


def reported(words, what, means, baseline=10):
    ledger = Ledger(hourly([baseline] * 168))
    feed(ledger, "ab", what=what, size_words=words, size_means=means, **WINDOW)
    return ledger


class Amounts(unittest.TestCase):
    def assert_needs_size(self, words, what, means):
        ledger = reported(words, what, means)
        (event,) = forward(ledger)
        self.assertIsNone(event.factor)
        self.assertIsNone(event.level)
        self.assertIn("size", event.missing)
        self.assertIn("size", [q["missing"] for q in ledger.questions()])
        np.testing.assert_array_equal(ledger.forecast(flat), flat(None, 24))

    def test_explicit_alternatives_leave_size_open(self):
        for words, what, means in (
            ("2 or 6 units", "level", "level"),
            ("20% lower or 40% lower", "lower", "percent_less"),
            ("20 to 40% lower or 70% lower", "lower", "percent_less"),
            ("x2 OR x4", "higher", "times_usual"),
        ):
            with self.subTest(words=words):
                self.assert_needs_size(words, what, means)
                self.assertEqual(amount.read(words), [])

    def test_like_units_can_be_spelled_differently(self):
        for words, what, means, factor in (
            ("x2 to x4", "higher", "times_usual", 3),
            ("2x–4 times the usual level", "higher", "times_usual", 3),
            ("20% to 40 percent lower", "lower", "percent_less", 0.7),
            ("between 20 per cent and 40% lower", "lower", "percent_less", 0.7),
            ("20–40% lower", "lower", "percent_less", 0.7),
        ):
            with self.subTest(words=words):
                (event,) = forward(reported(words, what, means))
                self.assertEqual(event.status, "applied")
                self.assertAlmostEqual(event.factor, factor)

    def test_signed_grouped_and_precise_levels(self):
        for words, baseline, midpoint in (
            ("1,200 to 1,600 units", 1000, 1400),
            ("1,200.25–1,600.75 units", 1000, 1400.5),
            ("-8 to -2 units", -6, -5),
            ("−9–−3 units", -6, -6),
            ("between -4 and +10 units", 10, 3),
            ("20.000001-20.000002", 10, 20.0000015),
            ("0.000001 to 0.000003 units", 0.000001, 0.000002),
        ):
            with self.subTest(words=words):
                self.assertEqual([a.value for a in amount.read(words)], [midpoint])
                (event,) = forward(reported(words, "level", "level", baseline))
                self.assertEqual((event.status, event.level), ("applied", midpoint))

    def test_unmatched_units_and_unhandled_scales_need_clarification(self):
        for words in (
            "x2 to 4 units",
            "20 units to 40 percent lower",
            "20% to 40 units",
            "2–3 million units",
            "3 thousand units",
            "2 to 4k units",
            "between 4 and 8 billion units",
        ):
            with self.subTest(words=words):
                self.assert_needs_size(words, "level", "level")
                self.assertEqual(amount.read(words), [])

    def test_a_change_in_units_is_not_a_new_level(self):
        self.assert_needs_size("2 units", "higher", "change")
        for words in (
            "change by 2 units",
            "increase by 2 units",
            "down by 2–3 units",
            "2 units higher",
            "a 2-unit increase",
        ):
            with self.subTest(words=words):
                self.assert_needs_size(words, "level", "level")
        (event,) = forward(reported("2 units", "level", "level"))
        self.assertEqual((event.status, event.level), ("applied", 2))

    def test_a_date_clock_or_duration_is_not_a_range_of_levels(self):
        for words in ("2024-03-18", "09:00", "2 hours"):
            with self.subTest(words=words):
                self.assertEqual(amount.read(words), [])


if __name__ == "__main__":
    unittest.main()
