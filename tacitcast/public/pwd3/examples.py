"""Generate unlabeled verification examples using the same fixed search for every task."""

import argparse

from .cards import diagnose_needs, pool_for, shortlist
from .evidence import features, get_card, proposals
from .io import BUILD, Client, Model, batch, guard, identity, read, save, series
from .ranker import Ranker


def run(record=False):
    guard()
    rows = read(BUILD / "inputs.json")
    index = pool_for(False)
    model = Model(record)
    rank = Ranker()

    def work(i, row):
        client = Client()
        t = series(row["series"])
        needs, _ = diagnose_needs(t, model, client)
        docs = shortlist(t, index, needs)
        cards = [get_card(t, s, client, rank) for s in docs]
        examples = []
        for c, s in zip(cards, docs, strict=True):
            checked, errors = proposals(t, c["effects"], [s], model)
            xs = [features(c, cards, op) for op in checked or [None]]
            examples.append({"key": s.id, "x": xs, "errors": len(errors)})
        save(
            BUILD / "examples" / f"{i}.json",
            {
                "input": identity(t),
                "rows": examples,
                "topics": [n.terms for n in needs],
            },
        )

    batch(work, rows, 4, None)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--record", action="store_true")
    run(**vars(p.parse_args()))
