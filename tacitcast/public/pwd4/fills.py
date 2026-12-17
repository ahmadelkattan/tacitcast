"""Forecast side. Let the stand-in assistant read each arriving text and file notes.

One call per (series card, text, habit, model). The reply depends on nothing
else, so later rounds of the loop replay these calls for free.
"""

import argparse
from dataclasses import asdict

from loop.types import Source

from . import assistant
from .io import BUILD, Budget, Client, batch, guard, read, save, series


def folder_of(habit, model, tool=2):
    """Where one assistant's notes are kept. The note tool's version is part of the name from version 3 on."""
    return BUILD / "fills" / (f"{habit}-{model}" if tool == 2 else f"{habit}-{model}-t{tool}")


def run(world="true", habit="plain", model="cheap", rows=None, record=False, workers=8, limit=1.0, tool=2):
    guard(world=world)
    tasks = read(BUILD / "inputs" / "tasks.json")
    arrivals = read(BUILD / "inputs" / f"{world}.json")
    pool = read(BUILD.parent / "loop" / "pool.json")
    budget = Budget() if record else None
    if budget:
        budget.limit = min(budget.limit, budget.spent + limit)
    chosen = set(rows) if rows else None
    folder = folder_of(habit, model, tool)

    def work(i, row):
        if chosen is not None and i not in chosen:
            return
        t = series(row["series"])
        client = Client(budget)
        out = {}
        for key in arrivals[i]:
            filed = assistant.fill(
                t, Source(key, pool[key]), client, habit=habit, strong=model == "strong", alt=model == "other", tool=tool
            )
            out[key] = [asdict(n) for n in filed]
        have = read(folder / f"{i}.json") if (folder / f"{i}.json").exists() else {}
        save(folder / f"{i}.json", {**have, **out})

    batch(work, tasks, workers, budget)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("world", choices=["true", "own"])
    p.add_argument("--habit", default="plain", choices=list(assistant.HABITS))
    p.add_argument("--model", default="cheap", choices=["cheap", "strong", "other"])
    p.add_argument("--rows", type=lambda s: [int(x) for x in s.split(",")])
    p.add_argument("--record", action="store_true")
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--limit", type=float, default=1.0, help="dollars this run may add")
    p.add_argument("--tool", type=int, default=2, choices=[2, 3], help="the note tool's version")
    run(**vars(p.parse_args()))
