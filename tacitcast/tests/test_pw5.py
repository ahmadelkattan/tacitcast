"""Front-door checks with published PW4 traces and miniature, synthetic files."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import demo
import plot_asking
import preflight
import replay_locked
from evaluator.pw4.export import HERE
from public.pwd4 import arrays, final


class EntryPoints(unittest.TestCase):
    def test_published_figure(self):
        for accuracy, expected in (
            (50, (-0.20, -0.25)),
            (74, (-0.20, -0.25)),
            (78, (0.28, 0.0236)),
            (100, (2.92, 1.5284)),
        ):
            self.assertEqual(plot_asking.values(accuracy), expected)
        svg = plot_asking.draw()
        self.assertEqual(plot_asking.FIGURE.read_bytes(), svg.encode("utf-8"))
        runs = json.loads(plot_asking.SUMMARY.read_bytes())["results"]
        for mode in ("human-rate", "default-rate", "oracle"):
            # A single loop point represents both recorded policies.
            self.assertEqual(runs[mode]["pwd4"]["net"], runs[mode]["pwd6"]["net"])
            for desk in ("ordinary", "pwd6"):
                net = runs[mode][desk]["net"] / 100
                self.assertIn(f"{net:+.2f}".replace("-", "−"), svg)

    def test_trace_rendering(self):
        files = {
            path.relative_to(HERE).as_posix(): path.read_text()
            for path in [HERE / "summary.json", *HERE.glob("trace/*.jsonl")]
        }
        for branch in demo.BRANCHES.values():
            with self.subTest(branch=branch), redirect_stdout(io.StringIO()) as out:
                demo.show(files, branch)
                result = out.getvalue()
                self.assertIn(
                    "ordinary -49.20 (96 calls) | loop -72.50 (38 calls)", result
                )
                self.assertIn(result.splitlines()[3], (Path(__file__).resolve().parents[2] / "README.md").read_text())
                self.assertIn("S01-J01-20251106/allocation/rep_se", result)
                self.assertIn("S01-J01-20251113/allocation/rep_se", result)
                if branch == "on-time":
                    self.assertIn("Demand 140. Net vs records +7.55.", result)
                if branch == "stale":
                    self.assertIn("Demand 100. Net vs records -22.45.", result)

    def test_preflight_reports_bad_missing_and_empty_files(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
            root = Path(folder)
            (root / "wrong").write_bytes(b"corrupt")
            (root / "empty").touch()
            checks = [(root / f, "0" * 64) for f in ("empty", "wrong", "gone")]
            self.assertEqual(len(preflight.inspect_files("toy", checks)), 3)


class DigestOrder(unittest.TestCase):
    """Use the archive's actual folder hash functions, with no benchmark data."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "prepared"
        (self.root / "inputs").mkdir(parents=True)
        (self.root / "fit").mkdir()
        (self.root / "inputs/third.json").write_text("[7]")
        self.stub = Path(tmp.name) / "expected"
        self.stub.mkdir()
        (self.stub / "inputs").mkdir()
        self.produce(self.stub, {}, 1)
        manifest = self.stub / "manifest.json"
        manifest.write_text(json.dumps(arrays.build(self.stub)))
        self.published = arrays.OUT
        self.enterContext(patch.object(arrays, "OUT", manifest))
        self.enterContext(redirect_stdout(io.StringIO()))

    @staticmethod
    def produce(root, arms, jobs):
        for name in ("runs/fake", "old/other"):
            (root / name).mkdir(parents=True)
            (root / name / "0.npy").write_bytes(b"fixture")
        (root / "inputs/pooled.json").write_text("[]")

    def test_first_and_repeat_run_then_bad_prior(self):
        with patch.object(replay_locked, "forecast", self.produce):
            replay_locked.replay(self.root, 1)
            self.assertEqual(arrays.check(self.root), [])
            replay_locked.replay(self.root, 1)
            prior = self.root / "old/other/0.npy"
            prior.write_bytes(b"local mismatch")
            with self.assertRaisesRegex(SystemExit, "local arrays differ"):
                replay_locked.replay(self.root, 1)
            self.assertEqual(prior.read_bytes(), b"local mismatch")

    def test_bad_first_run_leaves_no_outputs(self):
        def wrong(root, arms, jobs):
            self.produce(root, arms, jobs)
            (root / "runs/fake/0.npy").unlink()

        with (
            patch.object(replay_locked, "forecast", wrong),
            self.assertRaisesRegex(SystemExit, "published digests"),
        ):
            replay_locked.replay(self.root, 1)
        self.assertFalse((self.root / "old").exists())
        self.assertFalse((self.root / "runs").exists())
        self.assertFalse((self.root / "inputs/pooled.json").exists())

    def test_published_manifest_rejects_an_unrelated_complete_local_run(self):
        # Local consistency alone must never pass the first comparison.
        with patch.object(replay_locked, "forecast", self.produce):
            replay_locked.replay(self.root, 1)
            with (
                patch.object(arrays, "OUT", self.published),
                self.assertRaisesRegex(SystemExit, "published digests"),
            ):
                replay_locked.replay(self.root, 1)

    def test_same_commands_as_archived_worker_driver(self):
        # Record command lines only. No worker opens inputs or produces forecasts.
        with (
            patch.object(final, "_call") as call,
            patch.dict(final.ROOTS, locked=self.root),
        ):
            final.run(jobs=1)
            expected = [item.args[0] for item in call.call_args_list]
        with patch.object(final, "_call") as call:
            replay_locked.forecast(self.root, final.verify()["arms"], 1)
        self.assertEqual([item.args[0] for item in call.call_args_list], expected)
        for item in call.call_args_list:
            self.assertIs(item.kwargs["record"], False)
            self.assertNotIn("--record", item.args[0])
