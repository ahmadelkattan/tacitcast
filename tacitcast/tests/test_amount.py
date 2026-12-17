"""Reading stated sizes: multiples, percents and plain numbers."""

import json
import unittest

from loop import amount
from public.pwd4 import timeset

CASES = json.loads(timeset.PATH.read_text(encoding="utf-8"))["cases"]


def of(kind):
    return [c for c in CASES if c["kind"] == kind]


class TestCases(unittest.TestCase):
    def test_amount(self):
        for case in of("amount"):
            with self.subTest(id=case["id"]):
                got = [{"value": a.value, "means": a.means} for a in amount.read(case["words"])]
                self.assertEqual(got, case["expect"], case["words"])

    def test_numbers(self):
        for case in of("numbers"):
            with self.subTest(id=case["id"]):
                self.assertEqual(amount.numbers(case["words"]), case["expect"], case["words"])


class TestDirect(unittest.TestCase):
    def test_example_fields(self):
        got = amount.read("a total load representing a fourfold increase over historical seasonal averages")
        self.assertEqual(len(got), 1)
        self.assertEqual((got[0].value, got[0].means, got[0].text), (4.0, "times", "fourfold"))
        words = "demand was 4 times the usual level"
        self.assertEqual(words[got_at(words) :][:7], "4 times")

    def test_exclusions(self):
        for words in [
            "2024-03-11", "23/10/2023", "17:00", "5 PM", "the 8th", "the 3rd", "P12", "doc_1587", "Q3",
            "a three-hour window", "60 minutes", "T-LOG-Q3-062", "version 1.8.9", "192.168.1.1",
        ]:
            with self.subTest(words=words):
                self.assertEqual(amount.read(words), [])

    def test_numbers_keep_length_counts_only(self):
        self.assertEqual(amount.numbers("a three-hour window and 60 minutes"), [3.0, 60.0])
        self.assertEqual(amount.numbers("2024-03-11 17:00, the 8th, P12, doc_1587"), [])

    def test_positions(self):
        words = "up 3% then 4x then 7"
        got = amount.read(words)
        self.assertEqual([(a.means, words[a.at : a.at + len(a.text)]) for a in got],
                         [("percent_up", "3%"), ("times", "4x"), ("plain", "7")])

    def test_spelled_shares(self):
        for words, value, means in [
            ("one-tenth of its standard baseline", 0.1, "times"),
            ("three quarters of baseline", 0.75, "times"),
            ("a quarter of the usual", 0.25, "times"),
            ("1/10 of baseline", 0.1, "times"),
            ("two-thirds of usual", 2 / 3, "times"),
            ("reduced by one-third", 100 / 3, "percent_down"),
            ("one third higher than normal", 100 / 3, "percent_up"),
            ("a third lower", 100 / 3, "percent_down"),
        ]:
            with self.subTest(words=words):
                (got,) = amount.read(words)
                self.assertAlmostEqual(got.value, value)
                self.assertEqual(got.means, means)

    def test_a_third_or_a_half_that_is_not_a_share(self):
        self.assertEqual(amount.read("a third outage followed"), [])
        self.assertEqual(amount.read("the first half of June"), [])

    def test_without_fractions_it_is_the_old_reading(self):
        got = amount.read("one-tenth of its standard baseline", fractions=False)
        self.assertEqual((got[0].value, got[0].means), (1.0, "plain"))

    def test_one_as_a_pronoun_is_not_a_size(self):
        self.assertEqual(amount.numbers("no one of them, any one"), [])


def got_at(words):
    return amount.read(words)[0].at


if __name__ == "__main__":
    unittest.main()
