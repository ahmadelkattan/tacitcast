"""Evaluator side. Prepare the development rotation, diagnostic cards, and separate personal desks."""

from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256
from pathlib import Path

from loop import form
from loop.pwd5.needs import better, work
from loop.types import Source
from public.pwd4 import assistant, gap, judge, stream
from public.pwd4.io import BUILD as OLD
from public.pwd4.io import Client, read, save, series

BUILD = Path("build/pwd5")


def prepare():
    rows = judge.development()
    tasks, arrivals, known = [read(OLD / "inputs" / f"{k}.json") for k in ("tasks", "strict", "known")]
    assert len(rows) == len(tasks) == len(known) == len(arrivals) == 133
    assert [r["row"] for r in tasks] == [i for i, _, _ in rows]
    pool = read(Path("build/loop/pool.json"))
    refs = gap.references()
    pool_rows = defaultdict(list)
    chosen, slices = [], {}
    counts = defaultdict(lambda: defaultdict(Counter))
    thinned = {1: [], 2: []}
    for i, ((_, _, m), row, keys, papers) in enumerate(zip(rows, tasks, arrivals, known, strict=True)):
        t = series(row["series"])
        pool_rows[m["fold"]].append(i)
        group, _ = work(t)
        client = Client()
        for k in keys:
            for n in assistant.fill(t, Source(k, pool[k]), client):
                counts[m["fold"]][group][n.what] += 1
        by_day = defaultdict(list)
        for k in papers:
            span = stream.dated(pool[k])
            if span and datetime.fromisoformat(t.past[0]) <= span[0] < datetime.fromisoformat(t.future[0]):
                by_day[span[0].date()].append(k)
        if by_day:
            slices[i] = by_day[max(by_day)]
        for cap, world in thinned.items():
            yes = [k for k in keys if k in papers][:cap]
            world.append([k for k in keys if k not in papers or k in yes])
    for fold in sorted(pool_rows):
        train = defaultdict(Counter)
        held = {tuple(rows[i][2]["block"]) for i in pool_rows[fold]}
        for f, train_ids in pool_rows.items():
            if f == fold:
                continue
            assert held.isdisjoint(tuple(rows[i][2]["block"]) for i in train_ids)
            for group, freq in counts[f].items():
                train[group].update(freq)
        used = set()
        for i in sorted(pool_rows[fold], key=lambda j: sha256(f"pwd5:{j}".encode()).digest()):
            m = rows[i][2]
            block = tuple(m["block"])
            if block in used:
                continue
            used.add(block)
            t = series(tasks[i]["series"])
            kinds = sorted({op["kind"] + " " + op["shape"] for op in refs.get(m["id"], [])})
            base = form.card(t)
            diagnostic = dict(base, priority_change=kinds or ["no reference adjustment"])
            chosen.append(
                {
                    "i": i,
                    "fold": fold,
                    "round": len(used),
                    "keys": arrivals[i],
                    "cards": {"base": base, "better": better(t, train), "diagnostic": diagnostic},
                }
            )
            if len(used) == 4:
                break
    assert len(chosen) == 20
    save(BUILD / "inputs/cards.json", sorted(chosen, key=lambda x: (x["round"], x["fold"])))
    save(BUILD / "inputs/tasks.json", [r["series"] for r in tasks])
    save(BUILD / "inputs/strict.json", arrivals)
    for k, data in thinned.items():
        save(BUILD / f"inputs/thin{k}.json", data)
    for desk, data in (("full", known), ("slice", [slices.get(i, []) for i in range(len(rows))])):
        save(BUILD / desk / "inputs/known.json", data)
    save(BUILD / "inputs/eligible.json", sorted(slices))
    print("screen", len(tasks), sum(map(len, arrivals)), "arrivals", len(slices), "dated tasks")
    print("cards", len(chosen), sum(len(x["keys"]) for x in chosen) * 18, "maximum calls")


if __name__ == "__main__":
    prepare()
