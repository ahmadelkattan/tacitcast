"""Synthetic local drafts only. Never read benchmark files or call a model."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from public import submission as previous
from public.acquisition.submission import METADATA, check, prepare


def record(i, *, labelled=False):
    task = SimpleNamespace(id=f"sample_{i}", future=tuple(range(1 + i % 3)))
    return SimpleNamespace(task=task, target=(1,) if labelled else ())


class SubmissionTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "draft"
        self.path = self.folder / "forecasts.jsonl"
        self.meta = self.folder / "metadata.json"
        self.rows = [record(80, labelled=True), *(record(i) for i in range(80))]
        for i, row in enumerate(self.rows[1:]):
            x = np.zeros((4, 100, len(row.task.future)))
            x[3] = 100 * i + np.arange(100)[:, None]
            np.save(self.root / f"pool-{i}.npy", x, allow_pickle=False)

    def write(self, **kwargs):
        return prepare(self.rows, self.folder, root=self.root, **kwargs)

    def test_round_three_id_order_and_offline_verification(self):
        digest = self.write()
        self.assertEqual(self.write(expected=digest), digest)
        self.assertEqual(METADATA.keys(), previous.METADATA.keys())
        self.assertEqual(json.loads(self.meta.read_text())["type"], "agentic")
        self.assertEqual(previous.validate(self.path, self.rows), digest)
        output = [json.loads(line) for line in self.path.read_text().splitlines()]
        self.assertEqual(len(output), 80)
        for i, item in enumerate(output):
            self.assertEqual(item["benchmark_id"], f"sample_{i}")
            self.assertEqual(item["samples"][99], [100 * i + 99] * (1 + i % 3))
        (self.root / "pool-0.npy").unlink()
        self.assertEqual(check(self.rows, self.folder, expected=digest), digest)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            check(self.rows, self.folder, expected="0" * 64)
        with self.assertRaisesRegex(ValueError, "one pooled"):
            self.write()

    def test_partial_inputs_bad_dtype_and_digest_do_not_replace_draft(self):
        with self.assertRaisesRegex(ValueError, "hidden split"):
            prepare(self.rows[:-1], self.folder, root=self.root)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.write(expected="0" * 64)
        self.assertFalse(self.path.exists())
        self.assertFalse(self.meta.exists())
        digest = self.write()
        for bad in (
            np.zeros((3, 100, 1)),
            np.zeros((4, 99, 1)),
            np.zeros((4, 100, 2)),
            np.zeros((4, 100, 1), dtype=bool),
            np.full((4, 100, 1), np.nan),
            np.full((4, 100, 1), np.inf),
        ):
            np.save(self.root / "pool-0.npy", bad, allow_pickle=False)
            with self.assertRaisesRegex(ValueError, "finite paths"):
                self.write()
            self.assertEqual(check(self.rows, self.folder), digest)
        np.save(self.root / "pool-0.npy", np.ones((4, 100, 1)), allow_pickle=False)
        with self.assertRaisesRegex(ValueError, "different forecasts"):
            self.write()
        self.assertEqual(check(self.rows, self.folder), digest)

    def test_custom_content_survives(self):
        self.write()
        custom = json.dumps({**METADATA, "contact": "edited"})
        self.meta.write_text(custom)
        with self.assertRaisesRegex(ValueError, "customized"):
            self.write()
        self.assertEqual(self.meta.read_text(), custom)
        self.meta.unlink()
        self.meta.symlink_to(self.path)
        with self.assertRaisesRegex(ValueError, "Unexpected content"):
            self.write()
        self.meta.unlink()
        self.meta.write_text(json.dumps(METADATA))
        (self.folder / "extra").touch()
        with self.assertRaisesRegex(ValueError, "Unexpected content"):
            self.write()

    def test_only_verified_previous_release_can_be_upgraded(self):
        digest = self.write()
        self.meta.write_text(json.dumps(previous.METADATA))
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.write()
        self.assertEqual(json.loads(self.meta.read_text()), previous.METADATA)
        with patch.object(previous, "EXPECTED", digest):
            self.assertEqual(self.write(), digest)
        self.assertEqual(json.loads(self.meta.read_text()), METADATA)
