"""Synthetic regressions for time fields with more than one possible reading."""

import unittest
from datetime import date, datetime

from loop.pwd5 import when


class CalendarExtra(unittest.TestCase):
    day = date(2026, 1, 5)

    def unresolved(self, words, **options):
        # The schedule reader enters through _special. None would permit a second guess.
        self.assertEqual(when._special(words, self.day, options), [])
        self.assertEqual(when.periods(words, self.day, **options), [])

    def test_multiple_candidates(self):
        for words in (
            "09:00 or 10:00",
            "2026-01-06 09:00 or 10:00",
            "on 6 January 2026 at 9 am / 10 am",
            "2026-01-06 09:00, 10:00",
            "09:00 to 10:00 or 11:00",
            "6 or 7 January 2026",
        ):
            with self.subTest(words=words):
                self.unresolved(words)

    def test_keep_one_explicit_range_for_fine_clock(self):
        for words in ("2026-01-06 09:00 to 10:00", "between 09:00 and 10:00", "09:00 – 10:00"):
            with self.subTest(words=words):
                self.assertIsNone(when._special(words, self.day, {}))

    def test_zoned_words(self):
        for tail in (
            " JST",
            "JST",
            " ET",
            " ist",
            " Asia/Tokyo",
            " America/Argentina/Buenos_Aires",
            "+02",
            "+5:30",
            " -05",
            "+0530",
            "−03:30",
            "Z",
            " AEDT",
        ):
            with self.subTest(tail=tail):
                words = "2026-01-06T09:00:00" + tail
                self.assertTrue(when.ZONE.search(words))
                self.unresolved(words)
                self.assertEqual(when.read(words), [])

    def test_date_order_with_clock(self):
        words = "04/05/2026 at 09:15"
        self.unresolved(words)
        self.unresolved("31/04/2026 at 09:15", date_order="DMY")
        self.unresolved("2026-04-31 at 09:15")
        at = datetime(2026, 8, 8, 9, 15)
        self.assertEqual(when.periods("08/08/2026 at 09:15"), [(at, at)])
        for order, month, day in (("DMY", 5, 4), ("MDY", 4, 5)):
            with self.subTest(order=order):
                at = datetime(2026, month, day, 9, 15)
                self.assertEqual(when.periods(words, self.day, date_order=order), [(at, at)])
                self.assertEqual(when.read(words, dayfirst=order == "DMY")[0].month, month)

    def test_incomplete_or_conflicting_constraints(self):
        for words in (
            "2026 Q1 2027",
            "Q2 and Q3 2026",
            "November to December 2026",
            "in November to December 2026",
            "May 2026 except May 20",
            "May 2026 excluding weekends",
            "May 2026 apart from Sundays",
            "April 2026 and bogus",
            "January and bogus and April 2026",
            "first and fifth weeks of February 2026",
            "third and sixth weeks of March 2026",
            "winter and spring 2026",
        ):
            with self.subTest(words=words):
                self.unresolved(words, hemisphere="north", month_week_rule="day_blocks")

    def test_valid_ordinal_pair(self):
        self.assertEqual(
            when.periods("first and fifth weeks of February 2028", month_week_rule="day_blocks"),
            [(datetime(2028, 2, 1), datetime(2028, 2, 8)), (datetime(2028, 2, 29), datetime(2028, 3, 1))],
        )

    def test_current_cross_year_season(self):
        for season, hemisphere in (("winter", "north"), ("summer", "south")):
            with self.subTest(season=season):
                self.assertEqual(
                    when.periods("this " + season, self.day, hemisphere=hemisphere),
                    [(datetime(2025, 12, 1), datetime(2026, 3, 1))],
                )
                self.assertEqual(
                    when.periods(season + " 2026", self.day, hemisphere=hemisphere),
                    [(datetime(2026, 12, 1), datetime(2027, 3, 1))],
                )

    def test_year_end_list_needs_explicit_years(self):
        for words in ("December and January 2026", "Nov, Dec and Jan", "December 2026 and January"):
            with self.subTest(words=words):
                self.unresolved(words)
        self.assertEqual(
            when.periods("December 2025 and January 2026"),
            [(datetime(2025, 12, 1), datetime(2026, 1, 1)), (datetime(2026, 1, 1), datetime(2026, 2, 1))],
        )
