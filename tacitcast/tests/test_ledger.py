"""The ledger: when a note is kept, how texts are joined, and what changes in the forecast."""

import unittest
from dataclasses import replace
from datetime import datetime, timedelta

import numpy as np

from loop import form
from loop.ledger import Ledger, Rules, named
from loop.types import Series

DEFAULT = Rules()
WINDOW = {"start_words": "2024-03-18 09:00:00", "end_words": "2024-03-18 12:00:00"}


def stamps(first, count, step, fmt="%Y-%m-%d %H:%M:%S"):
    return tuple((first + step * i).strftime(fmt) for i in range(count))


def hourly(history=None, entity="Sentinel-P12"):
    past = stamps(datetime(2024, 3, 11), 168, timedelta(hours=1))
    future = stamps(datetime(2024, 3, 18), 24, timedelta(hours=1))
    return Series(entity, "occupancy rate", "test", "1 hour", past, tuple(history or [10.0] * 168), future)


def daily(history=None, entity="Kiosk-Sigma-9"):
    past = stamps(datetime(1996, 9, 1), 73, timedelta(days=1))
    future = stamps(datetime(1996, 11, 13), 56, timedelta(days=1))
    return Series(entity, "number of cash withdrawals", "test", "1 day", past, tuple(history or [10.0] * 73), future)


def weekly(history=None, entity="Sentinel-P12"):
    past = stamps(datetime(2024, 3, 11) - timedelta(weeks=29), 30, timedelta(weeks=1))
    future = stamps(datetime(2024, 3, 18), 8, timedelta(weeks=1))
    return Series(entity, "occupancy rate", "test", "7 days", past, tuple(history or [10.0] * 30), future)


def flat(history, n):
    return np.full((5, n), 10.0)


def note(ledger, origin, **fields):
    return form.Note(**{"subject_words": ledger.series.entity, "status": "happened", "origin": origin, **fields})


def feed(ledger, origins, **fields):
    for origin in origins:
        ledger.add(note(ledger, origin, **fields))


def forward(ledger):
    return [e for e in ledger.events() if e.family == "forward"]


def past(ledger):
    return [e for e in ledger.events() if e.family == "past"]


class LedgerTest(unittest.TestCase):
    def test_one_text_is_not_enough(self):
        ledger = Ledger(hourly())
        self.assertIsNone(ledger.add(note(ledger, "a", what="stops", **WINDOW)))
        (event,) = forward(ledger)
        self.assertEqual(event.status, "unconfirmed")
        self.assertEqual((event.weights, event.belief), ({}, 0.0))
        (question,) = ledger.questions()
        self.assertEqual(question["missing"], "confirmation")
        self.assertTrue(np.all(ledger.forecast(flat) == 10.0))
        ledger.add(note(ledger, "b", what="stops", **WINDOW))
        (event,) = forward(ledger)
        self.assertEqual(event.status, "applied")
        self.assertEqual(set(event.weights), {9, 10, 11})
        x = ledger.forecast(flat)
        expected = np.full((5, 24), 10.0)
        expected[:, 9:12] = 0.0
        self.assertTrue(np.array_equal(x, expected))

    def test_the_same_text_counts_once(self):
        ledger = Ledger(hourly())
        feed(ledger, ["a", "a"], what="stops", **WINDOW)
        (event,) = forward(ledger)
        self.assertEqual(event.status, "unconfirmed")

    def test_a_note_about_another_subject_is_set_aside(self):
        ledger = Ledger(hourly())
        reason = ledger.add(form.Note(subject_words="Sentinel-P14", what="stops", status="happened", origin="a", **WINDOW))
        self.assertEqual(reason, "about another subject")

    def test_names_match_by_the_words_that_name_the_series(self):
        entity = "Arterial Segment ID-4822 (The Cedar Glen Overpass)"
        self.assertTrue(named(entity, "the Cedar Glen Overpass"))
        self.assertTrue(named(entity, "Arterial Segment ID-4822"))
        self.assertFalse(named(entity, "Segment R7"))
        self.assertTrue(named("Apex-Module Gen 2", "second-generation Apex module"))
        self.assertFalse(named("Ardentia Data Center Hub", "Ardentia City"))

    def test_only_what_is_stated_as_happening_counts_as_a_witness(self):
        for status, rules in (("possible", Rules(maybe=False)), ("cancelled", DEFAULT), ("", DEFAULT)):
            with self.subTest(status=status):
                ledger = Ledger(hourly(), rules)
                reason = ledger.add(form.Note(subject_words="Sentinel-P12", what="stops", status=status, origin="a", **WINDOW))
                self.assertEqual(reason, "not stated as happening")

    def test_a_note_that_names_another_series_id_is_not_for_this_record(self):
        ledger = Ledger(hourly())
        mine = form.Note(series="S1", subject_words="Sentinel-P12", what="stops", status="scheduled", origin="a", **WINDOW)
        self.assertEqual(ledger.add(replace(mine, series="S2")), "for another tracked series")
        self.assertEqual(ledger.add(replace(mine, series="S2", answers="F177", reply="yes")), "for another tracked series")
        self.assertFalse(ledger.pieces or ledger.answers)
        self.assertIsNone(ledger.add(mine))
        self.assertIsNone(ledger.add(replace(mine, series="", origin="b")))  # an assistant that left the id out
        self.assertEqual(len(ledger.pieces), 2)
        other = Ledger(hourly(), key="S2")
        self.assertEqual(other.add(mine), "for another tracked series")

    def test_another_period_is_set_aside(self):
        ledger = Ledger(hourly())
        reason = ledger.add(note(ledger, "a", what="stops", start_words="2023-01-05 09:00:00"))
        self.assertEqual(reason, "about another period, or its time cannot be read")

    def test_a_missing_year_and_a_clock_only_end_are_filled_in(self):
        ledger = Ledger(hourly())
        feed(ledger, ["a", "b"], what="stops", start_words="March 18 at 09:00", end_words="12:00")
        (event,) = forward(ledger)
        self.assertEqual(event.status, "applied")
        self.assertEqual(event.start, datetime(2024, 3, 18, 9))
        self.assertEqual(event.end, datetime(2024, 3, 18, 12))

    def test_a_clock_time_takes_its_date_from_the_text_date(self):
        ledger = Ledger(hourly())
        feed(ledger, ["a", "b"], what="stops", start_words="09:00", end_words="12:00", text_date_words="March 18, 2024")
        (event,) = forward(ledger)
        self.assertEqual(event.status, "applied")
        self.assertEqual(event.start, datetime(2024, 3, 18, 9))

    def test_a_clock_time_takes_its_date_from_the_assistants_reading(self):
        ledger = Ledger(hourly())
        feed(ledger, ["a", "b"], what="stops", start_words="09:00", end_words="12:00", start="2024-03-18T09:00:00")
        (event,) = forward(ledger)
        self.assertEqual(event.status, "applied")
        self.assertEqual(event.start, datetime(2024, 3, 18, 9))

    def test_a_clock_time_takes_its_date_from_another_text_naming_the_day(self):
        ledger = Ledger(hourly())
        feed(ledger, ["a", "b"], what="stops", start_words="09:00", end_words="12:00")
        ledger.add(note(ledger, "c", what="event", start_words="March 18, 2024"))
        self.assertIn(datetime(2024, 3, 18, 9), [e.start for e in forward(ledger)])

    def test_a_direction_must_be_clear(self):
        ledger = Ledger(hourly())
        up = {"what": "higher", "size_words": "4 times the usual level", "size_means": "times_usual", **WINDOW}
        down = {"what": "lower", "size_words": "0.5 times the usual level", "size_means": "times_usual", **WINDOW}
        feed(ledger, ["a", "b"], **up)
        feed(ledger, ["c"], **down)
        event = next(e for e in forward(ledger) if e.start == datetime(2024, 3, 18, 9))
        self.assertEqual(event.status, "contested")
        self.assertFalse([e for e in forward(ledger) if e.status == "applied"])
        self.assertIn("choice", [q["missing"] for q in ledger.questions()])
        ledger = Ledger(hourly())
        feed(ledger, list("abcdef"), **up)
        feed(ledger, ["g"], **down)
        event = next(e for e in forward(ledger) if e.start == datetime(2024, 3, 18, 9))
        self.assertEqual(event.status, "applied")
        self.assertEqual(event.factor, 4.0)
        x = ledger.forecast(flat)
        self.assertTrue(np.all(x[:, 9:12] == 40.0))

    def test_a_size_is_joined_from_a_text_with_no_time(self):
        ledger = Ledger(hourly())
        feed(ledger, ["a", "b"], what="higher", **WINDOW)
        ledger.add(note(ledger, "c", what="higher", size_words="four times the standard baseline", size_means="times_usual"))
        (event,) = forward(ledger)
        self.assertEqual(event.status, "applied")
        self.assertEqual(event.factor, 4.0)

    def test_a_tolerance_band_is_not_a_size(self):
        ledger = Ledger(hourly())
        feed(ledger, ["a", "b"], what="lower", size_words="typical ±5% idle fluctuations", size=5.0, size_means="percent_of_usual", **WINDOW)
        (event,) = forward(ledger)
        self.assertNotEqual(event.status, "applied")
        self.assertIn("size", event.missing)
        self.assertIn("size", [q["missing"] for q in ledger.questions()])

    def test_a_level_named_for_a_whole_day_is_not_spread_over_its_hours(self):
        ledger = Ledger(hourly())
        feed(ledger, ["a", "b"], what="level", start_words="2024-03-18", size_words="12", size_means="level")
        (event,) = forward(ledger)
        self.assertNotEqual(event.status, "applied")
        self.assertIn("hours", event.missing)

    def test_a_vague_end_gives_way_to_a_stated_length(self):
        ledger = Ledger(daily())
        feed(
            ledger, ["a", "b"], what="higher", start_words="November 22", end_words="early December",
            length_words="eleven days", size_words="four times the standard baseline", size_means="times_usual",
        )
        (event,) = forward(ledger)
        self.assertEqual(event.status, "applied")
        self.assertEqual(event.start, datetime(1996, 11, 22))
        self.assertEqual(event.end, datetime(1996, 12, 3))
        self.assertEqual(len(event.weights), 11)

    def test_a_measured_drift_stands_against_plainer_texts(self):
        ledger = Ledger(hourly())
        start = "2024-03-12 00:00:00"
        feed(ledger, ["a"], what="readings_drift_up", start_words=start, size_words="0.5 units for every sixty minutes", size_means="per_time")
        feed(ledger, ["b", "c", "d"], what="readings_wrong", start_words=start)
        applied = [e for e in past(ledger) if e.status == "applied"]
        self.assertEqual(len(applied), 1)
        (event,) = applied
        self.assertEqual(event.what, "readings_drift_up")
        self.assertAlmostEqual(event.per_tick, 0.5)
        self.assertEqual(min(event.weights), 24)
        mended = ledger.mend(ledger.events())
        self.assertAlmostEqual(mended[24], 10.0 - 0.5)
        self.assertAlmostEqual(mended[25], 10.0 - 1.0)
        self.assertAlmostEqual(mended[23], 10.0)

    def test_the_history_decides_the_edge_reading_of_a_stated_fault(self):
        line = 200.0 - np.arange(168)
        for first, last, expected in ((21, 30, range(21, 31)), (20, 29, range(20, 30))):
            with self.subTest(jump=(first, last)):
                h = line.copy()
                h[first : last + 1] += 50.0
                series = hourly(list(h))
                ledger = Ledger(series)
                feed(ledger, ["a", "b"], what="readings_wrong", start_words=series.past[20], end_words=series.past[30])
                (event,) = past(ledger)
                self.assertEqual(event.status, "applied")
                self.assertEqual(set(event.weights), set(expected))
                mended = ledger.mend(ledger.events())
                self.assertLess(np.max(np.abs(mended - line)), 1e-6)

    def test_a_fault_over_half_the_history_is_capped(self):
        ledger = Ledger(hourly())
        feed(ledger, ["a", "b"], what="readings_wrong", start_words="2024-03-11 02:00:00", end_words="2024-03-16 00:00:00")
        (event,) = past(ledger)
        self.assertEqual(event.status, "capped")
        self.assertTrue(np.all(ledger.forecast(flat) == 10.0))

    def test_equal_rivals_cancel(self):
        ledger = Ledger(hourly())
        feed(ledger, ["a"], what="readings_wrong", start_words="2024-03-12 00:00:00", end_words="2024-03-12 10:00:00")
        feed(ledger, ["b"], what="readings_wrong", start_words="2024-03-12 05:00:00", end_words="2024-03-12 15:00:00")
        events = past(ledger)
        self.assertEqual(len(events), 2)
        for e in events:
            self.assertEqual(e.status, "tied")
            self.assertEqual(e.weights, {})

    def test_a_stop_said_to_have_begun_before_the_forecast_must_show_in_the_history(self):
        fields = {"what": "stops", "start_words": "2024-03-16 00:00:00", "end_words": "2024-03-18 12:00:00"}
        ledger = Ledger(hourly())
        feed(ledger, ["a", "b"], **fields)
        (event,) = forward(ledger)
        self.assertEqual(event.status, "refuted by the history")
        self.assertTrue(np.all(ledger.forecast(flat) == 10.0))
        ledger = Ledger(hourly([10.0] * 120 + [0.0] * 48))
        feed(ledger, ["a", "b"], **fields)
        (event,) = forward(ledger)
        self.assertEqual(event.status, "applied")
        self.assertEqual(set(event.weights), set(range(12)))
        self.assertEqual(set(event.mask), set(range(120, 168)))

    def test_a_start_on_another_events_end_is_that_end_restated(self):
        ledger = Ledger(hourly())
        feed(ledger, ["a", "b", "c"], what="stops", **WINDOW)
        feed(ledger, ["d", "e"], what="stops", start_words="2024-03-18 12:00:00", end_words="2024-03-18 15:00:00")
        by_start = {e.start: e for e in forward(ledger)}
        self.assertEqual(by_start[datetime(2024, 3, 18, 9)].status, "applied")
        self.assertEqual(by_start[datetime(2024, 3, 18, 12)].status, "restates an end")
        x = ledger.forecast(flat)
        self.assertTrue(np.all(x[:, 12:15] == 10.0))

    def test_on_a_daily_clock_a_named_day_is_exact(self):
        ledger = Ledger(daily())
        feed(ledger, ["a", "b"], what="stops", start_words="December 25, 1996")
        (event,) = forward(ledger)
        self.assertEqual(event.status, "applied")
        self.assertEqual(len(event.weights), 1)
        (tick,) = event.weights
        self.assertEqual(ledger.series.future[tick], "1996-12-25 00:00:00")

    def test_a_short_event_keeps_its_share_of_a_long_tick(self):
        ledger = Ledger(weekly())
        feed(ledger, ["a", "b"], what="stops", start_words="2024-03-19 00:00:00", end_words="2024-03-21 00:00:00")
        (event,) = forward(ledger)
        self.assertEqual(event.status, "applied")
        self.assertEqual(len(event.weights), 1)
        (share,) = event.weights.values()
        self.assertAlmostEqual(share, 2 / 7)
        self.assertAlmostEqual(ledger.forecast(flat)[0, 0], 10.0 * (1 - 2 / 7))

    def test_with_votes_off_a_single_text_is_applied(self):
        ledger = Ledger(hourly(), Rules(votes=False))
        ledger.add(note(ledger, "a", what="stops", **WINDOW))
        (event,) = forward(ledger)
        self.assertEqual(event.status, "applied")


def many(history, n):
    return np.full((100, n), 10.0)


HALF = Rules(belief=0.5)


class BeliefTest(unittest.TestCase):
    def test_one_witness_changes_half_the_paths_and_is_still_asked_about(self):
        ledger = Ledger(hourly(), HALF)
        ledger.add(note(ledger, "a", what="stops", **WINDOW))
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.belief, set(event.weights)), ("unconfirmed", 0.5, {9, 10, 11}))
        x = ledger.forecast(many)
        stopped = np.all(x[:, 9:12] == 0.0, axis=1)
        self.assertEqual(int(stopped.sum()), 50)
        self.assertTrue(np.all(x[~stopped] == 10.0))
        self.assertTrue(np.all(np.delete(x, [9, 10, 11], axis=1) == 10.0))
        self.assertTrue(np.array_equal(x, ledger.forecast(many)))
        (question,) = ledger.questions()
        self.assertEqual(question["missing"], "confirmation")

    def test_a_second_witness_or_the_persons_yes_changes_every_path(self):
        for confirm in ("text", "person"):
            with self.subTest(confirm=confirm):
                ledger = Ledger(hourly(), HALF)
                ledger.add(note(ledger, "a", what="stops", **WINDOW))
                if confirm == "text":
                    ledger.add(note(ledger, "b", what="stops", **WINDOW))
                else:
                    (q,) = ledger.questions()
                    ledger.answer(q["id"], reply="yes")
                (event,) = forward(ledger)
                self.assertEqual((event.status, event.belief), ("applied", 1.0))
                self.assertTrue(np.all(ledger.forecast(many)[:, 9:12] == 0.0))

    def test_a_no_takes_the_half_away(self):
        ledger = Ledger(hourly(), HALF)
        ledger.add(note(ledger, "a", what="stops", **WINDOW))
        (q,) = ledger.questions()
        ledger.answer(q["id"], reply="no")
        self.assertTrue(np.all(ledger.forecast(many) == 10.0))

    def test_two_single_claims_draw_different_paths(self):
        ledger = Ledger(hourly(), HALF)
        ledger.add(note(ledger, "a", what="stops", **WINDOW))
        later = {"start_words": "2024-03-18 15:00:00", "end_words": "2024-03-18 16:00:00"}
        ledger.add(note(ledger, "b", what="stops", **later))
        x = ledger.forecast(many)
        first, second = np.all(x[:, 9:12] == 0.0, axis=1), x[:, 15] == 0.0
        self.assertEqual((int(first.sum()), int(second.sum())), (50, 50))
        self.assertFalse(np.array_equal(first, second))

    def test_half_is_never_worse_than_a_quarter_of_the_full_error(self):
        # Two-point forecasts under CRPS: a share p of the paths at 0 and the rest at d, truth at 0 or at d.
        d = 10.0

        def crps(paths, truth):
            return np.mean(np.abs(paths - truth)) - 0.5 * np.mean(np.abs(paths[:, None] - paths[None, :]))

        half = np.array([0.0] * 50 + [d] * 50)
        for truth in (0.0, d):
            self.assertAlmostEqual(crps(half, truth), d / 4)
        self.assertAlmostEqual(crps(np.full(100, d), 0.0), d)  # ignoring a true claim
        self.assertAlmostEqual(crps(np.zeros(100), d), d)  # obeying a false one


class AnswerTest(unittest.TestCase):
    def fault(self, rules=DEFAULT):
        series = hourly(level(range(100, 106), 0.0))
        ledger = Ledger(series, rules)
        ledger.add(note(ledger, "a", what="readings_wrong", start_words=series.past[100], end_words=series.past[106]))
        (event,) = past(ledger)
        self.assertEqual(event.status, "applied")
        (q,) = [q for q in ledger.questions() if q["id"] == event.key]
        return ledger, q

    def test_a_fault_the_person_calls_a_real_closure_stays_out_of_what_the_forecaster_learns_from(self):
        ledger, q = self.fault()
        ledger.add(note(ledger, "answer", answers=q["id"], reply="no", what="stops"))
        found = {(e.what, e.status) for e in past(ledger)}
        self.assertEqual(found, {("readings_wrong", "denied by the person"), ("stops", "applied")})
        (real,) = [e for e in past(ledger) if e.what == "stops"]
        self.assertEqual(set(real.weights), set(range(100, 106)))
        self.assertTrue(np.all(ledger.mend(ledger.events())[100:106] > 5.0))

    def test_without_that_rule_the_denial_drops_the_stretch_back_in(self):
        ledger, q = self.fault(Rules(real=False))
        ledger.add(note(ledger, "answer", answers=q["id"], reply="no", what="stops"))
        self.assertEqual([(e.what, e.status) for e in past(ledger)], [("readings_wrong", "denied by the person")])

    def test_a_real_event_the_history_does_not_show_changes_nothing(self):
        series = hourly()
        ledger = Ledger(series)
        ledger.add(note(ledger, "a", what="readings_wrong", start_words=series.past[100], end_words=series.past[106]))
        (q,) = ledger.questions()
        ledger.add(note(ledger, "answer", answers=q["id"], reply="no", what="lower"))
        self.assertFalse([e for e in ledger.events() if e.status == "applied"])

    def test_a_no_that_restates_only_the_window_confirms_nothing(self):
        for rules, status in ((Rules(), "denied by the person"), (Rules(restated=False), "applied")):
            with self.subTest(restated=rules.restated):
                ledger = Ledger(hourly(), rules)
                ledger.add(note(ledger, "a", what="stops", **WINDOW))
                (q,) = ledger.questions()
                ledger.add(note(ledger, "answer", answers=q["id"], reply="no", what="event", **WINDOW))
                (event,) = forward(ledger)
                self.assertEqual(event.status, status)

    def test_a_no_that_restates_the_kind_is_a_correction_where_no_is_the_only_way_to_correct(self):
        ledger = Ledger(hourly(), Rules(parts=False))
        ledger.add(note(ledger, "a", what="stops", **WINDOW))
        (q,) = ledger.questions()
        ledger.add(note(ledger, "answer", answers=q["id"], reply="no", what="stops", **WINDOW))
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.said), ("applied", "corrected"))


class SpanTest(unittest.TestCase):
    def one(self, rules=DEFAULT, **fields):
        ledger = Ledger(daily(), rules)
        feed(ledger, ["a", "b"], what="lower", status="scheduled", **fields)
        return ledger, ledger.pieces

    def test_a_lasting_word_makes_the_event_run_past_the_forecast(self):
        fields = {"start_words": "November 20, 1996", "length_words": "permanently"}
        ledger, (piece, _) = self.one(**fields)
        self.assertEqual(piece.start, datetime(1996, 11, 20))
        self.assertEqual(piece.end, ledger.hi)
        self.assertTrue(piece.lasting)
        ledger, (piece, _) = self.one(Rules(spans=False), **fields)
        self.assertEqual((piece.start, piece.end), (datetime(1996, 11, 20), datetime(1996, 11, 21)))
        self.assertFalse(piece.lasting)

    def test_the_words_right_after_the_time_can_say_it_lasts(self):
        claim = "Reduced hours from November 20, 1996 onwards."
        ledger, (piece, _) = self.one(start_words="November 20, 1996", claim_words=claim)
        self.assertEqual(piece.end, ledger.hi)
        self.assertTrue(piece.lasting)

    def test_from_a_day_with_no_end_is_a_start_not_one_day(self):
        _, (piece, _) = self.one(start_words="from November 20, 1996")
        self.assertEqual(piece.start, datetime(1996, 11, 20))
        self.assertIsNone(piece.end)
        self.assertIsNone(piece.day)
        _, (piece, _) = self.one(Rules(spans=False), start_words="from November 20, 1996")
        self.assertEqual((piece.start, piece.end), (datetime(1996, 11, 20), datetime(1996, 11, 21)))

    def test_a_stated_end_still_decides(self):
        for rules in (Rules(), Rules(spans=False)):
            with self.subTest(spans=rules.spans):
                _, (piece, _) = self.one(rules, start_words="from November 20, 1996", end_words="November 25, 1996")
                self.assertEqual((piece.start, piece.end), (datetime(1996, 11, 20), datetime(1996, 11, 26)))

    def test_a_range_that_shares_its_month_inside_the_start_words(self):
        _, (piece, _) = self.one(start_words="19 to 28 November 1996")
        self.assertEqual((piece.start, piece.end), (datetime(1996, 11, 19), datetime(1996, 11, 29)))
        _, (piece, _) = self.one(Rules(spans=False), start_words="19 to 28 November 1996")
        self.assertEqual(piece.start, datetime(1996, 11, 28))


class ShareTest(unittest.TestCase):
    def factor(self, rules=DEFAULT, **fields):
        ledger = Ledger(hourly(), rules)
        feed(ledger, ["a", "b"], what="lower", size_means="percent_of_usual", **WINDOW, **fields)
        (piece, _) = ledger.pieces
        return piece.factor

    def test_a_bare_share_filed_as_a_percentage_is_a_share(self):
        self.assertEqual(self.factor(size_words="a multiplier of 0.40"), 0.4)
        self.assertAlmostEqual(self.factor(Rules(shares=False), size_words="a multiplier of 0.40"), 0.004)
        self.assertAlmostEqual(self.factor(size_words="40%"), 0.4)
        self.assertAlmostEqual(self.factor(Rules(shares=False), size_words="40%"), 0.4)

    def test_a_spelled_share_is_read(self):
        words = "one-tenth of its standard baseline"
        self.assertAlmostEqual(self.factor(size_words=words), 0.1)
        self.assertAlmostEqual(self.factor(Rules(shares=False), size_words=words), 0.01)


def surge(history, first=100, last=106, rules=DEFAULT):
    series = hourly(history)
    ledger = Ledger(series, rules)
    ledger.add(note(ledger, "a", what="higher", start_words=series.past[first], end_words=(series.past + series.future)[last]))
    return ledger


def level(high=(), value=30.0):
    h = [10.0] * 168
    for i in high:
        h[i] = value
    return h


class OneOffTest(unittest.TestCase):
    def test_a_surge_wholly_in_the_past_that_the_history_shows_is_left_out(self):
        ledger = surge(level(range(100, 106)))
        (event,) = past(ledger)
        self.assertEqual((event.what, event.status), ("higher", "applied"))
        self.assertEqual(set(event.weights), set(range(100, 106)))
        mended = ledger.mend(ledger.events())
        self.assertTrue(np.all(np.abs(mended[100:106] - 10.0) <= 1.0))

    def test_when_readings_that_high_are_common_nothing_is_left_out(self):
        high = set(range(100, 106)) | set(range(0, 168, 5))
        ledger = surge(level(high))
        (event,) = past(ledger)
        self.assertEqual(event.status, "not unusual in the history")
        self.assertEqual(event.mask, ())
        self.assertTrue(np.array_equal(ledger.mend(ledger.events()), np.array(level(high))))

    def test_a_stretch_that_reaches_the_last_reading_cannot_be_checked(self):
        ledger = surge(level(range(162, 168)), 162, 168)
        (event,) = past(ledger)
        self.assertEqual(event.status, "cannot be checked against the history")

    def test_with_one_off_off_the_surge_makes_no_applied_event(self):
        ledger = surge(level(range(100, 106)), rules=Rules(one_off=False))
        self.assertFalse([e for e in ledger.events() if e.status == "applied"])

    def test_such_an_event_is_not_put_to_the_person(self):
        ledger = surge(level(range(100, 106)))
        (event,) = past(ledger)
        self.assertEqual(event.status, "applied")
        self.assertFalse([q for q in ledger.questions() if q["id"] == event.key or q["event"]["key"] == event.key])


def asked(**fields):
    ledger = Ledger(hourly())
    ledger.add(note(ledger, "a", what="stops", status="scheduled", **{**WINDOW, **fields}))
    (question,) = ledger.questions()
    return ledger, question


def applied(ledger):
    return [e for e in forward(ledger) if e.status == "applied"]


class AskingTest(unittest.TestCase):
    def test_one_text_about_the_forecast_window_becomes_a_question(self):
        ledger = Ledger(hourly())
        ledger.add(note(ledger, "a", what="stops", status="scheduled", **WINDOW))
        (event,) = forward(ledger)
        self.assertEqual(event.status, "unconfirmed")
        (q,) = ledger.questions()
        self.assertTrue({"id", "missing", "worth", "question"} <= set(q))
        self.assertIn("09:00", q["question"])
        ledger.answer(q["id"], reply="yes")
        (event,) = forward(ledger)
        self.assertEqual(event.status, "applied")

    def test_a_no_drops_the_claim_and_it_is_not_asked_again(self):
        ledger, q = asked()
        ledger.answer(q["id"], reply="no")
        self.assertFalse(applied(ledger))
        self.assertNotIn(q["id"], [x["id"] for x in ledger.questions()])

    def test_unsure_changes_nothing_and_is_not_asked_again(self):
        ledger, q = asked()
        ledger.answer(q["id"], reply="unsure")
        self.assertFalse(applied(ledger))
        self.assertNotIn(q["id"], [x["id"] for x in ledger.questions()])

    def test_the_questions_are_the_most_worth_first_and_can_be_limited(self):
        ledger = Ledger(hourly())
        ledger.add(note(ledger, "a", what="stops", status="scheduled", **WINDOW))
        later = {"start_words": "2024-03-18 15:00:00", "end_words": "2024-03-18 16:00:00"}
        ledger.add(note(ledger, "b", what="stops", status="scheduled", **later))
        found = ledger.questions()
        self.assertEqual(len(found), 2)
        self.assertGreater(found[0]["worth"], found[1]["worth"])
        self.assertEqual(ledger.questions(limit=1), found[:1])
        self.assertEqual(len(ledger.questions(limit=1)), 1)

    def test_an_answer_arrives_as_a_note_and_corrects_the_claim(self):
        ledger, q = asked()
        ledger.add(
            note(
                ledger, "answer", answers=q["id"], reply="no", what="lower", start_words="2024-03-18 09:00:00",
                end_words="2024-03-18 11:00:00", size_words="0.40 times the usual level", size_means="times_usual",
            )
        )
        (event,) = applied(ledger)
        self.assertEqual((event.what, event.factor, event.end), ("lower", 0.4, datetime(2024, 3, 18, 11)))

    def test_an_answer_that_names_another_start_denies_the_claim_as_asked(self):
        ledger, q = asked()
        ledger.add(note(ledger, "answer", answers=q["id"], reply="no", what="lower", start_words="2024-03-18 15:00:00"))
        self.assertFalse(applied(ledger))


THREE_DAYS = {
    "what": "lower", "status": "scheduled", "start_words": "1996-11-18", "end_words": "1996-11-20",
    "size_words": "0.4 times the usual level", "size_means": "times_usual",
}  # fmt: skip


def three_days(rules=DEFAULT):
    """One text says three days at 0.4 times the usual level, from Monday 18 November 1996."""
    ledger = Ledger(daily(), rules)
    ledger.add(note(ledger, "a", **THREE_DAYS))
    (question,) = ledger.questions()
    return ledger, question


class PartsTest(unittest.TestCase):
    """An answer has a word and fields. Round 6: "partly" exists, and only a no can deny."""

    def after(self, rules=DEFAULT, **fields):
        ledger, q = three_days(rules)
        ledger.add(note(ledger, "answer", answers=q["id"], **fields))
        (event,) = forward(ledger)
        return event

    def test_partly_with_one_named_day_limits_the_claim_to_that_day(self):
        for words in ({}, {"end_words": "that Monday"}, {"length_words": "that Monday"}, {"end_words": "Monday 1996-11-18"}):
            with self.subTest(words=words):
                event = self.after(reply="partly", what="lower", start_words="Monday 1996-11-18", **words)
                self.assertEqual((event.status, event.said), ("applied", "corrected"))
                self.assertEqual((event.start, event.end), (datetime(1996, 11, 18), datetime(1996, 11, 19)))
                self.assertEqual(event.factor, 0.4)

    def test_on_an_hourly_clock_too(self):
        ledger = Ledger(hourly())
        ledger.add(note(ledger, "a", what="lower", status="scheduled", size_words="0.4 times the usual", size_means="times_usual", **WINDOW))
        (q,) = ledger.questions()
        ledger.add(note(ledger, "answer", answers=q["id"], reply="partly", what="lower", start_words="2024-03-18 09:00:00", end_words="2024-03-18 10:00:00"))
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.end), ("applied", datetime(2024, 3, 18, 10)))

    def test_a_yes_that_names_the_start_day_changes_no_end(self):
        event = self.after(reply="yes", what="lower", start_words="Monday 1996-11-18")
        self.assertEqual((event.status, event.end), ("applied", datetime(1996, 11, 21)))

    def test_partly_with_nothing_told_settles_nothing_and_is_not_asked_again(self):
        ledger, q = three_days()
        ledger.add(note(ledger, "answer", answers=q["id"], reply="partly"))
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.said), ("unconfirmed", "unsure"))
        self.assertFalse(ledger.questions())

    def test_partly_with_another_size_takes_the_size(self):
        event = self.after(reply="partly", size_words="0.7 times the usual level", size_means="times_usual")
        self.assertEqual((event.status, event.said, event.factor), ("applied", "corrected", 0.7))
        self.assertEqual(event.end, datetime(1996, 11, 21))

    def test_without_the_rule_partly_is_no_reply_at_all(self):
        event = self.after(Rules(parts=False), reply="partly")
        self.assertEqual(event.status, "unconfirmed")

    def test_a_bare_no_denies_whatever_else_the_question_asked(self):
        for rules, status in ((Rules(), "denied by the person"), (Rules(parts=False), "open")):
            with self.subTest(parts=rules.parts):
                ledger = Ledger(hourly(), rules)
                ledger.add(note(ledger, "a", what="lower", status="scheduled", **WINDOW))
                (q,) = ledger.questions()
                self.assertEqual(q["missing"], "size")
                ledger.add(note(ledger, "answer", answers=q["id"], reply="no"))
                (event,) = forward(ledger)
                self.assertEqual(event.status, status)

    def test_a_no_that_restates_the_kind_gives_details_and_no_confirmation(self):
        ledger = Ledger(hourly())
        ledger.add(note(ledger, "a", what="stops", **WINDOW))
        (q,) = ledger.questions()
        ledger.add(note(ledger, "answer", answers=q["id"], reply="no", what="stops", start_words="2024-03-18 09:00:00", end_words="2024-03-18 11:00:00"))
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.said, event.end), ("unconfirmed", "corrected", datetime(2024, 3, 18, 11)))

    def test_only_a_no_can_deny_a_claim_about_what_is_ahead(self):
        for reply, texts, status in (
            ("partly", 1, "unconfirmed"), ("yes", 1, "unconfirmed"), ("partly", 2, "applied"), ("yes", 2, "applied"),
            ("no", 1, "denied by the person"), ("no", 2, "denied by the person"),
        ):  # fmt: skip
            with self.subTest(reply=reply, texts=texts):
                ledger = Ledger(hourly())
                feed(ledger, ["a", "b"][:texts], what="stops", **WINDOW)
                (q,) = ledger.questions()
                ledger.add(note(ledger, "answer", answers=q["id"], reply=reply, what="readings_wrong", **WINDOW))
                (event,) = forward(ledger)
                self.assertEqual(event.status, status)

    def test_an_answer_whose_end_runs_into_the_next_claim_keeps_the_end_that_was_asked(self):
        for rules, end in ((Rules(), 10), (Rules(parts=False), 12)):
            with self.subTest(parts=rules.parts):
                ledger = Ledger(hourly(), rules)
                ledger.add(note(ledger, "a", what="stops", start_words="2024-03-18 09:00:00", end_words="2024-03-18 10:00:00"))
                feed(ledger, ["b", "c"], what="stops", start_words="2024-03-18 11:00:00", end_words="2024-03-18 12:00:00")
                first = ledger.questions()[0]
                self.assertEqual(first["missing"], "confirmation")
                ledger.add(
                    note(
                        ledger, "answer", answers=first["id"], reply="partly" if rules.parts else "no", what="stops",
                        start_words="2024-03-18 09:00:00", end_words="2024-03-18 12:00:00",
                    )
                )
                event = next(e for e in forward(ledger) if e.key == first["id"])
                self.assertEqual(event.end, datetime(2024, 3, 18, end))

    def test_a_range_copied_into_the_end_field_ends_where_the_range_ends(self):
        ledger = Ledger(hourly())
        ledger.add(note(ledger, "a", what="stops", **WINDOW))
        (q,) = ledger.questions()
        spoken = "between 09:00 and 10:00 on 2024-03-18"
        ledger.add(
            note(
                ledger, "answer", answers=q["id"], reply="no", what="higher", start_words=spoken, end_words=spoken,
                size_words="four times the usual", size_means="times_usual",
            )
        )
        (event,) = forward(ledger)
        self.assertEqual((event.what, event.factor, event.status), ("higher", 4.0, "applied"))
        self.assertEqual((event.start, event.end), (datetime(2024, 3, 18, 9), datetime(2024, 3, 18, 10)))

    def test_two_overlapping_claims_the_person_confirmed_are_not_rivals(self):
        wide = {"start_words": "1996-11-18", "end_words": "1996-11-24"}
        last = {"start_words": "1996-11-24", "end_words": "1996-11-24"}
        size = {"size_words": "3 times the usual level", "size_means": "times_usual"}
        for rules, statuses in ((Rules(), {"applied", "outside"}), (Rules(parts=False), {"tied"})):
            with self.subTest(parts=rules.parts):
                ledger = Ledger(daily(), rules)
                ledger.add(note(ledger, "a", what="higher", status="scheduled", **wide, **size))
                ledger.add(note(ledger, "b", what="higher", status="scheduled", **last, **size))
                self.assertEqual({e.status for e in forward(ledger)}, {"tied"})
                for e in forward(ledger):
                    ledger.answer(e.key, reply="yes")
                self.assertEqual({e.status for e in forward(ledger)}, statuses)


def tie(high=range(100, 106), rules=DEFAULT):
    """Two texts, one against one: a surge over six readings, or over sixteen that hold those six."""
    series = hourly(level(high))
    ledger = Ledger(series, rules)
    ledger.add(note(ledger, "a", what="higher", start_words=series.past[100], end_words=series.past[106]))
    ledger.add(note(ledger, "b", what="higher", start_words=series.past[96], end_words=series.past[112]))
    return ledger


class ArbiterTest(unittest.TestCase):
    def test_the_readings_settle_a_tie_between_texts_about_the_past(self):
        by = {e.key: e for e in tie().events()}
        self.assertEqual((by["F100"].status, by["F96"].status), ("applied", "tied"))
        self.assertIn("tie between texts settled by the history", by["F100"].how)
        self.assertEqual(set(by["F100"].weights), set(range(100, 106)))

    def test_a_tie_the_readings_do_not_settle_changes_nothing(self):
        for high in ((), range(96, 112)):
            with self.subTest(high=len(high)):
                ledger = tie(high)
                self.assertEqual({e.status for e in ledger.events()}, {"tied"})
                self.assertTrue(np.array_equal(ledger.mend(ledger.events()), np.array(level(high))))

    def test_such_a_tie_is_shown_and_not_put_to_the_person(self):
        self.assertFalse(tie(()).questions())

    def test_without_the_rule_tied_claims_about_the_past_vanish(self):
        self.assertFalse(tie(rules=Rules(arbiter=False)).events())


def two_faults(rules=DEFAULT):
    series = hourly()
    ledger = Ledger(series, rules)
    ledger.add(note(ledger, "a", what="readings_wrong", start_words=series.past[20], end_words=series.past[30]))
    ledger.add(note(ledger, "b", what="readings_wrong", start_words=series.past[60], end_words=series.past[70]))
    return ledger


class WaryTest(unittest.TestCase):
    def test_one_text_may_state_a_fault(self):
        self.assertEqual([e.status for e in two_faults().events()], ["applied", "applied"])

    def test_after_the_person_denies_one_fault_another_lone_claim_waits_for_them(self):
        for rules, status, missing in ((Rules(), "unconfirmed", "confirmation"), (Rules(wary=False), "applied", "check")):
            with self.subTest(wary=rules.wary):
                ledger = two_faults(rules)
                ledger.answer("P20", reply="no")
                by = {e.key: e.status for e in ledger.events()}
                self.assertEqual(by, {"P20": "denied by the person", "P60": status})
                self.assertEqual([(q["id"], q["missing"]) for q in ledger.questions()], [("P60", missing)])

    def test_two_texts_still_carry_a_fault_after_a_denial(self):
        ledger = two_faults()
        ledger.add(note(ledger, "c", what="readings_wrong", start_words=ledger.series.past[60], end_words=ledger.series.past[70]))
        ledger.answer("P20", reply="no")
        self.assertEqual({e.key: e.status for e in ledger.events()}["P60"], "applied")


SIZED = {
    "what": "higher", "status": "scheduled", "claim_words": "it runs at five times the baseline",
    "size_words": "five times the baseline", "size_means": "times_usual",
}  # fmt: skip


ASKS_WHEN = Rules(when=True)


def sized(rules=ASKS_WHEN):
    """One text gives a size and no time at all."""
    ledger = Ledger(hourly(), rules)
    ledger.add(note(ledger, "a", **SIZED))
    return ledger


class WhenTest(unittest.TestCase):
    def test_a_size_with_no_time_and_nothing_else_on_record_is_asked_when(self):
        ledger = sized()
        self.assertFalse(ledger.events())
        (q,) = ledger.questions()
        self.assertEqual((q["id"], q["missing"]), ("W0", "when"))
        self.assertIn("5 times the usual level, but not when", q["question"])

    def test_the_answer_places_the_claim_and_stands_as_confirmed(self):
        ledger = sized()
        ledger.questions()
        ledger.add(note(ledger, "answer", answers="W0", reply="yes", what="higher", **WINDOW))
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.what, event.factor), ("applied", "higher", 5.0))
        self.assertEqual((event.start, event.end), (datetime(2024, 3, 18, 9), datetime(2024, 3, 18, 12)))
        self.assertFalse(ledger.questions())

    def test_a_no_or_a_shrug_leaves_nothing_and_it_is_not_asked_again(self):
        for reply in ("no", "unsure"):
            with self.subTest(reply=reply):
                ledger = sized()
                ledger.questions()
                ledger.add(note(ledger, "answer", answers="W0", reply=reply))
                self.assertFalse(ledger.events())
                self.assertFalse(ledger.questions())

    def test_it_is_not_asked_once_any_event_ahead_is_on_record(self):
        ledger = sized()
        ledger.add(note(ledger, "b", what="stops", status="scheduled", **WINDOW))
        self.assertEqual([q["missing"] for q in ledger.questions()], ["confirmation"])

    def test_it_is_not_asked_when_the_loose_texts_disagree(self):
        ledger = sized()
        ledger.add(note(ledger, "b", **{**SIZED, "what": "lower", "size_words": "half the baseline"}))
        self.assertFalse(ledger.questions())

    def test_the_rule_is_off_unless_asked_for(self):
        self.assertFalse(DEFAULT.when)
        self.assertFalse(sized(DEFAULT).questions())


AT_HALF = {"size_words": "0.5 times the usual", "size_means": "times_usual"}


def hedged(texts=("a",), rules=DEFAULT, **fields):
    """Texts that say the series may be lower from 09:00 to 12:00."""
    ledger = Ledger(hourly(), rules)
    feed(ledger, texts, **{"what": "lower", "status": "possible", **AT_HALF, **WINDOW, **fields})
    return ledger


class MaybeTest(unittest.TestCase):
    """A claim the text itself hedges is no witness. With a time of its own ahead, it is a question for the person."""

    def test_a_dated_hedged_claim_is_kept_and_changes_nothing(self):
        ledger = hedged()
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.support, event.hedged), ("unconfirmed", 0.0, True))
        self.assertTrue(event.summary()["hedged"])
        self.assertFalse(event.weights)

    def test_any_number_of_unsure_texts_is_still_no_witness(self):
        (event,) = forward(hedged(texts=("a", "b", "c")))
        self.assertEqual((event.status, event.support), ("unconfirmed", 0.0))

    def test_it_is_put_to_the_person_as_something_that_may_happen(self):
        ledger = hedged()
        (q,) = ledger.questions()
        self.assertEqual(q["missing"], "confirmation")
        self.assertIn("it may be that", q["question"])
        self.assertIn("Does that happen?", q["question"])

    def test_the_hedge_halves_what_the_question_is_worth(self):
        (maybe,) = hedged().questions()
        (plain,) = hedged(status="scheduled").questions()
        self.assertAlmostEqual(maybe["worth"], plain["worth"] / 2, places=3)

    def test_the_persons_yes_applies_it_and_their_no_removes_it(self):
        for reply, status in (("yes", "applied"), ("no", "denied by the person"), ("unsure", "unconfirmed")):
            with self.subTest(reply=reply):
                ledger = hedged()
                (q,) = ledger.questions()
                ledger.add(note(ledger, "answer", answers=q["id"], reply=reply))
                (event,) = forward(ledger)
                self.assertEqual(event.status, status)

    def test_without_a_start_and_an_end_ahead_a_hedged_claim_is_set_aside(self):
        ledger = Ledger(hourly())
        last_week = {"start_words": "2024-03-12 09:00:00", "end_words": "2024-03-12 12:00:00"}
        for name, fields in (
            ("no time", {"what": "lower"}),
            ("no end", {"what": "lower", "start_words": "2024-03-18 09:00:00"}),
            ("in the past", {"what": "lower", **last_week}),
            ("no direction", {"what": "event", **WINDOW}),
            ("a fault", {"what": "readings_wrong", **WINDOW}),
        ):
            with self.subTest(name):
                self.assertEqual(ledger.add(note(ledger, name, status="possible", **fields)), "not stated as happening")
        self.assertFalse(ledger.events())

    def test_it_must_name_the_series_like_any_note(self):
        ledger = Ledger(hourly())
        reason = ledger.add(form.Note(subject_words="Elsewhere", what="lower", status="possible", origin="a", **WINDOW))
        self.assertEqual(reason, "about another subject")

    def test_it_adds_nothing_to_a_claim_a_text_states(self):
        ledger = Ledger(hourly())
        ledger.add(note(ledger, "a", what="stops", status="scheduled", **WINDOW))
        ledger.add(note(ledger, "b", what="stops", status="possible", **WINDOW))
        (event,) = forward(ledger)
        self.assertEqual((event.support, event.hedged, event.texts), (1.0, False, ("a",)))

    def test_no_switch_lets_the_texts_alone_apply_it(self):
        for rules in (Rules(votes=False), Rules(belief=0.5), Rules(confirm=1.0)):
            with self.subTest(rules=rules):
                (event,) = forward(hedged(rules=rules, what="stops"))
                self.assertEqual((event.status, event.belief), ("unconfirmed", 0.0))
                self.assertFalse(event.weights)

    def test_a_named_day_on_a_finer_clock_is_that_day(self):
        (event,) = forward(hedged(start_words="2024-03-18", end_words=""))
        self.assertEqual((event.start, event.end), (datetime(2024, 3, 18), datetime(2024, 3, 19)))

    def test_with_the_rule_off_it_is_set_aside_as_before(self):
        self.assertFalse(hedged(rules=Rules(maybe=False)).events())

    def test_a_stretch_that_began_before_the_forecast_and_runs_into_it_is_kept(self):
        ledger = Ledger(daily())
        running = {"start_words": "1996-11-10", "end_words": "1996-11-20"}
        self.assertIsNone(ledger.add(note(ledger, "a", what="lower", status="possible", **running)))
        (event,) = ledger.events()
        self.assertEqual((event.family, event.hedged, event.since), ("forward", True, datetime(1996, 11, 10)))
        (q,) = ledger.questions()
        self.assertEqual(q["missing"], "size")
        self.assertIn("it may be that", q["question"])

    def test_a_stretch_that_is_over_or_has_no_end_is_set_aside(self):
        ledger = Ledger(daily())
        for name, times in (("over", {"start_words": "1996-11-01", "end_words": "1996-11-05"}), ("no end", {"start_words": "1996-11-10"})):
            with self.subTest(name):
                reason = ledger.add(note(ledger, name, what="lower", status="possible", **times))
                self.assertEqual(reason, "not stated as happening")

    def test_it_is_never_checked_against_the_history_as_a_past_event(self):
        ledger = Ledger(daily())
        ledger.add(note(ledger, "a", what="stops", status="scheduled", start_words="1996-11-13", end_words="1996-11-15"))
        ledger.add(note(ledger, "b", what="lower", status="possible", start_words="1996-11-10", end_words="1996-11-20"))
        self.assertEqual([(e.family, e.hedged, e.texts) for e in ledger.events()], [("forward", False, ("a",))])

    def test_unsure_texts_that_disagree_make_one_question_at_half_its_worth(self):
        later = {"start_words": "2024-03-18 10:00:00", "end_words": "2024-03-18 14:00:00"}
        worth = {}
        for status in ("possible", "scheduled"):
            ledger = Ledger(hourly())
            ledger.add(note(ledger, "a", what="stops", status=status, **WINDOW))
            ledger.add(note(ledger, "b", what="stops", status=status, **later))
            self.assertEqual({e.status for e in ledger.events()}, {"tied"})
            (q,) = ledger.questions()
            self.assertEqual(q["missing"], "choice")
            worth[status] = q["worth"]
        self.assertAlmostEqual(worth["possible"], worth["scheduled"] / 2, places=3)


if __name__ == "__main__":
    unittest.main()
