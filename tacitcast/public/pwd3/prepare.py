"""Evaluator side only. Export detached tasks and a separate augmented retrieval condition."""

import argparse
import math
from dataclasses import asdict
from pathlib import Path

from public.acquisition.analysis import roles_for
from public.acquisition.inputs import hidden_series, project
from public.data import load

from .io import BUILD, read, save


def development():
    rows = [r for r in load() if r.target]
    meta = read(BUILD / "history.json")
    for r, entry in zip(rows, meta, strict=True):
        if r.task.id != entry["id"]:
            raise ValueError("Development order")
    return rows, meta


def hidden_input(task):
    row = asdict(hidden_series(task))
    row["history"] = [v if math.isfinite(v) else None for v in row["history"]]
    return row


def prepare():
    rows, meta = development()
    roles = roles_for(rows)
    inputs, extras = [], []
    for r, entry in zip(rows, meta, strict=True):
        inputs.append({"series": asdict(project(r.task)), "detector": entry["policy"]})
        extras.append(
            [s.id for s in r.messages if roles[r.task.id, s.id] == "supporting"]
        )
    save(BUILD / "inputs.json", inputs)
    save(BUILD / "oracle" / "extra.json", extras)
    save(
        BUILD / "hidden.json",
        [
            {"series": hidden_input(r.task), "detector": read(BUILD / "full.json")}
            for r in load()
            if not r.target
        ],
    )


def selected(arm, root):
    """Project the final kept pile and the supplied reader's windows, offline only."""
    _, meta = development()
    support = read(BUILD / "oracle" / "extra.json")
    result = []
    for i, entry in enumerate(meta):
        folder = BUILD / "baseline" if arm == "current" else BUILD / "oracle"
        turns = read(folder / arm / f"{i}.json")["rounds"]
        keys = turns[-1]["evidence"] if turns else []
        kept = [k for k in keys if k in support[i]]
        supplied = read(root / entry["split"] / f"gold-{entry['index']}.json")
        windows = [
            {
                key: op["effect"][key]
                for key in (
                    "kind",
                    "unit",
                    "value",
                    "upper",
                    "direction",
                    "shape",
                    "window",
                )
            }
            for op in supplied["operations"]
            if op["status"] == "applied"
        ]
        # No privileged prose, causes or magnitude quotations enter the rebind.
        for j, candidate in enumerate(windows):
            w = candidate["window"]
            w["source"] = str(j)
            w["quote"] = " / ".join(w[k] for k in ("start", "end", "duration") if w[k])
        result.append({"kept": kept, "windows": windows})
    save(BUILD / "oracle" / (arm + ".json"), result)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--selected", action="store_true")
    if p.parse_args().selected:
        for name in ("current", "retrieval"):
            selected(name, Path("build/loop"))
    else:
        prepare()
