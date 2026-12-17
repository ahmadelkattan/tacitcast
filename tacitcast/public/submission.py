"""Prepare and verify forecasting files locally. No upload or submission API."""

import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from .data import load
from .forecast import PATHS, forecast
from .harness import listen
from .model import MODEL, Client

DEST = Path("build/submissions/context-loop")
EXPECTED = "861500af71886a68d902d458ea526fe18e3147d7aab8fbbc01ca6103a7a2222a"
METADATA = {
    "method": "Context loop / local documents + bootstrap Naive",
    "organization": "Independent",
    "type": "statistical",
    "base_model": MODEL,
    "reproduction": "https://github.com/ahmadelkattan/context-loop",
    "contact": "https://github.com/ahmadelkattan",
    "notes": "Forecasting only. Local document corpus with order and labels removed. "
    "DeepSeek selects source fields. Code applies them to 100 bootstrap paths. "
    "No test annotations, asking, model-generated forecasts or test feedback.",
}


def validate(path, records):
    remaining = {r.task.id: len(r.task.future) for r in records if not r.target}
    if len(remaining) != 80:
        raise ValueError("Expected the complete hidden split")
    with path.open() as stream:
        for line in stream:
            row = json.loads(line)
            if set(row) != {"benchmark_id", "samples"} or row["benchmark_id"] not in remaining:
                raise ValueError("Unexpected or duplicate entry")
            if not isinstance(row["samples"], list) or any(
                not isinstance(sample, list) or any(type(v) not in (int, float) for v in sample)
                for sample in row["samples"]
            ):
                raise ValueError("Samples require JSON numbers")
            x = np.asarray(row["samples"])
            if (
                x.shape != (PATHS, remaining.pop(row["benchmark_id"]))
                or x.dtype.kind not in "iuf"
                or not np.isfinite(x).all()
            ):
                raise ValueError("Expected complete finite paths")
    if remaining:
        raise ValueError("Incomplete submission")
    return sha256(path.read_bytes()).hexdigest()


def _write(records, draft):
    with draft.open("w") as stream:
        for r in records:
            if r.target:
                continue
            result = listen(r.task, r.messages, Client())
            x, _ = forecast(r.task, result)
            print(
                json.dumps(
                    {"benchmark_id": r.task.id, "samples": x.tolist()},
                    allow_nan=False,
                    separators=(",", ":"),
                ),
                file=stream,
            )


def prepare(records, folder=DEST):
    folder.mkdir(parents=True, exist_ok=True)
    path, meta = folder / "forecasts.jsonl", folder / "metadata.json"
    if any(p not in (path, meta) or p.is_symlink() or not p.is_file() for p in folder.iterdir()):
        raise ValueError("Unexpected content in submission folder")
    if meta.exists() and json.loads(meta.read_text()) != METADATA:
        raise ValueError("Preserving customized metadata, use a fresh folder")
    with TemporaryDirectory(dir=folder.parent) as tmp:
        draft = Path(tmp) / path.name
        _write(records, draft)
        digest = validate(draft, records)
        if digest != EXPECTED:
            raise ValueError("Forecasts differ from frozen replay")
        draft.replace(path)
        meta.write_text(json.dumps(METADATA, indent=2) + "\n")
    return digest


if __name__ == "__main__":
    print(DEST, prepare(load()))
