"""Chronological and economic checks for the chosen two-Monday demonstration."""

import json
import subprocess
import sys
import unittest
from dataclasses import asdict, replace
from fractions import Fraction
from itertools import product
from unittest.mock import patch

from company.commitment import ASK_AT, WORLDS
from company.lot import Lot, Signal, price
from company.pw4.channel import Brief, content
from company.pw4.tape import ROOT, Tape, manifest
from evaluator.pw4.export import products, verify
from evaluator.pw4.run import BRANCHES, MODES, collect, project
from evaluator.pw4.score import BURDEN, STAGES
from evaluator.pw4.worlds import cases
from loop.pw4.desk import ARMS, Desk, Message
from loop.pw4.prices import Quote, choose, prices, update

QUOTE = Quote(
    "2025-11-06",
    "2025-11-03T10:15:00+00:00",
    "2025-11-03T16:00:00+00:00",
    "2025-11-03T15:45:00+00:00",
    "rep_se",
)


class PriceTests(unittest.TestCase):
    def test_pencil_examples_and_each_move(self):
        for q, p, expected, move in [
            (QUOTE, 0.5, [-720, 0, 0, 2.36, -60, -57.64], "ask"),
            (replace(QUOTE, early=True), 0.5, [-720, 0, 390, 365, 330, 305], "wait"),
            (
                replace(QUOTE, early=True, contested=True),
                0.5,
                [-720, 0, 195, 170, 330, 305],
                "reserve",
            ),
            (replace(QUOTE, extra=20), 0.5, [-1720, 0, 0, -25, -60, -85], "keep"),
            (QUOTE, 1, [780, 0, 780, 755, 720, 695], "wait"),
            (QUOTE, 0.1, [-1920, 0, 0, -25, -60, -85], "keep"),
        ]:
            values = prices(q, p, 0.78)
            self.assertEqual(
                [values[k] for k in ("buy", "keep", "wait", "ask", "reserve", "both")],
                expected,
            )
            self.assertEqual(choose(values, can_ask=True), move)
        values = prices(replace(QUOTE, contested=True), 1, 0.78)
        self.assertEqual(choose(values), "buy")
        self.assertEqual(choose(values, force=True), "ask+buy")
        self.assertEqual(
            choose(
                prices(replace(QUOTE, early=True, contested=True), 0.5, 0.78),
                force=True,
            ),
            "both",
        )
        self.assertEqual(choose(prices(QUOTE, 0.74, 0.5)), "keep")
        self.assertEqual(prices(QUOTE, 0.4, 0.86)["ask"], 12.31904)
        self.assertEqual(prices(replace(QUOTE, omission=0.07), 0.5, 0.78)["ask"], 19.64)

    def test_pw2e_independent_rational_check(self):
        for amount, p, a, r in product(
            (5, 20, 40),
            (0, 0.1, 0.4, 0.5, 0.74, 0.8, 1),
            (0.68, 0.78, 0.86),
            (0.07, 0.43),
        ):
            signal = Signal(prior=Fraction(str(p)), accuracy=Fraction(str(a)))
            base, _, call = price(Lot(extra=amount), signal)
            self.assertAlmostEqual(
                prices(replace(QUOTE, extra=amount, omission=r), p, a)["ask"],
                base + call * (1 - r) - 25,
            )
            for value in (True, False, None):
                self.assertAlmostEqual(
                    update(p, a, value), float(signal.posterior(value))
                )


class AccessTests(unittest.TestCase):
    def test_worker_denies_files_and_network(self):
        subprocess.run(
            [
                sys.executable,
                "-c",
                """
import socket, sys
from company.pw4.worker import guard
assert not any(k.startswith("evaluator") or k=="company.commitment" for k in sys.modules)
guard()
for probe in (lambda: open("export.json"), lambda: open("cases.json"),
              lambda: open("outcomes.csv"),lambda: __import__("company.commitment"),
              lambda: __import__("evaluator.pw4.score"), socket.socket):
    try: probe()
    except PermissionError: continue
    raise AssertionError(probe)
""",
            ],
            check=True,
        )

    def test_indistinguishable_routine_feeds_and_no_extra_fields(self):
        worlds = dict(cases())

        def visible(day):
            return asdict(day.terms), [project(day, m) for m in day.world.view(ASK_AT)]

        routine = visible(worlds["timely"][0])
        for name in ("stale", "declined", "silent", "late", "wrong", "correction"):
            self.assertEqual(visible(worlds[name][0]), routine)
        self.assertEqual(list(worlds)[:10], [w.name for w in WORLDS])
        self.assertEqual(len(worlds), 48)
        for pair in worlds.values():
            self.assertNotEqual(pair[0].terms.event, pair[1].terms.event)
            for day in pair:
                for m in day.world.replies + day.world.routine:
                    wire = project(day, m)
                    if wire["source"] != "erp":
                        self.assertIsNone(wire["posted"])
                        self.assertEqual(
                            wire, project(day, replace(m, allocation=None))
                        )
                    self.assertFalse(
                        {
                            "allocation",
                            "name",
                            "case",
                            "award",
                            "draw",
                            "answers",
                            "outcome",
                        }
                        & wire.keys()
                    )

    def test_person_never_sees_the_eventual_result(self):
        single = Brief(QUOTE.question(True), QUOTE.delivery, False, False, 40, 0.2)
        self.assertEqual(content(single, 0.43)[0], "omit")
        self.assertEqual(content(single, 0.07)[0], "yes")
        self.assertEqual(content(replace(single, amount=0), 0.43)[0], "no")
        self.assertEqual(content(replace(single, proposed=True), 0.43)[0], "yes")
        multi = replace(single, multiple=True, draw=0.95)
        self.assertEqual(content(multi, 0.43)[0], "clarify")
        self.assertEqual(
            content(replace(multi, question=QUOTE.question(False)), 0.43)[0], "yes"
        )
        self.assertEqual(content(single, 0.43, perfect=True)[0], "yes")

    def test_receipt_gate_and_wrong_source(self):
        d = Desk("pwd6")
        d.begin(asdict(QUOTE))
        m = Message(
            QUOTE.event + "/1",
            "someone",
            QUOTE.opportunity,
            QUOTE.opportunity,
            "40 firm",
        )
        reading = {"kind": "yes", "amount": "40", "quote": "40 firm"}
        self.assertIsNone(d.observe(QUOTE.opportunity, asdict(m), reading))
        for bad in (
            replace(m, posted=40),
            replace(m, received=QUOTE.lock),
            replace(m, question="fake"),
            replace(m, id="other"),
        ):
            with self.assertRaises(ValueError):
                d.observe(
                    QUOTE.opportunity, asdict(replace(bad, id=bad.id + "x")), reading
                )
        self.assertFalse(d.propose()["sent"])
        with self.assertRaises(ValueError):
            d.feedback(QUOTE.lock)
        with self.assertRaises(ValueError):
            d.observe(
                QUOTE.lock,
                asdict(
                    replace(
                        m,
                        id=QUOTE.event + "/2",
                        received=QUOTE.lock.replace("16:00", "16:05"),
                    )
                ),
                reading,
            )

    def test_tape_is_pinned_and_misses_fail_closed(self):
        self.assertEqual((ROOT / "SHA256SUMS").read_text(), manifest())
        with Tape() as tape, self.assertRaises(FileNotFoundError):
            tape.request("file", "new", {})


class WholeLoopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (
            patch("llm.urlopen", side_effect=AssertionError("network")),
            Tape() as tape,
        ):
            predictions, cls.ablated, cls.resets = collect(tape)
            cls.files, table = products(predictions, cls.ablated, cls.resets, tape)
            cls.receipts = tape.used
            cls.table = table
            cls.rows = [json.loads(line) for line in table.splitlines()]
            cls.primary = {
                (r["case"], r["arm"], r["week"]): r
                for r in cls.rows
                if r["mode"] == MODES[0]
            }

    def test_published_replay_every_case_and_arm(self):
        from evaluator.pw4.table import HERE, review

        verify(self.files)
        self.assertEqual(
            (HERE / "decisions.csv").read_bytes(), review(self.table).encode()
        )
        self.assertEqual(len(self.rows), 48 * 2 * len(MODES) * len(ARMS))
        self.assertEqual(len(self.receipts), 39)
        self.assertEqual(len(self.primary), 384)
        for r in self.rows:
            self.assertTrue(set(STAGES) <= r["stage"].keys())
            self.assertEqual(set(BURDEN), set(r["burden"]))
            self.assertLessEqual(r["ceiling"], r["cost"]["total"])
            self.assertEqual(
                sum(
                    r["cost"][k]
                    for k in ("fee", "attention", "expired", "missed", "premium")
                ),
                r["cost"]["total"],
            )
            self.assertEqual(
                r["burden"]["sent"], r["burden"]["proposed"] - r["burden"]["held"]
            )
            if r["arm"] in ("records", "ordinary"):
                self.assertEqual(r["start"]["sent"], r["arm"] == "ordinary")

    def test_no_privileged_planner_and_price_parity(self):
        for r in self.rows:
            start = r["start"]
            ref = r["reference"]
            self.assertEqual(r["final"]["buy"], ref["buy"])
            self.assertEqual(start["reserve"], ref["reserve"])
            self.assertAlmostEqual(r["final"]["p"], ref["p"])
            self.assertAlmostEqual(start["prices"][start["move"]], ref["expected"])
            self.assertEqual(r["cost"]["total"], ref["cost"])
            self.assertEqual(
                r["burden"]["consequential"],
                start["sent"] and ref["buy"] != ref["without_reply"],
            )

    def test_paired_forks_and_each_stage(self):
        on = self.primary["timely", "pwd6", 1]
        stale = self.primary["stale", "pwd6", 1]
        self.assertEqual(on["feed"][:-1], stale["feed"][:-1])
        self.assertEqual(on["final"], stale["final"])
        self.assertEqual([on["net"], stale["net"]], [755, -2245])
        self.assertTrue(all(on["stage"][k] for k in STAGES[:6]))
        self.assertTrue(stale["stage"]["read"])
        self.assertFalse(stale["stage"]["sound"])
        self.assertFalse(stale["stage"]["better"])
        self.assertFalse(self.primary["silent", "pwd6", 1]["stage"]["discovered"])
        self.assertFalse(self.primary["late", "pwd6", 1]["stage"]["timely"])
        self.assertFalse(self.primary["wrong", "pwd6", 1]["stage"]["changed"])
        self.assertTrue(
            self.primary["small-timely", "pwd6", 1]["stage"]["unchanged_right"]
        )
        self.assertFalse(
            self.primary["small-timely", "ordinary", 1]["stage"]["optimal"]
        )
        for arm in ARMS:
            self.assertTrue(self.primary["volunteered-stale", arm, 1]["final"]["buy"])
            self.assertTrue(self.primary["scarce-timely", arm, 1]["start"]["reserve"])
            self.assertFalse(
                self.primary["scarce-timely", arm, 1]["final"]["available"]
            )
            self.assertTrue(self.primary["scarce-timely", arm, 1]["final"]["buy"])
            self.assertTrue(self.primary["free-timely", arm, 1]["final"]["buy"])
            self.assertFalse(self.primary["free-timely", arm, 1]["start"]["reserve"])

    def test_native_filing_and_history_both_matter(self):
        for arm in ("pwd6", "pwd4"):
            first = self.primary["timely", arm, 1]
            next_week = self.primary["timely", arm, 2]
            self.assertTrue(first["start"]["native"])
            self.assertEqual(first["initial"]["routed"], "rep_se")
            self.assertEqual(first["initial"]["at_risk"], 30)
            self.assertEqual(next_week["start"]["accuracy"], 0.86)
            self.assertEqual(next_week["final"]["cases"], 140)
            self.assertEqual(next_week["reset"]["final"]["cases"], 110)
            self.assertFalse(next_week["reset"]["start"]["sent"])
            stale = self.primary["stale", arm, 2]
            self.assertEqual(stale["start"]["accuracy"], 0.68)
            self.assertFalse(stale["initial"]["old_retry"])
            self.assertTrue(stale["initial"]["new_retry"])
            self.assertFalse(stale["start"]["sent"])
            self.assertTrue(stale["reset"]["start"]["sent"])
        self.assertEqual([r["final"]["cases"] for r in self.ablated], [110, 110])
        self.assertFalse(any(r["start"]["sent"] for r in self.ablated))

    def test_failed_contact_cannot_be_retried_on_same_bid(self):
        s = self.primary["silent", "pwd6", 1]
        desk = Desk("pwd6")
        desk.begin(s["terms"])

        def show(e):
            m = e["message"]
            desk.observe(m["received"], m, e["reading"])

        for e in s["feed"][:-1]:
            show(e)
        self.assertTrue(desk.propose()["sent"])
        desk.close()
        show(s["feed"][-1])
        desk.feedback(s["checked"])
        desk.begin(s["terms"])
        for e in s["feed"][:-1]:
            show(e)
        self.assertFalse(desk.propose()["sent"])
        other = self.primary["silent", "pwd6", 2]
        self.assertTrue(desk.begin(other["terms"])["new_retry"])

    def test_stable_event_stream_and_replacements(self):
        for name in BRANCHES.values():
            events = [
                json.loads(line)
                for line in self.files["trace/" + name + ".jsonl"].splitlines()
            ]
            self.assertEqual(len(events), len({e["id"] for e in events}))
            times = [e["at"] for e in events]
            self.assertEqual(times, sorted(times))
            self.assertEqual(sum(e["step"] == "outcome" for e in events), 2)
            self.assertEqual(events[0]["event"], QUOTE.event)
        for arm in ("pwd4", "pwd6", "ordinary"):
            r = self.primary["correction", arm, 1]
            versions = [e["version"] for e in r["feed"] if e["saying"]]
            self.assertEqual(versions[1]["replaces"], versions[0]["id"])
            self.assertEqual(r["final"]["source"], versions[1]["id"])
            self.assertEqual(r["final"]["cases"], 110)
            self.assertEqual(r["cost"]["fee"], 20)

    def test_snapshot_and_offline_stdio(self):
        from company.pw4.record import FOLDER, PROTOCOL, URIS
        from evaluator.pw4.snapshots import EXAMPLES, snapshot

        for name, branch in EXAMPLES.items():
            text = (FOLDER / (name + ".json")).read_text()
            self.assertEqual(text, snapshot(self.files["trace/" + branch + ".jsonl"]))
            self.assertNotIn("outcome", text)
            self.assertNotIn("net_over_records", text)
        messages = [
            {
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": PROTOCOL,
                    "capabilities": {},
                    "clientInfo": {"name": "offline", "version": "1"},
                },
            },
            {"method": "notifications/initialized"},
            {"id": 2, "method": "resources/list"},
            {"id": 3, "method": "resources/read", "params": {"uri": list(URIS)[1]}},
            {"id": 4, "method": "resources/read", "params": {"uri": "file:///sample"}},
            {"id": 5, "method": "tools/call", "params": {"name": "write"}},
        ]
        data = "".join(json.dumps(dict(jsonrpc="2.0", **m)) + "\n" for m in messages)
        proc = subprocess.run(
            [sys.executable, "-m", "company.pw4.record"],
            input=data,
            capture_output=True,
            text=True,
            check=True,
        )
        a, b, c, d, e = map(json.loads, proc.stdout.splitlines())
        self.assertEqual(a["result"]["capabilities"], {"resources": {}})
        self.assertEqual(len(b["result"]["resources"]), 2)
        entries = json.loads(c["result"]["contents"][0]["text"])["entries"]
        self.assertEqual([x["superseded"] for x in entries], [False, True, False])
        self.assertEqual(d["error"]["code"], -32002)
        self.assertEqual(e["error"]["code"], -32601)


class RecordingTests(unittest.TestCase):
    def test_bad_envelope_stop_counts_unique_receipts(self):
        import io

        with Tape() as tape:
            tape.writer = io.StringIO()
            for i in range(6):
                tape._validate("word", str(i), {"text": "answer"})
            for _ in range(10):
                tape._validate("word", "bad", {})
            tape._validate("word", "other", {})
            with self.assertRaises(RuntimeError):
                tape._validate("word", "third", {})
            self.assertTrue(tape.writer.closed)

    def test_no_retry_or_overspend(self):
        import tempfile
        from decimal import Decimal
        from pathlib import Path

        from company.pw4 import tape as module

        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(module, "BUILD", Path(d)),
            patch.object(module, "ROOT", Path(d) / "receipts"),
            patch.object(module, "_request", return_value=(None, None)) as request,
            patch.object(
                module, "_complete", side_effect=RuntimeError("test transport")
            ),
        ):
            with Tape(True) as tape:
                tape.spent = Decimal(6)
                with self.assertRaisesRegex(RuntimeError, "budget"):
                    tape.request("file", "prompt", {})
                request.assert_not_called()
                tape.spent = Decimal(0)
                with self.assertRaisesRegex(RuntimeError, "transport"):
                    tape.request("file", "prompt", {})
            with Tape(True) as tape:
                self.assertGreater(tape.spent, 0)
                with self.assertRaisesRegex(RuntimeError, "Unresolved"):
                    tape.request("file", "prompt", {})
                request.assert_called_once()

    def test_audit_wording_and_unsupported_extra_sentence(self):
        from collections import Counter

        from company.pw4.tape import STAGES

        with Tape() as tape:
            self.assertEqual(
                Counter(x["stage"] for x in tape.rows.values()),
                dict(zip(STAGES, (5, 18, 16), strict=True)),
            )
            additions = [
                key
                for key, row in tape.rows.items()
                if row["stage"] == "word" and "110 cases are ours alone" in row["text"]
            ]
            self.assertEqual(len(additions), 1)
            reads = [
                r
                for r in tape.rows.values()
                if r["stage"] == "read"
                and "110 cases are ours alone"
                in r["request"]["messages"][-1]["content"]
            ]
            self.assertTrue(reads)
            for raw in reads:
                answer = json.loads(raw["text"])
                self.assertEqual(answer["kind"], "no")
                self.assertNotIn("110", answer["quote"])
