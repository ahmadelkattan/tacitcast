"""The one-claim-about-next-week test: no peeking at next week, and half lies between ignoring and obeying."""

import inspect
import json
import unittest
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

from loop import form
from loop.ledger import Ledger, Rules
from loop.types import Series
from public.pwd4 import ahead

NEEDED = (Path("build/retail"), Path("public/recordings/pwd4/stockout.npz"), Path("build/pwd4/inputs/ahead.json"), ahead.RESULT)


class AheadTest(unittest.TestCase):
    def test_the_forecast_step_never_opens_next_week(self):
        self.assertNotIn("eval", inspect.getsource(ahead.forecast))

    def test_half_lies_between_ignoring_and_obeying_on_a_made_up_pair(self):
        start = datetime(2024, 1, 1)
        days = [(start + timedelta(days=k)).date().isoformat() for k in range(97)]
        t = Series(
            "Product 1 at store 1", "daily sales", "Made up daily sales.", "1 day",
            tuple(f"{d} 00:00:00" for d in days[:90]), (10.0,) * 90, tuple(f"{d} 00:00:00" for d in days[90:]),
        )  # fmt: skip
        d = days[92]
        note = form.Note(
            series="S1",
            subject_words=t.entity,
            what="stops",
            claim_words=f"{t.entity} will be out of stock all day on {d}.",
            topic_words="out of stock",
            status="scheduled",
            start_words=d,
            origin=f"plan:{d}",
        )

        def paths(rules):
            ledger = Ledger(t, rules)
            ledger.add(note)
            return ledger.forecast(lambda history, n: np.full((100, n), 10.0))

        ignored, half, obeyed = (paths(Rules(belief=b)) for b in (0.0, 0.5, 1.0))
        self.assertTrue((ignored == 10.0).all())
        self.assertEqual(int((half[:, 2] == 0).sum()), 50)
        self.assertTrue(np.isin(half, (0.0, 10.0)).all())
        self.assertTrue((np.delete(half, 2, axis=1) == 10.0).all())
        self.assertTrue((obeyed[:, 2] == 0).all())
        self.assertTrue((np.delete(obeyed, 2, axis=1) == 10.0).all())

    @unittest.skipUnless(all(p.exists() for p in NEEDED), "needs the retail data, the recordings and the claims file")
    def test_the_result_file_matches_a_rerun(self):
        kept = json.loads(ahead.RESULT.read_text())["reliability"]
        report = ahead.score(ahead.forecast())
        for q, table in report.items():
            for scope in ("week", "claimed day"):
                for arm in ahead.ARMS:
                    self.assertAlmostEqual(table[scope][arm], kept[q][scope][arm], places=9)


if __name__ == "__main__":
    unittest.main()
