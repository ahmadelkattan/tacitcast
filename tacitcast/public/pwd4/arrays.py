"""Digests of the locked run's saved arrays of paths, so that a rerun on another machine can be compared with ours.

`final run` compares an offline rerun with the arrays that the last run left in the same checkout. A fresh
clone holds none, so its first pass has nothing to compare with and a second pass compares it with itself.
This module publishes one digest for each run folder of the arrays our own last offline rerun left, and
`python -m public.pwd4.arrays --check` compares a local rerun with them.

A digest covers every array of one folder, by row number and bytes. It names no task. The arrays are forecast
paths: no target or label is read here. Evaluator side all the same, and only once the locked table exists.
"""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from . import final

OUT = Path(__file__).parent / "results" / "final" / "arrays.json"


def build(root=None):
    """One digest for each folder of saved arrays under the locked run."""
    if not final.OUT["locked"].exists():
        raise PermissionError("the locked set has not been scored")
    saved = final._saved(Path(root or final.ROOTS["locked"]))
    if not saved:
        raise SystemExit("No saved arrays. Run `python replay_locked.py` first.")
    folders = {}
    for name, digest in saved.items():
        folder, _, row = name.rpartition("/")
        folders.setdefault(folder, []).append(f"{row} {digest}")
    return {
        "what": "sha256 over the lines '<file> <sha256 of its bytes>' of each folder's arrays, in name order",
        "arrays": len(saved),
        "folders": {k: {"arrays": len(v), "sha256": sha256("\n".join(v).encode()).hexdigest()} for k, v in sorted(folders.items())},
    }


def check(root=None):
    """The folders whose arrays differ from the published digests, or are missing on either side."""
    ours, theirs = json.loads(OUT.read_text())["folders"], build(root)["folders"]
    return sorted(k for k in ours.keys() | theirs.keys() if ours.get(k) != theirs.get(k))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true", help="compare the local arrays with the published digests and write nothing")
    a = p.parse_args()
    if a.check:
        differ = check()
        print(f"{len(json.loads(OUT.read_text())['folders'])} folders: {len(differ)} differ from the published digests")
        if differ:
            raise SystemExit("Arrays differ in: " + ", ".join(differ[:12]))
    else:
        out = build()
        OUT.write_text(json.dumps(out, indent=1) + "\n")
        print(f"{out['arrays']} arrays in {len(out['folders'])} folders")
