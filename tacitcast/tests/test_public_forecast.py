"""Verify every route on signed, gapped and adversarial inputs."""

import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

from public.data import ARCHIVE, Source, Task, load
from public.evaluate import EMPTY
from public.fields import annotate, parse
from public.forecast import PATHS, forecast
from public.harness import Result
from public.model import Client
from public.pretrained import paths
from public.record import context
from public.submission import prepare, validate

T = Task(
    "place",
    "P",
    "traffic",
    "road",
    "1 day",
    ("2024-01-01", "2024-01-02", "2024-01-03"),
    (10.0, 10.0, 10.0),
    ("2024-01-04", "2024-01-05"),
)


def event(text, route):
    src = Source("source", text)
    fields, _ = annotate((src,))
    fact = parse(
        {"route": route, "start": "A", "end": "B", "effect": "" if route == "mask" else "C"},
        fields,
        {src.id: text},
    )
    return Result((fact,), (src,), ())


class ForecastTest(unittest.TestCase):
    def test_percent_of_by_and_stop(self):
        for route, effect, value in [
            ("share", "20% of usual", 2),
            ("up", "up by 20%", 12),
            ("factor", "2 times usual", 20),
            ("limit", "closed", 0),
            ("down", "down by 20%", 8),
        ]:
            result = event("From 2024-01-04 for 1 day, " + effect, route)
            x, applied = forecast(T, result)
            self.assertEqual(len(applied), 1)
            np.testing.assert_array_equal(x, np.tile([value, 10], (PATHS, 1)))
            with self.assertRaises(ValueError):
                forecast(T, replace(result, sources=()))

    def test_history_mask_preserves_clock_and_does_not_bridge(self):
        result = event("Anomaly from 2024-01-02 for 1 day", "mask")
        task = replace(T, history=(-9.0, 999.0, -5.0))
        x, _ = forecast(task, result)
        np.testing.assert_array_equal(x, np.full((PATHS, 2), -5.0))
        for mode in ("naive", "seasonal"):
            a, _ = forecast(task, result, mode)
            b, _ = forecast(replace(task, history=(-9.0, np.nan, -5.0)), EMPTY, mode)
            np.testing.assert_array_equal(a, b)

    def test_quantile_adapter(self):
        p = paths(np.arange(18, dtype=float).reshape(9, 2)[::-1])
        self.assertEqual(p.shape, (100, 2))
        self.assertTrue((np.diff(p, axis=0) >= 0).all())
        np.testing.assert_allclose(p.mean(axis=0), [8, 9])

    def test_incomplete_submission_rejected(self):
        with self.assertRaises(ValueError):
            validate(Path("missing"), [])


@unittest.skipUnless(ARCHIVE.is_file(), "optional Dr-CiK")
class ReplayTest(unittest.TestCase):
    def test_replay_forecast_and_submission(self):
        rows = load()
        for r in rows:
            if not r.target:
                continue
            result = context(r, "listen", Client())
            first, _ = forecast(r.task, result)
            alternative = replace(r, target=tuple(-1 for _ in r.target), evidence=())
            second, _ = forecast(r.task, context(alternative, "listen", Client()))
            np.testing.assert_array_equal(first, second)
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            self.assertEqual(prepare(rows, folder), prepare(rows, folder))
            path = folder / "forecasts.jsonl"
            lines = path.read_text().splitlines()
            self.assertEqual(len(lines), 80)
            extra = folder / "extra"
            extra.touch()
            with self.assertRaisesRegex(ValueError, "Unexpected content"):
                prepare(rows, folder)
            first = json.loads(lines[0])
            first["samples"][0][0] = True
            path.write_text(json.dumps(first) + "\n")
            with self.assertRaisesRegex(ValueError, "JSON numbers"):
                validate(path, rows)
            path.write_text("\n".join(lines[1:] + [lines[-1]]))
            with self.assertRaises(ValueError):
                validate(path, rows)


@unittest.skipUnless(ARCHIVE.is_file(), "optional Dr-CiK")
class AuditTest(unittest.TestCase):
    def test_locked_results_and_development_role_join(self):
        from unittest.mock import patch

        from public.audit import audit
        from public.evaluate import evaluate

        with tempfile.TemporaryDirectory() as d, patch("public.evaluate.AUDIT", Path(d)):
            summary = evaluate(load())
            self.assertEqual(summary["tasks"], 199)
            self.assertEqual(summary["coverage"]["linked"], 71)
            self.assertEqual(summary["burden"]["ask"]["taps"], 398)
            self.assertAlmostEqual(summary["naive"]["history"]["sCRPS"], 0.6862071852242523)
            self.assertAlmostEqual(summary["naive"]["gold"]["sCRPS"], 0.6529983172581024)
            self.assertAlmostEqual(summary["naive"]["listen"]["sCRPS"], 0.6804461477190991)
            self.assertAlmostEqual(summary["naive"]["ask"]["sCRPS"], 0.665201230379157)
            results = Path(d) / "tasks.jsonl"
            report = audit(results=results)
            self.assertEqual(report["listen_tasks"], {"any_distractor": 29, "support_only": 6})
            results.write_text('{"id":"hidden"}\n')
            with self.assertRaises(ValueError):
                audit(results=results)
