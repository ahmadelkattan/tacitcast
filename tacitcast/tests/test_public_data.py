"""No provider, data download or secret lookup in the public tests."""

import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from public.data import ARCHIVE, Source, Task, load, messages
from public.fields import annotate, parse, structure
from public.harness import ask
from public.metrics import paired, score
from public.model import Client
from public.record import context
from public.respondent import QUESTIONS, Respondent

TASK = Task(
    "place",
    "P",
    "traffic",
    "road traffic",
    "1 day",
    ("2024-01-01", "2024-01-02"),
    (3.0, 4.0),
    ("2024-01-03", "2024-01-04"),
)


class Stub:
    def __init__(self, **outputs):
        self.outputs = outputs

    def choose(self, stage, prompt, data):
        return self.outputs.get(stage, {})


class DataTest(unittest.TestCase):
    def test_strip_order_and_metadata(self):
        raw = [
            {"role": "supporting", "content": "red", "document_id": "doc_1"},
            {"role": "distractor", "content": "blue", "document_id": "doc_2"},
        ]
        self.assertEqual(messages(raw), messages(reversed(raw)))
        self.assertTrue(
            all(set(vars(s)) == {"id", "text"} and len(s.id) == 64 for s in messages(raw))
        )
        self.assertFalse({"target", "evidence", "roles", "messages"} & set(vars(TASK)))

    def test_reject_unverified_archive_and_missing_recording(self):
        with TemporaryDirectory() as d, patch("llm._complete", side_effect=AssertionError):
            path = Path(d) / "bad"
            path.write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "checksum"):
                load(path)
            with self.assertRaises(FileNotFoundError):
                Client(root=Path(d)).choose("check", "", {})

    def test_witness_cannot_invent_or_exceed_budget(self):
        lines = (Source("real", "Office is shut."), Source("other", "x" * 301))
        client = Stub(wording={"when": "A", "effect": "B", "text": "extra claims"})
        witness = Respondent(TASK.id, lines, client, TASK.past[-1])
        result = ask(TASK, witness, client)
        self.assertEqual(result.sources, (lines[0],))
        self.assertEqual(result.audit[1]["response"], "unsure")
        self.assertEqual(sum(a["cost_taps"] for a in result.audit), 2)
        with self.assertRaises(ValueError):
            ask(TASK, witness, client)
        with self.assertRaises(ValueError):
            Respondent("test", (), client, TASK.past[-1])
        for bad in (None, {}, "A extra", "unknown", 1):
            client = Stub(wording={"when": bad})
            witness = Respondent(TASK.id, lines, client, TASK.past[-1])
            q = {"kind": "context", "place": TASK.id, "text": QUESTIONS[0]}
            self.assertIsNone(witness.answer(TASK.id, q, [], TASK.past[-1]))

    def test_whole_number_and_quote_binding(self):
        s = Source("source", "From 2024-01-03 for 1 day, traffic down by 120%.")
        fields, _ = annotate((s,))
        row = {"route": "up", "start": "A", "end": "B", "effect": "C"}
        texts = {s.id: s.text}
        fact = parse(row, fields, texts)
        self.assertEqual(fact.magnitude(), 120)
        for token in ("20%", "12%", "99%", "120"):
            forged = replace(fact, effect=replace(fact.effect, token=token))
            with self.assertRaises(ValueError):
                forged.check(texts)
        for bad in [
            dict(row, effect="120%"),
            dict(row, start="2024-01-04"),
            dict(row, effect="A"),
            dict(row, route="down"),
            dict(row, amount=10),
        ]:
            with self.assertRaises(ValueError):
                parse(bad, fields, texts)
        with self.assertRaises(ValueError):
            fact.check({"other": s.text})
        with self.assertRaises(ValueError):
            fact.check({"source": s.text.replace("120%", "12%")})
        self.assertFalse(annotate((Source("s", "-10% 12.5e9% abc15% 1,000%"),))[0])

    def test_independent_field_check_and_date_gate(self):
        s = Source("s", "Closed from 2024-01-03 for 1 day")
        row = {"route": "limit", "start": "B", "end": "C", "effect": "A"}
        client = Stub(structure={"facts": [row]})
        self.assertEqual(structure(TASK, (s,), client), [])
        client.outputs["check"] = {"keep": ["A"]}
        self.assertEqual(structure(TASK, (s,), client)[0].route, "limit")
        wrong = replace(s, text=s.text.replace("2024", "2023"))
        self.assertEqual(structure(TASK, (wrong,), client), [])
        client.outputs["structure"] = {"facts": [dict(row, start=1), [], None]}
        self.assertEqual(structure(TASK, (s,), client), [])

    def test_paper_equation_including_denominator_and_cap(self):
        rng = np.random.default_rng(42)
        for n in (1, 2, 25, 100):
            paths, target = rng.normal(size=(n, 9)), rng.normal(size=9)
            direct = (
                np.abs(paths - target).mean() - np.abs(paths[:, None] - paths[None, :]).mean() / 2
            ) / np.abs(target).mean()
            self.assertAlmostEqual(score(paths, target)["sCRPS"], direct, delta=1e-10)
            np.testing.assert_allclose(
                score(paths, target)["sMAE"],
                np.abs(paths.mean(0) - target).sum() / np.abs(target).sum(),
            )
        self.assertEqual(score([[99]], [1]), {"sMAE": 5.0, "sRMSE": 5.0, "sCRPS": 5.0})
        for paths, truth in [([], []), ([[1]], [0]), ([[np.nan]], [3]), ([[2]], [])]:
            with self.assertRaises(ValueError):
                score(paths, truth)

    def test_cluster_pairs(self):
        args = ([(1,), (1,), (2,)], [1.0, 1.0, 3.0], [1.0, 1.0, 0.0])
        result = paired(*args)
        self.assertEqual(result, paired(*args))
        self.assertEqual(result["groups"], 2)
        self.assertEqual(result["gain"], 1)
        self.assertEqual(result["equal_history_gain"], 1.5)


@unittest.skipUnless(ARCHIVE.is_file(), "optional Dr-CiK archive")
class ReleaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load()

    def test_complete_release_and_witness_boundary(self):
        self.assertEqual(len(self.rows), 279)
        self.assertEqual(sum(len(r.evidence) for r in self.rows), 835)
        self.assertEqual(sum(bool(r.target) for r in self.rows), 199)
        for r in self.rows:
            if not r.target:
                self.assertFalse(r.evidence)
                for arm in ("gold", "ask"):
                    with self.assertRaises(ValueError):
                        context(r, arm, Client())
                continue
            result = context(r, "ask", Client())
            self.assertTrue(set(result.sources) <= set(r.evidence[1:]))
            self.assertEqual(len(result.audit), 2)

    def test_all_gold_facts_replay(self):
        for r in self.rows:
            if not r.target:
                continue
            result = context(r, "gold", Client())
            for f in result.facts:
                f.check({s.id: s.text for s in r.evidence})
            self.assertEqual(result, context(r, "gold", Client()))
