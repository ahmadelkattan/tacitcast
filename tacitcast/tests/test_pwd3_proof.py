"""Integrity checks and reproducible counterexamples for the frozen decision rules."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from loop.types import Source
from public.pwd3 import archive, check, replay, selection, submission
from public.pwd3.clock import expand
from public.pwd3.evidence import proposals
from public.pwd3.io import BUILD, HERE, ROOT, read, series
from public.pwd3.results import RESULTS
from tests.test_pwd3_clock import T, row


class ProofTests(unittest.TestCase):
    def test_published_results(self):
        archive.verify(ROOT)
        archive.verify(RESULTS)
        self.assertEqual(archive.bill(), read(RESULTS / "costs.json"))
        items = [
            json.loads(s) for s in (RESULTS / "tasks.jsonl").read_text().splitlines()
        ]
        self.assertEqual(len(items), 199)
        for f, audit in enumerate(read(RESULTS / "training.json")):
            held = f if f != 5 else None
            self.assertEqual(audit["held"], held)
            self.assertEqual(
                audit["train"], [i for i, t in enumerate(items) if t["fold"] != held]
            )
        for item in items:
            self.assertEqual(len(item["arms"]), 11)
            for info in (item["frozen_audit"], item["current_audit"]):
                for turn in info["rounds"]:
                    self.assertEqual(len(turn["by_reference"]), info["reference"])
            for arm in ("ask", "fixed", "random"):
                self.assertEqual(len(item["arms"][arm]["taps"]), 2)

    def test_offline_connect_denied(self):
        for event in ("socket.connect", "socket.sendto", "socket.getaddrinfo"):
            with self.assertRaises(PermissionError):
                replay.deny_connections(event, ())

    def test_changed_frozen_draft(self):
        info = read(HERE / "results/draft.json")
        h, hashes = info["sha256"], info["tasks"]
        self.assertEqual(len(hashes), 80)
        submission.verify_digest(h, hashes)
        with self.assertRaises(ValueError):
            submission.verify_digest("0" * 64, hashes, "0" * 64)
        for i in [0, 1]:
            changed = read(HERE / "results/draft.json")["tasks"]
            changed[0][i] = "0" * 64
            with self.assertRaises(ValueError):
                submission.verify_digest(h, changed)

    def test_linked_inputs(self):
        with TemporaryDirectory() as tmp, patch.object(check, "BUILD", Path(tmp)):
            folder = Path(tmp) / "draft" / "documents"
            folder.mkdir(parents=True)
            for ext in ("json", "npy"):
                file = folder / ("0." + ext)
                file.symlink_to(folder / "missing")
                with self.assertRaisesRegex(ValueError, "Linked"):
                    check.load_run("documents", T, {}, 0, hidden=True)
                file.unlink()

    @unittest.skipUnless(
        (BUILD / "draft/documents/79.npy").exists(), "needs local replay"
    )
    def test_real_draft_alterations(self):
        info = read(RESULTS / "draft.json")
        t = series(read(BUILD / "hidden.json")[0]["series"])
        x, log = check.load_run(
            "documents", t, read(BUILD / "final.json"), 0, hidden=True
        )
        self.assertTrue(np.array_equal(x[0], x[-1]))
        self.assertEqual(
            info["tasks"][0], [check.array_hash(x), check.fingerprint(log)]
        )
        x[0, 0, 0] += 1
        log["turns"][0]["gap"]["topic"] = "altered"
        for col, new in enumerate([check.array_hash(x), check.fingerprint(log)]):
            altered = read(RESULTS / "draft.json")["tasks"]
            altered[0][col] = new
            with self.assertRaises(ValueError):
                submission.verify_digest(info["sha256"], altered)

    def test_matched_time_preserves_source_and_falls_back(self):
        doc = Source(
            "original", "Shop sales will increase by 20% on 2024-01-02 for 2 hours."
        )
        claim = row(start="2024-01-02", duration="2 hours", source="A")
        oracle = dict(
            claim,
            window={
                "start": "2024-01-03",
                "duration": "2 hours",
                "quote": "2024-01-03 / 2 hours",
            },
        )
        call = {"text": json.dumps({"effects": [claim]})}
        with patch.object(selection, "receipt", return_value=call):

            def attempt(w):
                return selection.retime(T, [doc], [("extract", "a", 0)], [w])

            ops, _, _, n = attempt(oracle)
            self.assertEqual(n, 1)
            self.assertEqual(ops[0].window.start, "2024-01-03")
            self.assertEqual(ops[0].source, ops[0].window.source)
            self.assertEqual(ops[0].quote, doc.text)
            self.assertNotIn("since", ops[0].window.quote)
            ops, _, _, n = attempt(
                dict(oracle, window={"start": "2024-01-03", "quote": "2024-01-03"})
            )
            self.assertEqual(n, 0)
            self.assertEqual(ops[0].window.start, "2024-01-02")


class FrozenLimits(unittest.TestCase):
    """These checks reproduce review findings before the learned gate. No claim of semantic safety."""

    def test_single_dated_morning_can_repeat(self):
        doc = Source(
            "x", "Shop sales will increase by 20% on the morning of 2024-01-02."
        )
        ops, _ = proposals(T, [row(source="A", hours=[6, 12])], [doc], None)
        self.assertEqual(len(ops[0].ticks), 42)

    def test_document_wide_matches_can_pass(self):
        for text in (
            "Shop sales will not in fact increase by 20% on 2024-01-02 for 2 hours.",
            "Shop sales will increase by 20% on 2024-01-02. Delivery will take 2 hours.",
        ):
            ops, _ = proposals(
                T,
                [row(source="A", start="2024-01-02", duration="2 hours")],
                [Source("x", text)],
                None,
            )
            self.assertEqual(len(ops), 1)

    def test_minutes_can_be_reparsed_as_hours(self):
        self.assertIn("11:10:00 pm", expand("11:10 pm", T))
