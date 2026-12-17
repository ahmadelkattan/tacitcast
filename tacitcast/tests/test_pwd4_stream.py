"""The strict stream's date filter: what it drops, and what it cannot see.

`stream.dated` reads a text's own date from a labelled line near its top, and `stream.arrivals` leaves out of the
strict stream the texts dated inside the forecast window or shortly after it. The filter removes hindsight that
announces its own date and no other: a text with no such line is kept whatever it describes. The last class
pins that limit, which `docs/loop-core.md` states.
"""

import unittest
from datetime import datetime

from public.pwd4 import stream

FIRST, START, END = datetime(2024, 3, 1), datetime(2024, 3, 15, 11), datetime(2024, 3, 16, 11)  # two weeks of readings, one day ahead


class Dated(unittest.TestCase):
    def test_a_labelled_full_date_near_the_top_is_the_texts_date(self):
        for text in ("Date: 14 March 2024\nThe road closes.", "REPORT\n\nPublished: 2024-03-14\nThe road closes.", "Issued: March 14, 2024 09:30\nThe road closes."):
            with self.subTest(text=text):
                found = stream.dated(text)
                self.assertIsNotNone(found)
                self.assertEqual(found[0].date(), datetime(2024, 3, 14).date())

    def test_a_date_with_no_year_is_no_date(self):
        self.assertIsNone(stream.dated("Issue Date: January 15\nStatus: closed"))

    def test_a_date_in_the_body_is_no_date(self):
        self.assertIsNone(stream.dated("The overpass closes on 14 March 2024 at 16:00."))
        self.assertIsNone(stream.dated("\n".join(["filler"] * 15 + ["Date: 14 March 2024"])))

    def test_a_label_inside_a_longer_heading_is_not_read(self):
        self.assertIsNone(stream.dated("Incident Date: 14 March 2024\nThe overpass closes."))


POOL = {
    "undated": "The overpass closes for six hours.",
    "before": "Date: 10 March 2024\nThe overpass will close.",
    "inside": "Date: 15 March 2024 18:00\nThe overpass is closed.",
    "just after": "Date: 20 March 2024\nThe overpass was closed.",
    "far after": "Date: 2 May 2024\nA review of the spring closures.",
}


class Arrivals(unittest.TestCase):
    def test_undated_texts_come_first_and_dated_ones_follow_in_date_order(self):
        both, _ = stream.arrivals(["far after", "inside", "undated", "before", "just after"], POOL, FIRST, START, END)
        self.assertEqual(both, ["undated", "before", "inside", "just after", "far after"])

    def test_the_strict_stream_drops_texts_dated_inside_the_window_or_shortly_after(self):
        _, strict = stream.arrivals(list(POOL), POOL, FIRST, START, END)
        self.assertEqual(strict, ["undated", "before", "far after"])


class WhatTheFilterCannotSee(unittest.TestCase):
    """Limits of the filter, pinned as it behaves today."""

    def test_today_an_undated_text_about_the_window_in_the_past_tense_is_kept(self):
        pool = {"report": "Internal report\nSensor readings for the closure confirm that traffic dropped to one-tenth of its baseline."}
        _, strict = stream.arrivals(["report"], pool, FIRST, START, END)
        self.assertEqual(strict, ["report"])

    def test_today_a_text_dated_to_the_day_the_forecast_starts_in_is_kept(self):
        pool = {"same day": "Date: 15 March 2024\nBy the evening the overpass had been closed for six hours."}
        _, strict = stream.arrivals(["same day"], pool, FIRST, START, END)
        self.assertEqual(strict, ["same day"])  # a header with no clock time begins at midnight, before the 11:00 start

    def test_today_a_text_dated_long_after_the_series_is_kept(self):
        pool = {"review": "Date: 2 May 2024\nIn March the overpass was closed from 16:00 to 22:00 on the fifteenth."}
        _, strict = stream.arrivals(["review"], pool, FIRST, START, END)
        self.assertEqual(strict, ["review"])


if __name__ == "__main__":
    unittest.main()
