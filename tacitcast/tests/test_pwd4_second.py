"""The second tests and diagnostics: every published result file is accounted for, and each has an offline command."""

import unittest
from pathlib import Path

from public.pwd4 import second

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "public" / "pwd4" / "results"
OTHERS = ("development.json", "fit.json", "replies.json", "intake.json", "costs.json", "costs-by-commit.json")
# Under `results/final`: the one locked scoring, which only `python -m public.pwd4.final score` writes.
AFTER = ("locked.json",)
NEEDED = (
    "build/pwd4/fills",
    "build/pwd4/inputs/company.json",
    "build/pwd4/inputs/answers.json",
    "build/pwd4/ceiling",
    "build/pwd4/human/runs/draft",
    "build/retail",
    "build/loop/pool.json",
)


class SecondResults(unittest.TestCase):
    def test_every_result_file_is_accounted_for(self):
        for path in sorted(RESULTS.glob("*.json")):
            name = path.name
            self.assertTrue(
                name.startswith("run-") or name in OTHERS or name in second.FILES,
                f"{name} is neither a run, a named result nor in second.FILES",
            )

    def test_every_listed_file_exists(self):
        for name in second.FILES:
            self.assertTrue((RESULTS / name).is_file(), name)
        for name in second.SLOW:
            self.assertIn(name, second.FILES)

    def test_every_command_is_offline_and_names_a_module(self):
        for name, args in {**second.FILES, **second.FINAL}.items():
            self.assertTrue(args[0].startswith("public.pwd4."), name)
            self.assertTrue((ROOT / (args[0].replace(".", "/") + ".py")).is_file(), name)
            self.assertNotIn("--record", args, name)

    def test_every_result_made_after_the_freeze_is_accounted_for(self):
        final = RESULTS / "final"
        if not final.is_dir():
            self.skipTest("nothing has been made after the freeze")
        for path in sorted(final.glob("*.json")):
            self.assertIn(path.name, {*second.FINAL, *AFTER}, path.name)

    @unittest.skipUnless((ROOT / "build/pwd4/runs/strict-r7/49.json").exists(), "the development runs are not here")
    def test_one_task_can_be_walked_from_a_text_to_the_forecast_change(self):
        from public.pwd4 import walk

        text = walk.walk(49)
        for part in ("the write tool", "The record with no question asked", "What the record asks", "the answer tool", "after asking"):
            self.assertIn(part, text)
        self.assertNotRegex(text, r"task_\d+")

    @unittest.skipUnless(all((ROOT / p).exists() for p in NEEDED), "the build folder's inputs are not here")
    def test_the_offline_commands_rewrite_every_file_unchanged(self):
        changed, failed = second.replay()
        self.assertEqual((changed, failed), ([], []))


if __name__ == "__main__":
    unittest.main()
