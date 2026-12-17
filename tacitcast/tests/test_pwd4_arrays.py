"""The published digests of the locked run's arrays of paths match the arrays a local rerun left."""

import json
import unittest
from pathlib import Path

from public.pwd4 import arrays, final

ROOT = Path(__file__).resolve().parents[1]


class Arrays(unittest.TestCase):
    def test_the_digests_cover_every_frozen_arm_and_both_earlier_readers(self):
        published = json.loads(arrays.OUT.read_text())
        frozen = json.loads((ROOT / "public" / "pwd4" / "frozen.json").read_text())
        self.assertEqual(sum(f["arrays"] for f in published["folders"].values()), published["arrays"])
        self.assertEqual({k for k in published["folders"] if k.startswith("old/")}, {"old/ceiling", "old/documents"})
        self.assertEqual(len([k for k in published["folders"] if k.startswith("runs/")]), len(frozen["arms"]))

    def test_a_local_rerun_left_the_arrays_the_digests_name(self):
        if not any(final.ROOTS["locked"].glob("runs/*/*.npy")):
            self.skipTest("no local rerun of the locked arms: run `python -m public.pwd4.final run`")
        self.assertEqual(arrays.check(), [])


if __name__ == "__main__":
    unittest.main()
