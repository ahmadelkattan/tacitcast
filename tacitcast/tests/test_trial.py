import unittest

from public.pwd4 import trial


def blocks(n):
    return [[i // 2] for i in range(n)]


class TrialTest(unittest.TestCase):
    def test_the_order_is_fixed_and_covers_every_task_once(self):
        self.assertEqual(trial.order(133), trial.order(133))
        self.assertEqual(sorted(trial.order(133)), list(range(133)))
        self.assertNotEqual(trial.order(133), list(range(133)))

    def test_batches_split_the_order(self):
        parts = trial.batches(133, 30)
        self.assertEqual([len(p) for p in parts], [30, 30, 30, 30, 13])
        self.assertEqual([i for p in parts for i in p], trial.order(133))

    def test_an_arm_that_is_clearly_losing_stops(self):
        old = [0.20] * 30
        new = [0.30 + 0.01 * (i % 3) for i in range(30)]
        out = trial.verdict(blocks(30), old, new, total=133, floor=-0.66)
        self.assertTrue(out["stop"])
        self.assertLess(out["high"], -0.66)

    def test_an_arm_that_might_still_reach_the_bar_goes_on(self):
        old = [0.20] * 30
        new = [0.20 + (0.3 if i % 10 == 0 else -0.01) for i in range(30)]
        out = trial.verdict(blocks(30), old, new, total=133, floor=-0.66)
        self.assertLess(out["projected"], 0)
        self.assertFalse(out["stop"])

    def test_it_never_stops_for_being_ahead(self):
        old = [0.30] * 30
        new = [0.10] * 30
        out = trial.verdict(blocks(30), old, new, total=133, floor=-0.66)
        self.assertGreater(out["low"], 0)
        self.assertFalse(out["stop"])

    def test_a_finished_trial_is_never_marked_as_stopped(self):
        old = [0.20] * 10
        new = [0.40] * 10
        self.assertFalse(trial.verdict(blocks(10), old, new, total=10, floor=-0.66)["stop"])

    def test_the_projection_scales_the_mean_paired_gain_to_the_planned_size(self):
        old = [0.25, 0.25, 0.25, 0.25]
        new = [0.20, 0.30, 0.20, 0.20]
        out = trial.verdict(blocks(4), old, new, total=100, floor=-1.0)
        self.assertAlmostEqual(out["projected"], 100 * 0.025)


if __name__ == "__main__":
    unittest.main()
