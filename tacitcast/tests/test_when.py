"""Reading stated times, ranges, lengths and rates, and covering a series clock."""

import json
import unittest
from datetime import date, datetime, timedelta

from loop import when
from public.pwd4 import timeset

CASES = json.loads(timeset.PATH.read_text(encoding="utf-8"))["cases"]


def of(kind):
    return [c for c in CASES if c["kind"] == kind]


def parts(stated):
    """The stated parts of a reading, in the same shape as the test set."""
    out = {}
    for name in ("year", "month", "day", "hour", "minute", "second", "weekday", "part", "holiday"):
        if getattr(stated, name) is not None:
            out[name] = getattr(stated, name)
    out["grain"] = stated.grain
    if stated.shift is not None:
        out["shift"] = list(stated.shift)
    return out


def iso(t):
    return t.isoformat()


def ticks_of(case):
    spec = case["ticks"]
    if isinstance(spec, dict):
        return timeset.expand_clock(spec["first"], spec["step"], spec["count"])
    return [datetime.fromisoformat(t) for t in spec]


class TestCases(unittest.TestCase):
    def test_read(self):
        for case in of("read"):
            with self.subTest(id=case["id"]):
                got = when.read(case["words"], dayfirst=case.get("dayfirst"))
                self.assertEqual([parts(s) for s in got], case["expect"], case["words"])

    def test_ranges(self):
        for case in of("ranges"):
            with self.subTest(id=case["id"]):
                got = when.ranges(case["words"])
                self.assertEqual(
                    [{"start": parts(r.start), "end": parts(r.end), "closed": r.closed} for r in got],
                    case["expect"],
                    case["words"],
                )

    def test_lengths(self):
        for case in of("lengths"):
            with self.subTest(id=case["id"]):
                got = [{"count": n.count, "unit": n.unit, **({"approx": True} if n.approx else {})} for n in when.lengths(case["words"])]
                self.assertEqual(got, case["expect"], case["words"])

    def test_rate(self):
        for case in of("rate"):
            with self.subTest(id=case["id"]):
                got = when.rate(case["words"])
                want = case["expect"]
                if want is None:
                    self.assertIsNone(got, case["words"])
                    continue
                self.assertIsNotNone(got, case["words"])
                per = None if got.per is None else {"count": got.per.count, "unit": got.per.unit}
                self.assertEqual({"amount": got.amount, "per": per, "step": got.step}, want, case["words"])

    def test_holiday(self):
        for case in of("holiday"):
            with self.subTest(id=case["id"]):
                self.assertEqual(when.holiday(case["name"], case["year"]).isoformat(), case["expect"])

    def test_bounds(self):
        for case in of("bounds"):
            with self.subTest(id=case["id"]):
                found = when.read(case["words"])
                self.assertEqual(len(found), 1, case["words"])
                anchor = case.get("anchor")
                anchor = datetime.fromisoformat(anchor) if anchor and "T" in anchor else date.fromisoformat(anchor) if anchor else None
                got = when.bounds(found[0], year=case.get("year"), anchor=anchor)
                self.assertEqual(None if got is None else [iso(got[0]), iso(got[1])], case["expect"], case["words"])

    def test_cover(self):
        for case in of("cover"):
            with self.subTest(id=case["id"]):
                got = when.cover(
                    datetime.fromisoformat(case["start"]), datetime.fromisoformat(case["end"]),
                    ticks_of(case), stamp=case.get("stamp", "start"),
                )
                self.assertTrue(all(0.0 <= share <= 1.0 for share in got))
                self.assertEqual([[i, round(s, 6)] for i, s in enumerate(got) if s], case["expect"])

    def test_cover_errors(self):
        for case in of("cover_error"):
            with self.subTest(id=case["id"]), self.assertRaises(ValueError):
                when.cover(datetime.fromisoformat(case["start"]), datetime.fromisoformat(case["end"]), ticks_of(case))


class TestDirect(unittest.TestCase):
    def test_not_times(self):
        for words in ["12.5", "0.0097", "ratio 3:2", "P12", "doc_1587", "v2.1", "$12", "12", "2024", "Section 5", "192.168.1.1"]:
            with self.subTest(words=words):
                self.assertEqual(when.read(words), [])

    def test_fraction_ignored(self):
        got = when.read("12:00:00.000")
        self.assertEqual(len(got), 1)
        self.assertEqual((got[0].hour, got[0].minute, got[0].second), (12, 0, 0))

    def test_one_stated_with_text_and_offset(self):
        words = "At 00:00:27 on October 8, then"
        got = when.read(words)
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0].text, "00:00:27 on October 8")
        self.assertEqual(words[got[0].at : got[0].at + len(got[0].text)], got[0].text)
        self.assertTrue(got[0].has_date and got[0].has_clock)

    def test_clock_only_has_no_bounds(self):
        self.assertIsNone(when.bounds(when.read("17:00")[0]))

    def test_cover_examples(self):
        hours = [datetime(2024, 3, 4, 17) + timedelta(hours=i) for i in range(7)]
        got = when.cover(datetime(2024, 3, 4, 19), datetime(2024, 3, 4, 22), hours)
        self.assertEqual(got, [0.0, 0.0, 1.0, 1.0, 1.0, 0.0, 0.0])
        got = when.cover(datetime(2024, 3, 4, 19, 30), datetime(2024, 3, 4, 21, 30), hours)
        self.assertEqual(got, [0.0, 0.0, 0.5, 1.0, 0.5, 0.0, 0.0])
        weeks = [datetime(2024, 1, 1) + timedelta(days=7 * i) for i in range(4)]
        got = when.cover(datetime(2024, 1, 9), datetime(2024, 1, 12), weeks)
        self.assertAlmostEqual(got[1], 3 / 7)

    def test_cover_errors(self):
        a, b = datetime(2024, 1, 1), datetime(2024, 1, 2)
        with self.assertRaises(ValueError):
            when.cover(b, a, [a, b])
        with self.assertRaises(ValueError):
            when.cover(a, b, [a])
        with self.assertRaises(ValueError):
            when.cover(a, b, [b, a])
        with self.assertRaises(ValueError):
            when.cover(a, b, [a, b], stamp="middle")

    def test_length_after_clips_month_end(self):
        month = when.lengths("one month")[0]
        self.assertEqual(month.after(datetime(2024, 1, 31, 8)), datetime(2024, 2, 29, 8))
        self.assertEqual(month.after(datetime(2023, 1, 31)), datetime(2023, 2, 28))
        year = when.lengths("one year")[0]
        self.assertEqual(year.after(datetime(2024, 2, 29)), datetime(2025, 2, 28))
        hours = when.lengths("three hours")[0]
        self.assertEqual(hours.after(datetime(2024, 1, 1)), datetime(2024, 1, 1, 3))
        self.assertEqual(hours.seconds, 10800)
        self.assertIsNone(month.seconds)

    def test_a_range_that_shares_its_month(self):
        for words, year, month, first, last in [
            ("19 to 28 August", None, 8, 19, 28),
            ("14-20 August", None, 8, 14, 20),
            ("from 14 to 20 August", None, 8, 14, 20),
            ("between 3 and 9 May 2025", 2025, 5, 3, 9),
            ("May 3 to 9", None, 5, 3, 9),
            ("May 3 to 9, 2025", 2025, 5, 3, 9),
            ("the 3rd to the 9th of June", None, 6, 3, 9),
        ]:
            with self.subTest(words=words):
                got = when.read(words)
                self.assertEqual([(s.year, s.month, s.day) for s in got], [(year, month, first), (year, month, last)])
                (found,) = when.ranges(words)
                self.assertEqual((found.start.year, found.start.month, found.start.day), (year, month, first))
                self.assertEqual((found.end.year, found.end.month, found.end.day), (year, month, last))

    def test_what_only_looks_like_a_shared_range(self):
        got = when.read("May 3 to 9 units")
        self.assertEqual([(s.month, s.day) for s in got], [(5, 3)])
        self.assertEqual(when.ranges("May 3 to 9 units"), [])
        self.assertEqual(len(when.read("June 5 - 7 pm")), 1)
        self.assertEqual(when.read("2025-08-14-20 August"), [])
        got = when.read("3 and 9 May")
        self.assertEqual([(s.month, s.day) for s in got], [(5, 9)])

    def test_without_shared_ranges_it_is_the_reading_of_the_first_three_rounds(self):
        got = when.read("19 to 28 August", shared=False)
        self.assertEqual([(s.month, s.day) for s in got], [(8, 28)])
        self.assertEqual(when.ranges("19 to 28 August", shared=False), [])

    def test_set_is_large_and_covers_every_kind(self):
        self.assertGreaterEqual(len(CASES), 400)
        self.assertGreaterEqual(len([c for c in CASES if c["group"] == "corpus"]), 60)
        kinds = {c["kind"] for c in CASES}
        self.assertTrue({"read", "ranges", "lengths", "rate", "holiday", "bounds", "cover", "amount", "numbers"} <= kinds)

    def test_regenerating_the_set_gives_the_committed_file(self):
        text = timeset.PATH.read_text(encoding="utf-8")
        self.assertEqual(timeset.render(timeset.build()), text)
        self.assertEqual(json.loads(text)["cases"], sorted(json.loads(text)["cases"], key=lambda c: c["id"]))
        self.assertTrue(text.endswith("\n"))


if __name__ == "__main__":
    unittest.main()
