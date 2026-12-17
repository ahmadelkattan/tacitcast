"""Forecast side. PWD3's listener and reader on one task set, with one frozen fit.

Two arms, both PWD3's own code (`public.pwd3.policy.listen`) and both without asking:

* `documents`: the listener as PWD3 ran it, three searches of the pooled corpus;
* `ceiling`: the same reader given only the task's true raw texts, in three equal batches in hash order.
  The list of true texts is an evaluator-made arrival list. This run sees text hashes, never a role.

The fit is read from the task set's own `fit` folder. For the locked set it is the fit made on unlocked
tasks by `public.pwd4.fit`.
"""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np

from public.pwd3.cards import pool_for
from public.pwd3.policy import listen

from .io import BUILD, Budget, Client, Model, Ranker, batch, checked, guard, identity, read, save, series

ARMS = ("documents", "ceiling")


def run(arm, root=BUILD, record=False, workers=5, limit=1.0, rows=""):
    root = Path(root)
    guard(root=root, world="true" if arm == "ceiling" else None)
    tasks = read(root / "inputs" / "tasks.json")
    arrivals = read(root / "inputs" / "true.json") if arm == "ceiling" else None
    params = read(root / "fit" / "weights.json")
    stamp = sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()
    pool = pool_for(False)
    model, rank = Model(record), Ranker(record)
    budget = Budget() if record else None
    if budget:
        budget.limit = min(budget.limit, budget.spent + limit)
    only = {int(x) for x in rows.split(",") if x}

    def work(i, row):
        if only and i not in only:
            return
        t = series(row["series"])
        searches = None
        if arm == "ceiling":
            ids = arrivals[i]
            size = -(-len(ids) // 3)
            searches = [ids[:size], ids[size : 2 * size], ids[2 * size :]]
        client = Client(budget)
        paths, trace = listen(t, pool, client, rank, model, params, searches=searches)
        trace.update(arm=arm, series=identity(t), fit=stamp)
        save(root / "old" / arm / f"{i}.json", trace)
        np.save(root / "old" / arm / f"{i}.npy", checked(paths, t, 4), allow_pickle=False)

    try:
        batch(work, tasks, workers, budget)
    finally:
        rank.flush()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("arm", choices=ARMS)
    p.add_argument("--root", default=str(BUILD))
    p.add_argument("--record", action="store_true")
    p.add_argument("--workers", type=int, default=5)
    p.add_argument("--limit", type=float, default=1.0, help="dollars this run may add")
    p.add_argument("--rows", default="", help="only these task rows")
    run(**vars(p.parse_args()))
