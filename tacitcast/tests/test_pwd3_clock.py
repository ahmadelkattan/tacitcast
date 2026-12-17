"""The clock evidence is constructed from one cited document per window."""

import unittest
from datetime import datetime, timedelta

from loop.extract import scope
from loop.types import Series, Source
from public.pwd3.clock import bind_time, expand, resolved


def series(start, n, horizon, unit="hour"):
    inc = timedelta(**{unit + "s": 1})
    ticks = tuple(
        str(datetime.fromisoformat(start) + i * inc) for i in range(n + horizon)
    )
    return Series(
        "Shop",
        "sales",
        "Daily purchases",
        "1 " + unit,
        ticks[:n],
        (3.0,) * n,
        ticks[n:],
    )


T = series("2024-01-01", 24, 24 * 7)


def row(**window):
    return {
        "kind": "excursion",
        "unit": "percent",
        "value": 20,
        "direction": "up",
        "source": "A",
        "window": {"source": "B", **window},
    }


def docs(text, t=T):
    return {
        "A": Source("size", expand("Shop sales will increase by 20%.", t)),
        "B": Source("time", expand(text, t)),
    }


class ClockTests(unittest.TestCase):
    def test_relative_refers_to_document_date_and_requires_one(self):
        claim = row(start="tomorrow", end="tomorrow")
        lookup = docs("Issued on January 4, 2024. The event is tomorrow.")
        e = bind_time(T, claim, lookup)
        self.assertEqual(e.window.start, "2024-01-05")
        self.assertEqual(scope(T, e), tuple(range(72, 96)))
        self.assertEqual((e.source, e.window.source), ("size", "time"))
        for text in (
            "It happens tomorrow.",
            "Date: 2024-01-04. Posted 2024-01-05. Tomorrow.",
        ):
            self.assertFalse(resolved(T, claim, docs(text)))
        self.assertIn("2024-01-08", expand("Date: 2024-01-04. Next Monday.", T))

    def test_calendar_ranges_and_named_periods(self):
        for phrase in (
            "2–3 Jan 2024",
            "January 2nd to 3rd, 2024",
            "2024-01-02 through 2024-01-03",
        ):
            e = bind_time(T, row(start="2024-01-02", end="2024-01-03"), docs(phrase))
            self.assertEqual(scope(T, e), tuple(range(48)))
        self.assertIn("2024-02-29", expand("February 2024", T))
        self.assertIn("2024-03-31", expand("Q1 2024", T))

    def test_undated_strictly_single_day_and_exact_seconds(self):
        t = series("2024-01-01 12:00", 10, 90, "second")
        lookup = docs("From 12:00:30 for 30 seconds.", t)
        claim = row(start="12:00:30", duration="30 seconds")
        self.assertEqual(scope(t, bind_time(t, claim, lookup)), tuple(range(20, 50)))
        self.assertFalse(resolved(t, row(start="12:00", duration="30 seconds"), lookup))
        self.assertFalse(resolved(T, claim, docs("From 12:00:30 for 30 seconds.")))
        self.assertFalse(
            resolved(
                T,
                claim,
                docs("2024-01-02 12:00:30 and 2024-01-03 12:00:30 for 30 seconds."),
            )
        )

    def test_aliased_clock_and_duration_units(self):
        for text in [
            "10 am on 3 January 2024 for two hours.",
            "2024-01-03T10:00:00 for 2 hrs.",
            "Date: 2024-01-02. Tomorrow at 10:00 for 120 minutes.",
        ]:
            e = bind_time(
                T, row(start="2024-01-03 10:00", duration="2 hours"), docs(text)
            )
            self.assertEqual(scope(T, e), (34, 35))

    def test_recurrences_and_named_morning(self):
        e = bind_time(
            T,
            row(start="2024-01-03 12:00", duration="1 hour", repeat="24 hours"),
            docs("2024-01-03 at noon for one hour, daily."),
        )
        self.assertEqual(scope(T, e), (36, 60, 84, 108, 132, 156))
        e = bind_time(
            T,
            row(weekdays=list(range(5)), hours=[6, 12]),
            docs("Every weekday morning."),
        )
        self.assertEqual(len(scope(T, e)), 30)

    def test_pointer_and_amount_are_checked_separately(self):
        lookup = docs("From 2024-01-02 at noon for 2 hours.")
        claim = row(start="2024-01-02 12:00", duration="2 hours")
        wrong = {**claim, "value": 2, "unit": "offset"}
        self.assertTrue(resolved(T, wrong, lookup))
        with self.assertRaises(ValueError):
            bind_time(T, wrong, lookup)
        self.assertFalse(
            resolved(
                T, row(source="A", start="2024-01-02 12:00", duration="2 hours"), lookup
            )
        )
        negated = docs("A hypothetical 2024-01-02 at noon for 2 hours.")
        self.assertIn("hypothetical", negated["B"].text)
        with self.assertRaises(ValueError):
            bind_time(T, claim, negated)

    def test_calendar_dates_cannot_be_promoted_to_document_dates(self):
        for text in (
            "Event date: 2024-01-03. Tomorrow.",
            "The sale on January 3, 2024 is tomorrow.",
        ):
            self.assertFalse(
                resolved(T, row(start="tomorrow", end="tomorrow"), docs(text))
            )
        text = "Date: 2024-01-03. Tomorrow at 9 am for 1 hour and 30 minutes."
        e = bind_time(
            T, row(start="tomorrow at 9 am", duration="90 minutes"), docs(text)
        )
        self.assertEqual(scope(T, e), (57, 58))

    def test_added_clock_aliases_cannot_be_sizes(self):
        lookup = docs(
            "Sales will increase tomorrow at noon for an hour. Issued 2024-01-02."
        )
        for amount in (1, 3, 12, 2024):
            effect = {
                **row(start="2024-01-03 12:00", duration="1 hour"),
                "source": "B",
                "value": amount,
                "unit": "offset",
            }
            self.assertTrue(resolved(T, effect, lookup))
            with self.assertRaisesRegex(ValueError, "Number and unit"):
                bind_time(T, effect, lookup)

    def test_quoted_repetition_does_not_establish_duration(self):
        claim = row(start="2024-01-03 12:00", duration="1 day")
        self.assertFalse(
            resolved(T, claim, docs("Starting 2024-01-03 at noon, daily."))
        )

    def test_checked_clock_ranges_cannot_leave_scope_or_reverse(self):
        lookup = docs("10:00–13:00 on January 5th 2024. Issued 2024-01-01.")
        e = bind_time(T, row(start="2024-01-05 10:00", end="2024-01-05 13:00"), lookup)
        self.assertEqual(scope(T, e), (82, 83, 84, 85))
        self.assertFalse(
            resolved(T, row(start="2024-01-05 13:00", end="2024-01-05 10:00"), lookup)
        )
        self.assertFalse(resolved(T, row(start="2024-01-01", end="2024-01-01"), lookup))
