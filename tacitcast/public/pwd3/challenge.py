"""Exploratory reader. Try only the single best testable historical repair to date.

Reuse the first-pass cards, with neither a fitted verifier nor a supplied clock.
The 18-document shortlist is independent of the order the primary reads it in.
Use the original search ranking directly rather than an order set by the record.
"""

import argparse

import numpy as np

from .cards import claim, diagnose_needs, pool_for, shortlist
from .evidence import proposals
from .io import BUILD, Client, Model, batch, checked, guard, read, save, series
from .record import Fact, forecast


def best(testable):
    return max(testable, key=lambda c: c.replay_gain, default=None)


def run(record=False):
    guard()
    rows = read(BUILD / "inputs.json")
    model = Model(record)
    for name in ("documents", "chat"):
        pool = pool_for(name == "chat")

        def work(i, row, pool=pool, name=name):
            t = series(row["series"])
            client = Client()
            needs, _ = diagnose_needs(t, model, client)
            sources = shortlist(t, pool, needs)
            options = []
            x = [model(t.history, len(t.future))]
            info = []
            for j in range(3):
                for s in sources[6 * j : 6 * j + 6]:
                    ops = claim(t, s, client).get("effects")
                    if not isinstance(ops, list) or len(ops) > 6:
                        continue
                    valid, _ = proposals(t, ops, [s], model)
                    options.extend(o for o in valid if o.n and o.replay_gain > 1e-8)
                win = best(options)
                x.append(forecast(t, model, [Fact(win, j + 1, 1.0)]) if win else x[0])
                info.append(
                    [win.effect.source, win.n, win.replay_gain] if win else None
                )
            folder = BUILD / "challenge" / name
            save(folder / f"{i}.json", info)
            np.save(folder / f"{i}.npy", checked(x, t, 4), allow_pickle=False)

        batch(work, rows, 5, None)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--record", action="store_true")
    run(**vars(p.parse_args()))
