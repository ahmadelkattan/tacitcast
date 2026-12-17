"""Evaluator side only. Prepare detached inputs for unlocked tasks and score saved forecasts.

Targets, labels and document roles are read here and nowhere in a forecasting
run. Locked tasks are dropped before anything about them is used.
"""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np

from public.acquisition.analysis import roles_for
from public.acquisition.inputs import project
from public.data import load
from public.metrics import paired, score
from public.pwd3.io import read, save

from . import lock

BUILD = Path("build/pwd4")
OLD = Path("build/pwd3")
RESULTS = Path(__file__).with_name("results")


def development():
    """Unlocked labelled rows with PWD3's row index, fold, block and published scores.

    The dataset is one file, so every labelled row is parsed. Only task names are compared before
    `lock.development` drops the locked rows: nothing is computed from a locked series, text or target.
    """
    rows = [r for r in load() if r.target]
    meta = read(OLD / "history.json")
    if [r.task.id for r in rows] != [entry["id"] for entry in meta]:
        raise ValueError("Development order")
    place = {r.task.id: i for i, r in enumerate(rows)}
    return [(place[r.task.id], r, meta[place[r.task.id]]) for r in lock.development(rows)]


def prepare():
    """Detached inputs and arrival lists. `true` uses roles and is an evaluator-made world."""
    rows = development()
    roles = roles_for([r for _, r, _ in rows])
    inputs, own, true = [], [], []
    for i, r, _ in rows:
        inputs.append({"row": i, "series": asdict(project(r.task))})
        ids = sorted({s.id for s in r.messages})
        own.append(ids)
        true.append([k for k in ids if roles[r.task.id, k] == "supporting"])
    save(BUILD / "inputs" / "tasks.json", inputs)
    save(BUILD / "inputs" / "own.json", own)
    save(BUILD / "inputs" / "true.json", true)
    print(len(inputs), "tasks,", sum(map(len, own)), "own texts,", sum(map(len, true)), "true texts")


def curves(folder, rows, index=None):
    """Scores for every saved round of one run, and the round its own stop rule chose."""
    out = []
    for n, (_, r, _) in zip(index or range(len(rows)), rows):
        log = read(folder / f"{n}.json")
        x = np.load(folder / f"{n}.npy", allow_pickle=False)
        full = [score(y, r.target)["sCRPS"] for y in x]
        out.append({"rounds": full, "stop": log.get("stop", len(full) - 1), "calls": log.get("calls", [])})
    return out


def table(rows, arms):
    """Means, recovery against both references, and paired intervals by history block."""
    base = [m["scores"]["timesfm"] for _, _, m in rows]
    stack = [m["scores"]["stack"] for _, _, m in rows]
    reader = [m["scores"]["gold"] for _, _, m in rows]
    history = [m["block"] for _, _, m in rows]
    mean = lambda x: float(np.mean(x))
    out = {
        "tasks": len(rows),
        "timesfm": mean(base),
        "supplied_stack": mean(stack),
        "supplied_reader": mean(reader),
        "arms": {},
    }
    for name, values in arms.items():
        gain = paired(history, base, values)
        out["arms"][name] = {
            "score": mean(values),
            "share_of_stack_gain": (mean(base) - mean(values)) / (mean(base) - mean(stack)),
            "share_of_reader_gain": (mean(base) - mean(values)) / (mean(base) - mean(reader)),
            "gain": gain["gain"],
            "interval": gain["interval"],
            "better": int(sum(b - v > 1e-9 for b, v in zip(base, values, strict=True))),
            "worse": int(sum(v - b > 1e-9 for b, v in zip(base, values, strict=True))),
        }
    return out


def ceiling():
    rows = development()
    runs = curves(BUILD / "ceiling", rows)
    for n, ((_, r, m), run) in enumerate(zip(rows, runs, strict=True)):
        if abs(run["rounds"][0] - m["scores"]["timesfm"]) > 1e-9:
            raise ValueError(f"Mismatched floor at {n}")
    arms = {f"round_{k}": [run["rounds"][k] for run in runs] for k in (1, 2, 3)}
    arms["stopped"] = [run["rounds"][run["stop"]] for run in runs]
    published = [m["scores"] for _, _, m in rows]
    out = table(rows, arms)
    out["note"] = "PWD3 reader and fold fits, given only each task's supporting raw texts in three batches"
    out["cost"] = float(sum(c[2] or 0 for run in runs for c in run["calls"]))
    out["per_task"] = [
        {"id": r.task.id, "timesfm": p["timesfm"], "reader": p["gold"], **{k: v[n] for k, v in arms.items()}}
        for n, ((_, r, _), p) in enumerate(zip(rows, published, strict=True))
    ]
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "ceiling.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "per_task"}, indent=1))


def run(name):
    """Score one run of the new loop on unlocked tasks. A run made on a sample is scored on that sample."""
    rows = development()
    index = [n for n in range(len(rows)) if (BUILD / "runs" / name / f"{n}.npy").exists()]
    rows = [rows[n] for n in index]
    runs = curves(BUILD / "runs" / name, rows, index)
    for n, ((_, _, m), r) in enumerate(zip(rows, runs, strict=True)):
        if abs(r["rounds"][0] - m["scores"]["timesfm"]) > 1e-9:
            raise ValueError(f"Mismatched floor at {n}")
    arms = {"loop": [r["rounds"][1] for r in runs]}
    for k in range(2, min(len(r["rounds"]) for r in runs)):
        arms[f"asked{k - 1}"] = [r["rounds"][k] for r in runs]
    out = table(rows, arms)
    logs = [read(BUILD / "runs" / name / f"{n}.json") for n in index]
    asked = [a for log in logs for a in log.get("asked", [])]
    out["settings"] = logs[0].get("settings", {})
    out["rows"] = index
    out["asked"] = {
        "questions": len(asked),
        "per_task": len(asked) / len(rows),
        "per_task_by_round": {str(k): sum(a["round"] <= k for a in asked) / len(rows) for k in sorted({a["round"] for a in asked})},
        "by_round": {str(k): sum(a["round"] == k for a in asked) for k in sorted({a["round"] for a in asked})},
        "by_kind": {k: sum(a["missing"] == k for a in asked) for k in sorted({a["missing"] for a in asked})},
        "how": {k: sum(a["how"] == k for a in asked) for k in sorted({a["how"] for a in asked})},
        "nothing_filed": sum(not a["filed"] for a in asked),
    }
    last = list(arms)[-1]
    out["worse_after_asking"] = int(sum(b - a > 1e-9 for a, b in zip(arms["loop"], arms[last], strict=True)))
    out["better_after_asking"] = int(sum(a - b > 1e-9 for a, b in zip(arms["loop"], arms[last], strict=True)))
    status = {}
    for log in logs:
        for e in log["events"]:
            status[e["status"]] = status.get(e["status"], 0) + 1
    out["events"] = status
    out["changed"] = int(sum(any(e["status"] == "applied" for e in log["events"]) for log in logs))
    out["notes"] = int(sum(log["notes"] for log in logs))
    out["kept"] = int(sum(log["kept"] for log in logs))
    out["questions"] = int(sum(len(log["questions"]) for log in logs))
    out["per_task"] = [
        {"id": r.task.id, "timesfm": m["scores"]["timesfm"], "reader": m["scores"]["gold"], "loop": arms["loop"][n], "last": arms[last][n]}
        for n, (_, r, m) in enumerate(rows)
    ]
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"run-{name}.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "per_task"}, indent=1))
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=["prepare", "ceiling", "run"])
    p.add_argument("name", nargs="?")
    args = p.parse_args()
    if args.step == "run":
        run(args.name)
    else:
        {"prepare": prepare, "ceiling": ceiling}[args.step]()
