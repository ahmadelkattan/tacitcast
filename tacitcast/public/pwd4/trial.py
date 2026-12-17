"""Evaluator side only. A paired trial in batches, with a rule that stops a failing arm early.

A paid run that can no longer reach the gain set beforehand as worth keeping is money spent on nothing. So
tasks run in a fixed random order, in batches. After each batch the paired difference between the new arm
and the arm it would replace is bootstrapped by history block on the tasks done so far and projected to all
tasks. The trial stops when even the upper end of that interval is below the loss the keep rule allows.

It never stops for being ahead. Stopping on a lucky streak inflates the result, so a winning arm always runs
its planned size.
"""

import argparse
import json

import numpy as np

from public.metrics import paired

from .judge import RESULTS, development

SEED = 20261214


def order(n, seed=SEED):
    """The fixed random order the tasks run in."""
    return [int(i) for i in np.random.default_rng(seed).permutation(n)]


def batches(n, size=30, seed=SEED):
    rows = order(n, seed)
    return [rows[i : i + size] for i in range(0, n, size)]


def verdict(blocks, old, new, total, floor):
    """Should a trial stop after these tasks?

    `old` and `new` are scores on the tasks done, lower being better. `total` is how many tasks the trial
    plans. `floor` is the summed loss over all tasks that the keep rule allows, as a negative number. The
    projected difference is the mean paired gain of the new arm times `total`.
    """
    gain = paired(blocks, old, new)
    low, high = (x * total for x in gain["interval"])
    return {
        "done": len(old),
        "planned": total,
        "projected": gain["gain"] * total,
        "low": low,
        "high": high,
        "floor": floor,
        "stop": bool(len(old) < total and high < floor),
    }


def check(new, old, arm="loop", old_arm=None, floor=-0.66):
    """Compare two scored runs on the tasks the new one has done so far."""
    rows = development()
    block = {r.task.id: m["block"] for _, r, m in rows}
    a = {r["id"]: r[old_arm or arm] for r in json.loads((RESULTS / f"run-{old}.json").read_text())["per_task"]}
    b = {r["id"]: r[arm] for r in json.loads((RESULTS / f"run-{new}.json").read_text())["per_task"]}
    ids = [k for k in b if k in a]
    return verdict([block[k] for k in ids], [a[k] for k in ids], [b[k] for k in ids], len(a), floor)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=["order", "check"])
    p.add_argument("--new")
    p.add_argument("--old")
    p.add_argument("--arm", default="loop", help="which round of the new run: loop is zero questions, last is after asking")
    p.add_argument("--old-arm", help="which round of the old run, when it differs")
    p.add_argument("--floor", type=float, default=-0.66, help="the summed loss over all tasks the keep rule allows")
    p.add_argument("--size", type=int, default=30)
    a = p.parse_args()
    if a.step == "order":
        print(json.dumps(batches(len(development()), a.size)))
    else:
        out = check(a.new, a.old, a.arm, a.old_arm, a.floor)
        print(json.dumps(out))
        raise SystemExit(3 if out["stop"] else 0)
