"""Pack the PWD4 response receipts into one archive per stage. No requests, credentials or benchmark inputs are stored.
Packing is run once, after the last recorded call."""

import argparse
import json
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from .io import ROOT

COSTS = Path(__file__).with_name("results") / "costs.json"
BY_COMMIT = Path(__file__).with_name("results") / "costs-by-commit.json"
FIELDS = {"text", "model", "cost", "prompt_tokens", "completion_tokens"}


def pack(root=ROOT):
    for folder in sorted(root.iterdir()):
        if not folder.is_dir() or folder.name == "paths":
            continue
        dest = folder / "archive.jsonl"
        stored = (
            dict(json.loads(s) for s in dest.read_text().splitlines())
            if dest.exists()
            else {}
        )
        sources = sorted(folder.glob("*.json"))
        if not sources:
            continue
        for path in sources:
            row = json.loads(path.read_text(encoding="utf-8"))
            if set(row) != FIELDS or stored.get(path.stem, row) != row:
                raise ValueError(f"Unexpected receipt at {path}")
            stored[path.stem] = row
        text = "".join(
            json.dumps(
                [k, v], ensure_ascii=False, allow_nan=False, separators=(",", ":")
            )
            + "\n"
            for k, v in sorted(stored.items())
        )
        tmp = dest.with_suffix(".tmp")
        tmp.write_text(text, encoding="utf-8")
        if dict(json.loads(s) for s in tmp.read_text(encoding="utf-8").splitlines()) != stored:
            raise ValueError("Lossy archive")
        tmp.replace(dest)
        for path in sources:
            path.unlink()


def receipts(root=ROOT):
    for path in sorted(root.glob("*/*.json")):
        yield path.parent.name, path.stem, json.loads(path.read_text(encoding="utf-8"))
    for path in sorted(root.glob("*/archive.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            key, row = json.loads(line)
            yield path.parent.name, key, row


def bill(root=ROOT):
    def blank():
        return {"calls": 0, "cost": 0.0, "prompt_tokens": 0, "completion_tokens": 0}

    out = defaultdict(blank)
    seen = set()
    for stage, key, row in receipts(root):
        if (stage, key) in seen:
            raise ValueError("Duplicate receipt")
        seen.add((stage, key))
        for group in ("total", stage, row["model"]):
            line = out[group]
            line["calls"] += 1
            line["cost"] += row["cost"] or 0.0
            line["prompt_tokens"] += row["prompt_tokens"] or 0
            line["completion_tokens"] += row["completion_tokens"] or 0
    for v in out.values():
        v["cost"] = round(v["cost"], 10)
    return dict(out)


def by_commit(root=ROOT):
    """The receipts grouped by the commit that first added each one, oldest first. Needs the repository's history.

    A receipt is named by its request, so its file name survives packing: the cost is read from the receipt as it
    stands, the commit from `git log`.
    """
    import subprocess

    rel = root.resolve().relative_to(Path.cwd().resolve()).as_posix()
    log = subprocess.run(
        ["git", "log", "--reverse", "--diff-filter=A", "--name-only", "--format=@%s", "--", rel],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    cost = {(stage, key): row for stage, key, row in receipts(root)}
    rows, seen, subject = [], set(), None
    for line in log.splitlines():
        if line.startswith("@"):
            subject = line[1:]
            rows.append({"commit": subject, "calls": 0, "cost": 0.0})
            continue
        path = Path(line)
        at = (path.parent.name, path.stem)
        if path.suffix != ".json" or at not in cost or at in seen:
            continue
        seen.add(at)
        rows[-1]["calls"] += 1
        rows[-1]["cost"] += cost[at]["cost"] or 0.0
    if len(seen) != len(cost):
        raise ValueError(f"{len(cost) - len(seen)} receipts are in no commit")
    for row in rows:
        row["cost"] = round(row["cost"], 10)
    return [row for row in rows if row["calls"]]


def manifest(root=ROOT):
    return "".join(
        f"{sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root)}\n"
        for p in sorted(root.rglob("*"))
        if p.is_file() and p != root / "SHA256SUMS"
    )


def verify(root=ROOT):
    if (root / "SHA256SUMS").read_text() != manifest(root):
        raise ValueError(f"Changed archive inventory or content at {root}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--pack", action="store_true")
    p.add_argument("--by-commit", action="store_true", help="print the receipts by the commit that added them, and store the table")
    a = p.parse_args()
    if a.by_commit:
        rows = by_commit()
        BY_COMMIT.write_text(json.dumps(rows, indent=1) + "\n")
        for row in rows:
            print(f"{row['calls']:6d}  ${row['cost']:.4f}  {row['commit']}")
        raise SystemExit
    if a.pack:
        pack()
        (ROOT / "SHA256SUMS").write_text(manifest(ROOT))
        COSTS.write_text(json.dumps(bill(), indent=1) + "\n")
    verify(ROOT)
    if bill() != json.loads(COSTS.read_text()):
        raise ValueError("Cost mismatch")
    print(json.dumps(bill(), indent=2))
