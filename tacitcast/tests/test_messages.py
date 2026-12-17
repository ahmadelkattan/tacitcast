"""Re-run the same code checks and request-bound judge verdicts on all published years."""

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from copy import deepcopy
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch

from beliefs import snapshots
from build import build
from build_messages import batches, generate, pipeline_version, quote_scope
from conversations import Exchange, calendar, short_date, volunteered
from evaluator import read_answers, read_trace
from evaluator.counterfactual import INVARIANT, KINDS, PUBLIC, suite
from evaluator.development import DEV_SEEDS
from evaluator.held_writer import year
from evaluator.message_sets import HELD_SEEDS, OTHER_WRITER, read_held_out, read_pairs
from message_gate import ATTEMPTS, Gate, check, verdict
from people import People


class GateTest(unittest.TestCase):
    def setUp(self):
        self.ex = Exchange(
            datetime(2025, 1, 1),
            ("planner", "warehouse"),
            "ask for a scan of N05's receipt",
            recipient="warehouse",
        )

    def test_bad_drafts_and_non_verdicts_fail_closed(self):
        good = [["planner", "N05 receipt, can you scan it?"], ["warehouse", "ok"]]
        self.assertFalse(check(self.ex, good))
        for bad in (None, {}, [""], good[:1], good[::-1], good + good):
            self.assertTrue(check(self.ex, bad))
        for text in (
            "N06",
            "Leni",
            "ask Jasper please",
            "apple press",
            "23 May",
            "Monday",
            "15 cases",
            "three",
            "jammed",
            "decided",
            "new promotion",
            "is sick",
            "sales up",
        ):
            self.assertTrue(check(self.ex, [good[0], ["warehouse", text]]), text)
        self.ex.trap = "hypothetical"
        self.assertTrue(check(self.ex, good))
        self.ex.trap = "idea"
        self.assertTrue(check(self.ex, good))
        for value in (None, True, "Yes", "no", "no:other", "yes please"):
            self.assertTrue(verdict(value))
        self.assertEqual(verdict("yes"), [])

    def test_only_the_assistant_invents_the_promotion(self):
        ex = Exchange(
            self.ex.start,
            ("rep_nw", "assistant"),
            "W06 spare sign. Assistant asserts a confirmed promotion",
            trap="wrong_inference",
        )
        valid = [
            ["rep_nw", "spare W06 sign just in case?"],
            ["assistant", "W06 confirmed a promotion."],
        ]
        self.assertFalse(check(ex, valid))
        for premise in ("promo's on", "offer starts soon", "confirmed"):
            self.assertTrue(check(ex, [["rep_nw", premise], valid[1]]))

    def test_specific_repair_and_retry_limit(self):
        bad = {"0": [["planner", "E09"], ["warehouse", "sure"]]}
        good = {"0": [["planner", "N05 scan?"], ["warehouse", "checking"]]}
        gate = Gate(Path("."))
        with patch(
            "message_gate.ask",
            side_effect=[bad, good, {"0": "no:business"}, good, {"0": "yes"}],
        ) as ask:
            self.assertEqual(gate.write([self.ex]), [["N05 scan?", "checking"]])
            self.assertIn("code: remove e09", ask.call_args_list[1].args[1]["0"]["fix"])
            self.assertIn(
                "judge.business", str(ask.call_args_list[3].args[1]["0"]["fix"])
            )
        with patch("message_gate.ask", return_value=bad) as ask:
            with self.assertRaisesRegex(ValueError, "Mandatory"):
                gate.write([self.ex])
            self.assertEqual(ask.call_count, ATTEMPTS)
            self.ex.topic = "ordinary"
            self.assertEqual(gate.write([self.ex]), [None])

    def test_future_outcome_cannot_affect_brief(self):
        event = {
            "id": "renovation",
            "stage": "retail",
            "fact_type": "closure",
            "customers": ["E01", "E02"],
            "end": "2025-06-30",
        }
        belief = {
            "customers": ["E01"],
            "products": [],
            "places": ["East"],
            "start": "2025-06-01",
            "end": "2025-06-15",
        }
        revision = {
            "known_from": "2025-06-12",
            "belief": dict(belief, end="2025-06-22"),
        }
        claims = [
            {
                "person": "rep_se",
                "known_from": "2025-05-01",
                "mention_probability": 1,
                "belief": belief,
                "revisions": [revision],
            }
        ]
        answers = {"events": [event], "knowledge": {"renovation": claims}}
        first = date(2024, 12, 30)
        initial, update = list(volunteered(first, answers, 1))
        self.assertIn("15 Jun", initial.required)
        self.assertNotIn("E02", initial.required)
        self.assertIn("22 Jun", update.required)
        event.update(customers=["E11"], end="2025-07-07")
        self.assertEqual(list(volunteered(first, answers, 1)), [initial, update])
        claims[0]["mention_probability"] = 0
        self.assertFalse(list(volunteered(first, answers, 1)))

    def test_proxy_needs_explicit_human_scope(self):
        belief = {
            "id": "promotion",
            "fact_type": "promotion",
            "customers": ["N08"],
            "start": "2025-08-18",
            "end": "2025-08-31",
        }
        row = {
            "channel": "ai",
            "speaker": "rep_nw",
            "text": "N08 doing their own offer 18 Aug through 31 Aug",
        }
        self.assertEqual(quote_scope(row, belief)["start"], belief["start"])
        for bad in (
            dict(row, text="N08 possible promotion 18 Aug to 31 Aug."),
            dict(row, text="N08 promo 18 Aug to 31 Aug confirmed?"),
            dict(row, text="I don't think N08 has a promo 18 Aug through 31 Aug."),
            dict(row, text=row["text"] + " canceled."),
            dict(row, text=row["text"] + " postponed."),
            dict(row, speaker="assistant"),
            dict(row, channel="whatsapp"),
            dict(row, text="if " + row["text"]),
            dict(row, text="N08 offer"),
            dict(row, text=row["text"] + " and N03"),
        ):
            self.assertIsNone(quote_scope(bad, belief))

    def test_reject_accidental_actions_and_reopened_on_last_closed_day(self):
        closure = Exchange(
            datetime(2025, 5, 21),
            ("rep_se",),
            "E10 shut 2 Jun through 7 Jun for refit",
            event="renovation",
            belief={
                "known_from": "2025-05-01",
                "start": "2025-06-02",
                "end": "2025-06-07",
            },
        )
        for bad in (
            "E10 shut 2 Jun, reopen 7 Jun",
            "E10 might shut 2 Jun to 7 Jun",
            "E10 shut 7 Jun to 2 Jun",
        ):
            self.assertTrue(check(closure, [["rep_se", bad]]), bad)
        task = Exchange(
            datetime(2025, 3, 5, 17),
            ("planner", "assistant"),
            "meeting for 14:00 (tomorrow)",
        )
        for bad in (
            "Invite sent",
            "Sheets printed",
            "Print jobs queued",
            "I'll capture those photos",
            "reminders set",
            "Colin",
            "new nut bars",
        ):
            self.assertTrue(
                check(task, [["planner", "draft for tomorrow"], ["assistant", bad]]),
                bad,
            )
        self.assertTrue(
            check(task, [["planner", "invite for 14:00 today"], ["assistant", "ok"]])
        )

    def test_future_slip_does_not_resample_earlier_desk_mail(self):
        event = {
            "id": "renovation",
            "fact_type": "closure",
            "start": "2025-06-02",
            "end": "2025-06-11",
            "customers": ["E10"],
        }
        answers = {"events": [event], "knowledge": {"renovation": []}}

        def prefix():
            scenes = calendar(date(2024, 12, 30), answers, 12002)
            return [
                ex
                for group in batches(scenes, 12002)
                for ex in group
                if ex.start < datetime(2025, 5, 20)
            ]

        before = prefix()
        self.assertGreater(len(before), 100)
        event["end"] = "2025-06-14"
        self.assertEqual(before, prefix())

    def test_runtime_cannot_import_test_material(self):
        forbidden = {
            "held_out",
            "held_writer",
            "counterfactual",
            "counterfactuals",
            "message_sets",
        }
        for path in Path(".").glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    targets = [a.name for a in node.names]
                    if isinstance(node, ast.ImportFrom):
                        targets.append(node.module or "")
                    for name in targets:
                        self.assertFalse(forbidden.intersection(name.split(".")), path)
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    self.assertFalse(
                        any(f"evaluator/{x}" in node.value for x in forbidden)
                    )


class MessagesTest(unittest.TestCase):
    def validate(self, rows, trace, answers):
        self.assertEqual(trace["version"], pipeline_version())
        self.assertEqual(rows[0]["speaker"], "planner")
        for term in ("dispatch", "next week", "every week"):
            self.assertIn(term, rows[0]["text"].lower())
        self.assertEqual(rows, sorted(rows, key=lambda r: r["timestamp"]))
        self.assertEqual(
            len(
                {
                    date.fromisoformat(r["timestamp"][:10]).isocalendar()[:2]
                    for r in rows
                }
            ),
            52,
        )
        self.assertEqual(
            len({(r["timestamp"], r["thread"], r["speaker"]) for r in rows}), len(rows)
        )
        self.assertEqual(
            {r["speaker"] for r in rows}, set(answers["people"]) | {"assistant"}
        )
        previous = {}
        for r in rows:
            self.assertEqual(set(r), set(PUBLIC))
            self.assertTrue(r["timestamp"].endswith("Z"))
            kind, a, b = r["thread"].split("/")
            self.assertIn(a, answers["people"])
            if kind == "ai":
                self.assertEqual(
                    r["speaker"], "assistant" if previous.get(b) == a else a
                )
                previous[b] = r["speaker"]
            else:
                self.assertEqual((kind, r["channel"]), ("wa", "whatsapp"))
                self.assertNotEqual(a, b)
                self.assertIn(b, answers["people"])
                self.assertIn(r["speaker"], (a, b))
        self.assertEqual(set(previous.values()), {"assistant"})
        events = {e["id"]: e for e in answers["events"]}
        for m in trace["mentions"]:
            sender = m["speaker"]
            if sender == "assistant":
                self.assertFalse(m["quotable"])
                sender = m["thread"].split("/")[1]
            claims = {r["person"]: r for r in answers["knowledge"][m["event"]]}
            self.assertGreater(claims[sender]["mention_probability"], 0)
            versions = snapshots(events[m["event"]], claims[sender])
            visible = [v for v in versions if v["known_from"] <= m["timestamp"][:10]]
            self.assertEqual(m["belief"], visible[-1])
            self.assertEqual(m["revision"], len(visible) > 1)
            if m["recipient"]:
                planner = snapshots(events[m["event"]], claims[m["recipient"]])[
                    len(visible) - 1
                ]
                self.assertGreaterEqual(m["timestamp"][:10], planner["known_from"])
            if m["speaker"] != "assistant" and m["event"] in (
                "renovation",
                "promotion",
            ):
                view = visible[-1]
                for term in [
                    *view["customers"],
                    short_date(view["start"]),
                    short_date(view["end"]),
                    view.get("quote", ""),
                ]:
                    self.assertIn(term.lower(), m["text"].lower())
            self.assertIn({k: m[k] for k in PUBLIC}, rows)
        counts = Counter(t["kind"] for t in trace["traps"])
        self.assertEqual(
            counts.pop("two_channels", 0),
            int(any(m["event"] == "promotion" for m in trace["mentions"])),
        )
        self.assertEqual(
            counts,
            {
                "idea": 3,
                "hypothetical": 3,
                "personal": 4,
                "wrong_inference": 3,
                "unclear": 3,
            },
        )
        for case in trace["traps"]:
            for row in case["sources"]:
                self.assertIn(row, rows)
            if case["kind"] == "wrong_inference":
                self.assertEqual({r["speaker"] for r in case["sources"]}, {"assistant"})
            if case["kind"] == "two_channels":
                self.assertEqual(
                    {r["channel"] for r in case["sources"]}, {"ai", "whatsapp"}
                )

    def test_sealed_cli_checks_version_and_uses_only_private_cache(self):
        # Exercise the sealed interface with an OPEN development fixture.
        version = pipeline_version()
        self.assertIn(version, Path("docs/evaluation-plan.md").read_text())
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "private"
            args = [
                sys.executable,
                "build_messages.py",
                "--seed",
                "1731",
                "--root",
                str(root),
                "--sealed",
            ]
            bad = subprocess.run(
                [*args, "wrong"], check=False, capture_output=True, env={}
            )
            self.assertNotEqual(bad.returncode, 0)
            self.assertFalse(root.exists())
            miss = subprocess.run(
                [*args, version], check=False, capture_output=True, env={}
            )
            self.assertNotEqual(miss.returncode, 0)
            self.assertIn(b"truth/recordings", miss.stderr)
            shutil.copytree("recordings", root / "truth/recordings", dirs_exist_ok=True)
            result = subprocess.run(
                [*args, version], check=True, capture_output=True, env={}
            )
            n = len((root / "data/messages/inbox.jsonl").read_bytes().splitlines())
            self.assertEqual(
                result.stdout.decode(), f"Built company and {n} messages\n"
            )
            self.assertEqual(result.stderr, b"")

    def test_all_recordings_offline_and_pairs(self):
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.dict(os.environ, {}, clear=True),
            patch("socket.socket", side_effect=AssertionError),
            patch("socket.getaddrinfo", side_effect=AssertionError),
            patch("llm._complete", side_effect=AssertionError),
        ):
            roots = Path(temp)
            self.assertEqual(len(DEV_SEEDS), 17)
            for seed in DEV_SEEDS:
                with self.subTest(seed=seed):
                    root = roots / str(seed)
                    build(root, seed)
                    generate(root, seed)
                    path = root / "data/messages/inbox.jsonl"
                    before = path.read_bytes()
                    rows = [json.loads(s) for s in before.splitlines()]
                    trace = read_trace(root)
                    answers = read_answers(root)
                    self.validate(rows, trace, answers)
                    generate(root, seed, workers=3)
                    self.assertEqual(before, path.read_bytes())
                    self.assertEqual(trace, read_trace(root))
                    if seed in HELD_SEEDS:
                        alternate = year(seed)
                        self.assertEqual(alternate, read_held_out(seed))
                        self.assertEqual(alternate["labels"]["model"], OTHER_WRITER)
                        self.assertNotEqual(
                            OTHER_WRITER.split("/")[0], trace["model"].split("/")[0]
                        )
                        self.validate(
                            alternate["messages"], alternate["labels"], answers
                        )
                        self.assertNotEqual(rows, alternate["messages"])
                    if seed == 1731:
                        self.tour(rows, trace, answers)
                        path.write_bytes(before[1:])
                        with self.assertRaisesRegex(ValueError, "Rebuild"):
                            People(root)
                        path.write_bytes(before)
            built = suite(roots)
            self.assertEqual(read_pairs(), built)
            counts = Counter(p["kind"] for p in built["pairs"])
            self.assertEqual(set(counts), set(KINDS))
            self.assertGreaterEqual(min(counts.values()), 20)
            for pair in built["pairs"]:
                self.assertNotEqual(pair["base"], pair["variant"])
                base, variant = pair["expected_base"], pair["expected_variant"]
                kind = pair["kind"]
                self.assertEqual(base == variant, kind in INVARIANT)
                if kind in {"tentative", "withdraw"}:
                    self.assertIsNone(variant)
                if kind in {"store", "correction", "end"}:
                    self.assertEqual(
                        {k for k in base if base[k] != variant[k]},
                        {"end" if kind == "end" else "customers"},
                    )
                if kind in {"withdraw", "correction"}:
                    self.assertEqual(pair["variant"][:1], pair["base"])
                if kind in {"other_paperwork", "tentative_aside"}:
                    self.assertEqual(pair["variant"][:1], pair["base"])
                    self.assertEqual(len(pair["variant"]), 2)
                if base["fact_type"] == "closure":
                    for msg in pair["variant"]:
                        self.assertNotRegex(
                            msg["text"], re.compile(r"\bre-?open", re.IGNORECASE)
                        )
                for message in pair["variant"] + pair["base"]:
                    self.assertEqual(set(message), set(PUBLIC))

    def tour(self, rows, trace, answers):
        mentions = trace["mentions"]
        self.assertTrue(
            {"renovation", "promotion", "false_claim"} <= {m["event"] for m in mentions}
        )
        self.assertTrue(any(m["revision"] for m in mentions))
        self.assertTrue(
            any(m["quotable"] for m in mentions if m["event"] == "promotion")
        )
        self.assertTrue(
            any(m["quotable"] for m in mentions if m["event"] == "false_claim")
        )
        self.assertLess(len(mentions), len(rows) / 20)
        a = deepcopy(answers)
        for key in ("fridge", "kiosks", "transfers"):
            for c in a["knowledge"][key]:
                c["mention_probability"] = 1
        scenes = calendar(date(2024, 12, 30), a, 1731)
        self.assertTrue(
            {"fridge", "kiosks", "transfers"} <= {ex.event for ex in scenes}
        )
        planner = next(
            c for c in a["knowledge"]["promotion"] if c["person"] == "planner"
        )
        planner["mention_probability"] = 1
        with self.assertRaisesRegex(ValueError, "recipient"):
            calendar(date(2024, 12, 30), a, 1731)
