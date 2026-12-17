"""Fix whole history blocks before any PWD3 fits. IDs stay on the evaluation side."""

import json
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from public import data

FILE = Path(__file__).with_name("folds.json")


def make(tasks):
    groups = defaultdict(list)
    for task in tasks:
        groups[data.group(task)].append(task.id)
    blocks = [sorted(ids) for ids in groups.values()]
    blocks.sort(
        key=lambda b: (-len(b), sha256(("pwd3/" + ",".join(b)).encode()).digest())
    )
    folds = [[] for _ in range(5)]
    for block in blocks:
        min(folds, key=lambda f: (sum(map(len, f)), len(f))).append(block)
    return folds


def assignment(rows):
    folds = json.loads(FILE.read_text())
    if (
        folds != make(r.task for r in rows)
        or sum(map(len, folds)) != 85
        or len(rows) != 199
    ):
        raise ValueError("Check pinned development inventory and assignment")
    return {
        name: (i, j)
        for i, fold in enumerate(folds)
        for j, ids in enumerate(fold)
        for name in ids
    }


if __name__ == "__main__":
    with FILE.open("x") as f:
        json.dump(make(r.task for r in data.load() if r.target), f, indent=2)
        f.write("\n")
