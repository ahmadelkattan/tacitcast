"""MiniLM tape invariants and an optional isolated model check."""

import json
import os
import subprocess
import unittest
from concurrent.futures import ThreadPoolExecutor
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from public.pwd3 import ranker


class RankerTests(unittest.TestCase):
    def setUp(self):
        Path("build").mkdir(exist_ok=True)
        tmp = TemporaryDirectory(dir="build")
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "ranks.jsonl"

    def test_record_resume_and_offline_replay(self):
        score = Mock(return_value=4.12345677)
        with patch.object(ranker, "_load", return_value=score):
            r = ranker.Ranker(record=True, path=self.path)
            with ThreadPoolExecutor(4) as threads:
                self.assertEqual(
                    list(threads.map(lambda _: r("q", "é"), range(12))), [4.123457] * 12
                )
            score.assert_called_once_with("q", "é")
            r.flush()
            score.return_value = -2.556
            resumed = ranker.Ranker(record=True, path=self.path)
            self.assertEqual(resumed("q", "é"), 4.123457)
            self.assertEqual(resumed("é", "q"), -2.556)
            resumed.flush()
        saved = self.path.read_bytes()
        rows = [json.loads(line) for line in saved.splitlines()]
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows, sorted(rows))
        self.assertTrue(all(len(k) == 64 for k, _ in rows))
        with patch.object(ranker, "_load", side_effect=AssertionError):
            replay = ranker.Ranker(path=self.path)
            self.assertEqual(replay("é", "q"), -2.556)
            self.assertEqual(replay("q", "é"), 4.123457)
            with self.assertRaises(FileNotFoundError):
                replay("q", "e")
            replay.flush()
        self.assertEqual(self.path.read_bytes(), saved)

    def test_ambiguous_or_nonfinite_entries_rejected(self):
        row = json.dumps(["c" * 64, 1.0]) + "\n"
        for content in [row * 2, row.replace("1.0", "NaN")]:
            self.path.write_text(content)
            with self.assertRaises(ValueError):
                ranker.Ranker(record=True, path=self.path)

    def test_wrong_checkpoint_never_loaded_or_downloaded(self):
        self.path.with_name("config.json").write_text("{}")
        with (
            patch.object(ranker, "FOLDER", self.path.parent),
            patch("socket.socket.connect", side_effect=AssertionError),
            self.assertRaisesRegex(ValueError, "digest"),
        ):
            ranker.Ranker(record=True, path=self.path)("query", "passage")
        self.assertFalse(self.path.exists())

    @unittest.skipUnless(
        all((ranker.FOLDER / f).is_file() for f in ranker.FILES),
        "Optional MiniLM weights",
    )
    def test_offline_cpu_pair(self):
        env = os.environ.copy()
        python = env.pop("PUBLIC_MODEL_PYTHON", None)
        if python:
            result = subprocess.run(
                [
                    python,
                    "-m",
                    "unittest",
                    "-v",
                    "tests.test_pwd3_ranker.RankerTests.test_offline_cpu_pair",
                ],
                env=env,
                check=False,
                text=True,
                capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            if "skipped=1" in result.stderr:
                self.skipTest("Optional model packages")
            self.assertIn("Ran 1 test", result.stderr)
            return
        if not (find_spec("torch") and find_spec("transformers")):
            self.skipTest("Optional model packages")

        with patch("socket.socket.connect", side_effect=AssertionError):
            record = ranker.Ranker(record=True, path=self.path)
            query = "Which river runs through Paris?"
            text = "The Seine runs through Paris. " * 150
            value = record(query, text)
            self.assertGreater(value, 0)
            self.assertEqual(value, round(value, 6))
            self.assertEqual(record(query, text + "Trailing words."), value)
            record.flush()
            self.assertEqual(ranker.Ranker(path=self.path)(query, text), value)
