"""Lock a check set of whole history blocks before any PWD4 work.

The draw uses task inputs only (family, variable, frequency and the block
grouping), never targets, document roles or earlier scores. Every labelled task
was scored in earlier sessions, so this protects against PWD4's own tuning
only. Development code calls ``development``. Only ``public.pwd4.final`` may
call ``check_set``.
"""

import json
import sys
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from public import data

FILE = Path(__file__).with_name("locked.json")
SEED = "pwd4-locked/1731"
FINAL = "public.pwd4.final"


def stratum(task):
    variable = "traffic" if task.variable == "occupancy rate" else task.variable
    return data.family(task), variable, task.frequency


def make(tasks):
    """Systematic one-in-three draw over blocks ordered by domain, then by hash."""
    groups, cells = defaultdict(list), {}
    for task in tasks:
        key = data.group(task)
        groups[key].append(task.id)
        cells[key] = min(cells.get(key, stratum(task)), stratum(task))
    blocks = sorted(
        (cells[key], sha256((SEED + "/" + ",".join(sorted(ids))).encode()).hexdigest(), sorted(ids))
        for key, ids in groups.items()
    )
    offset = int(sha256(SEED.encode()).hexdigest(), 16) % 3
    chosen = blocks[offset::3]
    return {
        "seed": SEED,
        "rule": "blocks sorted by (family, variable, frequency) then SHA-256; every third from offset",
        "offset": offset,
        "blocks": [ids for _, _, ids in chosen],
        "strata": [list(cell) for cell, _, _ in chosen],
        "tasks": sorted((i for _, _, ids in chosen for i in ids), key=lambda k: int(k[5:])),
    }


def locked_ids():
    """IDs only. Reading the list never opens a locked series, text or label."""
    return frozenset(json.loads(FILE.read_text())["tasks"])


def development(rows):
    """Every PWD4 development script filters its rows through here."""
    hidden = locked_ids()
    return [r for r in rows if r.task.id not in hidden]


def check_set(rows):
    """The single door to the locked tasks. Refuses every caller but the final scorer."""
    main = sys.modules.get("__main__")
    name = getattr(getattr(main, "__spec__", None), "name", None)
    if name != FINAL:
        raise PermissionError("Only public.pwd4.final may load the locked check set")
    hidden = locked_ids()
    return [r for r in rows if r.task.id in hidden]


if __name__ == "__main__":
    labelled = [r.task for r in data.load() if r.target]
    with FILE.open("x") as f:
        json.dump(make(labelled), f, indent=2)
        f.write("\n")
