"""Small deterministic tests. Only the pinned result needs Parquet files."""

import unittest
from dataclasses import replace
from datetime import timedelta
from importlib.util import find_spec
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from public import retail


class PublicRetailTest(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(42)
        self.pairs = tuple((i // 2, i % 2) for i in range(24))
        active = rng.integers(2, size=(24, 90))
        self.train = retail.Panel(
            self.pairs,
            rng.random(active.shape) + active,
            rng.integers(2, size=active.shape),
            active,
        )
        self.holiday = np.zeros((24, 7))
        self.keeper = retail.Retailer(self.pairs, rng.integers(2, size=(24, 7)))

    def test_rolling_refits_only_on_each_available_prefix(self):
        before = retail.rolling(self.train)
        changed = self.train.sales.copy()
        changed[:, -7:] += 10
        after = retail.rolling(replace(self.train, sales=changed))
        self.assertEqual(len(before), 4)
        self.assertEqual(list(before.values())[:3], list(after.values())[:3])
        self.assertNotEqual(before["2024-06-18"], after["2024-06-18"])

    def test_only_the_oracle_sees_the_schedule(self):
        blind = retail.predict(self.train, self.holiday)
        full = retail.predict(self.train, self.holiday, self.keeper)
        other = retail.predict(
            self.train, self.holiday, replace(self.keeper, flags=1 - self.keeper.flags)
        )
        self.assertEqual(set(blind), {"seasonal_naive", "calendar", "past_activity"})
        for key in blind:
            np.testing.assert_array_equal(blind[key], full[key])
            np.testing.assert_array_equal(blind[key], other[key])
        self.assertFalse(np.allclose(full["perfect_activity"], other["perfect_activity"]))
        altered_train = replace(self.train, activity=1 - self.train.activity)
        np.testing.assert_allclose(
            blind["calendar"], retail.predict(altered_train, self.holiday)["calendar"]
        )
        with self.assertRaises(ValueError):
            retail.predict(self.train, self.holiday, replace(self.keeper, pairs=self.pairs[::-1]))

    def test_no_sales_or_topic_guessing_in_an_answer(self):
        at = retail.CLOSE.isoformat()
        choices = [
            {"label": "Inactive", "fact_type": "none"},
            {"label": "Active", "fact_type": "promotion"},
        ]
        q = {"kind": "context", "product": 1, "on": "2024-06-26"}
        for r, (store, product) in enumerate(self.pairs):
            for d, flag in enumerate(self.keeper.week(at)[r]):
                day = str(retail.CLOSE + timedelta(days=d + 1))
                reply = self.keeper.answer(store, dict(q, product=product, on=day), choices, at)
                self.assertEqual(reply["source"], ("eval", store, product, day, "activity_flag"))
                self.assertEqual(reply["option"], choices[flag])
        for bad in [
            dict(q, product=700),
            dict(q, on=at),
            dict(q, on="2024-07-03"),
            dict(q, kind="sales"),
            dict(q, place="elsewhere"),
        ]:
            self.assertIsNone(self.keeper.answer(0, bad, choices, at))
        self.assertIsNone(self.keeper.answer(0, q, choices, "2024-06-24"))
        self.assertIsNone(self.keeper.answer(0, q, [], at))
        with self.assertRaises(ValueError):
            retail.Retailer(self.pairs, self.keeper.flags + 2)

    def test_scale_excludes_target_and_aggregation_is_inside_pair(self):
        history = np.array([[0.0] * 7 + [2.0] * 7, [1.0] * 14])
        scores = retail.metrics(
            history, np.ones((2, 7)), np.array([[2, 0, 1, 1, 1, 1, 1], [0] * 7])
        )
        self.assertEqual(scores["scaled_pairs"], 1)
        self.assertAlmostEqual(scores["weekly_wape"], 0.5)
        self.assertAlmostEqual(scores["daily_wape"], 9 / 14)
        self.assertAlmostEqual(scores["daily_mase"], 1 / 7)

    def test_bad_cache_or_download_fails_closed(self):
        with TemporaryDirectory() as root:
            with (
                patch.object(retail, "urlopen", return_value=BytesIO(b"corrupt")),
                self.assertRaisesRegex(ValueError, "SHA-256"),
            ):
                retail.download(Path(root))
            self.assertEqual(list(Path(root).iterdir()), [])
            (Path(root) / "train.parquet").write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                retail.read_panel("train", Path(root))

    @unittest.skipUnless(
        find_spec("pyarrow")
        and all((retail.ROOT / f"{s}.parquet").is_file() for s in retail.SHA256),
        "Optional FreshRetailNet-50K files and pyarrow required",
    )
    def test_full_pinned_replay(self):
        report = retail.evaluate()
        self.assertEqual(report["pairs"], 50_000)
        self.assertEqual(report["oracle_daily_answers"], 350_000)
        self.assertEqual(report["training"]["zero_weeks"], 875)
        for arm, score in zip(retail.ARMS, [0.19912408, 0.19682260, 0.19112722]):
            self.assertAlmostEqual(report["scores"][arm]["weekly_wape"], score, places=7)
        self.assertAlmostEqual(report["scores"]["seasonal_naive"]["daily_mase"], 1.12285926)
