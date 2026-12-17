"""Evaluation process only. No acquisition or prediction imports this module."""

import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

import numpy as np

from public.metrics import score

from .prepare import development

BUILD = Path("build/pwd6")
HERE = Path(__file__).parent
RESULTS = HERE / "results"
EPS = 1e-8


def load(path):
    return json.loads(path.read_bytes())


def rows():
    ops = HERE / "opportunities.json"
    if (
        sha256(ops.read_bytes()).hexdigest()
        != "c59701d683ffd870206c849ba8483400b5fea970fe9e1bb717daf997fe659691"
    ):
        raise ValueError("Opportunity labels changed")
    labels = load(ops)
    for i, ((row, meta), op) in enumerate(zip(development(), labels, strict=True)):
        yield i, row, meta, op


def task(path, row, meta):
    with np.load(path, allow_pickle=False) as archive:
        arrays = {key: archive[key] for key in archive.files}
    base = arrays["history"]
    losses = {key: float(score(x, row.target)["sCRPS"]) for key, x in arrays.items()}
    if not abs(losses["history"] - meta["scores"]["timesfm"]) < EPS:
        raise ValueError("Unexpected baseline")
    changed = {key: not np.array_equal(x, base) for key, x in arrays.items()}
    digests = {key: sha256(x.astype("<f8").tobytes()).hexdigest() for key, x in arrays.items()}
    return losses, changed, digests


def screen(stream="strict"):
    folder = BUILD / stream
    result = {}
    detail = []
    for i, row, meta, op in rows():
        losses, changes, _ = task(folder / f"{i}.npz", row, meta)
        log = load(folder / f"{i}.json")
        if "issuer" in log and log["issuer"]["question"]:
            detail.append(log["issuer"]["question"][0]["missing"])
        for arm, changed in changes.items():
            r = result.setdefault(
                arm,
                Counter(tasks=0, eligible=0, changes=0, helpful=0, harmful=0, unsupported=0),
            )
            r["tasks"] += 1
            r["eligible"] += int(op["listener"]["eligible"])
            if not changed:
                continue
            r["changes"] += 1
            gain = losses["history"] - losses[arm]
            r["helpful"] += int(gain > EPS)
            r["harmful"] += int(gain < -EPS)
            events = [e for e in log[arm]["events"] if e["status"] == "applied"]
            supported = set(op["listener"]["sources"])
            unsupported = not events or any(not supported.intersection(e["texts"]) for e in events)
            r["unsupported"] += int(unsupported)
            if arm == "issuer":
                print("development passive", stream, i, gain, "unsupported", unsupported)
    print("development", stream, result, "specific", Counter(detail))
    return result


if __name__ == "__main__":
    screen()
