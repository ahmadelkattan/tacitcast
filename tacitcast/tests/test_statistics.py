import unittest
from importlib.util import find_spec

import numpy as np

from evaluator.statistics import dm, mcs


@unittest.skipUnless(find_spec("scipy"), "Install requirements-dev.txt to run DM tests")
class DieboldMarianoTest(unittest.TestCase):
    def test_one_step_correction_matches_paired_t(self):
        from scipy.stats import ttest_rel

        a = [3, 4, 1, 2]
        b = [2, 2, 2, 2]
        statistic, p = dm(a, b)
        self.assertAlmostEqual(statistic, np.sqrt(3 / 5))
        self.assertAlmostEqual(p, ttest_rel(a, b).pvalue)
        self.assertEqual(dm(b, a), (-statistic, p))
        # Gamma(0..3) = 5/4, -3/16, -3/8, -1/16. Bartlett sum = 9/16.
        self.assertAlmostEqual(dm(a, b, lag=3)[0], 2 / np.sqrt(3))

    def test_constant_differences(self):
        self.assertEqual(dm([1, 2], [1, 2]), (0, 1))
        self.assertEqual(dm([1, 2], [2, 3]), (-np.inf, 0))

    def test_unusable_origins(self):
        for other in ([2], [2, 3, 4], [2, np.nan], [[3], [4]]):
            with self.assertRaises(ValueError):
                dm([1, 2], other)
        with self.assertRaises(ValueError):
            dm([2, 3], [1, 2], lag=2)


class ConfidenceSetTest(unittest.TestCase):
    def test_tied_methods_and_constant_difference(self):
        base = np.arange(20)
        self.assertEqual(mcs({"one": base}), ["one"])
        losses = {"bad": base + 1, "b": base, "a": base}
        self.assertEqual(mcs(losses), ["a", "b"])

    def test_recentered_test_eliminates_inferior_methods(self):
        rng = np.random.default_rng(42)
        common = rng.uniform(2, 4, size=52)
        noise = rng.normal(0, 0.1, size=52)
        losses = {
            "first": common,
            "also": common + noise - noise.mean(),
            "worse": common + 0.5 + noise,
            "worst": common + 1.0 - noise,
        }
        original = mcs(losses)
        self.assertEqual(original, ["also", "first"])
        self.assertEqual(original, mcs(losses))
        self.assertEqual(original, mcs(dict(reversed(losses.items()))))

    def test_block_resampling_keeps_clusters_together(self):
        # A long run of misses looks much stronger under independent draws.
        losses = {"a": np.repeat([3, 1], [34, 18]), "b": np.full(52, 2)}
        self.assertEqual(mcs(losses, block=1), ["b"])
        self.assertEqual(mcs(losses, block=4), ["a", "b"])

    def test_unequal_lengths_and_invalid_bootstrap(self):
        with self.assertRaises(ValueError):
            mcs({"a": np.ones(8), "b": np.ones(7)})
        for args in ({"draws": 0}, {"block": 0}, {"block": 8}, {"alpha": 1.0}):
            with self.assertRaises(ValueError):
                mcs({"a": np.ones(8), "b": np.ones(8)}, **args)
