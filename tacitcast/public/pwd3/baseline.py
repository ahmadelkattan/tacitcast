"""Re-run the unchanged pooled algorithm, with fold-specific fits and detached inputs."""

import argparse

import numpy as np

from loop.policy import execute
from public.acquisition.detached import corpus
from public.acquisition.people import role

from .io import (
    BUILD,
    Budget,
    Client,
    Model,
    batch,
    checked,
    guard,
    identity,
    read,
    save,
    series,
)


class Extended:
    def __init__(self, pool, extra):
        self.pool = pool
        self.parts = [extra[k::3] for k in range(3)]
        self.opened = set()

    def search(self, t, query, seen, card):
        hits = self.pool.search(t, query, seen, card)
        part = self.parts.pop(0)
        keys = ({s.id for s in hits} | set(part)) - seen
        self.opened.update(keys)
        return [self.pool.by_id[k] for k in sorted(keys)]


def run(stage, record=False, workers=6):
    augmented = stage == "retrieval"
    guard(oracle=augmented)
    rows = read(BUILD / "inputs.json")
    additions = read(BUILD / "oracle" / "extra.json") if augmented else None
    pool = corpus()
    model = Model(record)
    budget = Budget() if record else None
    root = BUILD / ("oracle" if augmented else "baseline") / stage
    root.mkdir(exist_ok=True, parents=True)

    def work(i, row):
        client = Client(budget)
        t = series(row["series"])
        index = Extended(pool, additions[i]) if augmented else pool
        x, log, _ = execute(t, model, client, row["detector"], index, role)
        if augmented and not set(additions[i]) <= index.opened:
            raise ValueError("Incomplete augmentation")
        save(root / f"{i}.json", dict(log, calls=client.calls, series=identity(t)))
        np.save(root / f"{i}.npy", checked(x, t, 4), allow_pickle=False)

    batch(work, rows, workers, budget)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("stage", choices=["current", "retrieval"])
    p.add_argument("--record", action="store_true")
    p.add_argument("--workers", type=int, default=6)
    run(**vars(p.parse_args()))
