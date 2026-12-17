"""Read one saved trace beside its previously released scores. Evaluator only."""

import argparse
import json
from hashlib import sha256

import numpy as np

from public.audit import _dev_roles
from public.data import ARCHIVE, cohort

from .inputs import BUILD, project
from .joint import released
from .predict import VARIANTS, digest
from .tracecheck import verify_traces


def walkthrough(task_id, arm="pool"):
    verify_traces("heldout")
    rows = cohort("heldout")
    i = next((i for i, r in enumerate(rows) if r.task.id == task_id), None)
    if i is None or arm not in VARIANTS:
        raise ValueError("Choose a released task and acquisition policy")
    task = rows[i].task
    record = released()
    scores = record["tasks"][i]
    file = BUILD / "heldout" / f"{arm}-{i}.json"
    trace = json.loads(file.read_bytes())
    if (
        scores["id"] != task_id
        or trace["input_digest"] != digest(project(task))
        or trace["arm"] != arm
    ):
        raise ValueError("Trace belongs to a different task or policy")
    paths = np.load(file.with_suffix(".npy"), allow_pickle=False)
    mean = paths.mean(1)
    roles = _dev_roles(ARCHIVE, {task_id})
    result = {"task": task_id, "arm": arm, "needs": trace["needs"], "rounds": []}
    for j in range(4):
        name = f"loop/{arm}/r{j}" if j else "loop/r0"
        expected = record["inputs"]["predictions"][task_id][name]
        if sha256(np.asarray(paths[j], "<f8").tobytes()).hexdigest() != expected:
            raise ValueError("Unreleased prediction")
        r = trace["rounds"][j - 1] if 0 < j <= len(trace["rounds"]) else None
        step = {"round": j, "sCRPS": scores["scores"][name]["sCRPS"]}
        if r:
            step.update(
                card=r["card"],
                searched=r["query"],
                link=r.get("link"),
                missing=r.get("missing"),
                opened=len(r["opened"]),
                question=r["question"],
                checks=r.get("checks"),
                retained={
                    k: roles.get((task_id, k), "other task") for k in r["evidence"]
                },
                samples=r["extraction"]["samples"],
                disputes=r["extraction"]["conflicts"],
                operations=r["operations"],
                trust=r["trust"],
                replay_gain=r["replay_gain"],
                validation_ticks=r["validation_ticks"],
            )
        elif j:
            step["carry"] = True
        result["rounds"].append(step)
    # Choose the largest movement from the original forecast, without looking at outcomes.
    tick = int(np.abs(mean - mean[0]).max(axis=0).argmax())
    result["example_tick"] = task.future[tick]
    result["sample_means"] = mean[:, tick].tolist()
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("task")
    p.add_argument("--arm", choices=VARIANTS, default="pool")
    args = p.parse_args()
    print(json.dumps(walkthrough(args.task, args.arm), indent=2, ensure_ascii=False))
