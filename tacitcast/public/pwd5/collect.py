"""A filer sees a card, a tool and a text. No outcomes. Run separately from review."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from loop.pwd5 import form
from public.pwd4.assistant import HABITS
from public.pwd4.io import read

from .guard import guard
from .tape import BUILD, Tape

STYLES = ("terse", "eager")
DRAWS = (1, 2, 3)


def jobs(rows, native=False):
    for row in rows:
        if native:
            for k in row["keys"][:3]:
                yield row, k, "base", "eager", 1
        else:
            for k, card, style, draw in product(row["keys"], row["cards"], STYLES, DRAWS):
                yield row, k, card, style, draw


def file(tape, text, key, card, style, draw, native=False):
    tool = form.tool()
    data = {"tracking": card, "shared_text": text}
    if native:
        call = {"name": tool["name"], "description": tool["description"], "parameters": tool["input_schema"]}
        reply = tape.request(
            "native",
            "File all relevant leads with the connected tool. Otherwise do nothing.",
            data,
            sample=draw,
            native=[{"type": "function", "function": call}],
        )
    else:
        reply = tape.request(
            "cards",
            HABITS[style] + " Err on the side of recall. File anything that may matter.",
            {**data, "tool": tool},
            sample=draw,
        )
    return reply


def collect(rounds=4, record=False, native=False, workers=24, limit=8.0, take=None):
    guard("pwd5/inputs/cards.json")
    rows = [r for r in read(BUILD / "inputs/cards.json") if r["round"] <= rounds]
    pool = read(Path("build/loop/pool.json"))
    with Tape(record, limit) as tape, ThreadPoolExecutor(workers) as executor:

        def run(job):
            row, k, c, s, d = job
            return file(tape, pool[k], k, row["cards"][c], s, d, native)

        todo = list(jobs(rows, native))[:take]
        bad = total = 0
        for start in range(0, len(todo), 100):
            for result in executor.map(run, todo[start : start + 100]):
                total += 1
                bad += not result
            print(total, "requests", bad, "empty objects, $", round(tape.spent, 5), flush=True)
            if total >= 50 and bad / total > 0.25:
                raise RuntimeError("unusable filing channel")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--rounds", type=int, default=4)
    p.add_argument("--take", type=int)
    p.add_argument("--workers", type=int, default=24)
    p.add_argument("--record", action="store_true")
    p.add_argument("--native", action="store_true")
    p.add_argument("--limit", type=float, default=8.0)
    collect(**vars(p.parse_args()))
