"""Independent, pre-written answers. Require exact intervals, not a token match."""

import json
import unittest
from datetime import date
from pathlib import Path

from loop.pwd5 import when


def evaluate(reader):
    for row in json.loads(Path(__file__).with_name("pwd5_calendar.json").read_text()):
        day = date.fromisoformat(row["anchor"]) if row["anchor"] else None
        opts = row["options"]
        if hasattr(reader, "periods"):
            got = reader.periods(row["words"], day, **opts)
        else:
            order = opts.get("date_order")
            found = reader.read(row["words"], dayfirst=order == "DMY" if order else None)
            got = [span for s in found if (span := reader.bounds(s, year=day.year if day else None, anchor=day))]
        yield row, [[str(a.date()), str(b.date())] for a, b in got]


class CalendarTest(unittest.TestCase):
    def test_calendar(self):
        for row, got in evaluate(when):
            with self.subTest(**row):
                self.assertEqual(row["expected"], got)


if __name__ == "__main__":
    from loop import when as frozen

    for reader in (frozen, when):
        rows = list(evaluate(reader))
        print(reader.__name__, sum(r["expected"] == g for r, g in rows), "of", len(rows))
