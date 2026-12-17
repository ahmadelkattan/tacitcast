"""What a note, an answer or a clock may hold without breaking the record, and what each is then read as.

Most of these come from two reviews made before the configuration was frozen. Each test states one case.
"""

import json
import os
import subprocess
import sys
import unittest
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

from loop import amount, form, when
from loop.ledger import Ledger, Rules, named
from loop.types import Series
from tests.test_ledger import WINDOW, daily, feed, flat, forward, hourly, note, past, stamps

ROOT = Path(__file__).resolve().parents[1]
DAY, HOUR = timedelta(days=1), timedelta(hours=1)


def series(past_stamps, future_stamps, history=None, entity="Sentinel-P12"):
    return Series(entity, "occupancy rate", "test", "1 day", tuple(past_stamps), tuple(history or [10.0] * len(past_stamps)), tuple(future_stamps))


class SizeWordsTest(unittest.TestCase):
    def test_a_decimal_comma_is_a_decimal(self):
        (a,) = amount.read("40,5% lower")
        self.assertEqual((a.value, a.means), (40.5, "percent_down"))
        self.assertEqual(amount.read("2,5x normal")[0].value, 2.5)
        self.assertEqual(amount.read("about 1,500 units")[0].value, 1500.0)

    def test_percentage_points_are_not_a_percent_of_the_level(self):
        self.assertEqual(amount.read("5 percentage points higher")[0].means, "points")
        ledger = Ledger(hourly())
        ledger.add(note(ledger, "a", what="higher", size_words="5 percentage points higher", size_means="percent_more", **WINDOW))
        self.assertIsNone(ledger.pieces[-1].factor)

    def test_digits_too_long_to_be_a_number_and_a_zero_divisor_are_no_size(self):
        self.assertEqual(amount.read("9" * 400 + " times the usual level"), [])
        self.assertIsNone(when.number_value("9" * 400))
        self.assertEqual([a.means for a in amount.read("1/0 of capacity")], ["plain"])

    def test_a_percent_sign_in_the_words_outranks_a_note_that_calls_it_a_multiple(self):
        ledger = Ledger(hourly())
        fields = {"what": "higher", "size_words": "approximately 300% (3x) of the usual baseline", "size_means": "times_usual"}
        ledger.add(note(ledger, "a", **fields, **WINDOW))
        self.assertEqual(ledger.pieces[-1].factor, 3.0)

    def test_a_multiple_must_leave_the_series_on_its_own_scale(self):
        ledger = Ledger(hourly())
        for words, factor in (("4 times the usual level", 4.0), ("300 times the usual level", None), ("9" * 400 + " times the usual", None)):
            ledger.add(note(ledger, "a", what="higher", size_words=words, size_means="times_usual", **WINDOW))
            self.assertEqual(ledger.pieces[-1].factor, factor, words)

    def test_an_error_that_outgrows_the_whole_range_at_every_reading_is_not_a_drift(self):
        ledger = Ledger(hourly())
        when_ = {"start_words": "2024-03-12 00:00:00", "end_words": "2024-03-14 00:00:00"}
        ledger.add(note(ledger, "a", what="readings_drift_up", size_words="0.5 per hour", **when_))
        self.assertIsNotNone(ledger.pieces[-1].rate)
        ledger.add(note(ledger, "b", what="readings_drift_up", size_words="5000 per hour", **when_))
        self.assertIsNone(ledger.pieces[-1].rate)

    def test_a_history_of_zeros_has_no_scale_to_refuse_a_level_with(self):
        ledger = Ledger(hourly([0.0] * 168))
        feed(ledger, ["a", "b"], what="level", size_words="50 units", size_means="level", **WINDOW)
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.level), ("applied", 50.0))

    def test_below_zero_higher_still_moves_up(self):
        ledger = Ledger(hourly([-12.0, -8.0] * 84))
        feed(ledger, ["a", "b"], what="higher", size_words="20% higher", size_means="percent_more", **WINDOW)
        x = ledger.forecast(lambda history, n: np.full((5, n), -10.0))
        self.assertTrue(np.allclose(x[:, 9:12], -8.0))
        self.assertTrue(np.all(x[:, :9] == -10.0))


class IntakeTest(unittest.TestCase):
    def test_calls_are_found_in_a_list_written_as_a_string_and_under_two_names_at_once(self):
        reply = {"notes": json.dumps([{"what": "stops", "claim_words": "closed"}]), "tool_calls": [{"what": "higher", "claim_words": "busy"}]}
        self.assertEqual([n.what for n in form.notes(reply)], ["stops", "higher"])

    def test_other_words_for_a_status_are_read_and_an_unknown_one_is_no_witness(self):
        call = {"what": "stops", "claim_words": "closed"}
        for word, status in (("canceled", "cancelled"), ("Planned", "scheduled"), ("ongoing", "happened"), ("", "happened"), ("unsure", "possible"), ("who knows", "possible")):
            self.assertEqual(form.parse({**call, "status": word}).status, status, word)
        self.assertEqual(form.parse({**call, "status": "unsure"}, strict=True).status, "happened")  # rounds 1 to 3

    def test_no_field_is_kept_past_a_thousand_characters(self):
        self.assertEqual(len(form.parse({"what": "stops", "claim_words": "a" * 5000}).claim_words), 1000)

    def test_nothing_a_note_holds_can_stop_the_record(self):
        ledger = Ledger(daily())
        ledger.add(note(ledger, "a", what="stops", start_words="December 25, 1996", length_words="999999999999 years"))
        ledger.add(note(ledger, "b", what="stops", start_words="December 25, 1996", length_words="99999999 days"))
        self.assertEqual([e.status for e in forward(ledger)], ["applied"])
        ledger._times = lambda note: (_ for _ in ()).throw(OverflowError("date value out of range"))
        self.assertEqual(ledger.add(note(ledger, "c", what="stops", start_words="December 26, 1996")), "could not be read")

    def test_a_number_in_a_name_matches_only_itself_and_a_lone_capital_says_which_one(self):
        self.assertFalse(named("Store 1234", "Store 12345"))
        self.assertTrue(named("Store 1234", "the store 1234 site"))
        self.assertFalse(named("Ward A", "Ward B"))
        self.assertTrue(named("Ward A", "ward A, east wing"))
        self.assertTrue(named("Sentinel-P12", "Sentinel P12"))


class AnswerChannelTest(unittest.TestCase):
    def asked(self):
        ledger = Ledger(hourly())
        ledger.add(note(ledger, "a", what="stops", **WINDOW))
        (q,) = ledger.questions()
        return ledger, q

    def test_an_answer_to_a_question_that_was_never_put_is_not_taken(self):
        ledger = Ledger(hourly())
        ledger.add(note(ledger, "a", what="stops", **WINDOW))
        for key in ("F177", "W0", "P3"):
            reason = ledger.add(note(ledger, "text", answers=key, reply="yes", what="stops", **WINDOW))
            self.assertEqual(reason, "answers a question that is not open")
        self.assertEqual((ledger.answers, len(ledger.pieces)), ({}, 1))
        self.assertEqual(forward(ledger)[0].status, "unconfirmed")

    def test_an_answer_is_taken_while_its_question_is_open_and_not_after(self):
        ledger, q = self.asked()
        self.assertIsNone(ledger.add(note(ledger, "answer", answers=q["id"], reply="yes")))
        self.assertEqual(forward(ledger)[0].status, "applied")
        self.assertEqual(ledger.questions(), [])
        self.assertEqual(ledger.add(note(ledger, "late", answers=q["id"], reply="no")), "answers a question that is not open")
        self.assertEqual(forward(ledger)[0].status, "applied")

    def test_a_reply_word_that_is_none_of_the_choices_settles_nothing(self):
        ledger, q = self.asked()
        ledger.add(note(ledger, "answer", answers=q["id"], reply="probably not", what="stops", **WINDOW))
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.said), ("unconfirmed", "unsure"))

    def test_a_yes_stays_with_the_claim_it_was_given_to(self):
        ledger, q = self.asked()
        ledger.add(note(ledger, "answer", answers=q["id"], reply="yes"))
        feed(ledger, ["b", "c", "d"], what="higher", **WINDOW)  # later texts turn the claim round
        (event,) = forward(ledger)
        self.assertEqual((event.what, event.said, event.support), ("higher", "unsure", 4.0))


class RoundEightTest(unittest.TestCase):
    """The two rules round 8 tested and did not keep. Both are off by default."""

    def agreed(self, rules):
        ledger = Ledger(hourly(), rules)
        feed(ledger, ["a", "b"], what="stops", **WINDOW)
        return ledger

    def test_by_default_a_settled_claim_is_checked_and_a_bare_no_removes_it(self):
        ledger = self.agreed(Rules())
        (q,) = ledger.questions()
        self.assertEqual(q["missing"], "check")
        ledger.add(note(ledger, "answer", answers=q["id"], reply="no"))
        self.assertEqual(forward(ledger)[0].status, "denied by the person")

    def test_settled_stops_the_check_question(self):
        self.assertEqual(self.agreed(Rules(settled=True)).questions(), [])

    def test_weighing_keeps_a_claim_texts_agree_on_against_a_bare_no_and_still_takes_a_correction(self):
        ledger = self.agreed(Rules(weigh=True))
        (q,) = ledger.questions()
        ledger.add(note(ledger, "answer", answers=q["id"], reply="no"))
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.said), ("applied", "no"))
        ledger = self.agreed(Rules(weigh=True))
        (q,) = ledger.questions()
        ledger.add(note(ledger, "answer", answers=q["id"], reply="no", what="lower", size_words="20% lower", size_means="percent_less", **WINDOW))
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.what, event.said), ("applied", "lower", "corrected"))

    def test_weighing_does_not_protect_a_claim_on_one_text(self):
        ledger = Ledger(hourly(), Rules(weigh=True))
        ledger.add(note(ledger, "a", what="stops", **WINDOW))
        (q,) = ledger.questions()
        ledger.add(note(ledger, "answer", answers=q["id"], reply="no"))
        self.assertEqual(forward(ledger)[0].status, "denied by the person")

    def test_a_fault_on_one_text_needs_a_second_when_the_switch_says_so_whatever_its_kind(self):
        when_ = {"start_words": "2024-03-12 00:00:00", "end_words": "2024-03-14 00:00:00"}
        for what, extra in (("readings_wrong", {}), ("readings_drift_up", {"size_words": "0.5 per hour"})):
            for alone, status in ((True, "applied"), (False, "unconfirmed")):
                ledger = Ledger(hourly(), Rules(past_alone=alone))
                ledger.add(note(ledger, "a", what=what, **when_, **extra))
                self.assertEqual(past(ledger)[0].status, status, (what, alone))


class ClockTest(unittest.TestCase):
    def test_a_stamp_with_an_offset_is_read_as_the_wall_clock_time_it_shows(self):
        zone = lambda xs: tuple(x.replace(" ", "T") + "+01:00" for x in xs)
        t = hourly()
        ledger = Ledger(replace(t, past=zone(t.past), future=zone(t.future)))
        self.assertEqual(ledger.cut, datetime(2024, 3, 18))
        feed(ledger, ["a", "b"], what="stops", **WINDOW)
        self.assertEqual(set(forward(ledger)[0].weights), {9, 10, 11})

    def test_a_clock_that_repeats_an_hour_is_refused_with_a_reason(self):
        fold = ("2024-10-27T01:00:00+02:00", "2024-10-27T02:00:00+02:00", "2024-10-27T02:00:00+01:00", "2024-10-27T03:00:00+01:00")
        with self.assertRaisesRegex(ValueError, "daylight"):
            Ledger(Series("Sentinel-P12", "occupancy rate", "test", "1 hour", fold[:3], (1.0, 2.0, 3.0), fold[3:]))

    def months(self, first, count, end):
        out, year, month = [], first.year, first.month
        for _ in range(count):
            nxt = datetime(year + month // 12, month % 12 + 1, 1)
            out.append((nxt - DAY if end else datetime(year, month, 1)).strftime("%Y-%m-%d"))
            year, month = nxt.year, nxt.month
        return out

    def test_stamps_on_month_ends_are_read_as_the_months_they_close(self):
        for end in (False, True):
            ticks = self.months(datetime(2023, 1, 1), 30, end)
            ledger = Ledger(series(ticks[:24], ticks[24:]))
            self.assertEqual((ledger.ends, ledger.cut), (end, datetime(2025, 1, 1)))
            feed(ledger, ["a", "b"], what="stops", start_words="March 2025")
            (event,) = forward(ledger)
            self.assertEqual((event.status, set(event.weights)), ("applied", {2}), end)

    def test_stamps_on_quarter_ends_are_read_as_the_quarters_they_close(self):
        ticks = ["2023-03-31", "2023-06-30", "2023-09-30", "2023-12-31", "2024-03-31", "2024-06-30", "2024-09-30", "2024-12-31"]
        ledger = Ledger(series(ticks[:6], ticks[6:]))
        self.assertEqual((ledger.past[0], ledger.cut), (datetime(2023, 1, 1), datetime(2024, 7, 1)))

    def test_a_gap_in_the_clock_belongs_to_no_reading(self):
        days = [datetime(2024, 2, 5) + DAY * i for i in range(60)]
        work = [d.strftime("%Y-%m-%d") for d in days if d.weekday() < 5 and d < datetime(2024, 3, 30)]
        cut = work.index("2024-03-18")
        ledger = Ledger(series(work[:cut], work[cut:]))
        feed(ledger, ["a", "b"], what="stops", start_words="March 23, 2024")  # a Saturday
        (event,) = forward(ledger)
        self.assertEqual((event.status, event.weights), ("outside", {}))
        self.assertTrue(np.all(ledger.forecast(flat) == 10.0))
        friday = [datetime(2024, 3, 22), datetime(2024, 3, 25)]
        self.assertEqual(when.cover(datetime(2024, 3, 23), datetime(2024, 3, 24), friday)[0], 1 / 3)
        self.assertEqual(when.cover(datetime(2024, 3, 23), datetime(2024, 3, 24), friday, width=DAY)[0], 0.0)

    def test_what_an_ongoing_change_and_the_faults_set_aside_together_stays_under_the_cap(self):
        history = [10.0] * 138 + [0.0] * 30
        for hours, masked in ((20, 30), (60, 0)):
            ledger = Ledger(hourly(history))
            end = (datetime(2024, 3, 11) + HOUR * hours).strftime("%Y-%m-%d %H:%M:%S")
            feed(ledger, ["a", "b"], what="readings_wrong", start_words="2024-03-11 00:00:00", end_words=end)
            feed(ledger, ["c", "d"], what="stops", start_words="2024-03-16 18:00:00", end_words="2024-03-18 06:00:00")
            (event,) = forward(ledger)
            self.assertEqual((event.status, len(event.mask)), ("applied", masked), hours)


class PlacingTest(unittest.TestCase):
    def long(self):
        return Series(
            "Kiosk-Sigma-9", "number of cash withdrawals", "test", "1 day", stamps(datetime(1995, 6, 1), 500, DAY),
            (10.0,) * 500, stamps(datetime(1996, 10, 13), 30, DAY),
        )  # fmt: skip

    def test_a_planned_weekday_is_not_one_already_behind_the_text(self):
        fields = {"what": "stops", "start_words": "on Monday at 09:00", "end_words": "12:00", "text_date_words": "March 15, 2024"}
        for status, start in (("scheduled", datetime(2024, 3, 18, 9)), ("happened", datetime(2024, 3, 11, 9))):
            ledger = Ledger(hourly())
            ledger.add(note(ledger, "a", **fields, status=status))
            self.assertEqual(ledger.pieces[-1].start, start, status)

    def test_an_end_given_as_days_later_counts_from_the_start(self):
        ledger = Ledger(daily())
        ledger.add(note(ledger, "a", what="stops", start_words="November 20, 1996", end_words="three days later", text_date_words="November 1, 1996"))
        self.assertEqual((ledger.pieces[-1].start, ledger.pieces[-1].end), (datetime(1996, 11, 20), datetime(1996, 11, 24)))

    def test_an_end_without_a_month_is_the_first_such_day_after_the_start(self):
        ledger = Ledger(daily())
        ledger.add(note(ledger, "a", what="stops", start_words="December 28, 1996", end_words="until the 3rd"))
        self.assertEqual(ledger.pieces[-1].end, datetime(1997, 1, 4))

    def test_a_start_without_a_year_is_the_last_such_day_before_an_end_written_in_full(self):
        ledger = Ledger(self.long())
        ledger.add(note(ledger, "a", what="readings_wrong", start_words="September 2", end_words="September 5, 1996"))
        self.assertEqual(ledger.pieces[-1].start, datetime(1996, 9, 2))

    def test_a_date_that_fits_two_years_with_nothing_to_choose_by_is_not_guessed(self):
        ledger = Ledger(self.long())
        reason = ledger.add(note(ledger, "a", what="readings_wrong", start_words="September 2", end_words="September 5"))
        self.assertEqual(reason, "about another period, or its time cannot be read")
        dated = note(ledger, "b", what="readings_wrong", start_words="September 2", end_words="September 5", text_date_words="1996")
        self.assertIsNone(ledger.add(dated))
        self.assertEqual(ledger.pieces[-1].start, datetime(1996, 9, 2))

    def test_claims_that_feed_no_event_are_counted(self):
        ledger = Ledger(hourly())
        ledger.add(note(ledger, "a", what="lower", start_words="2024-03-17 10:00:00"))
        ledger.add(note(ledger, "b", what="stops", **WINDOW))
        ledger.add(note(ledger, "c", what="higher", start_words="March 19, 2024"))
        self.assertEqual(forward(ledger)[0].what, "stops")
        self.assertEqual(ledger.unused(), {"began before the forecast and states no end": 1})


GUARDED = """
import json, os, sys
from pathlib import Path
from public.pwd4 import person
from public.pwd4.io import guard, read
root = Path(sys.argv[1])
guard(root=root, world="strict")
out = {}
def attempt(name, fn):
    try:
        fn()
        out[name] = "ok"
    except PermissionError as error:
        out[name] = str(error)
attempt("tasks", lambda: read(root / "inputs" / "tasks.json"))
attempt("arrivals", lambda: read(root / "inputs" / "strict.json"))
attempt("another world", lambda: read(root / "inputs" / "own.json"))
attempt("papers", lambda: read(root / "inputs" / "known.json"))
attempt("papers by a link", lambda: read(root / "link.json"))
attempt("papers by the person", lambda: person.Desk(root, "strict", {}, read))
attempt("results read", lambda: open("public/pwd4/results/fit.json"))
attempt("results written", lambda: open("public/pwd4/results/zz-guard-test.json", "w"))
attempt("evaluator", lambda: __import__("public.pwd4.judge"))
print(json.dumps(out))
"""


class GuardTest(unittest.TestCase):
    def run_in(self, code, *args):
        done = subprocess.run([sys.executable, "-c", code, *args], cwd=ROOT, capture_output=True, text=True)
        return done

    def test_the_forecast_side_opens_its_own_inputs_and_only_the_person_opens_their_papers(self):
        root = ROOT / "build" / f"pwd4-guard-test-{os.getpid()}"
        (root / "inputs").mkdir(parents=True)
        try:
            for name in ("tasks", "strict", "own", "known", "true"):
                (root / "inputs" / f"{name}.json").write_text("[]")
            os.symlink(root / "inputs" / "known.json", root / "link.json")
            done = self.run_in(GUARDED, str(root))
            self.assertEqual(done.returncode, 0, done.stderr[-600:])
            out = json.loads(done.stdout.strip().splitlines()[-1])
        finally:
            for path in sorted(root.rglob("*"), reverse=True):
                path.unlink() if path.is_file() or path.is_symlink() else path.rmdir()
            root.rmdir()
        papers = "The person's own papers are open to the person stand-in only"
        self.assertEqual(
            out,
            {
                "tasks": "ok", "arrivals": "ok", "another world": "Not an input of this world", "papers": papers,
                "papers by a link": papers, "papers by the person": "ok",
                "results read": "Evaluation files unavailable during forecasting",
                "results written": "Evaluation files unavailable during forecasting", "evaluator": "Evaluator import",
            },
        )  # fmt: skip
        self.assertFalse((ROOT / "public" / "pwd4" / "results" / "zz-guard-test.json").exists())

    def test_an_evaluator_imported_before_the_guard_is_found(self):
        done = self.run_in("import public.pwd4.lock\nfrom public.pwd4.io import guard\nguard()")
        self.assertIn("Evaluator already imported: public.pwd4.lock", done.stderr)


class SwitchTest(unittest.TestCase):
    def test_a_switch_is_read_as_the_kind_of_value_it_holds(self):
        from public.pwd4.listen import options

        rules = options("asks=3,confirm=1,votes=0,rare=0.2")
        self.assertEqual((rules.asks, rules.confirm, rules.votes, rules.rare), (3, 1.0, False, 0.2))
        self.assertIs(type(rules.asks), int)


if __name__ == "__main__":
    unittest.main()
