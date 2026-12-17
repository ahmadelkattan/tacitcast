"""Offline-only companion to build_messages. Regenerate the same brief calendar."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from build import build
from build_messages import generate
from evaluator import read_trace
from evaluator.message_sets import HELD_OUT, HELD_SEEDS, OTHER_WRITER


def year(seed, *, mode="replay", workers=1):
    if seed not in HELD_SEEDS:
        raise ValueError(
            "Held-out generation is limited to the designated development years"
        )
    with TemporaryDirectory() as folder:
        root = Path(folder)
        build(root, seed)
        generate(
            root,
            seed,
            model=OTHER_WRITER,
            recordings=HELD_OUT / "recordings",
            mode=mode,
            workers=workers,
        )
        inbox = (root / "data/messages/inbox.jsonl").read_text(encoding="utf-8")
        return {
            "messages": [json.loads(row) for row in inbox.splitlines()],
            "labels": read_trace(root),
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["record", "replay"], default="replay")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    for seed in HELD_SEEDS:
        data = year(seed, mode=args.mode, workers=args.workers)
        (HELD_OUT / f"{seed}.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(seed, len(data["messages"]), data["labels"]["gate"])
