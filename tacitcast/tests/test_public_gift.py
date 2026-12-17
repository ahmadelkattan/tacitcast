"""Offline checks for the GIFT-Eval-CTX adapter and the paper's relative MASE."""

import json
import unittest
from importlib.util import find_spec
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from public import gift


def event(family, subtype, start, end, intensity, direction="up"):
    return {
        "family": family,
        "subtype": subtype,
        "start": start,
        "end": end,
        "direction": direction,
        "intensity": intensity,
    }


class GiftTest(unittest.TestCase):
    def setUp(self):
        self.x = [-2, np.nan, 2]
        self.macro = {"level_range": [-50, 150]}
        self.peak = event("excursion", "impulse", 1, 5, 125)

    def _correct(self, base, micro):
        return gift.correct(base, gift.translate(self.x, len(base), self.macro, micro))

    def test_normalization_is_signed_and_masks_include_both_endpoints(self):
        (bounds, full), (peak, where) = gift.translate(
            self.x, 7, self.macro, [self.peak]
        )
        self.assertEqual((bounds.value, bounds.upper, peak.value), (-4, 4, 3))
        self.assertEqual(peak.tier, "computed")
        self.assertEqual(json.loads(peak.quote), self.peak)
        self.assertEqual(json.loads(bounds.quote), self.macro)
        self.assertTrue(full.all())
        np.testing.assert_array_equal(
            where, [False, True, True, True, True, True, False]
        )

    def test_excursion_extremum_and_range(self):
        base = np.array([-6, 0, 0, 0, 0, 0, 5])
        for sign in (-1, 1):
            effect = dict(
                self.peak,
                direction="up" if sign > 0 else "down",
                intensity=50 + 75 * sign,
            )
            p = self._correct(base, [effect])
            self.assertEqual((sign * p[1:6]).max(), 3)
            np.testing.assert_allclose(p[[0, 1, 5, 6]], [-4, 0, 0, 4])
            np.testing.assert_array_equal(p, self._correct(base, [effect]))
        np.testing.assert_array_equal(base, [-6, 0, 0, 0, 0, 0, 5])

    def test_shift_settles_and_two_step_excursion_only_clips(self):
        shift = event("mean_shift", None, 1, 3, 100)
        event2 = event("excursion", "sustained", 4, 5, 75)
        p = self._correct(np.zeros(7), [event2, shift])
        self.assertEqual(p[0], 0)
        self.assertGreater(p[2], 0)
        self.assertLess(p[2], 2)
        np.testing.assert_array_equal(p[3:], [2, 1, 1, 2])
        low = self._correct(np.zeros(7), [event2])
        np.testing.assert_array_equal(low, np.zeros(7))

    def test_underspecified_effects_do_not_invent_peak_times_or_amplitudes(self):
        micro = [
            event("excursion", "recurrent", 0, 3, 90),
            event("seasonal_change", "disappearance", 0, 3, None, None),
        ]
        p = self._correct([-7, 0, 1, 5], micro)
        np.testing.assert_array_equal(p, [-4, 0, 1, 4])
        for bad in [dict(self.peak, end=7), dict(self.peak, intensity=True)]:
            with self.assertRaises(ValueError):
                self._correct(np.zeros(7), [bad])

    def test_publisher_lags_scale_and_missing_values(self):
        self.assertEqual(gift.scale([0, np.nan, 1, 4], "D"), 2)
        self.assertEqual(gift.scale([0, 1, 4], "H"), 2)
        self.assertEqual(gift.scale(np.arange(25), "H"), 24)
        self.assertEqual(gift.scale([0, 0], "D"), 1e-8)
        self.assertEqual(gift.mase([3, np.nan, 8], [1, 99, 2], 2), 2)
        for bad in [[1, np.nan], [1], [1, 2, 3]]:
            with self.assertRaises(ValueError):
                gift.mase([1, 2], bad, 2)

    def test_geometric_mean_of_group_ratios(self):
        # First group ratio = 3/6. Second group ratio = 1/8.
        groups = {"a": [[2, 1], [10, 5]], "b": [[8, 1]]}
        np.testing.assert_allclose(gift.aggregate(groups), [1, 0.25])
        with self.assertRaises(ValueError):
            gift.aggregate({"a": [[0, 1]]})

    def test_retail_census_and_identifier_sample_ignore_order(self):
        keys = [
            (d, t, "item", i)
            for d in ["restaurant", "a/H"]
            for t in ["short", "long"]
            for i in range(10)
        ]
        chosen = gift._subset(keys)
        self.assertEqual(chosen, gift._subset(reversed(keys)))
        self.assertEqual(len(chosen), 30)
        self.assertEqual(sum(k[0] == "restaurant" for k in chosen), 20)

    def test_offline_by_default_and_reject_corrupt_download(self):
        with (
            TemporaryDirectory() as root,
            patch.object(gift, "urlopen", return_value=BytesIO(b"bad")) as network,
        ):
            with self.assertRaises(FileNotFoundError):
                gift._verified(gift.BASE, Path(root), False)
            network.assert_not_called()
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                gift._verified(gift.BASE, Path(root), True)
            self.assertEqual(list(Path(root).iterdir()), [])

    @unittest.skipUnless(
        find_spec("pyarrow")
        and all((gift.ROOT / f"{name}.parquet").is_file() for name in gift.SHA256),
        "Optional pinned GIFT-Eval-CTX files and pyarrow required",
    )
    def test_full_replay_rescores_all_published_forecasts(self):
        report = gift.evaluate()
        full = report["table"]["overall"]
        self.assertEqual((full["windows"], full["strata"]), (10000, 78))
        self.assertEqual(report["table"]["retail"]["windows"], 227)
        self.assertEqual(sum(report["micro"].values()), 23476)
        self.assertEqual(report["coverage"]["windows_with_bounds_only"], 2392)
        self.assertEqual(report["coverage"]["two_step_excursions"], 155)
        self.assertLess(max(report["max_abs_reference_mase_difference"].values()), 1e-8)
        self.assertAlmostEqual(
            full["relative_mase"][gift.BASE + "_effects"], 0.6166479977, places=8
        )
        for name, value in [
            (gift.NAIVE, 1),
            (gift.BASE, 0.795),
            ("moirai_2_rules", 0.608),
            (gift.AGENT, 0.497),
        ]:
            self.assertAlmostEqual(full["relative_mase"][name], value, places=3)
