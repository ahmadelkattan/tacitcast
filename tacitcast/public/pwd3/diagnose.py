"""Measure PWD2 losses after prediction. Never open released outcomes in a worker."""

import argparse
from pathlib import Path

import numpy as np

from public.acquisition.inputs import project
from public.metrics import score

from .attempts import inspect_trace
from .io import BUILD, checked, identity, read, receipt, save
from .prepare import development


def diagnose(root=Path("build/loop")):
    rows, meta = development()
    pool = read(BUILD.parent / "loop" / "pool.json")
    extras = read(BUILD / "oracle" / "extra.json")
    results = []
    for i, (r, m) in enumerate(zip(rows, meta, strict=True)):
        t = project(r.task)

        def loadlog(arm, m=m):
            return read(root / m["split"] / f"{arm}-{m['index']}.json")

        def run(arm, n, i=i, t=t, r=r):
            stem = BUILD / ("baseline" if arm == "current" else "oracle") / arm / str(i)
            log = read(stem.with_suffix(".json"))
            x = checked(np.load(stem.with_suffix(".npy"), allow_pickle=False), t, n)
            if n == 4 and log["series"] != identity(t):
                raise ValueError("Wrong task")
            return log, [score(y, r.target)["sCRPS"] for y in x]

        gold = loadlog("gold")
        item = {k: m[k] for k in ("id", "fold", "block", "split")}
        scores = m["scores"].copy()
        for arm in ("current", "retrieval"):
            log, curve = run(arm, 4)
            if scores["timesfm"] != curve[0]:
                raise ValueError("Mismatched floor")
            scores[arm] = curve[1:]
            filtered, pair = run("selected-" + arm, 2)
            scores["select_" + arm], scores["time_" + arm] = pair
            opened = {k for turn in log["rounds"] for k in turn["opened"]}
            kept = set(log["rounds"][-1]["evidence"]) if log["rounds"] else set()
            truth = set(extras[i])
            if (arm == "retrieval" and not truth <= opened) or filtered["kept"] != len(
                kept & truth
            ):
                raise ValueError("Inconsistent intervention")
            item[arm] = {
                "available": len(truth),
                "seen": len(opened & truth),
                "kept": len(kept),
                "support": len(kept & truth),
                "time_draws": filtered["matched"],
            }
            if arm == "current":
                for name, trace in (("current", log), ("frozen", loadlog("pool"))):
                    stats = inspect_trace(t, trace, gold, receipt, pool)
                    clocks = stats.pop("clocks")
                    save(BUILD / "labels" / "clocks" / name / f"{i}.json", clocks)
                    item[name + "_audit"] = stats
        item["scores"] = scores
        results.append(item)
    save(BUILD / "diagnosis.json", results)
    for k in results[0]["scores"]:
        print(k, np.mean([item["scores"][k] for item in results], axis=0))
    for k in ("current", "retrieval", "frozen_audit", "current_audit"):
        print(
            k,
            {
                field: sum(item[k][field] or 0 for item in results)
                for field in results[0][k]
                if field != "rounds"
            },
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=Path("build/loop"))
    diagnose(**vars(p.parse_args()))
