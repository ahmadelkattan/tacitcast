"""The final scorer: what is frozen, how a share and its interval are computed, and which fit PWD3's parts use."""

import inspect
import json
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from public.pwd4 import final, old, study

ROOT = Path(__file__).resolve().parents[1]
WEIGHTS = ROOT / "build" / "pwd4" / "fit" / "weights.json"


class Share(unittest.TestCase):
    def test_the_share_is_the_ratio_of_summed_gains(self):
        blocks = [["a"], ["a"], ["b"], ["c"]]
        base, arm, top = [1.0, 1.0, 1.0, 1.0], [0.5, 1.0, 0.9, 1.0], [0.0, 1.0, 0.5, 0.8]
        got = final.share(blocks, base, arm, top)
        self.assertAlmostEqual(got["share"], 0.6 / 1.7)
        self.assertLessEqual(got["interval"][0], got["share"])
        self.assertGreaterEqual(got["interval"][1], got["share"])

    def test_no_share_of_a_gain_that_is_not_there(self):
        got = final.share([["a"], ["b"]], [1.0, 1.0], [0.5, 0.5], [1.0, 1.0])
        self.assertIsNone(got["share"])
        self.assertIsNone(got["interval"])
        self.assertEqual(got["draws_left_out"], 10000)

    def test_draws_where_the_reference_gains_nothing_are_counted(self):
        got = final.share([["a"], ["b"]], [1.0, 1.0], [0.5, 1.0], [0.0, 1.0])
        self.assertEqual(got["share"], 0.5)
        self.assertEqual(got["interval"], [0.5, 0.5])
        self.assertGreater(got["draws_left_out"], 2000)  # both draws fell on the block with no gain: a quarter of them


class Frozen(unittest.TestCase):
    def test_the_comparisons_name_arms_that_are_run(self):
        arms = set(study.locked())
        fixed = {"timesfm", "supplied_stack", "pwd3_listener_refit:stopped", "pwd3_open_search:stopped", "pwd3_reader_true_texts:stopped"}
        for label, a, b in final.COMPARISONS:
            for name in (a, b):
                self.assertTrue(name in fixed or name.split(":")[0] in arms, (label, name))
                if name not in fixed:
                    self.assertIn(name.split(":")[1], ("zero", "asked1", "asked2"), label)
        self.assertEqual(len({label for label, _, _ in final.COMPARISONS}), len(final.COMPARISONS))

    def test_the_primary_is_the_final_loop_in_the_strict_stream(self):
        self.assertEqual(final.PRIMARY, f"strict-r{study.FINAL}")
        self.assertEqual(study.locked()[final.PRIMARY]["rules"], "")

    def test_the_rehearsal_tasks_are_development_tasks_with_every_assistant_recorded(self):
        self.assertLessEqual(set(final.REHEARSAL), set(study.STRONG))
        self.assertEqual(len(final.REHEARSAL), 12)

    def test_arms_that_share_model_calls_run_in_one_lane(self):
        lanes = final._lanes(study.locked())
        self.assertEqual(lanes[0][:4], ["own-r7", "strict-r7", "true-r7", "pooled-r7"])
        self.assertEqual(sorted(n for lane in lanes for n in lane), sorted(study.locked()))
        for lane in lanes[1:]:
            self.assertEqual(len(lane), 1)
            run = study.locked()[lane[0]]
            self.assertTrue(run.get("habit", "plain") != "plain" or run.get("model", "cheap") != "cheap")

    def test_a_change_to_a_watched_file_stops_every_locked_step(self):
        files = final.digests()
        self.assertIn("loop/ledger.py", files)
        self.assertIn("public/pwd4/final.py", files)
        frozen = {
            "files": dict(files), "amendments": [], "arms": json.loads(json.dumps(study.locked())),
            "record": json.loads(json.dumps(final.asdict(final.Rules()))), "comparisons": [list(c) for c in final.COMPARISONS],
        }  # fmt: skip
        with patch.object(final, "read", return_value=frozen):
            final.verify()
            for change in (
                {"files": {**files, "loop/ledger.py": "0" * 64}},
                {"files": {k: v for k, v in files.items() if k != "loop/when.py"}},
                {"arms": {**frozen["arms"], "one-more": {}}},
                {"record": {**frozen["record"], "confirm": 1.0}},
                {"comparisons": frozen["comparisons"][:-1]},
            ):
                with patch.object(final, "read", return_value={**frozen, **change}), self.assertRaises(SystemExit):
                    final.verify()
            # A change entered as an amendment, with its digest, is accepted.
            amended = {**frozen, "files": {**files, "loop/ledger.py": "0" * 64}, "amendments": [{"file": "loop/ledger.py", "sha256": files["loop/ledger.py"]}]}
            with patch.object(final, "read", return_value=amended):
                final.verify()

    @unittest.skipUnless(final.FROZEN.exists(), "written by `python -m public.pwd4.final freeze`")
    def test_nothing_watched_has_changed_since_the_freeze(self):
        final.verify()


class Refit(unittest.TestCase):
    """PWD3's learned parts, when run on a set of their own, use the one fit made on unlocked tasks."""

    def test_the_old_listener_reads_its_fit_from_the_task_set_and_stamps_it(self):
        source = inspect.getsource(old.run)
        self.assertIn('read(root / "fit" / "weights.json")', source)
        self.assertIn("fit=stamp", source)

    def test_the_scorer_refuses_a_run_made_with_another_fit(self):
        source = inspect.getsource(final._old)
        self.assertIn('.get("fit") != fit', source)

    def test_the_fit_is_made_from_unlocked_tasks_only(self):
        from public.pwd4 import fit

        source = inspect.getsource(fit.build)
        self.assertIn("judge.development()", source)
        self.assertNotIn("check" + "_set", source)  # the door to the locked set, spelled so that this file does not name it
        self.assertEqual(json.loads(final.FIT.read_text())["tasks"], 133)

    @unittest.skipUnless(WEIGHTS.exists(), "needs the fit under build")
    def test_the_published_digest_is_the_fit_on_disk(self):
        digest = sha256(json.dumps(json.loads(WEIGHTS.read_text()), sort_keys=True).encode()).hexdigest()
        self.assertEqual(digest, json.loads(final.FIT.read_text())["digest"])


if __name__ == "__main__":
    unittest.main()
