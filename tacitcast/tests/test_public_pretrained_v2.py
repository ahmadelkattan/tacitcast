"""Model adapters use verified local weights and independent, aligned histories."""

import os
import subprocess
import tempfile
import unittest
from hashlib import sha256
from importlib.util import find_spec
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import numpy as np

from public import pretrained as models


class AdapterTest(unittest.TestCase):
    def test_irregular_levels_and_flat_tails(self):
        x = models.paths([[1, 2], [4, -1], [6, 8]], [0.05, 0.3, 0.8])
        self.assertEqual(x.shape, (100, 2))
        np.testing.assert_array_equal(x[0], [1, -1])
        np.testing.assert_array_equal(x[-1], [6, 8])
        np.testing.assert_allclose(x[30], [4.02, 2.06])
        for levels in ([0.1, 0.3, 0.3], [0, 0.3, 0.9], [0.3, 0.1, 0.9], [0.3, 0.6]):
            with self.assertRaises(ValueError):
                models.paths(np.ones((3, 2)), levels)
        with self.assertRaises(ValueError):
            models.paths(np.full((9, 2), np.nan))

    def test_no_implicit_download_or_unverified_weights(self):
        with tempfile.TemporaryDirectory() as folder, patch("public.pretrained.urlopen") as fetch:
            root = Path(folder)
            args = root, "fake", "revision", {"model": sha256(b"valid").hexdigest()}
            with self.assertRaises(FileNotFoundError):
                models._checkpoint(*args, download=False)
            fetch.assert_not_called()
            fetch.return_value = BytesIO(b"bad")
            with self.assertRaises(ValueError):
                models._checkpoint(*args, download=True)
            self.assertEqual(list(root.iterdir()), [])
            fetch.return_value = BytesIO(b"valid")
            models._checkpoint(*args, download=True)
            models._checkpoint(*args, download=False)
            (root / "model").write_bytes(b"corrupted")
            with self.assertRaises(ValueError):
                models._checkpoint(*args, download=False)
            self.assertEqual(fetch.call_count, 2)

    def test_misaligned_inputs_rejected_before_inference(self):
        predict = models._Predictor("chronos2", None)
        for series, horizon in (([np.nan], 1), ([0, np.inf], 1), ([[1], [2]], 2), ([3], 0)):
            with self.assertRaises(ValueError):
                predict(series, horizon)
        for past, future in (
            ({}, {"x": [1]}),
            ({"x": [1]}, {}),
            ({"x": [0, 1]}, {"y": [2]}),
            ({"x": [0, 1]}, {"x": [2, 3]}),
            ({"x": [0, 1]}, {"x": [np.nan]}),
        ):
            with self.assertRaises(ValueError):
                predict([2, 3], 1, past_covariates=past, future_covariates=future)
        with self.assertRaises(ValueError):
            models._Predictor("timesfm", None)([2, 3], 1, past_covariates={"x": [2, 3]})


class LocalModelTest(unittest.TestCase):
    def _check(self, name, package):
        folder = models.ROOT / "weights" / name
        if any(not (folder / f).is_file() for f in models.CHECKPOINTS[name][2]):
            self.skipTest(f"optional {name} weights")
        # A separate Python can host Torch without changing the company environment.
        env = os.environ.copy()
        python = env.pop("PUBLIC_MODEL_PYTHON", None)
        if python:
            case = f"tests.test_public_pretrained_v2.LocalModelTest.{self._testMethodName}"
            child = subprocess.run(
                [python, "-m", "unittest", "-v", case],
                env=env,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(child.returncode, 0, child.stdout + child.stderr)
            if "skipped=1" in child.stderr:
                self.skipTest(f"optional {name} package in isolated environment")
            self.assertIn("Ran 1 test", child.stderr)
            return
        if not (find_spec("torch") and find_spec(package)):
            self.skipTest(f"optional {name} package")
        with patch("socket.socket.connect", side_effect=AssertionError("network access")):
            predict = models.predictor(name)
            x = np.sin(np.arange(72) / 7)
            gapped = x.copy()
            gapped[10:20] = np.nan
            samples = predict.batch([x, gapped], 12)
            self.assertEqual(samples.shape, (2, 100, 12))
            self.assertTrue(np.isfinite(samples).all())
            self.assertTrue((np.diff(samples, axis=1) >= 0).all())
            np.testing.assert_array_equal(samples[0], predict(x, 12))
            self.assertFalse(np.array_equal(samples[0], samples[1]))
            if name == "chronos2":
                kwargs = {
                    "past_covariates": {"schedule": np.arange(len(x))},
                    "future_covariates": {"schedule": np.arange(12)},
                }
                adjusted = predict(x, 12, **kwargs)
                self.assertFalse(np.array_equal(samples[0], adjusted))
                np.testing.assert_array_equal(adjusted, predict(x, 12, **kwargs))

    def test_chronos2(self):
        self._check("chronos2", "chronos")

    def test_bolt_base(self):
        self._check("bolt", "chronos")

    def test_timesfm(self):
        self._check("timesfm", "timesfm")

    def test_tirex(self):
        self._check("tirex", "tirex")
