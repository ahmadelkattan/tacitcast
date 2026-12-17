"""Post-prediction audit of what was structurally available and what survived."""

from collections import Counter

import numpy as np

from effects import Effect, Window
from loop.extract import fields
from public.data import load

from .attempts import _applied
from .io import read, series


def signature(t, candidate):
    e = Effect(
        candidate["kind"],
        candidate["source"],
        "audit",
        Window(**candidate["window"]),
        **{k: candidate[k] for k in ("value", "unit", "direction", "shape", "upper")},
    )
    key = fields(t, e)
    if "ticks" in candidate and key[1] != tuple(candidate["ticks"]):
        raise ValueError("Stored ticks differ from the stated window")
    return key


def count(log, t, refs, counts):
    sets = {k: set() for k in ("proposed", "missed_round", "retained", "final")}
    counts["cards"] += len(log["cards"])
    final = log["stop"]
    for a in log["turns"]:
        counts["groups"] += sum(len(g) > 1 for g in a["chains"])
        counts["reads"] += len(a["chains"])
        for f in a["inferences"]:
            counts["inferences"] += 1
            counts["unresolved"] += int(f["unresolved"])
            counts["failure/" + f["reason"]] += 1
        proposed = set()
        for d in a["decisions"]:
            c = d["candidate"]
            proposed.add(signature(t, c))
            counts["decisions"] += 1
            counts["decision/" + d["status"]] += 1
            if c["source"] != c["timing"]:
                counts["linked/" + d["status"]] += 1
        kept = {signature(t, c) for c in a["record"]}
        sets["proposed"].update(proposed)
        sets["missed_round"].update(proposed - kept)
        sets["retained"].update(kept)
        if a["round"] == final:
            sets["final"] = kept
            counts["tasks_with_record"] += bool(kept)
    return {
        k: sum(r in used for r in refs) if refs else None for k, used in sets.items()
    }


def overlap(root, data):
    rows = [r for r in load() if r.target]
    if [r.task.id for r in rows] != [d["id"] for d in data]:
        raise ValueError("Unexpected overlap audit order")
    candidates = [
        {x["key"] for x in read(root / "examples" / f"{i}.json")["rows"]}
        for i in range(len(rows))
    ]
    shared = Counter()
    for i, r in enumerate(rows):
        train = [j for j, t in enumerate(data) if t["fold"] != data[i]["fold"]]
        for attr in ("history", "past", "entity", "description"):
            shared[attr] += any(
                getattr(rows[j].task, attr) == getattr(r.task, attr) for j in train
            )
        train_docs = {d.id for j in train for d in rows[j].messages}
        shared["task_with_shared_local_text"] += any(
            d.id in train_docs for d in r.messages
        )
        shared["shared_shortlist_pairs"] += len(
            candidates[i].intersection(set().union(*(candidates[j] for j in train)))
        )
        shared["all_shortlist_pairs"] += len(candidates[i])
    return dict(shared)


def audit(root):
    data = read(root / "history.json")
    inputs = read(root / "inputs.json")
    report = {"overlap": overlap(root, data)}
    for arm in ("documents", "mixed", "checks", "no_time", "no_record", "chat"):
        counts = Counter()
        tasks = {}
        for i, (h, row) in enumerate(zip(data, inputs, strict=True)):
            file = root.parent / "loop" / h["split"] / f"gold-{h['index']}.json"
            refs = list(_applied(read(file)))
            log = read(root / "runs" / arm / f"{i}.json")
            tasks[h["id"]] = count(log, series(row["series"]), refs, counts)
            counts["reference"] += len(refs)
            counts.update({k: v for k, v in tasks[h["id"]].items() if v is not None})
        report[arm] = {"counts": dict(counts), "tasks": tasks}
    human = Counter()
    for i, row in enumerate(read(root / "hidden.json")):
        folder = root / "draft/documents"
        log = read(folder / f"{i}.json")
        count(log, series(row["series"]), [], human)
        x = np.load(folder / f"{i}.npy", allow_pickle=False)
        human["changed"] += int(not np.array_equal(x[0], x[log["stop"]]))
        human["tasks"] += 1
    report["human"] = {"counts": dict(human)}
    return report
