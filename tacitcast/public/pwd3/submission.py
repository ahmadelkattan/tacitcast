"""Local only. Reconstruct the frozen forecasts independently even in check mode."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from public.acquisition.inputs import hidden_series
from public.acquisition.submission import _files
from public.data import load
from public.submission import METADATA, validate

from .check import array_hash, fingerprint, load_run, verify_fits
from .io import BUILD, HERE, read, save

DEST = Path("build/submissions/context-loop-pwd3")
INFO = {
    **METADATA,
    "method": "Context loop PWD3 / checked records and pooled search",
    "type": "agentic",
    "base_model": "TimesFM 2.5 200M",
    "notes": "Forecasting only. DeepSeek V4 Flash claim cards and V4 Pro review, MiniLM ranking, logistic document verifier fitted on public development blocks, historical replay and up to three pooled searches. No simulated answers or test feedback. No candidate passed all gates on these 80 series. Forecasts equal the history baseline. Marginal quantiles coupled by rank.",
}


def verify_digest(h, hashes, expected=None):
    if (expected is not None and h != expected) or read(
        HERE / "results" / "draft.json"
    ) != {"sha256": h, "tasks": hashes}:
        raise ValueError("Unexpected draft predictions or traces")


def prepare(*, folder=DEST, check=False, expected=None):
    verify_fits()
    params = read(HERE / "final.json")
    records = load()
    rows = [r for r in records if not r.target]
    if len(rows) != 80 or params != read(BUILD / "final.json"):
        raise ValueError("Expected 80 human cases and the frozen model")
    root = BUILD / "draft" / "documents"
    if {p.name for p in root.iterdir()} != {
        f"{i}.{ext}" for i in range(80) for ext in ("json", "npy")
    }:
        raise ValueError("Unexpected draft input files")
    if not check:
        folder.mkdir(parents=True, exist_ok=True)
    file, meta = _files(folder)
    hashes = []
    with TemporaryDirectory(dir=folder.parent) as tmp:
        path = Path(tmp) / "forecasts.jsonl"
        with path.open("x") as stream:
            for i, r in enumerate(rows):
                t = hidden_series(r.task)
                x, log = load_run("documents", t, params, i, hidden=True)
                if any(step["tap"] for step in log["turns"]):
                    raise ValueError("Listen only")
                chosen = x[log["stop"]]
                hashes.append([array_hash(x), fingerprint(log)])
                print(
                    json.dumps(
                        {"benchmark_id": r.task.id, "samples": chosen.tolist()},
                        allow_nan=False,
                        separators=(",", ":"),
                    ),
                    file=stream,
                )
        h = validate(path, records)
        verify_digest(h, hashes, expected)
        if file.exists() or check:
            if read(meta) != INFO or validate(file, records) != h:
                raise ValueError("Preserving different draft")
        else:
            save(Path(tmp) / "metadata.json", INFO)
            path.replace(file)
            (Path(tmp) / "metadata.json").replace(meta)
    return {"sha256": h, "tasks": hashes}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    p.add_argument("--expected")
    p.add_argument("--folder", type=Path, default=DEST)
    print(prepare(**vars(p.parse_args()))["sha256"])
