import json
import tempfile
import unittest
from pathlib import Path

import llm
from public.pwd4 import archive


def row(text="t", model="m", cost=0.5, prompt=10, completion=5):
    return {
        "text": text,
        "model": model,
        "cost": cost,
        "prompt_tokens": prompt,
        "completion_tokens": completion,
    }


def put(root, stage, key, value):
    folder = root / stage
    folder.mkdir(exist_ok=True)
    (folder / f"{key}.json").write_text(json.dumps(value))


def keys():
    return ["a" * 64, "b" * 64, "c" * 64, "d" * 64]


class Archive(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def fill(self):
        a, b, c, d = keys()
        put(self.root, "fill", a, row("one"))
        put(self.root, "fill", b, row("two"))
        put(self.root, "fill", c, row("three"))
        put(self.root, "reply", d, row("four"))

    def test_pack_keeps_every_receipt_and_lookup_still_finds_it(self):
        self.fill()
        (self.root / "paths").mkdir()
        (self.root / "paths" / "x.npy").write_bytes(b"\x93NUMPY")
        (self.root / "README.md").write_text("readme")
        a, b, c, d = keys()
        places = {
            a: self.root / "fill" / f"{a}.json",
            b: self.root / "fill" / f"{b}.json",
            c: self.root / "fill" / f"{c}.json",
            d: self.root / "reply" / f"{d}.json",
        }
        before = {k: llm._cached(p) for k, p in places.items()}
        self.assertTrue(all(v is not None for v in before.values()))
        archive.pack(self.root)
        self.assertEqual(list(self.root.glob("fill/*.json")), [])
        self.assertEqual(list(self.root.glob("reply/*.json")), [])
        self.assertTrue((self.root / "fill" / "archive.jsonl").is_file())
        self.assertTrue((self.root / "reply" / "archive.jsonl").is_file())
        for k, p in places.items():
            self.assertEqual(llm._cached(p), before[k])
        self.assertEqual((self.root / "paths" / "x.npy").read_bytes(), b"\x93NUMPY")
        self.assertEqual((self.root / "README.md").read_text(), "readme")
        self.assertEqual(len(list(archive.receipts(self.root))), 4)

    def test_pack_twice_merges_new_receipts(self):
        self.fill()
        archive.pack(self.root)
        e = "e" * 64
        put(self.root, "fill", e, row("five"))
        archive.pack(self.root)
        for k in keys()[:3] + [e]:
            self.assertIsNotNone(llm._cached(self.root / "fill" / f"{k}.json"))

    def test_pack_refuses_a_receipt_with_other_fields(self):
        a = keys()[0]
        put(self.root, "fill", a, {**row(), "extra": 1})
        with self.assertRaises(ValueError):
            archive.pack(self.root)
        self.assertTrue((self.root / "fill" / f"{a}.json").is_file())

    def test_pack_refuses_a_changed_receipt(self):
        self.fill()
        archive.pack(self.root)
        put(self.root, "fill", keys()[0], row("different"))
        with self.assertRaises(ValueError):
            archive.pack(self.root)

    def test_bill_sums_by_stage_and_model(self):
        a, b, c, _ = keys()
        put(self.root, "fill", a, row(model="m1", cost=0.25, prompt=10, completion=1))
        put(self.root, "fill", b, row(model="m2", cost=None, prompt=20, completion=2))
        put(self.root, "reply", c, row(model="m1", cost=0.5, prompt=30, completion=3))
        out = archive.bill(self.root)
        self.assertEqual(
            out["total"],
            {"calls": 3, "cost": 0.75, "prompt_tokens": 60, "completion_tokens": 6},
        )
        self.assertEqual(
            out["fill"],
            {"calls": 2, "cost": 0.25, "prompt_tokens": 30, "completion_tokens": 3},
        )
        self.assertEqual(
            out["reply"],
            {"calls": 1, "cost": 0.5, "prompt_tokens": 30, "completion_tokens": 3},
        )
        self.assertEqual(
            out["m1"],
            {"calls": 2, "cost": 0.75, "prompt_tokens": 40, "completion_tokens": 4},
        )
        self.assertEqual(
            out["m2"],
            {"calls": 1, "cost": 0.0, "prompt_tokens": 20, "completion_tokens": 2},
        )

    def test_manifest_detects_a_change(self):
        self.fill()
        archive.pack(self.root)
        (self.root / "SHA256SUMS").write_text(archive.manifest(self.root))
        archive.verify(self.root)
        target = self.root / "fill" / "archive.jsonl"
        data = bytearray(target.read_bytes())
        data[5] ^= 1
        target.write_bytes(bytes(data))
        with self.assertRaises(ValueError):
            archive.verify(self.root)
        (self.root / "SHA256SUMS").write_text(archive.manifest(self.root))
        archive.verify(self.root)
        (self.root / "new.txt").write_text("x")
        with self.assertRaises(ValueError):
            archive.verify(self.root)


class Released(unittest.TestCase):
    """The archive in the repository, as it was packed after the last recorded call."""

    RESULTS = Path(__file__).resolve().parents[1] / "public" / "pwd4" / "results"

    def test_every_file_is_the_one_the_checksum_list_names(self):
        archive.verify(archive.ROOT)

    def test_the_cost_file_is_the_sum_of_the_receipts(self):
        self.assertEqual(archive.bill(), json.loads(archive.COSTS.read_text()))

    def test_the_session_stayed_under_its_hard_limit(self):
        self.assertLess(archive.bill()["total"]["cost"], 20.0)

    def test_no_loose_receipt_is_left_beside_an_archive(self):
        self.assertEqual(sorted(archive.ROOT.glob("*/*.json")), [])

    def test_a_receipt_holds_five_fields_and_no_request(self):
        for stage, key, row in archive.receipts():
            self.assertEqual(set(row), archive.FIELDS, (stage, key))
            self.assertRegex(key, r"^[0-9a-f]{64}$")

    def test_the_table_by_commit_adds_up_to_the_cost_file(self):
        rows = json.loads(archive.BY_COMMIT.read_text())
        total = json.loads(archive.COSTS.read_text())["total"]
        self.assertEqual(sum(r["calls"] for r in rows), total["calls"])
        self.assertAlmostEqual(sum(r["cost"] for r in rows), total["cost"], places=6)

    def test_the_intake_counts_are_those_of_the_receipts(self):
        from public.pwd4 import audit

        self.assertEqual(audit.intake(), json.loads((self.RESULTS / "intake.json").read_text()))


if __name__ == "__main__":
    unittest.main()
