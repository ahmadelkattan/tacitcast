"""Cross-fold isolation, provenance, scope, stopping and runtime boundaries."""

import ast
import os
import subprocess
import sys
import unittest
from dataclasses import fields
from unittest.mock import patch

from effects import Effect, Window
from loop.types import Series, Source
from public.pwd3 import check, policy, train
from public.pwd3.evidence import Candidate, check_card, proposals
from public.pwd3.folds import FILE
from public.pwd3.io import BUILD, HERE, read
from public.pwd3.record import Fact, stop_at, update
from public.pwd3.sensitivity import unscaled
from tests.test_pwd3_clock import T, row


def card(k):
    return {
        "id": k,
        "coverage": 1.0,
        "entity": True,
        "clock": True,
        "time": True,
        "amount": True,
        "negation": False,
        "variable": True,
        "quotes": {},
        "logit": 1.0,
        "dated": True,
        "judge": 0.9,
        "event": "power outage",
        "side": "future",
        "sign": "up",
    }


def candidate(k="one", value=10, past=False):
    w = Window(start="2024-01-02", duration="1 hour", source=k, quote="witness")
    if past:
        e = Effect("correction", k, "witness", window=w)
    else:
        e = Effect(
            "excursion",
            k,
            "witness",
            window=w,
            unit="percent",
            direction="up",
            value=value,
        )
    return Candidate(e, (0,), 0.0, 0)


class RecordTests(unittest.TestCase):
    def test_record_persists_and_contradiction_requires_question(self):
        facts = [Fact(candidate(), 1, 0.9)]
        cards = {k: card(k) for k in ("one", "two", "three")}
        kept, log = update(
            T, 2, facts, ["two", "three"], cards, [candidate("two", 20)], None, None
        )
        self.assertEqual(kept, facts)
        self.assertEqual(len(log["comparisons"]), 2)
        self.assertEqual(log["comparisons"][0]["relation"], "contradiction")
        self.assertEqual(log["questions"][0]["field"], "confirmation")
        self.assertFalse(any("removed" in d for d in log["decisions"]))
        self.assertEqual(
            policy.missing([policy_stub()], kept, cards, log)[1]["field"],
            "confirmation",
        )

    def test_no_replacement_without_paired_history_win(self):
        old = Fact(candidate(past=True), 1, 0.8)
        op = candidate("two", past=True)
        op = Candidate(op.effect, (0, 1), 0.2, 2)
        cards = {k: card(k) for k in ("one", "two")}
        with patch("public.pwd3.record.compare", return_value=(0.1, 0.05, 2)):
            facts, _ = update(T, 2, [old], ["two"], cards, [op], None, None)
            self.assertEqual(facts, [old])
        with (
            patch("public.pwd3.record.compare", return_value=(0.1, 0.2, 2)),
            patch("public.pwd3.record.replay", return_value=(0.2, 2)),
        ):
            facts, log = update(T, 2, [old], ["two"], cards, [op], None, None)
            self.assertEqual(facts[0].learned, 2)
            self.assertEqual(log["decisions"][0]["removed"], [old.summary()])
            self.assertEqual(log["decisions"][0]["comparison"]["ticks"], 2)

    def test_trace_tamper(self):
        f = Fact(candidate(), 1, 0.9)
        turn = {
            "round": 1,
            "new": ["one"],
            "comparisons": [],
            "decisions": [{"status": "accepted", "candidate": f.summary()}],
            "record": [f.audit({"one": Source("one", "original quote")})],
        }
        check.verify_record([turn])
        with self.assertRaises(ValueError):
            check.verify_record(
                [
                    turn,
                    {
                        "round": 2,
                        "new": [],
                        "comparisons": [],
                        "record": [],
                        "decisions": [],
                    },
                ]
            )

    def test_stop_never_uses_future_rounds(self):
        self.assertEqual(stop_at([(0.0, 0), (0.05, 3), (-1.0, 8)]), 2)
        self.assertEqual(stop_at([(-0.05, 3), (1.0, 8)]), 0)
        self.assertEqual(stop_at([(0.0, 0), (0.0, 0), (0.0, 0)]), 3)


def policy_stub():
    from loop.types import Need

    return Need(
        "shop",
        "shop",
        "sales",
        "2024-01-01",
        "2024-01-03",
        "change",
        "what",
        0.1,
        "outage",
    )


class EvidenceTests(unittest.TestCase):
    def test_claim_quotes_and_rejection(self):
        s = Source(
            "one", "Shop sales will not increase by 20% on 2024-01-02 for 2 hours."
        )
        c = check_card(
            T,
            s,
            {
                "entity": "Shop",
                "time": "next week",
                "number": "20%",
                "variable": "sales",
            },
            lambda *a: 0.0,
        )
        self.assertEqual(c["unquoted"], ["time"])
        self.assertTrue(c["negation"])
        item = row(start="2024-01-02", duration="2 hours", source="A")
        valid, rejected = proposals(T, [item], [s], None)
        self.assertEqual(valid, [])
        self.assertIn("Negated", rejected[0]["reason"])

    def test_missing_time_and_bad_units_remain_inferences(self):
        s = Source("one", "Shop sales will increase by 20% on 2024-01-02 for 2 hours.")
        good = row(start="2024-01-02", duration="2 hours", source="A")
        valid, bad = proposals(
            T,
            [
                good,
                dict(good, value=30),
                row(start="tomorrow", duration="2 hours", source="A"),
            ],
            [s],
            None,
        )
        self.assertEqual(valid[0].ticks, (0, 1))
        self.assertEqual(len(bad), 2)
        self.assertTrue(bad[-1]["unresolved"])

    def test_post_hoc_scale_guard(self):
        effect = {
            "unit": "level",
            "value": 1.0,
            "witnesses": [{"quote": "1.0 (normalized)"}],
        }
        self.assertTrue(unscaled(effect, T))
        self.assertFalse(unscaled(dict(effect, unit="factor"), T))


class IsolationTests(unittest.TestCase):
    def test_training_is_insensitive_to_excluded_blocks(self):
        blocks = [(i // 2, 0) for i in range(10)]
        rows = [
            {k: [([float(i % 2)], i % 2, 1.0)] for k in ("verifier", "routing")}
            for i in range(10)
        ]
        fit, log = train.train(rows, blocks, 2)
        self.assertEqual(set(log["train"]), set(range(10)) - {4, 5})
        for i in (4, 5):
            rows[i] = None
        self.assertEqual(train.train(rows, blocks, 2)[0], fit)

    def test_assignment(self):
        groups = read(FILE)
        ids = [t for f in groups for b in f for t in b]
        self.assertEqual(
            (len(groups), sum(map(len, groups)), len(ids), len(set(ids))),
            (5, 85, 199, 199),
        )

    def test_no_label_fields_or_imports(self):
        self.assertEqual(
            {f.name for f in fields(Series)},
            {
                "description",
                "entity",
                "variable",
                "frequency",
                "past",
                "future",
                "history",
            },
        )
        for mod in (
            "cards",
            "clock",
            "evidence",
            "people",
            "policy",
            "record",
            "predict",
            "examples",
            "prerank",
            "ranker",
            "io",
            "baseline",
        ):
            tree = ast.parse((HERE / (mod + ".py")).read_text())
            for node in ast.walk(tree):
                if isinstance(node, ast.Attribute):
                    self.assertNotIn(
                        node.attr,
                        (
                            "target",
                            "evidence",
                            "labels_public",
                            "gt_evidence",
                            "future_values",
                            "document_role",
                        ),
                    )
                if isinstance(node, ast.ImportFrom):
                    self.assertNotIn(
                        node.module,
                        (
                            "public.data",
                            "public.metrics",
                            "public.audit",
                            "prepare",
                            "directory",
                            "train",
                            "history",
                            "evaluate",
                            "diagnose",
                        ),
                    )

    def test_file_guard(self):
        code = """from public.pwd3.io import guard
guard()
for path in ('build/Dr-CiK_public.tar.gz','public/pwd3/folds.json','build/pwd3/history.json','build/pwd3/people.json','build/pwd3/tasks.json','build/pwd3/summary.json','build/pwd3/runs/documents/0.json','build/pwd3/draft/documents/0.json','public/pwd3/results/summary.json','build/loop/heldout.json','build/pwd3/labels/people.json','build/pwd3/oracle/current.json','public/acquisition/release/heldout.json.gz','build/loop/heldout-gold.json'):
    try: open(path,'rb')
    except PermissionError: pass
    else: raise AssertionError(path)
try: import public.data
except PermissionError: pass
else: raise AssertionError('data imported')
"""
        subprocess.run([sys.executable, "-c", code], check=True)

    @unittest.skipUnless(
        (BUILD / "runs" / "documents" / "198.json").exists(),
        "needs prepared PWD3 traces",
    )
    def test_full_real_record_and_offline_replay(self):
        check.verify_fits()
        weights = read(BUILD / "weights.json")
        from public.pwd3.io import series

        for i, item in enumerate(read(BUILD / "inputs.json")):
            check.load_run("documents", series(item["series"]), weights[i], i)
        code = """import socket
from public.pwd3.io import *
from public.pwd3.cards import pool_for
from public.pwd3.ranker import Ranker
from public.pwd3.policy import listen
def denied(*a,**kw): raise AssertionError('network')
socket.socket.connect=denied
guard()
t=series(read(BUILD/'inputs.json')[0]['series'])
x,log=listen(t,pool_for(False),Client(),Ranker(),Model(),read(BUILD/'weights.json')[0])
print(sha256(np.asarray(x,dtype="<f8").tobytes()).hexdigest())
"""
        env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("LLM_API_KEY", "OPENROUTER_API_KEY")
        }
        actual = subprocess.check_output(
            [sys.executable, "-c", code], env=env, text=True
        )
        reference = read(BUILD / "tasks.json")[0]["arms"]["documents"]
        self.assertEqual(actual.strip(), reference["paths"])
