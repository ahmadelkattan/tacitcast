"""Development listening and private draft. Reuse earlier notes without their evaluations."""

import argparse
from collections import Counter
from pathlib import Path

import numpy as np

from loop import ledger
from loop.types import Source
from public.baselines.tape import Tape as Paths
from public.pwd4 import assistant
from public.pwd4.io import Client, Model, checked, read, save, series

from .guard import guard
from .study import StudyRecord
from .tape import BUILD, ROOT


def model(write):
    numbers = Model()
    cache = Paths("timesfm", record=write, folder=ROOT / "paths")
    previous = numbers._chunk

    def chunk(h, n):
        try:
            return previous(h, n)
        except FileNotFoundError:
            return cache(h, n)

    numbers._chunk = chunk
    return numbers


def filed(t, keys, pool):
    client = Client()
    return [n for k in keys for n in assistant.fill(t, Source(k, pool[k]), client)]


def listen(t, notes):
    b = StudyRecord(t)
    for n in notes:
        b.add(n)
    return b


def general(t):
    return {"id": "general", "question": f"What happens to {t.entity}: {t.variable} during the forecast period?"}


def run(draft=False, write=False, screen=False, thin=0):
    if draft and thin:
        raise ValueError("Thinning requires development inputs")
    if draft:
        base = "pwd4/human/inputs/"
        paths = [base + "tasks.json", base + "pooled.json"]
    else:
        paths = ["pwd5/inputs/" + k + ".json" for k in ("tasks", f"thin{thin}" if thin else "strict")]
    guard(*paths)
    tasks, arrivals = [read(Path("build") / p) for p in paths]
    pool = read(Path("build/loop/pool.json"))
    numbers = model(write)
    folder = BUILD / ("draft" if draft else f"thin{thin}" if thin else "listen")
    folder.mkdir(exist_ok=True, parents=True)
    total = Counter()
    for i, (row, keys) in enumerate(zip(tasks, arrivals, strict=True)):
        t = series(row["series"] if draft else row)
        notes = filed(t, keys, pool)
        book = listen(t, notes)
        events = book.events()
        questions = book.questions(1)
        total.update(e.status for e in events)
        total.update(texts=len(keys), notes=len(notes), questions=len(questions))
        if screen:
            continue
        forecasts = {"history": numbers(t.history, len(t.future)), "listen": book.forecast(numbers, events)}
        if not draft:
            for threshold in (1, 2):
                previous = ledger.Ledger(t, ledger.Rules(confirm=threshold))
                for n in notes:
                    previous.add(n)
                forecasts[f"thin{thin}_support{threshold}"] = previous.forecast(numbers)
        total["changes"] += int(not np.array_equal(forecasts["history"], forecasts["listen"]))
        save(
            folder / f"{i}.json",
            {
                "questions": questions,
                "events": [e.summary() for e in events],
                "aside": dict(Counter(why for _, why in book.aside)),
                "texts": len(keys),
                "notes": len(notes),
            },
        )
        np.savez_compressed(folder / f"{i}.npz", **{k: checked([x], t, 1)[0] for k, x in forecasts.items()})
    print(len(tasks), dict(total))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--thin", type=int, choices=(0, 1, 2), default=0)
    p.add_argument("--draft", action="store_true")
    p.add_argument("--write", action="store_true", help="local numerical model only")
    p.add_argument("--screen", action="store_true")
    run(**vars(p.parse_args()))
