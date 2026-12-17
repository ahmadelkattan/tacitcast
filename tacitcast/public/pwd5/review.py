"""Reconstruct filings from receipts. Only the notes and card go to the second pass."""

import argparse
from collections import Counter
from itertools import product
from pathlib import Path

import numpy as np

from loop import form as old
from loop import ledger
from loop.pwd5 import form
from loop.pwd5.needs import review
from public.pwd4.io import checked, read, save, series

from .collect import DRAWS, STYLES, file
from .forecast import model
from .guard import guard
from .study import StudyRecord
from .tape import BUILD, Tape


def intake(reply, key):
    calls = old.calls(reply)
    notes = [n for c in calls if (n := form.parse(c, key)) and not n.answers and not n.reply]
    return notes, len(calls) - len(notes)


def review_card(cards, name):
    """The privileged hint is for diagnostic filing only."""
    card = cards["base" if name == "diagnostic" else name]
    if "priority_change" in card:
        raise ValueError("Privileged card in review")
    return card


def compare(t, notes, card, numbers):
    checked_book, trace = review(t, notes, card, record=StudyRecord)
    previous = ledger.Ledger(t)
    for n in notes:
        previous.add(n)
    return trace, checked([previous.forecast(numbers), checked_book.forecast(numbers)], t, 2)


def run(write=False, rounds=4):
    guard("pwd5/inputs/cards.json", "pwd5/inputs/tasks.json")
    tasks = read(BUILD / "inputs/tasks.json")
    rows = read(BUILD / "inputs/cards.json")
    pool = read(Path("build/loop/pool.json"))
    tape = Tape()
    numbers = model(write)
    folder = BUILD / "review"
    folder.mkdir(exist_ok=True, parents=True)
    total = Counter()
    for r in rows:
        if r["round"] > rounds:
            continue
        i = r["i"]
        t = series(tasks[i])
        for name, style, draw in product(r["cards"], STYLES, DRAWS):
            card = r["cards"][name]
            notes = []
            unread = empty = 0
            for key in r["keys"]:
                reply = file(tape, pool[key], key, card, style, draw)
                got, bad = intake(reply, key)
                notes.extend(got)
                unread += bad
                empty += not reply
            trace, x = compare(t, notes, review_card(r["cards"], name), numbers)
            total.update(q["decision"] for q in trace)
            tag = f"{i}-{name}-{style}-{draw}"
            save(folder / f"{tag}.json", {"notes": trace, "empty": empty, "unread": unread})
            np.savez_compressed(folder / f"{tag}.npz", previous=x[0], review=x[1])
    print("reviewed", dict(total))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--rounds", type=int, default=4)
    p.add_argument("--write", action="store_true")
    run(**vars(p.parse_args()))
