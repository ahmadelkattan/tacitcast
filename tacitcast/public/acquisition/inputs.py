"""One-way export of permitted input fields to the forecasting process."""

import argparse
import json
from dataclasses import asdict, fields, replace
from hashlib import sha256
from pathlib import Path

from loop.types import Series
from public.data import cohort, load

BUILD = Path("build/loop")


def project(task):
    return Series(**{f.name: getattr(task, f.name) for f in fields(Series)})


def hidden_series(task):
    """Exclude any observation at the first forecast timestamp, retaining the requested horizon."""
    if task.past[-1] == task.future[0]:
        task = replace(task, past=task.past[:-1], history=task.history[:-1])
    return project(task)


def export(split):
    BUILD.mkdir(parents=True, exist_ok=True)
    records = load()
    rows = cohort(split) if split != "hidden" else [r for r in records if not r.target]
    pool = {s.id: s.text for r in records for s in r.messages}
    if any(sha256(text.encode()).hexdigest() != key for key, text in pool.items()):
        raise ValueError("Unexpected document hash")
    (BUILD / "pool.json").write_text(json.dumps(pool, sort_keys=True))

    def write(name, gold=False):
        items = []
        for r in rows:
            task = hidden_series(r.task) if split == "hidden" else project(r.task)
            item = asdict(task)
            if gold:
                item["description"] = ""
                item["entity"] = ""
                item["variable"] = ""
                sources = [s.text for s in r.evidence]
            else:
                sources = sorted({s.id for s in r.messages})
            items.append({"series": item, "sources": sources})
        (BUILD / f"{name}.json").write_text(json.dumps(items))

    write(split)
    if split != "hidden":
        write(split + "-gold", True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("split", choices=["design", "heldout", "hidden"])
    export(p.parse_args().split)
