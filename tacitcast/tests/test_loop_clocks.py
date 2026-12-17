"""The record on clocks and histories the benchmark's development tasks do not have.

Every development series is stamped in seconds to days and has no missing reading. Series people forecast are
also weekly, monthly, quarterly and yearly, stamped at the start or the end of a period, and have holes. These
series are made up here. No task is read.
"""

import calendar
import math
import random
import unittest
import warnings
from datetime import datetime, timedelta

import numpy as np

from loop import form
from loop.ledger import Ledger, Rules
from loop.types import Series

MONTHS = {"month": 1, "month_end": 1, "two_months": 2, "quarter": 3, "quarter_end": 3, "half_year": 6, "year": 12, "year_end": 12}
CLOCKS = ("quarter_hour", "hour", "day", "working_day", "week", "week_end", *MONTHS)
HISTORIES = ("whole", "holes", "edges", "a_run", "three_readings", "zeros_and_holes")
WORDS = (
    "{a:%Y-%m-%d %H:%M:%S}", "{a:%Y-%m-%d}", "{a:%d %B %Y}", "{a:%B %Y}", "{a:%B}", "{a:%Y}", "the week of {a:%d %B %Y}", "{a:%A}",
    "early {a:%B %Y}", "mid-{a:%Y}", "the first half of {a:%Y}", "summer {a:%Y}", "next month", "next week", "next year",
    "the following quarter", "{a:%B} {a.day}", "from now on", "permanently", "", "soon", "at 14:00", "noon", "{b:%Y-%m-%d %H:%M:%S}",
    "{b:%B %Y}", "since {b:%B %Y}", "last {b:%A}", "last year", "the past two years", "{b:%Y}-{a:%Y}", "{a:%m/%d/%Y}", "{a:%d/%m/%Y}",
    "31 February 2024", "0000-00-00", "9999-12-31", "0001-01-01", "the 1990s",
)  # fmt: skip
LENGTHS = ("", "", "three days", "two weeks", "six months", "a quarter", "two years", "48 hours", "a decade", "0 days", "-3 days")
SIZES = (
    ("", ""), ("30% lower", "percent_less"), ("120% of usual", "percent_of_usual"), ("2.5 times the usual level", "times_usual"),
    ("65 units", "level"), ("down by 12", "change"), ("0.4 per week", "per_time"), ("3 per month", "per_time"), ("1e9 units", "level"),
    ("-40 units", "level"), ("0%", "percent_of_usual"), ("100% lower", "percent_less"), ("0 units", "level"), ("nan", "level"),
)  # fmt: skip
STATED = {
    "higher": (("40% higher", "percent_more"), ("2 times the usual level", "times_usual"), ("", "")),
    "lower": (("30% lower", "percent_less"), ("60% of usual", "percent_of_usual"), ("", "")),
    "level": (("65 units", "level"), ("48 units", "level")),
    "limit": (("55 units", "level"),),
    "readings_drift_up": (("0.4 per week", "per_time"), ("0.02 per hour", "per_time"), ("3 per year", "per_time")),
    "readings_drift_down": (("0.4 per week", "per_time"), ("2 per month", "per_time")),
}


def stamps(clock, count):
    if clock in MONTHS:
        every, end = MONTHS[clock], clock.endswith("_end")
        first = 2005 * 12 if every < 12 else 1975 * 12
        out = []
        for i in range(count):
            year, month = divmod(first + every * i + (every - 1 if end else 0), 12)
            out.append(datetime(year, month + 1, calendar.monthrange(year, month + 1)[1] if end else 1))
        return out
    if clock == "working_day":
        days = (datetime(2023, 9, 1) + timedelta(days=i) for i in range(4 * count))
        return [d for d in days if d.weekday() < 5][:count]
    first, step = {
        "quarter_hour": (datetime(2024, 3, 4), timedelta(minutes=15)), "hour": (datetime(2024, 3, 4), timedelta(hours=1)),
        "day": (datetime(2023, 9, 1), timedelta(days=1)), "week": (datetime(2019, 1, 7), timedelta(weeks=1)),
        "week_end": (datetime(2019, 1, 13), timedelta(weeks=1)),
    }[clock]  # fmt: skip
    return [first + step * i for i in range(count)]


def readings(rng, n, how):
    h = [50 + 20 * math.sin(i / 3) + rng.uniform(-5, 5) for i in range(n)]
    gone = {
        "whole": [], "holes": rng.sample(range(n), max(1, n // 7)), "edges": [*range(max(1, n // 6)), n - 1],
        "a_run": range(n // 3, n // 3 + max(2, n // 5)), "three_readings": set(range(n)) - set(rng.sample(range(n), 3)),
        "zeros_and_holes": range(0, n, 3),
    }[how]  # fmt: skip
    if how == "zeros_and_holes":
        h = [0.0] * n
    return [float("nan") if i in set(gone) else v for i, v in enumerate(h)]


def forecaster(history, n):
    h = np.asarray(history, float)
    good = h[np.isfinite(h)]
    return (float(good[-8:].mean()) if len(good) else 0.0) + np.random.default_rng(0).normal(0, 1, (100, n))


def case(seed, clock, how, rules=None):
    """One made-up series, notes that are well formed and notes that are not, and three rounds of answers."""
    rng = random.Random(f"{seed}{clock}{how}")
    fine = clock in ("quarter_hour", "hour")
    n_past, n_future = rng.choice((48, 168, 400) if fine else (4, 9, 23, 60, 200)), rng.choice((4, 24, 48) if fine else (1, 2, 4, 12))
    ticks = stamps(clock, n_past + n_future)
    past, future = ticks[:n_past], ticks[n_past:]
    fmt = "%Y-%m-%d" if not fine and rng.random() < 0.5 else "%Y-%m-%d %H:%M:%S"
    show = lambda ts: tuple(t.strftime(fmt) for t in ts)
    series = Series("Northgate Depot", "parcel volume", "made up", "1 period", show(past), tuple(readings(rng, n_past, how)), show(future))
    ledger = Ledger(series, rules or Rules())
    words = [w.format(a=rng.choice(future), b=rng.choice(past[n_past // 2 :])) for w in WORDS]
    step, iso = ticks[-1] - ticks[-2], lambda t: t.strftime("%Y-%m-%d %H:%M:%S")
    common = {"subject_words": "Northgate Depot", "claim_words": "volume at Northgate Depot changes"}
    for _ in range(rng.randint(0, 4)):  # well formed, so that events are applied
        what = rng.choice(list(form.WHAT))
        if what.startswith("readings") or (what == "event" and rng.random() < 0.7):
            i = rng.randrange(n_past - 1)
            lo, hi = past[i], past[min(n_past - 1, i + rng.randint(0, max(1, n_past // 4)))] + step
        else:
            i = rng.randrange(n_future)
            lo, hi = future[i], future[min(n_future - 1, i + rng.randint(0, 3))] + step
            if rng.random() < 0.2:
                lo = past[rng.randrange(n_past // 2, n_past)]  # it began before the forecast
        size_words, means = rng.choice(STATED.get(what, (("", ""),)))
        fields = {**common, "what": what, "status": rng.choice(("happened", "scheduled")), "start_words": iso(lo), "size_words": size_words, "size_means": means}
        if rng.random() < 0.85:
            fields["end_words"] = iso(hi)
        elif rng.random() < 0.5:
            fields["length_words"] = rng.choice(("permanently", "from now on", "three days", "two weeks", "six months"))
        for origin in rng.sample("pqr", rng.randint(1, 3)):
            ledger.add(form.Note(origin=origin, **fields))
    for _ in range(rng.randint(0, 6)):  # whatever an assistant might copy
        size_words, means = rng.choice(SIZES)
        fields = {
            **common, "subject_words": rng.choice(("Northgate Depot", "the depot", "Northgate")), "what": rng.choice(list(form.WHAT)),
            "status": rng.choice(("happened", "scheduled", "possible")), "start_words": rng.choice(words), "end_words": rng.choice(words),
            "length_words": rng.choice(LENGTHS), "text_date_words": rng.choice([*words, "", ""]), "size_words": size_words, "size_means": means,
        }  # fmt: skip
        for origin in rng.sample("abc", rng.randint(1, 3)):
            ledger.add(form.Note(origin=origin, **fields))
    base, applied = forecaster(series.history, n_future), 0
    for round_ in range(3):
        events = ledger.events()
        paths = ledger.forecast(forecaster, events)
        assert paths.shape == base.shape and np.isfinite(paths).all(), (seed, clock, how)
        applied += sum(e.status == "applied" for e in events)
        [e.summary() for e in events], ledger.unused()
        for q in ledger.questions(limit=ledger.rules.asks):
            reply = rng.choice(("yes", "no", "partly", "unsure", "yes"))
            more = {}
            if reply in ("partly", "no") and rng.random() < 0.7:
                more = {"start_words": rng.choice(words), "end_words": rng.choice(words), "size_words": rng.choice(SIZES)[0], "what": rng.choice(list(form.WHAT))}
            ledger.add(form.Note(subject_words="Northgate Depot", answers=q["id"], reply=reply, origin=f"answer{round_}", status="happened", **more))
    return applied


class OtherClocksTest(unittest.TestCase):
    def test_every_clock_and_every_kind_of_hole_gives_a_finite_forecast_and_no_warning(self):
        applied = {clock: 0 for clock in CLOCKS}
        with warnings.catch_warnings():
            warnings.simplefilter("error")  # a statistic taken over a stretch with no reading would warn
            for clock in CLOCKS:
                for how in HISTORIES:
                    for seed in range(6):
                        applied[clock] += case(seed, clock, how, Rules(weigh=True, settled=True, when=True) if seed == 5 else None)
        self.assertTrue(all(applied.values()), applied)  # the cases do reach the code that changes a forecast

    def test_a_stop_said_to_be_under_way_is_not_refuted_by_readings_that_are_missing(self):
        past, future = stamps("month", 24), stamps("month", 30)[24:]
        show = lambda ts: tuple(t.strftime("%Y-%m-%d") for t in ts)
        history = [40.0] * 21 + [float("nan")] * 3
        claim = {"subject_words": "Northgate Depot", "what": "stops", "status": "happened", "start_words": "2006-10-01", "length_words": "permanently"}
        for values, status in ((history, "applied"), ([40.0] * 24, "refuted by the history")):
            ledger = Ledger(Series("Northgate Depot", "parcel volume", "made up", "1 period", show(past), tuple(values), show(future)))
            for origin in "ab":
                ledger.add(form.Note(origin=origin, **claim))
            (event,) = [e for e in ledger.events() if e.family == "forward"]
            self.assertEqual(event.status, status)

    def test_a_level_stated_for_a_month_lands_on_the_reading_that_closes_it(self):
        past, future = stamps("month_end", 36), stamps("month_end", 42)[36:]
        show = lambda ts: tuple(t.strftime("%Y-%m-%d") for t in ts)
        history = [float("nan") if i % 5 == 0 else 50.0 for i in range(36)]
        ledger = Ledger(Series("Northgate Depot", "parcel volume", "made up", "1 period", show(past), tuple(history), show(future)))
        for origin in "ab":
            ledger.add(form.Note(origin=origin, subject_words="Northgate Depot", what="level", status="scheduled", start_words="March 2008", size_words="65 units", size_means="level"))
        paths = ledger.forecast(forecaster)
        self.assertEqual(show(future)[2], "2008-03-31")
        self.assertAlmostEqual(float(np.median(paths[:, 2])), 65.0, delta=0.5)  # the paths keep their spread around the stated level
        self.assertTrue(np.all(np.abs(paths[:, [0, 1, 3, 4, 5]] - 50.0) < 6))


if __name__ == "__main__":
    unittest.main()
