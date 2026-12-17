"""Midway review regressions on an invented hourly Hall-42 occupancy series."""

import unittest
from datetime import datetime, timedelta

import numpy as np

from loop.form import Note
from loop.pwd6 import Record, Stamp
from tests.test_ledger import flat, hourly

CUT = datetime(2024, 3, 18)
STOP = "occupancy drops to zero"
ALSO = "occupancy falls to zero"
HOURS = [7, 8, 9]


def time(hour):
    return str(CUT + timedelta(hours=hour)) if hour is not None else ""


def book(history=None, **options):
    return Record(hourly(history, entity="Hall-42"), **options)


def note(origin, claim, *, a=7, b=10, topic="grid test", what="stops", size="", **extra):
    fields = {
        "origin": origin,
        "subject_words": "Hall-42",
        "what": what,
        "status": "scheduled",
        "topic_words": topic,
        "claim_words": claim,
        "start_words": time(a),
        "end_words": time(b),
        "size_words": size,
        "size_means": "level" if what == "level" else "",
    }
    return Note(**{**fields, **extra})


def file(r, origin="a", claim=STOP, *, who=None, text=None, stamp=None, **fields):
    n = note(origin, claim, **fields)
    if text is None:
        text = f"{n.subject_words} {n.topic_words} {n.claim_words} {n.start_words} {n.end_words} {n.size_words} {n.text_date_words}"
    info = {
        "sender": "desk",
        "observer": who or origin,
        "published": CUT - timedelta(hours=2),
        "received": CUT,
        "verified": True,
        "firsthand": True,
        "text": text,
        "metric": r.series.variable,
        "unit": r.series.variable,
    }
    return r.file(n, Stamp(**{**info, **(stamp or {})}))


def changed(r):
    return np.flatnonzero((r.forecast(flat) != 10).any(axis=0)).tolist()


class Review(unittest.TestCase):
    def check_fields(self, missing, good, invalid_values, invalid_texts):
        cases = [(good, None, True), (good, good, True)]
        cases += [(value, None, False) for value in invalid_values]
        cases += [(good, text, False) for text in invalid_texts]
        for value, text, valid in cases:
            with self.subTest(value=value, text=text):
                r = book()
                if missing == "end":
                    file(r, b=None)
                    file(r, "b", ALSO, b=None)
                    hours = list(range(7, 12))
                else:
                    file(r, "a", "occupancy holds", what="level")
                    file(r, "b", "occupancy stays fixed", what="level")
                    hours = HOURS
                (q,) = r.questions()
                self.assertEqual(q["missing"], missing)
                ok = r.reply("owner", q["id"], action="field", value=value, text=text)
                self.assertEqual((ok, changed(r)), (valid, hours if valid else []))

    def test_01_end_requires_one_unqualified_time(self):
        self.check_fields(
            "end",
            "noon",
            ["not noon", "possibly noon", "before noon", "09:00 to 10:00"],
            ["noon or 17:00", "I cannot verify noon"],
        )

    def test_02_size_requires_one_exact_value_in_scope(self):
        self.check_fields("size", "14", ["14 kg", "14 then 8"], ["114", "14 kWh"])

    def test_03_confirmation_must_name_and_support_the_version(self):
        for text, valid in (
            ("Yes, I confirm version {}.", True),
            ("Yes, I confirm this report.", False),
            ("No, I reject this report.", False),
            ("No, I reject version {}.", False),
        ):
            with self.subTest(text=text):
                r = book()
                file(r)
                (q,) = r.questions()
                (version,) = q["versions"]
                ok = r.reply(
                    "owner",
                    q["id"],
                    action="confirm",
                    version=version,
                    text=text.format(version),
                )
                self.assertEqual((ok, changed(r)), (valid, HOURS if valid else []))

    def test_04_subject_and_size_must_match_the_actual_assertion(self):
        for name, size, valid in (
            ("Hall-42", "", True),
            ("Hall-420", "", False),
            ("Hall-53 will be unaffected. Hall-42", "", True),
            ("Hall-42 will be unaffected. Hall-53", "", False),
            ("Hall-42", "14", True),
            ("Hall-42", "114", False),
        ):
            with self.subTest(name=name, size=size):
                r = book()
                claim = "occupancy is fixed" if size else STOP
                text = f"{name} {claim} {size} from {time(7)} to {time(10)} during grid test."
                file(
                    r,
                    "owner",
                    claim,
                    text=text,
                    what="level" if size else "stops",
                    size="14" if size else "",
                )
                self.assertEqual(changed(r), HOURS if valid else [])

    def test_05_negative_or_conditional_language_does_not_assert_an_outage(self):
        for claim in (
            STOP,
            "occupancy will not drop to zero",
            "if occupancy drops to zero",
            "occupancy unlikely to drop to zero",
            "no occupancy drop to zero",
        ):
            with self.subTest(claim=claim):
                r = book()
                file(
                    r,
                    "owner",
                    claim,
                    text=f"Hall-42 {claim} from {time(7)} to {time(10)} during grid test.",
                )
                self.assertEqual(changed(r), HOURS if claim == STOP else [])

    def test_06_only_independent_firsthand_sources_count(self):
        original = f"Hall-42 grid test {STOP} {time(7)} {time(10)}"
        for claim, fields, count in (
            (ALSO, {}, 2),
            (ALSO, {"who": "a"}, 1),
            (ALSO, {"stamp": {"verified": False, "firsthand": False}}, 1),
            ("occupancy ceases", {}, 2),
            ("drops to zero", {"text": original}, 1),
            (ALSO, {"stamp": {"firsthand": False}}, 1),
        ):
            with self.subTest(claim=claim, fields=fields):
                r = book()
                file(r, text=original)
                file(r, "b", claim, **fields)
                (event,) = r.events()
                self.assertEqual((event.support, changed(r)), (count, HOURS if count == 2 else []))

    def test_07_status_and_dateline_must_be_available_at_forecast_time(self):
        for status, valid in (("scheduled", True), ("happened", False)):
            with self.subTest(status=status):
                r = book()
                file(r, "owner", status=status, stamp={"published": CUT})
                self.assertEqual(changed(r), HOURS if valid else [])
        for date, valid in (("2024-03-17", True), ("2024-03-19", False)):
            with self.subTest(date=date):
                r = book()
                file(r, "owner", text_date_words=date)
                self.assertEqual(changed(r), HOURS if valid else [])

    def test_08_dissent_can_block_only_a_relevant_forecast(self):
        for case in ("open", "fault", "agree", "veto"):
            for stress in (False, True):
                with self.subTest(case=case, stress=stress):
                    r = book()
                    file(r, "owner")
                    if case == "open":
                        file(
                            r,
                            "b",
                            "occupancy unchanged",
                            what="unchanged",
                            a=8 if stress else 11,
                            b=None,
                        )
                    elif case == "fault":
                        file(
                            r,
                            "b",
                            "occupancy was logged incorrectly",
                            what="readings_wrong",
                            a=8 if stress else 11,
                            b=9 if stress else 12,
                        )
                    elif case == "agree":
                        file(
                            r,
                            "b",
                            "occupancy is zero",
                            a=8 if stress else 7,
                            b=9 if stress else 10,
                        )
                    else:
                        file(
                            r,
                            "b",
                            "occupancy unchanged",
                            what="unchanged",
                            a=8,
                            b=9,
                            stamp={"verified": not stress, "firsthand": not stress},
                        )
                    conflict = case == "veto" or (stress and case in ("open", "agree"))
                    self.assertEqual(changed(r), [] if conflict else HOURS)
                    if conflict:
                        self.assertEqual([e.status for e in r.events()], ["conflict", "conflict"])

    def test_09_retired_version_cannot_replace_the_survivor(self):
        for size in ("15", "14"):
            with self.subTest(size=size):
                r = book()
                file(r)
                file(r, "b", "occupancy holds", what="level", size="14")
                keys = {e.what: e.key for e in r.events()}
                (q,) = r.questions()
                self.assertTrue(r.reply("owner", q["id"], action="reject", version=keys["level"]))
                (q,) = r.questions()
                new = note("new", "occupancy holds", what="level", size=size)
                ok = r.reply(
                    "owner",
                    q["id"],
                    action="supersede",
                    version=keys["stops"],
                    account=new,
                )
                self.assertEqual((ok, changed(r)), (True, HOURS) if size == "15" else (False, []))
                self.assertIn(keys["level"], r.lost)
                (remaining,) = r.events()
                self.assertEqual(remaining.level, 15 if ok else None)
                if not ok:
                    self.assertEqual(remaining.key, keys["stops"])

    def test_10_one_question_per_conflict(self):
        for unchanged in (False, True):
            with self.subTest(unchanged=unchanged):
                r = book()
                file(r)
                file(
                    r,
                    "b",
                    "occupancy is unaffected" if unchanged else "occupancy holds",
                    what="unchanged" if unchanged else "level",
                    size="" if unchanged else "14",
                )
                self.assertEqual([q["missing"] for q in r.questions(limit=2)], ["conflict"])

    def test_11_fresh_account_cannot_prompt_the_same_request_again(self):
        for competing in (False, True):
            with self.subTest(competing=competing):
                r = book()
                file(r, stamp={} if competing else {"received": None})
                if competing:
                    file(r, "b", ALSO, topic="transformer test")
                (q,) = r.questions()
                self.assertEqual(q["missing"], "account")
                self.assertTrue(
                    r.reply(
                        "owner",
                        q["id"],
                        action="account",
                        account=note("new", "occupancy is zero"),
                    )
                )
                self.assertFalse(r.questions())
                self.assertEqual(changed(r), [] if competing else HOURS)

    def test_12_unsure_suppresses_the_same_cause_window_and_scope(self):
        failed = set()
        r = book(failed=failed)
        file(r)
        (q,) = r.questions()
        r.reply("owner", q["id"], action="unsure")
        for topic in ("lighting test", "grid test"):
            with self.subTest(topic=topic):
                r = book(failed=failed)
                file(r, "b", "occupancy holds", what="level", size="14", topic=topic)
                expected = [] if topic == "grid test" else ["confirmation"]
                self.assertEqual([q["missing"] for q in r.questions()], expected)

    def test_13_independent_questions_remain_answerable_as_a_batch(self):
        for refresh in (True, False):
            with self.subTest(refresh=refresh):
                r = book()
                file(r)
                file(r, "b", ALSO, a=14, b=16)
                first, second = r.questions(limit=2)
                for index, q in enumerate((first, second)):
                    if index and refresh:
                        (q,) = r.questions()
                    (version,) = q["versions"]
                    self.assertTrue(
                        r.reply(
                            "owner",
                            q["id"],
                            action="confirm",
                            version=version,
                            text=f"I confirm version {version}.",
                        )
                    )
                self.assertEqual(changed(r), HOURS + [14, 15])

    def test_14_outage_in_progress_requires_matching_history(self):
        for start, last, valid in ((0, 0, True), (-1, 0, True), (-1, 10, False)):
            with self.subTest(start=start, last=last):
                r = book([10.0] * 167 + [last])
                file(r, "owner", a=start, b=2)
                (event,) = r.events()
                self.assertEqual(event.status == "applied", valid)
                self.assertEqual(changed(r), [0, 1] if valid else [])
                questions = [q["missing"] for q in r.questions()]
                if valid:
                    self.assertFalse(questions)
                else:
                    self.assertIn(questions, ([], ["account"]))

    def test_15_a_mixture_requires_at_least_two_paths(self):
        r = book()
        file(r, "owner")
        paths = r.forecast(lambda h, n: np.full((3, n), 10.0))
        self.assertEqual(np.all(paths == 10, axis=1).sum(), 2)
        with self.assertRaises(ValueError):
            r.forecast(lambda h, n: np.full((1, n), 10.0))

    def test_16_worth_uses_the_supplied_forecast_even_if_level_matches_history(self):
        for size in ("11", "10"):
            with self.subTest(size=size):
                r = book(baseline=[16.0] * 24)
                file(r, "a", "occupancy holds", what="level", size=size)
                (q,) = r.questions()
                self.assertGreater(q["worth"], 0)
                file(r, "b", "occupancy remains fixed", what="level", size=size)
                paths = r.forecast(lambda h, n: np.full((3, n), 16.0))
                expected = np.full((3, 24), 16.0)
                expected[0, 7:10] = float(size)
                self.assertCountEqual(map(tuple, paths), map(tuple, expected))

    def test_17_relay_must_respect_the_subject_named_in_the_claim(self):
        for subject in ("Hall-42", "Hall-53"):
            with self.subTest(subject=subject):
                r = book()
                n = note("z", f"occupancy is zero at {subject}", subject_words="")
                ok = r.account("owner", n)
                self.assertEqual(
                    (ok, changed(r)),
                    (True, HOURS) if subject == "Hall-42" else (False, []),
                )

    def test_18_invented_topics_cannot_corroborate_each_other(self):
        for topics in (("grid test", "grid test"), ("maintenance", "blackout")):
            with self.subTest(topics=topics):
                r = book()
                for origin, claim, topic in zip("ab", (STOP, ALSO), topics):
                    file(
                        r,
                        origin,
                        claim,
                        topic=topic,
                        text=f"Hall-42 grid test {claim} {time(7)} {time(10)}",
                    )
                self.assertEqual(changed(r), HOURS if topics[0] == "grid test" else [])

    def test_19_missing_end_cannot_hide_a_later_event(self):
        for end in (8, None):
            with self.subTest(end=end):
                r = book()
                file(
                    r,
                    "owner",
                    "occupancy will double",
                    a=18,
                    b=19,
                    what="higher",
                    size="two times",
                    topic="evening class",
                )
                file(r, b=end)
                file(r, "b", ALSO, b=end)
                self.assertEqual(changed(r), [18] if end is None else [7, 18])
                self.assertEqual(
                    [q["missing"] for q in r.questions(limit=2)],
                    ["end"] if end is None else [],
                )

    def test_20_day_only_dateline_must_have_elapsed_at_the_cutoff(self):
        for date in ("2024-03-17", "2024-03-18"):
            with self.subTest(date=date):
                r = book()
                file(
                    r,
                    "owner",
                    text_date_words=date,
                    stamp={"published": CUT, "received": CUT},
                )
                self.assertEqual(changed(r), HOURS if date == "2024-03-17" else [])


class ClosingReview(unittest.TestCase):
    def test_explicit_decision_not_just_an_id(self):
        for harmful, useful in (
            ("I dispute version {}", "I confirm version {}"),
            ("Version {} is unverified", "Version {} is correct"),
            ("Can you verify {}?", "Select {}"),
            ("It is wrong to reject {}", "I reject {}"),
        ):
            for text, expected in ((harmful, False), (useful, True)):
                with self.subTest(text=text):
                    b = book()
                    file(b)
                    (q,) = b.questions()
                    (key,) = q["versions"]
                    mode = "reject" if "reject" in text else "select"
                    ok = b.reply("owner", q["id"], action=mode, version=key, text=text.format(key))
                    self.assertEqual(ok, expected)
                    self.assertEqual(key in b.lost, expected and mode == "reject")
                    self.assertEqual(changed(b), HOURS if expected and mode == "select" else [])

    def test_detached_positive_fragment_in_a_conditional(self):
        for harmful, useful in (
            ("if ", "as scheduled, "),
            ("unlikely that ", "confirmed that "),
            ("possibly ", "definitely "),
        ):
            for prefix, expected in ((harmful, []), (useful, HOURS)):
                with self.subTest(prefix=prefix):
                    b = book()
                    text = f"Hall-42 grid test {prefix}{STOP} from {time(7)} to {time(10)}."
                    file(b, "owner", STOP, text=text)
                    self.assertEqual(changed(b), expected)

    def test_unit_next_to_value_in_source(self):
        for harmful, useful in (
            (" kg", ""),
            (" kWh", " units"),
            (" mph", " units"),
            (" liters", " units"),
            (" tons", ""),
            (" °C", " units"),
        ):
            for suffix, expected in ((harmful, []), (useful, HOURS)):
                with self.subTest(suffix=suffix):
                    b = book()
                    text = f"Hall-42 grid test occupancy holds at 14{suffix} from {time(7)} to {time(10)}."
                    file(b, "owner", "occupancy holds", what="level", size="14", text=text)
                    self.assertEqual(changed(b), expected)

    def test_internal_incident_cannot_leak_or_split_an_exact_restatement(self):
        for topic, ok in (("grid test", True), ("other outage", False)):
            with self.subTest(topic=topic):
                b = book()
                file(b, stamp={"incident": "IR-77"})
                (q,) = b.questions()
                self.assertNotIn("IR-77", q["question"])
                self.assertIn("grid test", q["question"])
                self.assertTrue(b.account("owner", note("reply", ALSO, topic=topic)))
                self.assertEqual(changed(b), HOURS if ok else [])

    def test_distinct_incidents_are_not_merged_by_a_shared_topic(self):
        for second in ("IR-77", "IR-88"):
            b = book()
            file(b, stamp={"incident": "IR-77"})
            file(b, "b", ALSO, stamp={"incident": second})
            self.assertEqual(changed(b), HOURS if second == "IR-77" else [])
            for q in b.questions():
                self.assertNotIn("IR-", q["question"])

    def test_internal_incident_hidden_on_field_and_conflict_questions(self):
        for end in (None, 10):
            b = book()
            file(b, b=end, stamp={"incident": "IR-77"})
            file(b, "b", ALSO, b=9 if end else None, stamp={"incident": "IR-77"})
            (q,) = b.questions()
            self.assertEqual(q["missing"], "conflict" if end else "end")
            self.assertNotIn("IR-77", q["question"])
            if not end:
                self.assertTrue(b.reply("owner", q["id"], action="field", value="noon"))
                self.assertEqual(changed(b), list(range(7, 12)))

    def test_only_a_declared_witness_can_corroborate_a_restatement(self):
        for witness in (False, True):
            b = book(grants={"desk": frozenset()})
            file(b)
            if witness:
                file(b, "desk", ALSO)
            else:
                self.assertTrue(b.account("desk", note("spoken", ALSO)))
                self.assertFalse(b.entries[-1].stamp.firsthand)
            self.assertEqual(changed(b), HOURS if witness else [])

    def test_actionable_account_outranks_an_unresolved_conflict(self):
        b = book()
        file(b)
        file(b, "b", ALSO, topic="transformer test")
        file(b, "c", STOP, a=14, b=15, stamp={"received": None})
        first, second = b.questions(2)
        self.assertEqual([first["preview"], second["preview"]], ["action", "knowledge"])
        self.assertIn("14:00", first["question"])
        self.assertEqual(changed(b), [])
