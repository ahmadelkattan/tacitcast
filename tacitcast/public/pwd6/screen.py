"""Only the passive channel. Seal paths here, join outcomes in another process."""

import argparse

import numpy as np

from public.pwd4.io import checked, save

from .inputs import BUILD, guard, inputs, numbers, record, trace

POINTS = {
    "corroborated": ("corroborated", 1 / 3),
    "issuer": ("issuer", 1 / 3),
    "assumed": ("assumed", 1 / 3),
    "issuer_high": ("issuer", 2 / 3),
    "pwd4": ("pwd4", 1 / 3),
}


def run(stream="strict", write=False):
    guard(stream=stream)
    model = numbers(write)
    folder = BUILD / stream
    folder.mkdir(parents=True, exist_ok=True)
    for i, t, notes, pool in inputs(stream):
        base = model(t.history, len(t.future))
        paths = {"history": base}
        log = {}
        for key, (mode, weight) in POINTS.items():
            if stream != "strict" and key != "issuer":
                continue
            b = record(t, notes, pool, mode, weight, baseline=np.median(base, axis=0))
            paths[key] = checked([b.forecast(model)], t, 1)[0]
            log[key] = trace(b)
            if key == "issuer":
                log[key]["question"] = b.questions()
            if not np.array_equal(paths[key], base):
                print(
                    i,
                    key,
                    [e.key for e in b.events() if e.status == "applied"],
                    flush=True,
                )
        save(folder / f"{i}.json", log)
        np.savez_compressed(folder / f"{i}.npz", **paths)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stream", default="strict")
    parser.add_argument("--write", action="store_true", help="record offline numerical model only")
    run(**vars(parser.parse_args()))
