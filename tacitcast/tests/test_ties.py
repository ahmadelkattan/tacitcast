"""The tie rule on a made-up series: the history settles a tie, a flat history does not, and next week stays shut."""

import inspect
import unittest
from datetime import datetime, timedelta

import numpy as np

from loop.ledger import Rules
from loop.types import Series
from public import retail
from public.pwd4 import stockout, ties

ENTITY = "Product 1 at store 1"


def made_up(history):
    start = datetime(2024, 1, 1)
    dates = [(start + timedelta(days=k)).date().isoformat() for k in range(97)]
    t = Series(
        ENTITY, "daily sales", "test", "1 day",
        tuple(f"{d} 00:00:00" for d in dates[:90]), tuple(history), tuple(f"{d} 00:00:00" for d in dates[90:]),
    )  # fmt: skip
    hours = np.zeros(97, dtype=int)
    hours[70] = retail.WIDTH
    (true_note,) = stockout.notes(ENTITY, dates, hours)
    return t, true_note, ties.rival(ENTITY, dates, true_note, 70, -2, 0)


class TiesTest(unittest.TestCase):
    def test_the_true_day_stands_against_a_wider_wrong_claim_that_ends_on_it(self):
        history = [10.0] * 90
        history[70] = 0.0
        t, true_note, wrong = made_up(history)
        self.assertEqual(ties.outcome(t, (true_note, wrong), Rules()), "first stands")
        self.assertEqual(ties.outcome(t, (true_note, wrong), Rules(arbiter=False)), "neither")

    def test_a_flat_history_settles_nothing(self):
        t, true_note, wrong = made_up([10.0] * 90)
        self.assertEqual(ties.outcome(t, (true_note, wrong), Rules()), "neither")

    def test_the_module_never_opens_the_next_week(self):
        source = inspect.getsource(ties)
        self.assertNotIn('"eval"', source)
        self.assertNotIn("forecast(", source)


if __name__ == "__main__":
    unittest.main()
