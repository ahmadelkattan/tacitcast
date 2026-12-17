"""Join outcomes, roles and custodians only after predictions. Historical open scores are read back."""

import json
from collections import Counter

import numpy as np

from loop.types import Source
from public.acquisition.analysis import roles_for
from public.acquisition.inputs import project
from public.acquisition.people import chat
from public.metrics import paired, score

from .check import array_hash, fingerprint, load_run, verify_fits
from .clock import bind_time, expand, resolved
from .evidence import ERRORS
from .io import BUILD, read, save
from .predict import NAMES
from .prepare import development

ASK = ("ask", "fixed", "random")


def revisit(t, pool, i, name):
    failures = read(BUILD / "labels" / "clocks" / name / f"{i}.json")
    unique = set()
    bound = resolved_count = 0
    views = {}
    for c in failures:
        for k in c["pointers"].values():
            if k not in views:
                views[k] = Source(k, expand(pool[k], t))
        lookup = {letter: views[k] for letter, k in c["pointers"].items()}
        row = c["row"]
        if resolved(t, row, lookup):
            resolved_count += 1
            w = {k: v for k, v in c["window"].items() if k != "source"}
            unique.add((c["timing"], json.dumps(w, sort_keys=True)))
            try:
                bind_time(t, row, lookup)
                bound += 1
            except ERRORS:
                pass
    return {
        "remaining": len(failures) - resolved_count,
        "resolved": resolved_count,
        "distinct": len(unique),
        "bound": bound,
    }


def curve(x, log, r, historical=None):
    if historical is None:
        full = [score(y, r.target)["sCRPS"] for y in x]
    else:
        full = [historical["timesfm"], *historical["open"]]
    return full, [full[min(i, log["stop"])] for i in range(4)]


def effect_counts(log, role, pool, *, messages=False):
    totals = Counter()
    for c in log["cards"].values():
        key = c["id"]
        text = chat(pool[key]) if messages else pool[key]
        if not all(q in text for q in c["quotes"].values()):
            raise ValueError("Fabricated quote")
        totals["opened_" + role(key)] += 1
        totals["unquoted_fields"] += len(c["unquoted"])
    for turn in log["turns"]:
        totals["questions"] += len(turn["questions"])
        totals["inferences"] += len(turn["inferences"])
        totals["unresolved"] += sum(item["unresolved"] for item in turn["inferences"])
        totals["proposals"] += len(turn["inferences"]) + len(turn["decisions"])
        totals["chains"] += len(turn["chains"])
        totals["checked_pairs"] += len(turn["comparisons"])
        totals.update(d["status"] for d in turn["decisions"])
        totals.update(a["relation"] for a in turn["comparisons"])
        for d in turn["decisions"]:
            totals["removed"] += len(d.get("removed", []))
        for fact in turn["record"]:
            for w in fact["witnesses"]:
                source = pool[w["id"]]
                if w["quote"] != (chat(source) if messages else source):
                    raise ValueError("Witness text mismatch")
    for mode, n in (("raw", 3), ("stopped", log["stop"])):
        for f in log["turns"][n - 1]["record"] if n else []:
            keys = {f["source"], f["timing"]}
            good = all(role(k) == "supporting" for k in keys)
            totals[mode + "_effects"] += 1
            totals[mode + "_" + f["kind"]] += 1
            totals[mode + "_all_support"] += int(good)
            totals[mode + "_linked"] += int(len(keys) > 1)
            totals[mode + "_supported_links"] += int(len(keys) > 1 and good)
            totals[mode + "_untestable_repairs"] += int(
                f["kind"] == "correction" and not f["validation_ticks"]
            )
    return dict(totals)


def evaluate():
    verify_fits()
    rows, meta = development()
    pool = read(BUILD.parent / "loop" / "pool.json")
    roles = roles_for(rows)
    people = read(BUILD / "people.json")
    holders = read(BUILD / "labels" / "people.json")
    weights = read(BUILD / "weights.json")
    results = read(BUILD / "diagnosis.json")
    totals = {arm: Counter() for arm in NAMES}
    for arm in NAMES:
        if {p.name for p in (BUILD / "runs" / arm).iterdir()} != {
            f"{i}.{ext}" for i in range(199) for ext in ("json", "npy")
        }:
            raise ValueError("Wrong task inventory: " + arm)
    for i, (r, m, item) in enumerate(zip(rows, meta, results, strict=True)):
        if r.task.id != item["id"]:
            raise ValueError("Mismatched diagnosis")
        t = project(r.task)

        def role(k, key=r.task.id):
            return roles.get((key, k), "outside")

        item["clocks"] = {
            mode: revisit(t, pool, i, mode) for mode in ("frozen", "current")
        }
        item["arms"] = {}
        first = None
        for arm in NAMES:
            x, log = load_run(arm, t, weights[i], i)
            old = None
            if arm == "open":
                path = BUILD.parent / "loop" / m["split"] / f"open-{m['index']}.npy"
                if not np.array_equal(x, np.load(path, allow_pickle=False)):
                    raise ValueError("Changed open predictions")
                old = m["scores"]
            raw, stop = curve(x, log, r, old)
            if raw[0] != m["scores"]["timesfm"]:
                raise ValueError("Changed history floor")
            if arm == "documents":
                first = x[:2]
            if arm in ASK and not np.array_equal(first, x[:2]):
                raise ValueError("Questions require the common initial conditions")
            detail = {
                "raw": raw,
                "stopped": stop,
                "stop": log["stop"],
                "paths": array_hash(x),
                "trace": fingerprint(log),
                "final": array_hash(x[-1]),
            }
            if arm in ASK:
                replies = []
                for j, q in enumerate(log["audit"], start=1):
                    who = q["person"]
                    k = q["source"]
                    if k and k not in people[i][who]["keys"]:
                        raise ValueError("Reply outside holdings")
                    replies.append(
                        {
                            "field": q["field"],
                            "job": q["job"],
                            "wrong": not holders[i][who],
                            "role": role(k) if k else "none",
                            "repeat": q["repeat"],
                            "status": q["status"],
                            "changed": not np.array_equal(x[j], x[j + 1]),
                        }
                    )
                detail["taps"] = replies
            if arm != "open":
                totals[arm].update(
                    effect_counts(log, role, pool, messages=arm == "chat")
                )
            totals[arm]["calls"] += len(log["calls"])
            totals[arm]["logical_usd"] += sum(c[-1] for c in log["calls"])
            totals[arm]["exposures"] += sum(
                len(step["opened"]) for step in log["turns"]
            )
            item["arms"][arm] = detail
    return results, totals


def mean(x):
    return float(np.mean(x))


def recovery(base, arm, ref):
    return 100 * mean(base - arm) / mean(base - ref) if mean(base - ref) > 0 else None


def summarize(items, totals):
    blocks = [tuple(x["block"]) for x in items]
    folds = np.asarray([x["fold"] for x in items])
    history = np.array([x["scores"]["timesfm"] for x in items])
    stack = np.array([x["scores"]["stack"] for x in items])
    supplied = np.array([x["scores"]["gold"] for x in items])
    controls = {
        k: np.asarray([x["scores"][k] for x in items]) for k in items[0]["scores"]
    }
    summary = {
        "diagnosis": {k: x.mean(axis=0).tolist() for k, x in controls.items()},
        "arms": {},
        "contrasts": {},
        "routes": {},
        "clocks": {},
    }

    def values(arm, mode):
        return np.array([x["arms"][arm][mode] for x in items])

    primary = values("documents", "stopped")[:, -1]

    def delta(a, b):
        d = a - b
        result = paired(blocks, a, b)
        result["fold_gain"] = [mean(d[folds == i]) for i in range(5)]
        result["omit"] = {
            f"{i}.{j}": mean(d[[k != (i, j) for k in blocks]])
            for i, j in sorted(set(blocks))
        }
        result["wlt"] = [int(np.sum(d > 0)), int(np.sum(d < 0)), int(np.sum(d == 0))]
        return result

    for arm in NAMES:
        row = {
            "counts": dict(totals[arm]),
            "stops": [
                sum(x["arms"][arm]["stop"] == k for x in items) for k in range(4)
            ],
        }
        for mode in ("raw", "stopped"):
            curve = values(arm, mode)
            last = curve[:, -1]
            row[mode] = {
                "mean": curve.mean(0).tolist(),
                "folds": [curve[folds == i].mean(0).tolist() for i in range(5)],
                "recovery": [recovery(history, v, stack) for v in curve.T],
                "vs_reader": recovery(history, last, supplied),
                "vs_history": delta(history, last),
                "vs_primary": delta(last, primary),
                "steps": [delta(curve[:, i - 1], curve[:, i]) for i in range(1, 4)],
            }
        summary["arms"][arm] = row
    for name, y in (
        ("current", controls["current"][:, -1]),
        ("old", controls["pool"][:, -1]),
        ("open_first", controls["open"][:, 0]),
        ("first", values("documents", "raw")[:, 1]),
        ("supplied", supplied),
        ("stack", stack),
    ):
        summary["contrasts"][name] = delta(y, primary)
    for arm in ASK:
        paths = values(arm, "raw")
        route = []
        for taps in (0, 1, 2):
            qs = [q for x in items for q in x["arms"][arm]["taps"][:taps]]
            x = paths[:, 1 + taps]
            route.append(
                {
                    "budget": taps,
                    "score": mean(x),
                    "recovery": recovery(history, x, stack),
                    "questions": len(qs),
                    "gain_per_tap": float((paths[:, 1] - x).sum() / len(qs))
                    if qs
                    else None,
                    "vs_first": delta(paths[:, 1], x),
                    "wrong": sum(q["wrong"] for q in qs),
                    "changed": sum(q["changed"] for q in qs),
                    "repeat": sum(q["repeat"] for q in qs),
                    "fields": dict(Counter(q["field"] for q in qs)),
                    "status": dict(Counter(q["status"] for q in qs)),
                    "roles": dict(Counter(q["role"] for q in qs)),
                }
            )
        summary["routes"][arm] = route
    for arm in ("fixed", "random"):
        comparison = delta(values(arm, "raw")[:, -1], values("ask", "raw")[:, -1])
        comparison["different"] = sum(
            x["arms"][arm]["final"] != x["arms"]["ask"]["final"] for x in items
        )
        summary["contrasts"]["ask_vs_" + arm] = comparison
    for mode in ("frozen", "current"):
        for split in ("design", "heldout", "all"):
            chosen = [x for x in items if split == "all" or x["split"] == split]
            summary["clocks"][mode + "_" + split] = {
                k: sum(x["clocks"][mode][k] for x in chosen)
                for k in chosen[0]["clocks"][mode]
            }
    for k in ("current", "retrieval", "frozen_audit", "current_audit"):
        summary[k] = {
            field: sum(x[k][field] or 0 for x in items)
            for field in items[0][k]
            if field != "rounds"
        }
    return summary


def build():
    items, totals = evaluate()
    result = summarize(items, totals)
    save(BUILD / "summary.json", result)
    save(BUILD / "tasks.json", items)
    for k, x in result["arms"].items():
        print(
            k, x["raw"]["mean"], x["stopped"]["mean"][-1], x["stopped"]["recovery"][-1]
        )
    print("Clock audit", result["clocks"])


if __name__ == "__main__":
    build()
