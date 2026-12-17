"""Evaluator only. Check inputs against the freeze and replay the published prediction hashes."""

import argparse
import gzip
import json
from contextlib import contextmanager
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import numpy as np

import llm
from public import data
from public.baselines import study
from public.baselines.tape import Tape
from public.model import StackClient

from .clients import ROOT, Numerical
from .detached import BUILD, POLICY
from .inputs import hidden_series, project
from .predict import VARIANTS, digest

HERE = Path(__file__).parent
RELEASE = HERE / "release"
ARMS = HERE / "arms.json"
ARCHIVED = ROOT.parent / "stack-heldout"
SINGLES = ("gold", "dated", "dated_control")


def check_files(folder):
    """Check all manifest entries even when the optional raw benchmark is absent."""
    for line in (folder / "SHA256SUMS").read_text().splitlines():
        expected, name = line.split("  ", 1)
        if sha256((folder / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Digest mismatch for {name}")


def frozen_names():
    check_files(HERE)
    names = json.loads(ARMS.read_text())
    expected = ["r0", *SINGLES] + [f"{v}/r{r}" for v in VARIANTS for r in range(1, 4)]
    if names != expected or len(set(names)) != 64:
        raise ValueError("Unexpected arm manifest")
    return names


def traces(split, arm, n):
    root = BUILD / split
    return [json.loads((root / f"{arm}-{i}.json").read_bytes()) for i in range(n)]


def collect(split):
    """Check clocks, alignment, settings, completeness, and common initial paths before scoring."""
    names = frozen_names()
    model = Numerical()
    hidden = split == "hidden"
    rows = [r for r in data.load() if not r.target] if hidden else data.cohort(split)
    root = BUILD / split
    variants = ["pool"] if hidden else [*SINGLES, *VARIANTS]
    paths = {f"{arm}-{i}" for arm in variants for i in range(len(rows))}
    for suffix in ("json", "npy"):
        if paths != {p.stem for p in root.glob("*." + suffix)}:
            raise ValueError(f"Incomplete or unexpected {split} {suffix} files")
    policy_hash = sha256(
        json.dumps(json.loads(POLICY.read_bytes()), sort_keys=True).encode()
    ).hexdigest()
    outputs = {
        k: {} for k in (["r0", "pool/r1", "pool/r2", "pool/r3"] if hidden else names)
    }
    for i, record in enumerate(rows):
        task = record.task
        t = hidden_series(task) if hidden else project(task)
        gold = replace(t, description="", entity="", variable="")
        base = model(t.history, len(t.future))
        outputs["r0"][task.id] = base
        for arm in variants:
            path = root / f"{arm}-{i}.npy"
            a = json.loads(path.with_suffix(".json").read_bytes())
            key = digest(gold if arm == "gold" else t)
            if (a["input_digest"], a["policy_digest"], a["arm"]) != (
                key,
                policy_hash,
                arm,
            ):
                raise ValueError(f"Wrong task, fit, or arm at {path}")
            x = np.load(path, allow_pickle=False)
            n = 1 if arm in SINGLES else 4
            if x.shape != (n, 100, len(t.future)) or not (np.abs(x) < 1e100).all():
                raise ValueError(f"Invalid forecast at {path}")
            if n == 1:
                outputs[arm][task.id] = x[0]
                continue
            if not np.array_equal(x[0], base):
                raise ValueError(f"Floor differs at {path}")
            for j in range(1, n):
                outputs[f"{arm}/r{j}"][task.id] = x[j]
    return rows, outputs


class ReplayClient:
    def __init__(self):
        self.clients = StackClient(), StackClient(root=ARCHIVED)
        self.calls = []

    def request(self, *args, **kwargs):
        for client in self.clients:
            try:
                result = client.request(*args, **kwargs)
            except FileNotFoundError:
                continue
            self.calls.append(client.calls[-1])
            return result
        raise FileNotFoundError("Missing frozen stack receipt")


def replay_tape(name):
    original, other = Tape(name), Tape(name, folder=ARCHIVED / "paths")

    def get(history, n):
        which = original if original.path(history, n).exists() else other
        return which(history, n)

    return get


@contextmanager
def archive_replay():
    # The original design command retains its own root and costs. Only the evaluator
    # can see this additional stack tape. Avoid cycling through 12 large archives.
    cache = lru_cache(maxsize=24)(llm._archive.__wrapped__)
    with (
        patch.object(study, "Tape", replay_tape),
        patch.object(study, "StackClient", ReplayClient),
        patch.object(llm, "_archive", cache),
    ):
        yield


def released():
    return json.loads(gzip.decompress((RELEASE / "heldout.json.gz").read_bytes()))


def verify(rows, outputs):
    """Compare every numerical forecast, including dated draws and tier variants. No scoring."""
    check_files(RELEASE)
    manifest = json.loads((RELEASE / "heldout-inputs.json").read_bytes())
    if manifest != released()["inputs"] or (
        manifest["archive"] != data.SHA256
        or manifest["split"] != sha256(data.SPLIT.read_bytes()).hexdigest()
        or manifest["settings"] != sha256(study.FREEZE.read_bytes()).hexdigest()
        or manifest["arms"] != frozen_names()
        or set(manifest["predictions"]) != {r.task.id for r in rows}
    ):
        raise ValueError("Inconsistent release manifest")
    settings = study.frozen()
    with archive_replay():
        for r in rows:
            task = r.task
            out, _ = study.predict_row(
                task, r.evidence, settings["trust"], repair=settings["repair"]
            )
            out.update({"loop/" + k: v[task.id] for k, v in outputs.items()})
            hashes = {
                k: sha256(np.asarray(x, "<f8").tobytes()).hexdigest()
                for k, x in out.items()
            }
            if hashes != manifest["predictions"][task.id]:
                raise ValueError(f"Forecast mismatch at {task.id}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("design", "heldout", "hidden"))
    parser.add_argument(
        "--verify", action="store_true", help="Compare to the single release"
    )
    args = parser.parse_args()
    rows, outputs = collect(args.split)
    if args.verify:
        if args.split != "heldout":
            parser.error("Use --verify with heldout")
        verify(rows, outputs)
    print(len(rows), "tasks,", len(outputs), "loop forecasts each")


if __name__ == "__main__":
    main()
