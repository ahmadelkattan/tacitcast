"""Public proposals must survive attribution, clock, selection and sizing checks."""

import unittest
from dataclasses import replace
from datetime import datetime, timedelta

import numpy as np

from effects import Effect, Window, adjust, check, resolve
from facts import FACT_TYPES, PLANT, Fact, company_effect
from public.baselines.extract import extract, parse
from public.data import Source, Task
from public.forecast import forecast_effects

CUTOFF = datetime(2026, 12, 14, 12)


def clock(a, b):
    return tuple(str(CUTOFF + timedelta(hours=i)) for i in range(a, b))


TASK = Task(
    "test",
    "store",
    "x",
    "sales",
    "1 hour",
    clock(-5, 1),
    (3.0, 5.0, 90.0, 9.0, 11.0, 13.0),
    clock(1, 25),
)


def baseline(h, n):
    return np.tile(np.arange(1, n + 1, dtype=float), (100, 1))


def run(es, sources, trust=None, method=baseline):
    return forecast_effects(TASK, es, sources, method, trust or {})


class WindowTest(unittest.TestCase):
    def test_calendar_recurrence(self):
        stamps = clock(1, 24 * 10)
        match = resolve(Window(weekdays=tuple(range(5)), hours=(6, 12)), stamps, CUTOFF)
        self.assertEqual(match.sum(), 8 * 6)
        for t, yes in zip(stamps, match, strict=True):
            dt = datetime.fromisoformat(t)
            self.assertEqual(yes, dt.weekday() < 5 and 6 <= dt.hour < 12)
        match = resolve(Window("next Tuesday", "next Tuesday"), stamps, CUTOFF)
        self.assertEqual(match.sum(), 24)
        self.assertTrue(
            all(t.startswith("2026-12-15") for t, yes in zip(stamps, match, strict=True) if yes)
        )
        match = resolve(Window("17:00", duration="six hours", repeat="1 day"), stamps, CUTOFF)
        self.assertEqual(match.sum(), 60)
        self.assertEqual(np.flatnonzero(match)[:7].tolist(), [4, 5, 6, 7, 8, 9, 28])
        self.assertEqual(
            resolve(Window("11:00", duration="1 hour"), TASK.future, CUTOFF).argmax(), 22
        )

    def test_reject_invalid_scopes(self):
        for kwargs in (
            {"hours": [24, 26]},
            {"weekdays": [True]},
            {"weekdays": [7]},
            {"source": "X"},
            {"repeat": "5 hours"},
            {"end": "today", "duration": "1 hour"},
        ):
            with self.assertRaises(ValueError):
                Window(**kwargs)
        for w in [
            Window("2026-99-99"),
            Window(duration="0 days"),
            Window("next Tuesday", "today"),
            Window(duration="2 days", repeat="1 day"),
        ]:
            with self.assertRaises(ValueError):
                resolve(w, TASK.future, CUTOFF)


class GroundingTest(unittest.TestCase):
    def test_share_by_factor_and_link(self):
        when = Source("A", "From 17:00 for six hours")
        window = Window("17:00", duration="six hours", source=when.id, quote=when.text)
        for text, kind, v, direction, factor in [
            ("40% of usual", "share", 40, None, 0.4),
            ("down by 40 percent", "percent", 40, "down", 0.6),
            ("2.5 × usual", "factor", 2.5, None, 2.5),
        ]:
            s = Source("B", text)
            e = Effect("excursion", s.id, text, window, unit=kind, value=v, direction=direction)
            paths, audit = run([e], [when, s])
            expected = baseline(None, 24)
            expected[:, 4:10] *= factor
            np.testing.assert_allclose(paths, expected)
            self.assertEqual(audit[0]["steps"], list(range(4, 10)))
            self.assertNotEqual(paths[0, 4], factor * TASK.history[-1])
            self.assertEqual(run([e], [s])[1][0]["status"], "rejected")

    def test_magnitude_must_be_a_whole_quoted_number_in_matching_units(self):
        for text, unit, number in [
            ("120% of normal", "share", 20),
            ("0.4% of usual", "share", 40),
            ("20% of typical", "percent", 20),
            ("20% more", "share", 20),
            ("2x normal", "level", 2),
            ("abc20", "level", 20),
            ("-2", "level", 2),
            ("1,200 units", "level", 200),
            ("2026-01-02", "level", 2),
            ("at 17:00", "level", 17),
            ("20 days", "level", 20),
            ("1.2e8", "level", 1.2),
        ]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                check(
                    Effect("excursion", "A", text, unit=unit, value=number, direction="up"),
                    {"A": text},
                )
        for quote, text in [("20% of usual", "120% of usual"), ("20", "20.5"), ("20", "20%")]:
            with self.assertRaises(ValueError):
                check(Effect("mean_shift", "A", quote, value=20), {"A": text})
        for value in [False, np.inf, np.nan, "3", 1e101]:
            with self.assertRaises(ValueError):
                Effect("excursion", "A", "text", value=value)
        with self.assertRaises(ValueError):
            parse(
                {"source": "A", "kind": "bounds", "tier": "computed", "value": 12}, {"A": "empty"}
            )

    def test_no_laundering_of_stops_or_clocks(self):
        for text, window in [
            ("Not closed.", Window()),
            ("Noisy.", Window()),
            ("Closed at 17:00 PM.", Window("17:00")),
            ("Closed 2025-01-02", Window("2026-12-15")),
            ("Closed", Window(weekdays=(0,))),
            ("Closed 2026-12-14 17:00:00+02:00", Window("2026-12-14 17:00:00")),
            ("Closed right now", Window(duration="4 hours")),
            ("Closed 2026-12-14 08:00 through 2026-12-14 13:00", Window(hours=(8, 13))),
        ]:
            with self.assertRaises(ValueError):
                check(Effect("stop", "s", text, window), {"s": text})
        e = Effect("stop", "s", "Closed")
        self.assertFalse(run([e], [Source("s", "Closed")])[0].any())
        with self.assertRaises(ValueError):
            check(replace(e, tier="computed"), {"s": "Closed"})

    def test_reader_cannot_shorten_quotes_or_repurpose_timestamps(self):
        for text, quote in [("Not closed", "closed"), ("20 days", "20"), ("20% of typical", "20%")]:
            kind = "stop" if quote == "closed" else "excursion"
            with self.assertRaises(ValueError):
                check(
                    Effect(
                        kind,
                        "s",
                        quote,
                        value=None if kind == "stop" else 20,
                        unit="percent" if quote == "20%" else "level",
                        direction="up",
                    ),
                    {"s": text},
                )
        row = {"kind": "stop", "source": "s", "quote": "closed"}
        e = parse(row, {"s": "Not closed"})
        self.assertEqual(e.quote, "Not closed")
        self.assertRaises(ValueError, check, e, {"s": e.quote})
        for token in ("2026-12-14", "17:00", "17:00:00", "00:00"):
            text = "Closed 2026-12-14 17:00:00"
            with self.assertRaises(ValueError):
                check(Effect("stop", "s", text, Window(token)), {"s": text})
        for interval, rate in (
            (None, "per step"),
            (TASK.past[1], "once"),
            (TASK.past[1], "per day"),
        ):
            s = Source("s", f"From {TASK.past[1]} by 2 {rate}")
            e = Effect(
                "correction",
                s.id,
                s.text,
                Window(interval),
                shape="drift",
                unit="offset",
                direction="up",
                value=2,
            )
            self.assertEqual(run([e], [s])[1][0]["status"], "rejected")

    def test_known_historical_reference_and_no_untagged_guess(self):
        s = Source("s", "Back to 2026-12-14 07:00:00 through 2026-12-14 08:00:00")
        e = Effect("mean_shift", "s", s.text, tier="history", reference=Window(*TASK.past[:2]))
        x, log = run([e], [s])
        self.assertEqual(log[0]["donors"], [0, 1])
        np.testing.assert_equal(x.mean(0), 4)
        for bad in (replace(e, value=9), replace(e, reference=None), replace(e, tier="stated")):
            self.assertEqual(run([bad], [s])[1][0]["status"], "rejected")

    def test_mask_and_drift_do_not_reuse_corruption(self):
        s = Source("s", "Error from 2026-12-14 09:00:00 for 1 hour")
        e = Effect("correction", "s", s.text, Window(TASK.past[2], duration="1 hour"))
        checked = []

        def capture(x, n):
            checked.append(x)
            return baseline(x, n)

        run([e], [s], method=capture)
        np.testing.assert_equal(checked[0], [3, 5, 7, 9, 11, 13])
        s = Source("s", "From 2026-12-14 10:00:00 increasing by 2 per step")
        e = Effect(
            "correction",
            "s",
            s.text,
            Window(TASK.past[3]),
            shape="drift",
            unit="offset",
            direction="up",
            value=2,
        )
        run([e], [s], method=capture)
        np.testing.assert_equal(checked[1], [3, 5, 90, 7, 7, 7])
        self.assertEqual(run([replace(e, value=3)], [s])[1][0]["status"], "rejected")
        gap = Source("t", "Error 2026-12-14 11:00:00 for 1 hour")
        correction = Effect("correction", "t", gap.text, Window(TASK.past[4], duration="1 hour"))
        self.assertEqual(run([correction, e], [s, gap])[1][1]["status"], "rejected")
        factor = Source("b", "2 times usual")
        e = Effect("excursion", "b", factor.text, unit="factor", direction="down", value=2)
        self.assertEqual(run([e], [factor])[1][0]["status"], "rejected")

    def test_trust_uncertainty_and_replay(self):
        s = Source("s", "Demand may rise")
        e = Effect("direction", "s", s.text, tier="guess", unit="direction", direction="up")
        np.testing.assert_equal(run([e], [s])[0], baseline(None, 24))
        x, audit = run([e], [s], {"direction": 0.25})
        np.testing.assert_equal(x, run([e], [s], {"direction": 0.25})[0])
        self.assertEqual(audit[0]["trust"], 0.25)
        np.testing.assert_allclose(x.mean(0), np.arange(1, 25) + 0.25 * np.std(TASK.history))
        self.assertTrue((x.std(0) > 0).all())
        with self.assertRaises(ValueError):
            adjust(x, np.ones(24, bool), e)
        g = Effect("excursion", "s", s.text, tier="guess", unit="factor", value=2)
        np.testing.assert_allclose(
            run([g], [s], {"excursion": 0.5})[0].mean(0), np.arange(1, 25) * 1.5
        )
        self.assertEqual(run([replace(g, tier="stated")], [s])[1][0]["status"], "rejected")

    def test_shapes_range_and_signed_history(self):
        x = np.tile([-4.0, -2.0, 2.0, 4.0], (50, 1))
        all_steps = np.ones(4, bool)
        e = Effect("bounds", "s", "range -3 to 2", value=-3, upper=2)
        check(e, {"s": e.quote})
        np.testing.assert_equal(adjust(x, all_steps, e)[0], [-3, -2, 2, 2])
        for kind, shape, y in [
            ("trend", "flat", [-3, -0, 5, 8]),
            ("excursion", "impulse", [0, -2, 2, 4]),
            ("seasonality", "flat", [0, 2, 6, 8]),
        ]:
            change = Effect(
                kind, "s", "up by 4", unit="offset", direction="up", value=4, shape=shape
            )
            np.testing.assert_equal(adjust(x, all_steps, change)[0], y)
            self.assertGreater(adjust(x, all_steps, replace(change, uncertain=True)).std(0)[0], 0)
        e = Effect("seasonal_change", "s", "2 times", unit="factor", value=2)
        np.testing.assert_equal(adjust(x, all_steps, e), x * 2)

    def test_one_call_and_no_labels(self):
        class Reader:
            def __init__(self):
                self.seen = []

            def request(self, stage, prompt, data, **kwargs):
                self.seen.append(data)
                return {"effects": [{"kind": "stop", "source": "A"}, {"kind": "bogus"}, 3]}

        c = Reader()
        es, errors = extract(TASK, [Source("A", "Closed")], c)
        self.assertEqual((len(es), len(errors), len(c.seen)), (1, 2, 1))
        self.assertFalse({"id", "target", "roles", "description"} & c.seen[0].keys())

    def test_company_types_use_typed_operations(self):
        for kind in FACT_TYPES:
            f = Fact(
                "id",
                kind,
                "plant" if kind in PLANT else "retail",
                "2026-12-01",
                "2026-12-20",
                "2026-12-01",
                "sender",
                "conversation",
                1,
                direction="up",
            )
            e = company_effect(f, 0.5)
            if kind == "none":
                self.assertIsNone(e)
                continue
            self.assertEqual(e.source, f.id)
            self.assertEqual(e.tier, "computed")
            self.assertEqual(e.window.start, f.start)
            if kind == "closure":
                self.assertEqual(e.kind, "stop")
            elif kind == "blocked_demand":
                self.assertEqual(e.upper, 0.5)
            else:
                self.assertEqual(e.value, 0.5)
