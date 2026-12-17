"""Optional local recording pass. No account or model-service calls."""

import argparse

from .cards import diagnose_needs, pool_for, shortlist
from .io import BUILD, Client, Model, guard, read, series
from .ranker import Ranker


def query(t):
    return f"What changed {t.variable} for {t.entity} between {t.past[0]} and {t.future[-1]}? Dates and size of incidents or measurement errors."


def warm(mode):
    rows = read(BUILD / ("hidden.json" if mode == "hidden" else "inputs.json"))
    index = pool_for(mode == "chat")
    model = Model()
    rank = Ranker(record=True)
    for i, row in enumerate(rows):
        t = series(row["series"])
        needs, _ = diagnose_needs(t, model, Client())
        for s in shortlist(t, index, needs):
            rank(query(t), s.text)
        if i % 20 == 0:
            rank.flush()
            print(mode, i, flush=True)
    rank.flush()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("modes", nargs="+", choices=["documents", "chat", "hidden"])
    guard()
    for mode in p.parse_args().modes:
        warm(mode)
