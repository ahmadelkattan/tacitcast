"""Hold all questions fixed, treat every desk answer as a secondhand filing without a field grant."""

from dataclasses import replace

import numpy as np

from loop.pwd6 import Stamp
from public.pwd4.io import checked
from public.pwd5.forecast import general

from .contact import People, details
from .inputs import BUILD, guard, inputs, numbers, record
from .tape import Tape


def run():
    guard(desks=True)
    model = numbers()
    folder = BUILD / "restatement"
    folder.mkdir(parents=True, exist_ok=True)
    desks = None
    with Tape() as tape:
        for i, t, notes, pool in inputs():
            if desks is None:
                desks = People(pool)
            base = model(t.history, len(t.future))
            paths = {"history": base}
            q = (record(t, notes, pool, baseline=np.median(base, axis=0)).questions() or [general(t)])[0]
            for person in ("oracle", "colleague"):
                for arm, question, entries in (
                    ("ordinary", general(t), []),
                    ("both", general(t), notes),
                    ("target", q, notes),
                ):
                    chat = desks.exchange(tape, person, i, t, question)
                    book = record(t, entries, pool, owner=False)
                    relay = chat["relay"]
                    if not chat["invalid"] and relay.get("action") == "account":
                        s = Stamp(
                            "relay",
                            "desk",
                            book.clock.cut,
                            book.clock.cut,
                            False,
                            False,
                            chat["words"],
                            t.variable,
                            t.variable,
                        )
                        for n in details(t, relay):
                            book.file(replace(n, origin=chat["reply_id"]), s)
                    paths[person + "_restatement_" + arm] = checked([book.forecast(model)], t, 1)[0]
            np.savez_compressed(folder / f"{i}.npz", **paths)


if __name__ == "__main__":
    run()
