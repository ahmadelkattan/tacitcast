"""The manifest of PWD4 runs: every name is a rerunnable configuration, and the result files are what it says."""

import json
import os
import random
import shutil
import subprocess
import sys
import unittest
from dataclasses import asdict
from datetime import UTC, datetime, timezone
from pathlib import Path

import numpy as np

from loop.ledger import Rules
from public.pwd4 import replies, study
from public.pwd4.listen import options

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "public" / "pwd4" / "results"
BUILD = ROOT / "build" / "pwd4"
NEEDED = (BUILD / "inputs" / "strict.json", ROOT / "build" / "loop" / "pool.json", ROOT / "build" / "pwd3" / "history.json")


def switched_off(text):
    return {part.split("=")[0] for part in text.split(",") if part}


class Manifest(unittest.TestCase):
    def test_every_run_is_a_valid_configuration(self):
        for runs in (study.development(), study.locked()):
            for name, run in runs.items():
                self.assertIsInstance(options(run["rules"]), Rules, name)
                self.assertIn(run["world"], ("own", "true", "strict", "pooled"), name)
                self.assertIn(run["rounds"], (0, 2), name)
                self.assertIn(run.get("habit", "plain"), ("plain", "terse", "eager"), name)
                self.assertIn(run.get("model", "cheap"), ("cheap", "strong", "other"), name)

    def test_a_round_only_switches_things_on(self):
        for k in range(1, max(study.OFF)):
            self.assertLessEqual(switched_off(study.OFF[k + 1]), switched_off(study.OFF[k]), k)
        self.assertEqual(set(study.OFF), set(study.ROUNDS))

    def test_the_final_loop_is_the_record_at_its_defaults(self):
        self.assertEqual(study.OFF[study.FINAL], "")
        self.assertEqual(options(study.OFF[study.FINAL]), Rules())
        # Round 8's two rules were dropped: both are switches that stay off.
        self.assertFalse(Rules().settled)
        self.assertFalse(Rules().weigh)
        for name, switch in study.ROUND8.items():
            self.assertNotEqual(options(switch), Rules(), name)

    def test_the_samples_are_the_seeded_draws_they_claim_to_be(self):
        self.assertEqual(sorted(random.Random("pwd4-assistants").sample(range(133), 45)), list(study.SAMPLE))
        self.assertLessEqual(set(study.STRONG), set(study.SAMPLE))
        self.assertEqual(len(study.STRONG), 26)

    def test_a_locked_arm_with_a_development_run_of_the_same_name_has_the_same_settings(self):
        development, locked = study.development(), study.locked()
        shared = set(development) & set(locked)
        self.assertGreaterEqual(len(shared), 20)
        for name in shared:
            self.assertEqual(development[name], locked[name], name)

    def test_every_run_has_its_result_file_and_no_other_is_published(self):
        runs = study.development()
        files = {p.name[4:-5] for p in RESULTS.glob("run-*.json")}
        self.assertEqual(files, set(runs))
        for name, run in runs.items():
            kept = json.loads((RESULTS / f"run-{name}.json").read_text())
            how = kept["settings"]
            self.assertEqual((how["world"], how["rules"], how["rounds"]), (run["world"], run["rules"], run["rounds"]), name)
            self.assertEqual(how["record"], asdict(options(run["rules"])), name)  # every switch as the run used it
            self.assertEqual(how["person"], "strong" if run.get("strong_person") else "cheap", name)
            self.assertEqual(kept["tasks"], len(run["rows"]) if run.get("rows") else 133, name)

    @unittest.skipUnless(all(p.exists() for p in NEEDED), "needs the detached inputs under build")
    def test_a_run_replays_offline_and_gives_its_published_scores(self):
        """Three tasks of the primary run, with no key in reach, scored here against the result file."""
        from public.metrics import score
        from public.pwd4 import judge

        name, rows = f"test-replay-{os.getpid()}", (0, 50, 68)
        run = study.development()[f"strict-r{study.FINAL}"]
        args = study.command(name, {**run, "rows": rows})
        env = {k: v for k, v in os.environ.items() if k not in ("OPENROUTER_API_KEY", "LLM_API_KEY")}
        env.update(CUDA_VISIBLE_DEVICES="", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
        folder = BUILD / "runs" / name
        try:
            done = subprocess.run(args, cwd=ROOT, env=env, capture_output=True, text=True, check=False)
            self.assertEqual(done.returncode, 0, done.stderr[-600:])
            kept = json.loads((RESULTS / f"run-strict-r{study.FINAL}.json").read_text())["per_task"]
            tasks = judge.development()
            for n in rows:
                _, r, _ = tasks[n]
                paths = np.load(folder / f"{n}.npy", allow_pickle=False)
                self.assertEqual(kept[n]["id"], r.task.id)
                self.assertAlmostEqual(score(paths[1], r.target)["sCRPS"], kept[n]["loop"], places=9)
                self.assertAlmostEqual(score(paths[-1], r.target)["sCRPS"], kept[n]["last"], places=9)
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    @unittest.skipUnless(all(p.exists() for p in NEEDED), "needs the detached inputs under build")
    def test_a_clock_the_record_refuses_leaves_the_forecast_alone(self):
        """A series whose clock repeats a wall-clock time: the run goes on, and that task keeps the forecaster's paths."""
        root = ROOT / "build" / f"pwd4-refusal-test-{os.getpid()}"
        row = json.loads((BUILD / "inputs" / "tasks.json").read_text())[0]
        # Stamps with offsets, as a clock that crosses the end of daylight saving gives them: two readings share one
        # wall-clock time. The series itself is valid, because the instants still increase.
        stamp = datetime.fromisoformat
        for side in ("past", "future"):
            row["series"][side] = [stamp(t).replace(tzinfo=UTC).isoformat() for t in row["series"][side]]
        a, b = stamp(row["series"]["past"][4]), stamp(row["series"]["past"][6])
        row["series"]["past"][5] = a.replace(tzinfo=timezone(-(b - a) / 4)).isoformat()
        try:
            (root / "inputs").mkdir(parents=True)
            (root / "inputs" / "tasks.json").write_text(json.dumps([row]))
            (root / "inputs" / "own.json").write_text(json.dumps([[]]))
            env = {k: v for k, v in os.environ.items() if k not in ("OPENROUTER_API_KEY", "LLM_API_KEY")}
            env.update(CUDA_VISIBLE_DEVICES="", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
            args = study.command("refused", {"world": "own", "rules": "", "rounds": 0}, root=root)
            done = subprocess.run(args, cwd=ROOT, env=env, capture_output=True, text=True, check=False)
            self.assertEqual(done.returncode, 0, done.stderr[-600:])
            trace = json.loads((root / "runs" / "refused" / "0.json").read_text())
            self.assertIn("repeats a wall-clock time", trace["refused"])
            paths = np.load(root / "runs" / "refused" / "0.npy", allow_pickle=False)
            self.assertEqual(paths.shape[0], 2)
            self.assertTrue(np.array_equal(paths[0], paths[1]))
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_python_is_the_interpreter_the_command_uses(self):
        args = study.command("x", study.development()["own-r1"])
        self.assertEqual(args[:4], [sys.executable, "-m", "public.pwd4.listen", "own"])


class RepliesTest(unittest.TestCase):
    """Round 8's second test: one word from a person against two agreeing texts, on retail series."""

    def test_the_forecast_step_never_opens_next_week(self):
        import inspect

        self.assertNotIn("eval", inspect.getsource(replies.forecast))

    @unittest.skipUnless(
        all(p.exists() for p in (Path("build/retail"), Path("public/recordings/pwd4/stockout.npz"), replies.INPUT, replies.RESULT)),
        "needs the retail data, the recordings and the claims file",
    )
    def test_the_result_file_matches_a_rerun_and_weighing_equals_never_asking(self):
        kept = json.loads(replies.RESULT.read_text())["reliability"]
        rows, paths, asked = replies.forecast()
        self.assertEqual(asked, len(rows) * len(replies.RELIABILITY) * len(replies.ERRORS) * len(replies.ARMS))
        report = replies.score(rows, paths)
        for q, table in report.items():
            for e in map(str, replies.ERRORS):
                self.assertTrue(table[e]["weigh_equals_never_asked"])
                for arm in ("never", "veto", "weigh"):
                    self.assertAlmostEqual(table[e][arm], kept[q][e][arm], places=9)
        # With a person who is never wrong, obeying a bare no is better than ignoring it, whatever the texts' rate.
        for q in report:
            self.assertGreater(report[q]["0.0"]["weigh_vs_veto_interval"][0], 0)


if __name__ == "__main__":
    unittest.main()
