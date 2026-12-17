"""The recorded experiment's boundaries and paired arithmetic."""

import subprocess
import sys
import unittest

import numpy as np

from loop.pwd6 import Record
from public.pwd6.analyze import Blocks, effects, ratio
from public.pwd6.contact import accept
from public.pwd6.direct import apply
from public.pwd6.inputs import record
from public.pwd6.tape import Tape
from tests.test_ledger import flat, hourly
from tests.test_pwd6_pairs import file, pair, window


class Boundaries(unittest.TestCase):
    def test_artifacts_and_evaluators_inaccessible_during_prediction(self):
        subprocess.run(
            [
                sys.executable,
                "-c",
                """
from public.pwd6.inputs import guard
guard(desks=True)
for path in ("build/Dr-CiK_public.tar.gz","build/loop/pool.json","public/pwd6/opportunities.json","public/pwd6/results/tasks.json",
             "build/pwd6/colleague.json","build/pwd5/full/inputs/known.json","build/pwd4/inputs/true.json",
             "build/pwd3/history.json","public/pwd5/results/tasks.json","build/pwd5/inputs/cards.json",
             "public/pwd4/locked.json","build/pwd6/comparison/0.json"):
    try: open(path).close()
    except PermissionError: continue
    raise AssertionError(path)
for name in ("public.pwd6.prepare","public.pwd6.opportunity","public.pwd6.evaluate","public.pwd6.analyze","public.pwd5.prepare",
             "public.data","public.metrics"):
    try: __import__(name)
    except PermissionError: continue
    raise AssertionError(name)
""",
            ],
            check=True,
        )

    def test_replay_does_not_send_a_cache_miss(self):
        with Tape() as tape, self.assertRaises(FileNotFoundError):
            tape.request("reply", "Synthetic request", {}, tokens=50)

    def test_direct_reader_abstains_on_out_of_range_overlap_and_wrong_types(self):
        base = flat(None, 24)
        good = {"start": 1, "end": 3, "level": 9}
        for e in (
            {**good, "start": True},
            {**good, "end": 25},
            {**good, "factor": 2},
            {**good, "level": float("nan")},
            good,
        ):
            out, ok = apply(base, {"edits": [good, e]})
            self.assertFalse(ok)
            np.testing.assert_array_equal(out, base)
        out, ok = apply(base, {"edits": [good]})
        self.assertTrue(ok)
        self.assertEqual(list(out[0, :4]), [10, 9, 9, 10])

    def test_weight_by_task_after_drawing_blocks(self):
        b = Blocks(["a", "a", "b"])
        draws = b.mean(np.array([1.0, 1.0, -1.0]))
        self.assertTrue(set(draws).issubset({1.0, 1 / 3, -1.0}))
        self.assertEqual(effects(np.array([0.0, -1.0, 1.0]))["tie"], 1)
        result = ratio(2.0, 1.0, np.array([2.0, 2.0, 2.0]), np.array([0.0, -1.0, 1.0]))
        self.assertEqual(
            result,
            {"percent": 200.0, "interval": [200.0, 200.0], "negative": 1, "zero": 1},
        )

    def test_year_outside_window_and_materiality(self):
        b = Record(hourly())
        file(b, "operator", **window(23, 23 + 365 * 24))
        file(b, "witness", claim_words="occupancy goes to zero")
        q = b.questions(2)
        self.assertEqual(len(q), 2)
        self.assertAlmostEqual(q[0]["worth"] / q[1]["worth"], 3)
        self.assertIn("09:00", q[0]["question"])

    def test_discarded_version_cannot_be_chosen_by_the_relay(self):
        for stress in (True, False):
            b = Record(hourly())
            file(b, "operator")
            file(
                b,
                "counter",
                what="level",
                claim_words="occupancy holds",
                size_words="14",
                size_means="level",
            )
            (q,) = b.questions()
            a, z = q["versions"]
            words = f"Select {a} and discard {z}" if stress else f"Select {z}"
            accept(
                b,
                {
                    "question": q,
                    "words": words,
                    "relay": {"action": "select", "version": z},
                },
            )
            self.assertEqual(any(e.weights for e in b.events()), not stress)

    def test_end_gets_only_the_end_grant(self):
        b = Record(hourly())
        pair(b, end_words="")
        (q,) = b.questions()
        accept(
            b,
            {
                "question": q,
                "words": "It ends at noon.",
                "relay": {"action": "field", "value": "noon"},
            },
        )
        info = b.audit()["events"][0]["fields"]
        self.assertEqual(info["end"]["authority"], ["owner"])
        for f in ("kind", "start", "shape"):
            self.assertEqual(info[f]["authority"], [])
            self.assertEqual(info[f]["origins"], 2)
        self.assertFalse(b.reply("owner", q["id"], action="field", value="11:00"))

    def test_told_by_person_channel_is_available_on_both_records(self):
        t = hourly()
        claim = "occupancy rate drops to zero"
        words = f"{t.entity} {claim} from {t.future[9]} until {t.future[12]}"
        receipt = {
            "question": {"id": "general"},
            "words": words,
            "relay": {
                "action": "account",
                "notes": [
                    {
                        "series": "S1",
                        "subject_words": t.entity,
                        "claim_words": claim,
                        "start_words": t.future[9],
                        "end_words": t.future[12],
                        "what": "stops",
                        "status": "scheduled",
                    }
                ],
            },
        }
        for mode in ("pwd4", "issuer"):
            b = record(t, [], {}, mode)
            accept(b, receipt)
            self.assertTrue(any(e.status == "applied" for e in b.events()), mode)

    def test_no_material_right_no_request(self):
        b = Record(hourly(), grants={"owner": {"size"}})
        pair(b, end_words="")
        self.assertFalse(b.questions())
        self.assertEqual(len(b.entries), 2)

    def test_no_privileged_preloaded_module(self):
        subprocess.run(
            [
                sys.executable,
                "-c",
                """
import public.pwd6.opportunity
from public.pwd6.inputs import guard
try: guard()
except PermissionError: pass
else: raise AssertionError("Preloaded opportunity labels")
""",
            ],
            check=True,
        )


class LaterGuardrails(unittest.TestCase):
    """Written after scoring. These synthetic repairs do not change the study reader."""

    def check_pair(self, stress, useful, reason):
        for words, expected in ((stress, reason), (useful, "evidence")):
            with self.subTest(words=words):
                b = Record(hourly(), grants={"operator": {"start", "end", "kind", "shape"}})
                file(b, "operator", claim_words=words)
                self.assertEqual(b.entries[0].reason, expected)
                self.assertEqual(any(e.weights for e in b.events()), expected == "evidence")
                self.assertEqual(bool(b.questions(person="operator")), expected != "evidence")

    def test_collection_outage_does_not_imply_zero_occupancy(self):
        for stress, useful in (
            (
                "occupancy data logging will be paused during that period",
                "occupancy will fall to zero",
            ),
            (
                "occupancy sensor transmission stops for calibration",
                "occupancy drops to zero during calibration",
            ),
            ("the telemetry feed is suspended", "occupancy will be zero"),
        ):
            self.check_pair(stress, useful, "measurement interruption")

    def test_habit_is_not_a_scheduled_effect(self):
        for stress, useful in (
            ("occupancy typically falls to zero", "occupancy will fall to zero"),
            ("the hall usually empties", "the hall will empty"),
            (
                "occupancy generally drops to zero",
                "occupancy drops to zero on the stated dates",
            ),
        ):
            self.check_pair(stress, useful, "typical relation")

    def test_explicit_foreign_scale_cannot_be_hidden_by_extracting_only_the_number(self):
        for suffix in (" kg", " mph", " kWh", "%", " units", ""):
            for span in ("14", "14" + suffix):
                b = Record(hourly(), grants={"operator": {"start", "end", "kind", "shape", "size"}})
                file(
                    b,
                    "operator",
                    what="level",
                    size_means="level",
                    size_words=span,
                    claim_words="occupancy level is 14" + suffix,
                )
                self.assertEqual(any(e.weights for e in b.events()), suffix in (" units", ""), (suffix, span))

    def test_default_is_ordinary_even_when_there_is_a_specific_gap(self):
        b = Record(hourly())
        pair(b, end_words="")
        self.assertEqual(b.choose_question()["id"], "general")
        self.assertFalse(b.pending)
        q = b.choose_question(targeted=True)
        self.assertEqual(q["missing"], "end")
        self.assertEqual(b.choose_question()["id"], "general")
        self.assertFalse(b.pending)

    def test_account_routing_preserves_a_requested_field(self):
        from public.pwd6.contact import routed

        t = hourly()
        relay = {
            "action": "field",
            "notes": [
                {
                    "series": "S1",
                    "what": "stops",
                    "claim_words": "occupancy stops",
                    "start_words": t.future[1],
                    "end_words": t.future[2],
                    "status": "scheduled",
                }
            ],
        }
        for kind in ("account", "end", "size", "fallback"):
            chat = {"question": {"missing": kind}, "relay": relay}
            self.assertEqual(
                routed(t, chat)["relay"]["action"], "field" if kind in ("end", "size") else "account"
            )
            self.assertEqual(relay["action"], "field")
