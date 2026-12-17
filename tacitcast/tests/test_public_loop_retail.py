"""Public retail acquisition and decision loss on synthetic, unlabelled histories."""

import ast
import json
import unittest
from hashlib import sha256
from pathlib import Path

import numpy as np

from public import retail
from public.acquisition.dlinear import PARAMETERS, evaluate_channel, recover, tensor
from public.acquisition.stock import ask, overlay, requests
from public.acquisition.stock_eval import order_cost, paired


def panel():
    pairs = ((1, 3), (1, 4), (2, 5))
    hourly = np.ones((3, 90, 16))
    hourly[:, 86:, -3:] = 0
    sales = hourly.sum(axis=-1)
    flags = np.zeros_like(sales)
    t = retail.Panel(pairs, sales, flags, flags)
    return retail.StockHistory(t, hourly, np.zeros((3, 7)))


class RetailLoopTest(unittest.TestCase):
    def test_only_evaluator_reads_the_next_week(self):
        for p in ["dlinear", "stock"]:
            src = (Path("public/acquisition") / (p + ".py")).read_text()
            names = {
                n.attr for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Attribute)
            }
            self.assertFalse(
                {"_stock_target", "score_stock_forecast", "_stock_cohorts"} & names
            )
            self.assertNotIn("eval.parquet", src)
        self.assertNotIn(
            "keeper",
            Path("public/acquisition/dlinear.py").read_text().replace("No keeper", ""),
        )

    def test_only_one_per_store_and_only_past_replies(self):
        h = panel()
        mask = retail.infer_stockouts(h.hourly)
        higher = h.train.sales + 1
        for random in (False, True):
            queries = list(requests(h, mask, higher, random=random))
            self.assertEqual(len(queries), 2)
            self.assertEqual({s for s, q in queries}, {1, 2})
            for _, q in queries:
                self.assertIn(retail._day_index(q["on"], h.issue, 90), range(83, 90))
            keeper = retail.StockKeeper(h.train.pairs, np.zeros_like(mask))
            after, log = ask(h, keeper, mask, higher, random=random)
            self.assertEqual(log["taps"], 2)
            self.assertEqual(log["corrected_days"], 2)
            self.assertEqual((after != mask).any(2).sum(), 2)
            self.assertFalse(after[:, :83].any())

    def test_unanswered_is_identity_and_one_reply_per_store(self):
        h = panel()
        m = retail.infer_stockouts(h.hourly)
        np.testing.assert_array_equal(overlay(h, m, [None]), m)
        good = {
            "source": ("train", 1, 3, h.issue.isoformat(), "hours_stock_status"),
            "hours": (7,),
        }
        for bad in (
            [good, good],
            [dict(good, hours=(22,))],
            [dict(good, source=("train", 1, 3, "2024-06-26", "hours_stock_status"))],
        ):
            with self.assertRaises(ValueError):
                overlay(h, m, bad)

    def test_trained_tape_matches_the_retrospective_evaluation(self):
        row = json.loads(Path("public/acquisition/release/retail.json").read_bytes())
        self.assertEqual(row["weights"], sha256(PARAMETERS.read_bytes()).hexdigest())
        self.assertEqual(
            row["audit"]["targeted"]["taps"], row["audit"]["random"]["taps"]
        )
        self.assertEqual(len(row["scores"]), 5)
        for report in row["scores"].values():
            self.assertEqual(report["in_stock"]["pair_days"], 206562)
            self.assertEqual(report["all"]["pair_days"], 350000)

    def test_published_replay_respects_visible_hours(self):
        h = panel()
        masks = np.zeros_like(h.hourly, dtype=bool)
        cov = np.zeros((9, 30, 4))
        with np.load(PARAMETERS, allow_pickle=False) as rec:
            fitted = dict(rec)
        np.testing.assert_allclose(recover(h, masks, cov, fitted), h.train.sales)
        masks[0, 0, 2:4] = True
        data, valid = tensor(
            h.hourly.reshape(-1, 30, 16), masks.reshape(-1, 30, 16), cov
        )
        self.assertFalse(data[0, 2:4, 0].any())
        self.assertFalse(valid[0, 2:4, 0].any())
        self.assertTrue(valid[0, 2:4, 1:].all())
        x = evaluate_channel(data, valid, fitted)
        adjusted = recover(h, masks, cov, fitted)
        expected = h.train.sales.copy()
        expected[0, 0] += x[0, 2:4].sum() - 2
        np.testing.assert_allclose(adjusted, expected)

    def test_shortage_leftover_and_store_weights(self):
        y = np.array([[4.0, 5.0], [4.0, 5.0]])
        pred = np.array([[3.0, 6.0], [6.0, 5.0]])
        cost = order_cost(y, pred)
        np.testing.assert_array_equal(cost, [[2, 1], [2, 0]])
        with self.assertRaises(ValueError):
            order_cost(y, -y)
        c = paired([1, 1], y, cost, 0 * cost, np.ones_like(y, bool))
        self.assertEqual(c["gain"], 5 / 18)
        self.assertEqual(c["interval"], [5 / 18] * 2)

    def test_only_the_largest_weighted_stop_is_queried(self):
        h = panel()
        mask = retail.infer_stockouts(h.hourly)
        higher = h.train.sales.copy()
        higher[0, -2] += 1
        higher[1, -1] += 2
        q = list(requests(h, mask, higher))
        self.assertEqual(q[0][0], 1)
        self.assertEqual(q[0][1]["product"], 4)
        self.assertEqual(q[0][1]["on"], h.issue.isoformat())
        higher[0, -2] += 9
        self.assertEqual(next(requests(h, mask, higher))[1]["product"], 3)

    def test_multiple_products_travel_with_the_store(self):
        y = np.array([[1.0], [3.0], [6.0]])
        errors = np.array([[3.0], [1.0], [0.0]])
        d = paired([0, 0, 1], y, errors, 0 * errors, np.ones_like(y, bool))
        # Two copies of the first store give 4 / 4, two of the other give 0 / 6.
        self.assertEqual(d["interval"], [0.0, 1.0])
        self.assertEqual(d["gain"], 0.4)

    @unittest.skipUnless(
        all((retail.ROOT / (k + ".parquet")).is_file() for k in ("train", "eval")),
        "Retail Parquet files required",
    )
    def test_complete_recovery_replay(self):
        from public.acquisition.stock import issue
        from public.acquisition.stock_eval import evaluate

        saved = json.loads(Path("public/acquisition/release/retail.json").read_bytes())
        h, keeper = retail.stock_history()
        with np.load(PARAMETERS, allow_pickle=False) as arrays:
            pred, audit = issue(h, keeper, dict(arrays))
        self.assertEqual(audit, saved["audit"])
        measured = evaluate(h, pred)
        for k, arms in saved["scores"].items():
            for group, v in arms.items():
                actual = measured[k][group]
                for metric in ("wape", "wpe", "order"):
                    self.assertAlmostEqual(v[metric], actual[metric], places=6)
                for metric in ("wape_change", "order_change"):
                    np.testing.assert_allclose(
                        v[metric]["interval"], actual[metric]["interval"], atol=1e-6
                    )
