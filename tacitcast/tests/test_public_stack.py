"""Reproduce the design cohort. Exercise release guards only with synthetic rows."""

import json
import tempfile
import unittest
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

from public.baselines import agent, direct, study
from public.baselines.extract import extract
from public.baselines.tape import Tape, key
from public.data import (
    ARCHIVE,
    SPLIT,
    Record,
    Source,
    Task,
    cohort,
    family,
    group,
    make_split,
)
from public.model import STACK_ROOT, StackClient, costs

TASK = Task(
    "task_1000",
    "shop",
    "units",
    "extra description",
    "1 day",
    ("2025-01-01", "2025-01-02"),
    (12.0, 15.0),
    ("2025-01-03", "2025-01-04"),
)
SOURCES = (Source("A", "A large event"),)
BASE = np.tile([5.0, 7.0], (100, 1))


class RequestTest(unittest.TestCase):
    def test_matched_inputs_and_no_labels(self):
        client = Mock()
        client.request.return_value = {}
        direct.draw(TASK, SOURCES, client, 0)
        direct.draw(TASK, SOURCES, client, 0, dated=True)
        agent.predict(TASK, SOURCES, client, lambda h, n: BASE)
        extract(TASK, SOURCES, client)
        for call in client.request.call_args_list:
            data = call.args[2]
            self.assertFalse(
                {"id", "target", "description", "roles", "future_values"} & data.keys()
            )
            self.assertNotIn(TASK.id, json.dumps(data))
            self.assertNotIn(TASK.description, json.dumps(data))
            self.assertIn(SOURCES[0].text, json.dumps(data))
        self.assertEqual(len(client.request.call_args_list), 4)
        self.assertEqual(direct.inputs(TASK, ())["context"], [])

    def test_reject_bad_draws_and_stop_at_25(self):
        c = Mock()
        bad = [[1], [True, 1], ["2", 3], [3, np.nan], [3, np.inf], [1e150, 2]]
        c.request.side_effect = [{"forecast": values} for values in bad + [[1, 2]] * 25]
        x, trace = direct.predict(TASK, SOURCES, c)
        self.assertEqual(trace, {"attempts": 31, "valid": 25, "fallback": False})
        np.testing.assert_array_equal(x, np.tile([1, 2], (25, 1)))
        self.assertEqual(
            [call.kwargs["draw"] for call in c.request.call_args_list], list(range(31))
        )
        c = Mock()
        c.request.return_value = {}
        x, trace = direct.predict(TASK, (), c)
        self.assertEqual(trace, {"attempts": 32, "valid": 0, "fallback": True})
        np.testing.assert_array_equal(
            x, study._base(np.asarray(TASK.history), TASK, "seasonal", 1731)
        )

    def test_interpreter_is_bounded_and_atomic(self):
        new = agent.execute(BASE, TASK.history, [["mul", 0, 1, 0.4], ["cap", 1, 1, 2.5]])
        np.testing.assert_array_equal(new[0], [2, 2.5])
        np.testing.assert_equal(
            agent.execute(BASE, TASK.history, [["lag", 0, 1, 2]])[0], TASK.history
        )
        for op in [
            ["import", 0, 1, 1],
            ["set", 0, 1, True],
            ["lag", 0, 1, 3],
            ["mul", -1, 0, 1],
            ["set", 0, 2, 1],
            ["spread", 0, 1, -2],
            ["set", 0, 1, np.inf],
            ["add", False, 1, 3],
            ["set", 0],
            "__import__('os')",
        ]:
            with self.subTest(op=op), self.assertRaises(ValueError):
                agent.execute(BASE, TASK.history, [["set", 0, 1, 0], op])
        for actions in [[["mul", 0, 1, 1e40]] * 3, [["add", 0, 0, 1]] * 33]:
            with self.assertRaises(ValueError):
                agent.execute(BASE, TASK.history, actions)
        np.testing.assert_array_equal(BASE[0], [5, 7])

    def test_replay_does_not_open_network_or_accept_unpriced_output(self):
        with tempfile.TemporaryDirectory() as root, patch("llm._complete") as network:
            with self.assertRaises(FileNotFoundError):
                StackClient(root=root).request("direct", "test", {})
            network.assert_not_called()
            with (
                patch("llm.chat", return_value='{"program":[NaN]}'),
                patch("llm._cached", return_value={"cost": 0.0001}),
            ):
                self.assertEqual(StackClient(root=root).request("agent", "test", {}), {})
            with (
                patch("llm.chat", return_value="{}"),
                patch("llm._cached", return_value={}),
                self.assertRaises(ValueError),
            ):
                StackClient(root=root).request("agent", "test", {})

    def test_design_receipt_and_model_integrity(self):
        manifest = (STACK_ROOT / "SHA256SUMS").read_text().splitlines()
        self.assertGreater(len(manifest), 250)
        for line in manifest:
            digest, filename = line.split("  ")
            self.assertEqual(
                sha256((STACK_ROOT / filename).read_bytes()).hexdigest(), digest, filename
            )

    def test_tape_key_tracks_model_input_and_rejects_bad_arrays(self):
        k = key("timesfm", TASK.history, 2)
        self.assertEqual(k, key("timesfm", [12 + 1e-14, 15], 2))
        for args in [
            ("timesfm", TASK.history, 3),
            ("bolt", TASK.history, 2),
            ("timesfm", [12, 14], 2),
        ]:
            self.assertNotEqual(k, key(*args))
        with tempfile.TemporaryDirectory() as folder:
            tape = Tape("timesfm", folder=folder)
            with self.assertRaises(ValueError):
                tape.save(TASK.history, 2, BASE)
            writer = Tape("timesfm", record=True, folder=folder)
            writer.save(TASK.history, 2, BASE)
            np.testing.assert_array_equal(tape(TASK.history, 2), BASE)
            for x in (BASE[1:], np.full((100, 2), np.nan)):
                writer.save(TASK.history, 2, x)
                with self.assertRaises(ValueError):
                    tape(TASK.history, 2)


class ProtocolTest(unittest.TestCase):
    def test_clock_linked_variants_and_manifest(self):
        a = replace(TASK, frequency="1 hour", variable="traffic")
        b = replace(a, variable="occupancy rate", history=(99.0, 8.0))
        self.assertEqual(group(a), group(b))
        self.assertNotEqual(group(a), group(replace(a, past=("other",))))
        self.assertEqual(group(TASK), group(replace(TASK, entity="another")))
        manifest = json.loads(SPLIT.read_text())
        d, h = set(manifest["design"]), set(manifest["heldout"])
        self.assertEqual((len(d), len(h), len(d & h)), (100, 99, 0))
        self.assertIn("task_108", d)

    @unittest.skipUnless(ARCHIVE.is_file(), "optional Dr-CiK input archive")
    def test_input_only_assignment_no_exact_or_group_crossover(self):
        design, held = ([r.task for r in cohort(name)] for name in ("design", "heldout"))
        self.assertEqual(make_split((held + design)[::-1]), json.loads(SPLIT.read_text()))
        for fn in (group, lambda t: t.history):
            self.assertFalse(set(map(fn, design)) & set(map(fn, held)))
        for tasks, blocks, gift in ((design, 43, 43), (held, 42, 42)):
            self.assertEqual(len(set(map(group, tasks))), blocks)
            self.assertEqual(sum(family(t) == "GIFT-CTX-like" for t in tasks), gift)

    def test_stronger_control_and_margin_can_veto(self):
        frozen = study.frozen()
        self.assertEqual((frozen["control"], frozen["comparator"]), ("tirex", "dated_gold"))
        self.assertAlmostEqual(frozen["margin"], 0.0144635895)
        names = [*study.BASES, *(m + s for m in study.METHODS for s in ("_none", "_gold"))]
        row = Record(TASK, (), (1, 2), SOURCES)

        def decide(**changes):
            values = dict.fromkeys(names, 0.4)
            values.update(tirex=0.33, dated_gold=0.29, stack=0.28)
            values.update(changes)
            table = {k: {"sCRPS": v} for k, v in values.items()}
            return study.decision(table, [row], [table], frozen)["passes"]

        self.assertTrue(decide())
        self.assertFalse(decide(direct_none=0.29))
        self.assertFalse(decide(agent_gold=0.25))
        self.assertFalse(decide(stack=0.31))
        self.assertFalse(decide(stack=0.33))

    def test_joint_release_once_on_mock_rows_only(self):
        row = Record(TASK, (), (1.0, 2.0), SOURCES)
        valid = {"round1": {TASK.id: BASE}}

        def issue(predictions):
            return study.joint_release(predictions, expected_arms=("round1",))

        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(study, "OUTPUT", Path(folder)),
            patch.object(study, "cohort", return_value=[row]),
            patch.object(study, "predict_row", side_effect=lambda *a, **k: ({"stack": BASE}, {})),
            patch.object(study, "report", return_value=({"ok": True}, [])) as report,
        ):
            for pred in (
                {},
                {"decoy": valid["round1"]},
                {"round1": {}},
                {"round1": {TASK.id: BASE[:1]}},
                {"round1": {TASK.id: BASE * np.nan}},
            ):
                with self.assertRaises(ValueError):
                    issue(pred)
            report.assert_not_called()
            self.assertEqual(list(Path(folder).iterdir()), [])
            self.assertTrue(issue(valid)["ok"])
            saved = json.loads((Path(folder) / "heldout.json").read_text())
            self.assertIn("loop/round1", saved["inputs"]["predictions"][TASK.id])
            with self.assertRaises(FileExistsError):
                issue(valid)
            report.assert_called_once()

    @unittest.skipUnless(ARCHIVE.is_file(), "optional Dr-CiK input archive")
    def test_offline_design_reproduction(self):
        with (
            patch("llm._complete", side_effect=AssertionError("paid request")),
            patch("socket.socket.connect", side_effect=AssertionError("network")),
        ):
            summary, detail = study.design()
            example = study.example("task_108")
        self.assertEqual(summary["choices"], study.frozen())
        self.assertTrue(summary["decision"]["passes"])
        self.assertEqual(len(detail), 100)
        self.assertEqual(
            {row["id"] for row in detail}, set(json.loads(SPLIT.read_text())["design"])
        )
        for k, expected in {
            "stack": 0.26629640366,
            "phase": 0.29363062754,
            "timesfm": 0.33425333579,
            "tirex": 0.32703586936,
            "dated_gold": 0.28927179045,
            "direct_gold": 0.34029065444,
            "agent_gold": 0.47264225891,
            "review_gold": 0.32121796279,
            "unwrapped_gold": 0.32079333878,
        }.items():
            self.assertAlmostEqual(summary["models"][k]["sCRPS"], expected, places=8)
        self.assertEqual(summary["diagnostics"]["counts"]["applied"], 45)
        self.assertEqual(summary["diagnostics"]["counts"]["tier/stated"], 45)
        self.assertAlmostEqual(summary["diagnostics"]["ranks25"]["stack"], 0.26643384278)
        self.assertTrue(all(v == 0 for v in study.frozen()["trust"].values()))
        self.assertAlmostEqual(example["after"]["sCRPS"], 0.28596265154)
        for i, t in enumerate(example["clock"]):
            self.assertAlmostEqual(t["adjusted"], t["usual"] * (0.4 if 4 <= i < 10 else 1))
        self.assertGreaterEqual(sum(c["calls"] for c in costs(STACK_ROOT).values()), 9129)
