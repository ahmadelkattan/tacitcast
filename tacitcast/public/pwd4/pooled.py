"""Forecast side. The harsher world: what a search over the pooled corpus brings.

PWD3's listener searched one corpus of 10,342 texts, every task's texts together, and read a shortlist of
eighteen. This writes that same shortlist as an arrival list, so the new loop can be run on what the old one
could read. The search uses the series and the corpus only. Its needs come from the series' own history (the
detector of PWD2, which has no fitted part) and the ranking is by shared words. No label, role or target.
"""

import argparse
from pathlib import Path

from public.pwd3.cards import diagnose_needs, pool_for, shortlist

from .io import BUILD, Budget, Client, Model, batch, guard, read, save, series


def run(root=BUILD, record=False, workers=6, limit=0.3):
    root = Path(root)
    guard(root=root)
    tasks = read(root / "inputs" / "tasks.json")
    index = pool_for(False)
    model = Model(record)
    budget = Budget() if record else None
    if budget:
        budget.limit = min(budget.limit, budget.spent + limit)
    found = [None] * len(tasks)

    def work(i, row):
        t = series(row["series"])
        needs, _ = diagnose_needs(t, model, Client(budget))
        found[i] = [s.id for s in shortlist(t, index, needs)]

    batch(work, tasks, workers, budget)
    save(root / "inputs" / "pooled.json", found)
    print(len(found), "tasks,", sum(map(len, found)), "texts from the pooled search")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--root", default=str(BUILD))
    p.add_argument("--record", action="store_true")
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--limit", type=float, default=0.3, help="dollars this run may add")
    run(**vars(p.parse_args()))
