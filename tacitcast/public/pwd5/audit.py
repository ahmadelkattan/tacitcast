"""Descriptive audit added after the closing review. Read completed outputs only."""

import argparse
import json
from collections import Counter
from pathlib import Path

from public.pwd3.io import parse
from public.pwd4.io import read

from .evaluate import RESULTS, paired
from .tape import BUILD, ROOT


def channel(path):
    counts = Counter(calls=0, invalid_json=0, valid_empty_objects=0, unusable=0)
    for line in path.read_bytes().splitlines():
        counts["calls"] += 1
        raw = json.loads(line)[1]["text"]
        try:
            counts["valid_empty_objects"] += json.loads(raw) == {}
        except ValueError:
            counts["invalid_json"] += 1
        reply = parse(raw)
        if path.parent.name == "reply":
            answer = reply.get("answer")
            counts["unusable"] += not isinstance(answer, str) or not answer.strip()
        elif path.parent.name == "relay":
            counts["unusable"] += reply.get("reply") not in ("yes", "no", "partly", "unsure")
        else:
            counts["unusable"] += not reply
    return dict(counts)


def tally(name):
    rows = [read(p) for p in (BUILD / name).glob("*.json")]
    return {
        "tasks": len(rows),
        "texts": sum(r["texts"] for r in rows),
        "notes": sum(r["notes"] for r in rows),
        "aside": dict(sum((Counter(r["aside"]) for r in rows), Counter())),
        "events": dict(Counter(e["status"] for r in rows for e in r["events"])),
        "questions_available": sum(bool(r["questions"]) for r in rows),
    }


def sparse(tasks):
    # Reuse the published task table. No target access or new forecasting.
    rows = [
        (None, None, {"block": t["block"], "scores": {"timesfm": t["scores"]["history"], "stack": t["stack"]}})
        for t in tasks
    ]
    values = {k: [t["scores"][k] for t in tasks] for k in tasks[0]["scores"] if k.startswith("thin")}
    return {
        f"thin{k}_two_minus_one": paired(rows, list(range(len(rows))), values, f"thin{k}_support2", f"thin{k}_support1")
        for k in range(3)
    }


def audit():
    full, part = [read(BUILD / f"{m}/inputs/known.json") for m in ("full", "slice")]
    files = [read(p) for p in (BUILD / "review").glob("*.json")]
    return {
        "listen": tally("listen"),
        "draft": tally("draft"),
        "review_reasons": dict(Counter(n["reason"] for r in files for n in r["notes"])),
        "slice": {
            "texts": sum(map(len, part)),
            "texts_per_task": dict(Counter(str(len(x)) for x in part)),
            "same_as_full": sum(x == y for x, y in zip(full, part, strict=True) if x),
        },
        "channels": {p.parent.name: channel(p) for p in ROOT.glob("*/archive.jsonl")},
        "threshold_differences": sparse(read(RESULTS / "tasks.json")),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    path = Path(RESULTS) / "audit.json"
    text = json.dumps(audit(), sort_keys=True, allow_nan=False, indent=2) + "\n"
    if args.write:
        path.write_text(text)
    elif text != path.read_text():
        raise ValueError("Audit differs")
    print("verified descriptive audit")


if __name__ == "__main__":
    main()
