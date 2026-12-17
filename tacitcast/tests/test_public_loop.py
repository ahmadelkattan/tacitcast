"""The predictor only accepts detached inputs. All cases here are outcome-free."""

import ast
import json
import subprocess
import sys
import unittest
from dataclasses import fields, replace
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from effects import Effect, Window
from loop.ask import COST, choose
from loop.clock import check_clock, dated
from loop.close import agrees, apply, repair, shrink
from loop.detect import backtests, cards, diagnose
from loop.extract import bind, canonical, extract, vote
from loop.policy import Options, corroborated, execute
from loop.search import Index, check_source
from loop.types import Series, Source
from loop.verify import confirmed_rate, scope_error
from public import data
from public.acquisition import inputs
from public.acquisition.clients import Numerical, Reader
from public.acquisition.fit import bandit, risk_cut, weights
from public.acquisition.joint import frozen_names
from public.acquisition.predict import PRIMARY, batch, expand

DATES = tuple(str(datetime(2024, 1, 1) + timedelta(days=i)) for i in range(33))
T = Series(
    "Shop 901",
    "sales",
    "Daily purchases",
    "1 day",
    DATES[:30],
    (10.0,) * 30,
    DATES[30:],
)
S = Source("s", f"Shop 901 sales increase by 20% from {T.future[0]} for 2 days.")
ROW = {
    "kind": "excursion",
    "source": "A",
    "window": {"start": T.future[0], "duration": "2 days"},
    "direction": "up",
    "unit": "percent",
    "value": 20,
}
PARAMS = {"weights": [1.0] * 6, "cut": 0.6, "ai_cut": 0.7, "theta": [], "trust": {}}


def constant(h, n):
    return np.full((100, n), float(h[-1]))


class Script:
    def __init__(self, ballots=()):
        self.log = []
        self.rows = iter(ballots)

    def request(self, stage, prompt, data, **kw):
        self.log.append((stage, data, kw))
        if stage in ("extract", "repair"):
            return {"effects": next(self.rows, [ROW])}
        if stage in ("open", "search"):
            return {"keep": ["A"], "link": "proposed lead 77%", "next": "confirmation"}
        return {"segments": [{"p": 0.93}] * 3, "terms": "sales increase"}


class BoundaryTest(unittest.TestCase):
    def test_information_contract_and_core_dependencies(self):
        self.assertEqual(
            [f.name for f in fields(Series)],
            [
                "entity",
                "variable",
                "description",
                "frequency",
                "past",
                "history",
                "future",
            ],
        )
        self.assertEqual([f.name for f in fields(Source)], ["id", "text"])
        imports = {
            "math",
            "itertools",
            "dataclasses",
            "datetime",
            "hashlib",
            "re",
            "effects",
            "numpy",
            "collections",
            "functools",
            # Added for the write tool's intake and its readers of times and sizes. All four are standard
            # library and none opens a file or a socket: `json` reads a tool call's arguments (its file
            # reader is still caught below as `load`), `calendar` gives month lengths, `zlib` a stable
            # checksum for a seed, `collections.abc` a type.
            "json",
            "calendar",
            "zlib",
            "collections.abc",
        }
        forbidden = {
            "open",
            "exec",
            "eval",
            "compile",
            "getattr",
            "setattr",
            "globals",
            "locals",
            "__import__",
            "vars",
            "load",
            "loadtxt",
            "fromfile",
            "memmap",
            "genfromtxt",
            "target",
            "future_values",
            "evidence_labels",
            "supporting",
            "labels",
            "roles",
            "gt_evidence",
            "holdings",
            "annotations",
            "labels_public",
            "__closure__",
        }
        for path in Path("loop").rglob("*.py"):
            tree = ast.parse(path.read_text())
            clocks = {
                node.func
                for node in ast.walk(tree)
                if isinstance(node, ast.Call)
                and path.name == "clock.py"
                and ast.unparse(node) == "getattr(w, k)"
            }
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    self.assertTrue(all(i.name in imports for i in node.names), path)
                elif isinstance(node, ast.ImportFrom):
                    # Nested packages can reach their parents inside loop, never above it.
                    internal = 1 <= node.level < len(path.parts)
                    self.assertTrue(internal or node.level == 0 and node.module in imports, path)
                elif isinstance(node, ast.Attribute):
                    self.assertNotIn(
                        node.attr, (forbidden - {"compile"}) | {"evidence"}, path
                    )
                    self.assertFalse(node.attr.startswith("__"), path)
                elif isinstance(node, ast.Name) and node not in clocks:
                    self.assertNotIn(node.id, forbidden, path)
                elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                    self.assertNotIn(node.value, forbidden - {"open", "load"}, path)
        self.assertEqual(len(frozen_names()), 64)

    def test_guard_in_worker_process(self):
        code = """
import sys
from public.acquisition import predict, guard
for name in ('public.data', 'public.audit', 'public.metrics','public.baselines.study','public.acquisition.fit'):
    assert name not in sys.modules, name
guard.install()
for run in (lambda: __import__('public.data'), lambda: __import__('public.acquisition.fit'),
            lambda: open('build/loop/heldout-gold.json'),lambda: open('build/Dr-CiK_public.tar.gz','rb'),
            lambda: open('build/loop/fit/ask0-1.json'),lambda: open('public/split-v2.json'),
            lambda: open('build/stack/heldout.json'), lambda: open('public/acquisition/release/heldout.json.gz')):
    try:
        run()
    except PermissionError:
        continue
    raise AssertionError('unguarded evaluation path')
"""
        result = subprocess.run(
            [sys.executable, "-c", code], capture_output=True, text=True, check=False
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_poisoned_labels_cannot_change_worker_inputs(self):
        docs = [
            {"content": S.text, "role": "supporting"},
            {"content": "unrelated", "role": "distractor"},
        ]
        task = data.Task(
            "private-benchmark-ID", **{f.name: getattr(T, f.name) for f in fields(T)}
        )
        record = data.Record(task, data.messages(docs), (1.0,), (S,))
        changed = replace(
            record,
            target=(90000.0,),
            evidence=(Source("k", "POISON"),),
            messages=data.messages(
                [{"content": d["content"], "role": "fake"} for d in reversed(docs)]
            ),
        )
        with TemporaryDirectory() as tmp, patch.object(inputs, "BUILD", Path(tmp)):
            seen = []
            for item in (record, changed):
                with (
                    patch.object(inputs, "load", return_value=[item]),
                    patch.object(inputs, "cohort", return_value=[item]),
                ):
                    inputs.export("design")
                seen.append(
                    [(Path(tmp) / k).read_bytes() for k in ("pool.json", "design.json")]
                )
            self.assertEqual(seen[0], seen[1])
            self.assertNotIn(b"private-benchmark-ID", seen[0][1])
            self.assertEqual(set(json.loads(seen[0][1])[0]), {"series", "sources"})

    def test_hidden_overlap_is_removed_without_moving_the_forecast(self):
        task = data.Task(
            "h",
            T.entity,
            T.variable,
            T.description,
            T.frequency,
            T.past + T.future[:1],
            T.history + (123456.0,),
            T.future,
        )
        with self.assertRaises(ValueError):
            inputs.project(task)
        self.assertEqual(inputs.hidden_series(task), T)

    def test_no_training_mixed_gold_or_hidden_experiments(self):
        for split, names, train in [
            ("heldout", ["pool"], True),
            ("design", ["gold", "pool"], False),
            ("hidden", ["ask"], False),
            ("hidden", ["gold"], False),
        ]:
            with self.assertRaises(ValueError):
                batch(split, names, initial=train)

    def test_missing_receipts_never_fall_back_to_paid_or_local_inference(self):
        with (
            patch("llm._complete", side_effect=AssertionError),
            patch("socket.socket.connect", side_effect=AssertionError),
        ):
            with self.assertRaises(FileNotFoundError):
                Reader().request("detect", "not a recorded request", {})
            with self.assertRaises(FileNotFoundError):
                Numerical()([4.1525, -12.64], 231)


class EffectTest(unittest.TestCase):
    def setUp(self):
        self.e = bind(T, ROW, {"A": S})

    def test_stated_effect_and_inference(self):
        for tier in ("guess", "history", "computed", "stated"):
            e = replace(self.e, tier=tier)
            x, audit = apply(T, [S], [e], constant)
            expected = [12, 12, 10] if tier == "stated" else [10] * 3
            np.testing.assert_array_equal(x, np.tile(expected, (100, 1)))
            self.assertEqual(
                audit["operations"][0]["status"] == "applied", tier == "stated"
            )
        with self.assertRaises(ValueError):
            bind(T, {**ROW, "tier": "guess"}, {"A": S})

    def test_negated_ideas_disputed_values_and_off_clock(self):
        for phrase in (
            "wasn't",
            "might",
            "if approved",
            "could increase",
            "did not increase",
            "proposal",
            "no change",
        ):
            with self.subTest(phrase=phrase), self.assertRaises(ValueError):
                bind(T, ROW, {"A": Source("q", phrase + " " + S.text)})
        for bad in (
            {"direction": "down"},
            {"value": 21},
            {"window": {"start": T.past[0]}},
            {"unit": "percent", "value": 2},
        ):
            with self.assertRaises(ValueError):
                bind(T, {**ROW, **bad}, {"A": S})

    def test_alternatives_do_not_become_two_events_or_a_consensus(self):
        e = self.e
        other = replace(
            e, window=replace(e.window, start=T.future[2], duration="1 day")
        )
        for candidate, key in [
            (other, "steps"),
            (replace(e, value=23), "value"),
            (replace(e, direction="down"), "direction"),
        ]:
            accepted, conflicts = vote(T, [[e], [e], [candidate]])
            self.assertFalse(accepted)
            self.assertIn(key, conflicts[0]["fields"])
        self.assertEqual(vote(T, [[e, other]] * 3)[0], [e, other])
        self.assertFalse(vote(T, [[e, e], [], []])[0])

    def test_adaptive_sampling_single_repair_and_abstention(self):
        script = Script([[{"bad": True}], [ROW], [ROW], [ROW]])
        ops, audit = extract(T, [S], script)
        self.assertEqual(len(ops), 1)
        self.assertEqual(audit["samples"], 3)
        self.assertEqual([k for k, _, _ in script.log].count("repair"), 1)
        self.assertTrue(script.log[1][1]["errors"])
        self.assertTrue(script.log[2][2]["alt"])
        for mode, count in (("one", 1), ("five", 5), ("adaptive", 1)):
            self.assertEqual(
                extract(T, [S], Script([[]] * 5), mode)[1]["samples"], count
            )
        ops, audit = extract(T, [S], Script([[ROW], [], [], [], []]))
        self.assertFalse(ops)
        self.assertEqual(audit["samples"], 5)
        self.assertEqual(audit["conflicts"][0]["status"], "inference")

    def test_corroboration_requires_another_desk_units_and_direction(self):
        owners = {"s": "events", "t": "sales"}
        for phrase, ok in [
            (S.text, True),
            (S.text.replace("20%", "20 minutes"), False),
            (S.text.replace("increase", "decrease"), False),
            ("might " + S.text, False),
        ]:
            self.assertEqual(corroborated(self.e, [S, Source("t", phrase)], owners), ok)
        self.assertFalse(
            corroborated(
                self.e, [S, Source("t", S.text)], dict.fromkeys(owners, "events")
            )
        )

    def test_dates_do_not_cross_midnight_or_fabricate_precision(self):
        self.assertIn("2024-01-31 13:15", canonical("January 31, 2024 at 1:15 pm"))
        raw = "2024-02-02 overnight at 02:15"
        self.assertEqual(dated(raw), raw)
        w = Window(
            start="10:00", source="x", quote="2024-01-01 10:00 and 2024-01-03 10:00"
        )
        self.assertEqual(check_clock(w), w)
        precise = replace(w, start="2024-01-01 10:00", quote="2024-01-01 10:00:45")
        self.assertEqual(check_clock(precise), precise)

    def test_scope_and_history_veto(self):
        self.assertEqual(
            check_source(T, Source("a", S.text.replace("901", "905"))), "off-entity"
        )
        self.assertEqual(
            check_source(T, Source("a", S.text.replace("2024", "2050"))), "off-window"
        )
        self.assertEqual(
            scope_error(T, replace(self.e, quote=S.text + " tourism revenue")),
            "off-variable",
        )
        e = Effect(
            "correction",
            "x",
            "zero readings",
            Window(start=T.past[1], end=T.past[3], source="x", quote="zero readings"),
        )
        self.assertFalse(agrees(T, e))
        damaged = replace(T, history=(10.0, 0.0, 0.0, 0.0, 1000.0) + T.history[5:])
        self.assertTrue(agrees(damaged, e))
        np.testing.assert_array_equal(repair(damaged, [e], 4), [10] * 4)

    def test_rate_join_does_not_override_conflicts_or_bounded_repairs(self):
        a = Source("x", f"Shop 901 calibration failure began on {T.past[2]}.")
        b = Source("y", "Shop 901 calibration drift increases by 2 units per day.")
        c = Source("z", "Shop 901 additive drift increment 2 units per day.")
        t = replace(T, history=tuple(float(i * 2) for i in range(30)))
        docs = [a, b, c]
        self.assertIsNotNone(confirmed_rate(t, [a], docs, [], []))
        self.assertIsNone(confirmed_rate(t, [a], docs, [], [{"fields": ["value"]}]))
        self.assertIsNone(
            confirmed_rate(t, [a], docs, [Effect("correction", "x", a.text)], [])
        )
        self.assertIsNone(
            confirmed_rate(
                t,
                [a],
                [*docs, Source("d", b.text.replace("2 units", "3 units"))],
                [],
                [],
            )
        )
        self.assertIsNone(confirmed_rate(T, [a], docs, [], []))

    def test_shrinkage_cannot_turn_a_guess_into_a_change(self):
        x = constant(T.history, 3)
        y, w = shrink(
            x,
            x * 2,
            [{"status": "applied", "effect": {"source": "s", "kind": "stop"}}],
            {"kind/stop": 0.5, "job/grid": 0.5},
            {"s": "grid"},
        )
        self.assertEqual(w, 0.25)
        np.testing.assert_array_equal(y, x * 1.25)


class LearningTest(unittest.TestCase):
    def test_origins_and_frozen_threshold(self):
        seen = []

        def model(h, n):
            seen.append(len(h))
            return constant(h, n)

        t = replace(T, history=T.history[:-4] + (100.0,) * 4)
        folds = list(backtests(t, model, [t.history]))
        self.assertEqual(seen, [a for a, *_ in folds])
        self.assertEqual(folds[-1][1], len(T.history))
        self.assertIsNotNone(folds[-1][3][-1])
        diagnostic = diagnose(t, constant, Script())
        policy = {**PARAMS, "cut": 1}
        base = constant(t.history, 3)
        self.assertEqual(len(cards(t, diagnostic, base, policy)[0]), 1)
        needs, _ = cards(t, diagnostic, base, policy, cap=False)
        self.assertEqual(needs[0].kind, "correction")
        self.assertGreater(len(needs), 1)

    def test_risk_correction_and_duplicate_verifiers(self):
        self.assertEqual(risk_cut([[0.5], [0], [0], [0]]), 0.5)
        self.assertEqual(risk_cut([]), 1.0)
        w = weights([([1, 1, 1, None], True), ([0, 0, 1, None], False)])
        self.assertEqual(w[0], w[1])
        self.assertEqual(w[-1], 1.0)

    def test_repeatable_policy_and_logged_probability(self):
        card = cards(
            T, diagnose(T, constant, Script()), constant(T.history, 3), PARAMS
        )[0][0]
        roster = [("a", "sales"), ("b", "grid")]
        q = choose(card, roster, [], 1)
        self.assertEqual(q, choose(card, roster, [], 1))
        self.assertAlmostEqual(sum(c["probability"] for c in q["choices"]), 1)
        self.assertTrue(all(c["probability"] > 0 for c in q["choices"]))
        self.assertEqual(choose(card, roster, [], 1, fixed=True)["person"], "a")
        self.assertIsNone(choose(card, [], [], 1))
        self.assertIsNone(choose(replace(card, value=0), roster, [], 1))
        self.assertEqual(len(bandit([{**q, "reward": -COST}])), len(q["features"]))

    def test_search_then_two_unanswered_taps_no_invented_text(self):
        def run():
            script = Script()
            interrupted = []
            paths, trace, _ = execute(
                T,
                constant,
                script,
                PARAMS,
                Index([S]),
                lambda text: "sales",
                Options(taps=2),
                roster=[("a", "sales"), ("b", "events"), ("c", "grid")],
                answer=lambda who, q: interrupted.append(who),
            )
            self.assertEqual(len(set(interrupted)), 2)
            self.assertEqual(
                [r["question"]["reward"] for r in trace["rounds"][1:]], [-COST] * 2
            )
            self.assertEqual(len(paths), PRIMARY.steps + 1)
            for k, payload, _ in script.log:
                if k == "extract":
                    self.assertNotIn("77%", str(payload))
            return paths, trace

        p, t = run()
        q, u = run()
        np.testing.assert_array_equal(p, q)
        self.assertEqual(t, u)

    def test_expansion_keeps_order_and_all_draws(self):
        for n in (1, 11, 23, 25, 100):
            x = expand(np.arange(n))
            self.assertEqual(len(x), 100)
            self.assertTrue((np.diff(x) >= 0).all())
            np.testing.assert_array_equal(np.unique(x), np.arange(n))
            self.assertLessEqual(np.ptp(np.bincount(x)), 1)


class IntegrationTest(unittest.TestCase):
    @unittest.skipUnless(data.ARCHIVE.exists(), "Verified raw archive required")
    def test_complete_real_trace_is_identical_offline_and_label_invariant(self):
        from public.acquisition.detached import POLICY
        from public.acquisition.predict import run

        original = data.cohort()[0]
        policies = json.loads(POLICY.read_bytes())

        def play(record):
            t = inputs.project(record.task)
            local = tuple(Source(s.id, s.text) for s in record.messages)
            return run(t, local, None, "ask", policies, Numerical(), None)

        poisoned = replace(
            original,
            target=tuple(-1e15 for _ in original.target),
            evidence=(Source("z", "POISON"),),
        )
        with (
            patch("llm._complete", side_effect=AssertionError),
            patch("socket.socket.connect", side_effect=AssertionError),
        ):
            a, x = play(original)
            b, y = play(poisoned)
        self.assertEqual(x, y)
        self.assertNotIn("POISON", json.dumps(x))
        self.assertTrue(x["calls"])
        self.assertLessEqual(sum(bool(r["question"]) for r in x["rounds"]), 2)
        np.testing.assert_array_equal(a, b)

    def test_bounds_and_two_documents_require_exact_links(self):
        sources = {
            "A": Source(
                "size", "Shop 901 sales expected in the range between 5 and 7 units."
            ),
            "B": Source(
                "timing", f"Shop 901 sales event starts at {T.future[0]} for 2 days."
            ),
        }
        row = {
            "source": "A",
            "kind": "bounds",
            "unit": "level",
            "value": 5,
            "upper": 7,
            "window": {**ROW["window"], "source": "B"},
        }
        e = bind(T, row, sources)
        self.assertEqual((e.source, e.window.source), ("size", "timing"))
        with self.assertRaises(ValueError):
            bind(T, {**row, "upper": 8}, sources)
        x, _ = apply(T, sources.values(), [e], constant)
        self.assertTrue((x[:, :2] <= 7).all())
        self.assertTrue((x[:, 2] == 10).all())

    def test_future_only_claim_never_earns_replay_gain(self):
        e = bind(T, ROW, {"A": S})
        _, a = apply(T, [S], [e], constant)
        self.assertEqual(a["validation_ticks"], 0)
        self.assertEqual(a["replay_gain"], 0)

    def test_dry_reading_stops_at_the_floor(self):
        x, log, _ = execute(T, constant, Script(), PARAMS, Index([]), lambda _: "grid")
        self.assertFalse(log["rounds"])
        np.testing.assert_array_equal(x, [x[0]] * 4)


class ReleaseTest(unittest.TestCase):
    def test_acquisition_and_stack_seals(self):
        from public.acquisition.joint import ARCHIVED, RELEASE, ROOT, check_files
        from public.acquisition.ledger import ledger

        for folder in (ARCHIVED, ROOT, RELEASE):
            check_files(folder)
            saved = {
                l.split("  ", 1)[1]
                for l in (folder / "SHA256SUMS").read_text().splitlines()
            }
            present = {
                str(p.relative_to(folder))
                for p in folder.rglob("*")
                if p.is_file() and p.name not in ("SHA256SUMS", ".DS_Store")
            }
            self.assertEqual(present, saved)
        paid = ledger()
        self.assertEqual(paid, json.loads((RELEASE / "costs.json").read_bytes()))
        self.assertLess(paid["new_usd"], 25)

    def test_joint_manifest_and_published_result_consistency(self):
        from public.acquisition.joint import RELEASE, released
        from public.acquisition.tables import render

        report = released()
        inputs = json.loads((RELEASE / "heldout-inputs.json").read_bytes())
        self.assertEqual(inputs, report["inputs"])
        self.assertEqual(frozen_names(), inputs["arms"])
        self.assertEqual(len(report["tasks"]), 99)
        self.assertEqual(len(report["summary"]["models"]), 84)
        self.assertEqual(
            set(inputs["predictions"]),
            set(json.loads(data.SPLIT.read_bytes())["heldout"]),
        )
        for row in report["tasks"]:
            hashes = inputs["predictions"][row["id"]]
            self.assertEqual(set(hashes), set(report["summary"]["models"]))
            self.assertEqual(hashes["timesfm"], hashes["loop/r0"])
            self.assertEqual(row["scores"]["loop/r0"], row["scores"]["timesfm"])
        for split, title in [("design", "Design"), ("heldout", "Held-out")]:
            stats = json.loads((RELEASE / (split + "-analysis.json")).read_bytes())
            self.assertEqual(
                render(stats, title), (RELEASE / (split + ".md")).read_text()
            )
            if split == "heldout":
                self.assertEqual(stats["models"], report["summary"]["models"])
