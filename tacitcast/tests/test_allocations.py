import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from openpyxl import load_workbook

from allocation_book import read_allocations, write_allocations


class AllocationBookTest(unittest.TestCase):
    def test_round_trip(self):
        rows = [
            (week, depot, sku, i)
            for week in ("2025-12-29", "2026-01-05")
            for depot in ("North", "South", "East", "West")
            for i, sku in enumerate(("J01", "J02", "S01"))
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "weekly.xlsx"
            write_allocations(path, rows)
            self.assertEqual(read_allocations(path), rows)
            book = load_workbook(path)
            self.assertEqual(book.sheetnames, ["North", "South", "East", "West"])
            self.assertEqual(book["South"].freeze_panes, "C8")
            self.assertEqual(book["South"]["F8"].value, "=SUM(C8:E8)")
            book["South"]["C8"] = 55
            book.save(path)
            book.close()
            rows[3] = ("2025-12-29", "South", "J01", 55)
            self.assertEqual(read_allocations(path), rows)

    def test_reproducible_metadata(self):
        rows = [("2026-01-05", "North", "J01", 5)]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "weekly.xlsx"
            write_allocations(path, rows)
            before = path.read_bytes()
            write_allocations(path, rows)
            self.assertEqual(before, path.read_bytes())
            with ZipFile(path) as book:
                self.assertEqual(book.read("docProps/core.xml").count(b"2000-01-01T00:00:00Z"), 2)
                self.assertEqual({i.date_time for i in book.infolist()}, {(1980, 1, 1, 0, 0, 0)})
