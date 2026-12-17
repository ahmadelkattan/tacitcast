"""Paired decisions on an invented hourly occupancy sensor, March 18, 2024."""

import unittest
from datetime import datetime, timedelta

import numpy as np

from loop.pwd6 import Record, Stamp
from tests.test_ledger import WINDOW, flat, hourly, note

MIDNIGHT = datetime(2024, 3, 18)
EARLY = MIDNIGHT - timedelta(hours=2)
LATE = MIDNIGHT + timedelta(hours=1)
ALL = frozenset({"start", "end", "kind", "size", "shape", "adjudicate"})
ZERO = ("occupancy rate drops to zero", "the occupancy rate falls to zero")
LEVEL = ("occupancy rate holds steady", "the occupancy rate stays constant")


def window(start, end):
    return {
        "start_words": str(MIDNIGHT + timedelta(hours=start)),
        "end_words": str(MIDNIGHT + timedelta(hours=end)),
    }


def report(book, origin, **fields):
    defaults = dict(
        what="stops",
        status="scheduled",
        topic_words="maintenance",
        claim_words=ZERO[0],
        **WINDOW,
    )
    return note(book, origin, **{**defaults, **fields})


def file(book, observer, *, origin=None, stamp=None, **fields):
    item = report(book, origin or observer, **fields)
    text = f"{item.subject_words} {item.topic_words} {item.claim_words} {item.start_words} {item.end_words} {item.size_words}".strip()
    metric = book.series.variable
    info = {
        "sender": "agent",
        "observer": observer,
        "published": EARLY,
        "received": EARLY,
        "firsthand": True,
        "verified": True,
        "text": text,
        "metric": metric,
        "unit": metric,
    }
    book.file(item, Stamp(**{**info, **(stamp or {})}))


def pair(book, **fields):
    claims = LEVEL if fields.get("what") == "level" else ZERO
    for observer, claim in zip(("operator", "technician"), claims):
        file(book, observer, claim_words=claim, **fields)


class MechanicalPairs(unittest.TestCase):
    def assert_paths(self, book, *changes):
        expected = flat(None, 24)
        # Paths are permuted by version. Check whole trajectories, including the unchanged majority.
        changed = round(len(expected) / 3)
        for start, end, value in changes:
            expected[:changed, start:end] = value
        self.assertCountEqual(map(tuple, book.forecast(flat)), map(tuple, expected))

    def question(self, book, missing, person="owner"):
        questions = book.questions(person=person)
        self.assertEqual([q["missing"] for q in questions], [missing])
        q = questions[0]
        self.assertTrue(q["question"].strip())
        self.assertGreater(q["worth"], 0)
        return q

    def test_simulation_has_no_side_effects_and_only_the_answer_changes_the_window(
        self,
    ):
        for answer, end in (("11:00", 11), ("noon", 12)):
            with self.subTest(answer=answer):
                book = Record(hourly())
                pair(book, end_words="")
                before = list(book.entries)
                q = self.question(book, "end")
                self.assertEqual(book.questions(), [q])
                self.assertEqual(book.entries, before)
                self.assertFalse(book.lost)
                self.assert_paths(book)
                book.reply("owner", q["id"], action="field", value=answer)
                self.assert_paths(book, (9, end, 0))
                self.assertFalse(book.questions())

    def test_only_a_grant_for_end_can_supply_end(self):
        book = Record(hourly(), grants={"scheduler": {"end"}, "counter": {"size"}})
        pair(book, end_words="")
        self.assertFalse(book.questions(person="counter"))
        q = self.question(book, "end", person="scheduler")
        book.reply("counter", q["id"], action="field", value="noon")
        self.assert_paths(book)
        q = self.question(book, "end", person="scheduler")
        book.reply("scheduler", q["id"], action="field", value="noon")
        self.assert_paths(book, (9, 12, 0))

    def test_size_alone_completes_an_otherwise_supported_level(self):
        book = Record(hourly(), grants={"counter": {"size"}})
        pair(book, what="level", size_means="level")
        q = self.question(book, "size", person="counter")
        self.assert_paths(book)
        book.reply("counter", q["id"], action="field", value="14")
        self.assert_paths(book, (9, 12, 14))

    def test_end_answer_cannot_supply_a_second_witness_for_kind(self):
        book = Record(hourly())
        file(book, "operator", end_words="")
        q = self.question(book, "account")
        book.reply("owner", q["id"], action="field", value="noon")
        self.assert_paths(book)
        self.assertFalse(book.questions())
        book = Record(hourly())
        pair(book, end_words="")
        q = self.question(book, "end")
        book.reply("owner", q["id"], action="field", value="noon")
        self.assert_paths(book, (9, 12, 0))

    def rivals(self):
        book = Record(hourly())
        file(book, "operator")
        file(
            book,
            "technician",
            what="level",
            claim_words=LEVEL[0],
            size_words="14",
            size_means="level",
        )
        events = book.events()
        self.assertEqual([e.status for e in events], ["conflict", "conflict"])
        keys = {e.what: e.key for e in events}
        q = self.question(book, "conflict")
        self.assertCountEqual(q["versions"], keys.values())
        self.assert_paths(book)
        return book, q, keys

    def test_select_names_a_version_and_keeps_the_loser(self):
        for chosen, other, value in (("stops", "level", 0), ("level", "stops", 14)):
            with self.subTest(chosen=chosen):
                book, q, keys = self.rivals()
                book.reply("owner", q["id"], action="select", version="unknown")
                self.assert_paths(book)
                self.assertFalse(book.lost)
                self.assertFalse(book.questions())
                book, q, keys = self.rivals()
                book.reply("owner", q["id"], action="select", version=keys[chosen])
                self.assertTrue(book.lost[keys[other]])
                self.assertNotIn(keys[chosen], book.lost)
                self.assert_paths(book, (9, 12, value))

    def test_reject_does_not_confirm_the_survivor(self):
        book, q, keys = self.rivals()
        book.reply("owner", q["id"], action="reject", version=keys["level"])
        self.assertTrue(book.lost[keys["level"]])
        self.assert_paths(book)
        q = self.question(book, "confirmation")
        self.assertEqual(q["versions"], [keys["stops"]])
        book.reply("owner", q["id"], action="confirm", version=keys["stops"])
        self.assert_paths(book, (9, 12, 0))

    def test_supersede_replaces_instead_of_extending_old_window(self):
        book = Record(hourly())
        file(book, "operator", **window(8, 12))
        q = self.question(book, "confirmation")
        (old,) = q["versions"]
        new = report(book, "correction")
        book.reply("owner", q["id"], action="supersede", version=old, account=new)
        self.assertTrue(book.lost[old])
        self.assert_paths(book, (9, 12, 0))
        file(book, "technician", claim_words=ZERO[1], **window(8, 12))
        self.assertIn(old, book.lost)
        self.assert_paths(book, (9, 12, 0))

    def test_ambiguous_identity_needs_a_fresh_account(self):
        for action in ("confirm", "account"):
            with self.subTest(action=action):
                book = Record(hourly())
                file(book, "operator")
                file(book, "technician", topic_words="power failure", claim_words=ZERO[1])
                q = self.question(book, "account")
                self.assert_paths(book)
                if action == "confirm":
                    self.assertFalse(book.reply("owner", q["id"], action=action, version=q["versions"][0]))
                    self.assert_paths(book)
                else:
                    fresh = report(book, "new", **window(14, 16))
                    self.assertTrue(book.reply("owner", q["id"], action=action, account=fresh))
                    self.assert_paths(book, (14, 16, 0))

    def test_one_failed_request_survives_rewording_but_is_local_to_its_subject(self):
        failed = set()
        book = Record(hourly(), failed=failed)
        file(book, "operator")
        q = self.question(book, "confirmation")
        book.reply("owner", q["id"], action="unsure")
        self.assertFalse(book.questions())
        self.assertTrue(failed)
        for entity, changes in (
            (book.series.entity, {}),
            ("Sentinel-P14", {}),
            (book.series.entity, window(14, 16)),
            (book.series.entity, {"topic_words": "power failure"}),
        ):
            with self.subTest(entity=entity, changes=changes):
                retry = Record(hourly(entity=entity), failed=failed)
                file(
                    retry,
                    "operator",
                    origin="new document",
                    claim_words=ZERO[1],
                    **changes,
                )
                if entity == book.series.entity and not changes:
                    self.assertFalse(retry.questions())
                else:
                    self.question(retry, "confirmation")
                self.assert_paths(retry)

    def test_question_priority_counts_only_hours_inside_forecast(self):
        book = Record(hourly())
        file(book, "operator", topic_words="power failure", **window(23, 36))
        file(book, "technician", claim_words=ZERO[1])
        long, short = book.questions(limit=2)
        self.assertGreater(long["worth"], short["worth"])
        keys = {e.start.hour: e.key for e in book.events()}
        self.assertEqual(long["versions"], [keys[9]])
        self.assertEqual(short["versions"], [keys[23]])
        book.reply("owner", long["id"], action="confirm", version=keys[9])
        self.assert_paths(book, (9, 12, 0))

    def test_forecast_endpoint_is_exclusive(self):
        for start in (23, 24):
            with self.subTest(start=start):
                book = Record(hourly())
                file(book, "operator", **window(start, 30))
                if start == 24:
                    self.assertFalse(book.questions())
                    self.assert_paths(book)
                else:
                    q = self.question(book, "confirmation")
                    book.reply("owner", q["id"], action="confirm", version=q["versions"][0])
                    self.assert_paths(book, (23, 24, 0))

    def test_provenance_requires_both_availability_and_verbatim_support(self):
        book = Record(hourly())
        item = report(book, "draft")
        original = (
            f"{item.subject_words} {item.topic_words} {item.claim_words} {item.start_words} {item.end_words}"
        )
        for bad in (
            {"published": LATE, "received": LATE},
            {"received": LATE},
            {"text": original.replace(item.claim_words, "checked at noon")},
            {"text": original.replace(item.end_words, "around noon")},
        ):
            with self.subTest(bad=bad):
                file(book, "operator", stamp=bad)
                self.assertIsNone(book.entries[-1].claim)
                self.assertFalse(book.questions())
                self.assert_paths(book)
        pair(book)
        self.assert_paths(book, (9, 12, 0))

    def test_undated_leads_require_a_new_account_even_from_the_owner(self):
        for missing in ("published", "received"):
            with self.subTest(missing=missing):
                book = Record(hourly())
                file(book, "owner", stamp={missing: None})
                self.assert_paths(book)
                q = self.question(book, "account")
                self.assertFalse(q["versions"])
                fresh = report(book, "new", claim_words=ZERO[1])
                self.assertTrue(book.reply("owner", q["id"], action="account", account=fresh))
                self.assert_paths(book, (9, 12, 0))

    def test_one_observer_or_one_copied_claim_cannot_corroborate_itself(self):
        for observer, claim, verified in (
            ("operator", ZERO[1], True),
            ("relay", ZERO[0], True),
            ("relay", ZERO[1], False),
        ):
            with self.subTest(observer=observer, claim=claim, verified=verified):
                book = Record(hourly())
                file(book, "operator", stamp={"verified": verified})
                file(
                    book,
                    observer,
                    origin="forwarded",
                    claim_words=claim,
                    stamp={"verified": verified},
                )
                self.assert_paths(book)
                file(book, "witness", claim_words="occupancy rate is zero")
                file(book, "meter", claim_words="occupancy rate reaches zero")
                self.assert_paths(book, (9, 12, 0))

    def test_linked_timing_does_not_corroborate_the_effect(self):
        book = Record(hourly())
        file(book, "operator")
        file(book, "scheduler", what="event", claim_words="maintenance is planned")
        self.assert_paths(book)
        file(book, "technician", claim_words=ZERO[1])
        self.assert_paths(book, (9, 12, 0))

    def test_matching_subject_and_start_do_not_corroborate_a_missing_end(self):
        book = Record(hourly())
        file(book, "operator")
        file(book, "technician", claim_words=ZERO[1], end_words="")
        self.assert_paths(book)
        file(book, "scheduler", claim_words="occupancy rate is zero")
        self.assert_paths(book, (9, 12, 0))

    def test_matching_windows_do_not_corroborate_a_missing_level(self):
        book = Record(hourly())
        file(
            book,
            "operator",
            claim_words=LEVEL[0],
            what="level",
            size_words="14",
            size_means="level",
        )
        file(book, "technician", claim_words=LEVEL[1], what="level", size_means="level")
        self.assert_paths(book)
        file(
            book,
            "scheduler",
            claim_words="occupancy rate is fixed",
            what="level",
            size_words="14",
            size_means="level",
        )
        self.assert_paths(book, (9, 12, 14))

    def test_authority_requires_firsthand_verified_evidence(self):
        for stamp in ({"verified": False}, {"firsthand": False}, {}):
            with self.subTest(stamp=stamp):
                book = Record(hourly(), grants={"operator": ALL})
                file(book, "operator", stamp=stamp)
                if stamp:
                    self.assert_paths(book)
                else:
                    self.assert_paths(book, (9, 12, 0))

    def test_uncertain_reports_cannot_apply_by_repetition(self):
        book = Record(hourly())
        pair(book, status="possible")
        self.assert_paths(book)
        file(book, "owner", claim_words="occupancy rate is zero")
        self.assert_paths(book, (9, 12, 0))

    def test_a_supported_outage_changes_one_third_of_paths_and_preserves_the_others(
        self,
    ):
        def samples(history, n):
            return np.tile(flat(history, n), (3, 1))

        book = Record(hourly())
        file(book, "operator")
        np.testing.assert_array_equal(book.forecast(samples), samples(None, 24))
        file(book, "technician", claim_words=ZERO[1])
        paths = book.forecast(samples)
        changed = np.any(paths != 10, axis=1)
        self.assertEqual(changed.sum(), 5)
        np.testing.assert_array_equal(paths[changed, 9:12], 0)
        np.testing.assert_array_equal(paths[:, :9], 10)
        np.testing.assert_array_equal(paths[:, 12:], 10)
        np.testing.assert_array_equal(paths, book.forecast(samples))
