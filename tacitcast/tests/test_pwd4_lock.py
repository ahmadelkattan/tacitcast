import json
import re
import unittest
from pathlib import Path

from public import data
from public.pwd4 import lock

ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "public" / "pwd4" / "final.py"


class LockedSet(unittest.TestCase):
    @unittest.skipUnless(data.ARCHIVE.is_file(), "optional Dr-CiK archive")
    def test_list_follows_the_committed_rule(self):
        labelled = [r.task for r in data.load() if r.target]
        self.assertEqual(lock.make(labelled), json.loads(lock.FILE.read_text()))

    @unittest.skipUnless(data.ARCHIVE.is_file(), "optional Dr-CiK archive")
    def test_whole_blocks_and_about_a_third(self):
        labelled = [r.task for r in data.load() if r.target]
        hidden = lock.locked_ids()
        blocks = {}
        for task in labelled:
            blocks.setdefault(data.group(task), set()).add(task.id in hidden)
        self.assertTrue(all(len(v) == 1 for v in blocks.values()))
        self.assertEqual(sum(True in v for v in blocks.values()), 28)
        self.assertEqual(len(blocks), 85)

    def test_only_the_final_scorer_may_open_it(self):
        with self.assertRaises(PermissionError):
            lock.check_set([])

    def test_the_gap_split_opens_locked_tasks_only_after_their_one_scoring(self):
        from unittest import mock

        from public.pwd4 import gap

        with mock.patch.object(gap, "SCORED", ROOT / "build" / "no-such-file.json"):
            for step in (gap.raw_rows, gap.references, gap.packets, gap.verify):
                with self.assertRaises(PermissionError):
                    step(locked=True)
        packets, labels, table = gap.places(True)
        for path in (packets, labels, table):
            self.assertIn("final", path.parts)

    @unittest.skipUnless(data.ARCHIVE.is_file(), "optional Dr-CiK archive")
    def test_development_drops_locked_rows(self):
        rows = data.load()
        kept = lock.development(rows)
        self.assertFalse({r.task.id for r in kept} & lock.locked_ids())
        self.assertEqual(len(rows) - len(kept), 66)

    def test_no_other_module_calls_the_door(self):
        for folder in ("public", "loop", "tests"):
            for path in (ROOT / folder).rglob("*.py"):
                if path in (FINAL, ROOT / "public" / "pwd4" / "lock.py", Path(__file__).resolve()):
                    continue
                self.assertNotIn("check_set", path.read_text(), path)

    def test_every_module_that_opens_tasks_filters_them(self):
        """A PWD4 module that loads tasks or the archive must drop the locked rows itself."""
        for path in (ROOT / "public" / "pwd4").rglob("*.py"):
            text = path.read_text()
            if path.name in {"lock.py", "final.py"}:
                continue
            if not re.search(r"data\.load\(|\bload\(\)|from public\.data import|data\.ARCHIVE|tarfile", text):
                continue
            self.assertRegex(text, r"lock\.development\(|lock\.locked_ids\(", path)

    @unittest.skipUnless(data.ARCHIVE.is_file(), "optional Dr-CiK archive")
    def test_the_task_sets_under_build_hold_what_they_should(self):
        """Development inputs name no locked row, and the locked set's inputs name nothing else. Row numbers only."""
        labelled = [r.task.id for r in data.load() if r.target]
        hidden = lock.locked_ids()
        locked_rows = {i for i, name in enumerate(labelled) if name in hidden}
        build = ROOT / "build" / "pwd4"
        for folder in (build, build / "rehearsal"):
            file = folder / "inputs" / "tasks.json"
            if file.exists():
                self.assertFalse({row["row"] for row in json.loads(file.read_text())} & locked_rows, file)
        file = build / "final" / "inputs" / "tasks.json"
        if file.exists():
            self.assertEqual({row["row"] for row in json.loads(file.read_text())}, locked_rows)

    @unittest.skipUnless(data.ARCHIVE.is_file(), "optional Dr-CiK archive")
    def test_no_real_sentence_of_the_time_test_set_comes_from_a_locked_task(self):
        """The time reader was developed against these sentences. None may be found only in a locked task's texts."""
        cases = json.loads((ROOT / "public" / "pwd4" / "timeset.json").read_text())["cases"]
        words = {c["words"] for c in cases if c["group"] == "corpus"}
        self.assertGreater(len(words), 90)
        hidden = lock.locked_ids()
        elsewhere, locked = set(), set()
        for r in data.load():
            (locked if r.task.id in hidden else elsewhere).update(s.text for s in r.messages)
        unseen = {w for w in words if not any(w in text for text in elsewhere)}
        self.assertFalse({w for w in unseen if any(w in text for text in locked - elsewhere)})

    def test_development_outputs_name_no_locked_task(self):
        hidden = lock.locked_ids()
        folder = ROOT / "public" / "pwd4"
        for path in folder.rglob("*"):
            if not path.is_file() or path.suffix not in {".json", ".jsonl", ".csv", ".md"}:
                continue
            if path.name == "locked.json" or "final" in path.relative_to(folder).parts:
                continue
            found = set(re.findall(r"task_\d+", path.read_text())) & hidden
            self.assertFalse(found, f"{path} names locked tasks")
        scanned = 0
        for pattern in ("pwd4*/**/*.json", "pwd4*/**/*.jsonl"):  # the replies are packed, one .jsonl archive a stage
            for path in (ROOT / "public" / "recordings").glob(pattern):
                if "final" in path.parts:
                    continue
                scanned += 1
                self.assertFalse(set(re.findall(r"task_\d+", path.read_text())) & hidden, path)
        self.assertGreater(scanned, 0, "no recording was scanned")


if __name__ == "__main__":
    unittest.main()
