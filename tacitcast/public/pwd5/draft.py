"""Validate the private, local 80-row draft. There is no submission operation."""

import json
from collections import Counter
from pathlib import Path

import numpy as np

from public.acquisition.submission import _files
from public.data import load
from public.pwd4.io import read, save
from public.submission import METADATA, validate

from .tape import BUILD


def build():
    dest = Path("build/submissions/context-loop-pwd5")
    dest.mkdir(exist_ok=True, parents=True)
    file, meta = _files(dest)
    rows = [r for r in load() if not r.target]
    counts = Counter()
    reasons = Counter()
    with file.open("w") as out:
        for i, r in enumerate(rows):
            log = read(BUILD / "draft" / f"{i}.json")
            reasons.update(log["aside"])
            with np.load(BUILD / "draft" / f"{i}.npz", allow_pickle=False) as x:
                counts.update(
                    tasks=1,
                    texts=log["texts"],
                    notes=log["notes"],
                    changed=int(not np.array_equal(x["history"], x["listen"])),
                )
                print(
                    json.dumps(
                        {"benchmark_id": r.task.id, "samples": x["listen"].tolist()},
                        allow_nan=False,
                        separators=(",", ":"),
                    ),
                    file=out,
                )
    digest = validate(file, rows)
    save(
        meta,
        {
            **METADATA,
            "method": "Context loop PWD5 / checked notes, pooled search, no questions",
            "type": "agentic",
            "base_model": "TimesFM 2.5 200M",
            "notes": "Local draft only. Recorded PWD4 assistant filings and the PWD5 record. No outcome feedback.",
        },
    )
    out = {**counts, "sha256": digest, "aside": dict(reasons)}
    save(BUILD / "draft-summary.json", out)
    print(out)


if __name__ == "__main__":
    build()
