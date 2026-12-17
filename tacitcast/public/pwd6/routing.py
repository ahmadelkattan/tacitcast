"""Pre-score diagnostic. Replay a timed account mistakenly routed as a detached field."""

import numpy as np

from public.pwd5.forecast import general

from .contact import People, routed
from .inputs import BUILD, guard, inputs, numbers, record
from .run import predict
from .tape import Tape


def run(write=False):
    guard(desks=True)
    model = numbers(write)
    folder = BUILD / "routed"
    folder.mkdir(exist_ok=True, parents=True)
    desks = None
    with Tape() as tape:
        for i, t, notes, pool in inputs():
            if desks is None:
                desks = People(pool)
            base = model(t.history, len(t.future))
            paths = {"history": base}
            q = (record(t, notes, pool, baseline=np.median(base, axis=0)).questions() or [general(t)])[0]
            for p in ("colleague", "oracle"):
                chats = {
                    a: routed(t, desks.exchange(tape, p, i, t, x))
                    for a, x in (("ordinary", general(t)), ("target", q))
                }
                forecasts, _ = predict(model, t, notes, pool, q, chats, base)
                for k, v in forecasts.items():
                    reader, arm = k.split("_")
                    paths[f"{p}_{reader}R_{arm}"] = v
            np.savez_compressed(folder / f"{i}.npz", **paths)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    run(**vars(parser.parse_args()))
