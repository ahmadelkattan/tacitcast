import unittest

import numpy as np

from facts import Fact, StatedChange
from routes import apply_change, apply_limit, apply_stated, mask_history


class RouteTests(unittest.TestCase):
    def test_signed_series_and_samples(self):
        x = np.array([[-7, 0, 3], [3, 10, -5]])
        keep = x.copy()
        mask = [False, True, True]
        np.testing.assert_equal(apply_limit(x, mask, lower=-3, upper=2), [[-7, 0, 2], [3, 2, -3]])
        np.testing.assert_equal(
            apply_change(x, mask, factor=2, offset=1), [[-7, 1, 7], [3, 21, -9]]
        )
        np.testing.assert_equal(mask_history(x[0], mask), [-7, np.nan, np.nan])
        np.testing.assert_equal(x, keep)
        with self.assertRaises(ValueError):
            apply_limit(x, mask, lower=1, upper=-2)
        with self.assertRaises(ValueError):
            mask_history(x, [0, 1, 0])

    def test_quoted_changes(self):
        for number, unit, direction, quote, expected in [
            (20, "percent", "down", "Falling by 20 percent.", 8),
            (2, "factor", "up", "Expected to double.", 20),
            (0.5, "factor", "down", "Orders halve.", 5),
            (2, "factor", "up", "Sales may reach 2x.", 20),
            (1200, "absolute", "up", "Add 1,200 units", 1210),
        ]:
            c = StatedChange(number, unit, direction, quote)
            np.testing.assert_equal(apply_stated([10, -1], [True, False], c), [expected, -1])
            f = Fact(
                "a",
                "promotion",
                "retail",
                "2025-01-01",
                "2025-01-02",
                "2024-12-29",
                "rep",
                "inference",
                1,
                stated_change=c,
            )
            self.assertFalse(f.usable("2025-01-01"))
        with self.assertRaises(TypeError):
            apply_stated([0.0], [True], 2.0)
        for quote in ("120%", "20.5%", "20 cases", "20,000%", "20x", ""):
            with self.assertRaises(ValueError):
                StatedChange(20, "percent", "up", quote)
        for quote in ("20%", "20-fold", "20 x", "Call me 2025-04-20", "20/04/2025", "20 times"):
            with self.subTest(quote=quote), self.assertRaises(ValueError):
                StatedChange(20, "absolute", "up", quote)
        with self.assertRaises(ValueError):
            StatedChange(2, "factor", "up", "Demand triples.")
