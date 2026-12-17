"""The publisher's separate task numbering must never be treated as an archive key."""

import unittest
from dataclasses import replace

from public.data import ARCHIVE, Record, Task
from public.reference import SITE, align, compare


class ReferenceTest(unittest.TestCase):
    def setUp(self):
        task = Task("b", "entity", "units", "series", "D", ("past",), (1,), ("future",))
        self.record = Record(task, (), (2,), ())
        self.page = {
            "id": "a",
            "metadata": {"targetDescription": task.description},
            "series": {
                "historyTimestamps": ["past"],
                "historyValues": [1],
                "futureTimestamps": ["future"],
                "futureValues": [2],
            },
        }

    def test_alignment_is_by_inputs_then_verify_targets(self):
        decoy = replace(self.record, task=replace(self.record.task, id="a", description="other"))
        hidden = replace(self.record, target=())
        self.assertEqual(align([decoy, self.record, hidden], [self.page]), {"a": self.record})
        for column in self.page["series"]:
            page = {**self.page, "series": {**self.page["series"], column: [99]}}
            with self.subTest(column=column), self.assertRaises(ValueError):
                align([self.record], [page])

    def test_no_duplicates_or_target_disambiguation(self):
        other = replace(self.record, target=(99,))
        with self.assertRaises(ValueError):
            align([self.record, other], [self.page])
        with self.assertRaises(ValueError):
            align([self.record], [self.page, self.page])

    @unittest.skipUnless(ARCHIVE.is_file() and (SITE / ".git").exists(), "optional site and data")
    def test_pinned_site_is_point_only(self):
        rows = compare()
        self.assertEqual(len(rows), 10)
        for row in rows.values():
            self.assertEqual(set(row), {"n", "sMAE", "sRMSE"})
            self.assertEqual(row["n"], 175)
        self.assertAlmostEqual(rows["no_context/naive"]["sMAE"], 0.7297441049444839)
        self.assertAlmostEqual(rows["original_context_raw/dp_gemini"]["sRMSE"], 0.2795177742090505)
