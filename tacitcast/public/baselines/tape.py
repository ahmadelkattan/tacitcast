"""Portable replay of local path arrays, addressed by model, history and horizon."""

from hashlib import sha256
from pathlib import Path

import numpy as np

from ..model import STACK_ROOT
from ..pretrained import CHECKPOINTS


def key(name, history, n):
    # Key on the actual float32 model inputs. Linear interpolation can vary
    # at the last double-precision bit across NumPy builds.
    digest = sha256(f"{name}/{CHECKPOINTS[name][1]}/{n}/".encode())
    digest.update(np.array(history, dtype="<f4").tobytes())
    return digest.hexdigest()


class Tape:
    def __init__(self, name, *, record=False, folder=STACK_ROOT / "paths"):
        self.name = name
        self.folder = Path(folder) / name
        self.record = record
        self._model = None

    def path(self, history, n):
        return self.folder / (key(self.name, history, n) + ".npz")

    def save(self, history, n, paths):
        if not self.record:
            raise ValueError("Replay is read-only")
        self.folder.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(self.path(history, n), paths=paths)

    def __call__(self, history, n):
        path = self.path(history, n)
        if not path.exists() and self.record:
            from ..pretrained import predictor

            if self._model is None:
                self._model = predictor(self.name)
            self.save(history, n, self._model(history, n))
        with np.load(path, allow_pickle=False) as data:
            x = data["paths"]
        if x.shape != (100, n) or not np.isfinite(x).all():
            raise ValueError("Invalid numerical recording")
        return x
