"""Forecast only. The PWD3 reader, given each task's true raw texts and nothing else.

The list of true texts is an evaluator-made arrival list. This run never sees a
role, a label or a target: it receives text hashes and reads them in three
equal batches, in hash order.
"""

import argparse

import numpy as np

from public.pwd3.cards import pool_for
from public.pwd3.policy import listen

from .io import (
    BUILD,
    Budget,
    Client,
    Model,
    Ranker,
    batch,
    checked,
    guard,
    identity,
    read,
    save,
    series,
)


def run(record=False, workers=5, limit=1.5):
    guard(world="true")
    rows = read(BUILD / "inputs" / "tasks.json")
    arrivals = read(BUILD / "inputs" / "true.json")
    fitted = read(BUILD.parent / "pwd3" / "weights.json")
    pool = pool_for(False)
    model, rank = Model(record), Ranker(record)
    budget = Budget() if record else None
    if budget:
        budget.limit = min(budget.limit, budget.spent + limit)

    def work(i, row):
        t = series(row["series"])
        ids = arrivals[i]
        size = -(-len(ids) // 3)
        searches = [ids[:size], ids[size : 2 * size], ids[2 * size :]]
        client = Client(budget)
        paths, trace = listen(t, pool, client, rank, model, fitted[row["row"]], searches=searches)
        trace.update(series=identity(t))
        save(BUILD / "ceiling" / f"{i}.json", trace)
        np.save(BUILD / "ceiling" / f"{i}.npy", checked(paths, t, 4), allow_pickle=False)

    try:
        batch(work, rows, workers, budget)
    finally:
        rank.flush()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--record", action="store_true")
    p.add_argument("--workers", type=int, default=5)
    p.add_argument("--limit", type=float, default=1.5, help="dollars this run may add")
    run(**vars(p.parse_args()))
