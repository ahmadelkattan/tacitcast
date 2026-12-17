"""Evaluator-side PWD2 controls and cross-fit pooled search parameters.

Run after the PWD2 replay. Only learned parameters may cross into the new
prediction process. The historical results include in-sample design tasks.
"""

import argparse
import json
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

import numpy as np

from loop.detect import Fold, probability
from public import data
from public.acquisition import fit, joint, replay, tracecheck
from public.acquisition.detached import BUILD, POLICY
from public.metrics import score

from .folds import assignment

OUT = Path("build/pwd3")


def _controls(record, split, i, saved, folder):
    """Reuse the released scores. Compute loop scores only for design."""
    if saved["id"] != record.task.id:
        raise ValueError("Mismatched PWD2 task")
    table = saved["scores"]
    values = {k: table[k]["sCRPS"] for k in ("timesfm", "stack")}
    for arm in ("pool", "open", "gold", "learn0", "ask0"):
        if split == "heldout":
            if table["loop/r0"]["sCRPS"] != values["timesfm"]:
                raise ValueError("Mismatched history control")
            if arm == "gold":
                values[arm] = table["loop/gold"]["sCRPS"]
            else:
                values[arm] = [table[f"loop/{arm}/r{j}"]["sCRPS"] for j in (1, 2, 3)]
        elif split == "design":
            paths = np.load(folder / f"{arm}-{i}.npy", allow_pickle=False)
            scores = [score(x, record.target)["sCRPS"] for x in paths]
            if arm != "gold" and scores[0] != values["timesfm"]:
                raise ValueError("Mismatched design paths")
            values[arm] = scores[0] if arm == "gold" else scores[1:]
        else:
            raise ValueError("Only labelled tasks")
    return values


def _signals(record, i, scores, folder):
    """Cache per-task weak labels and zero-fit policy gains before grouping."""
    examples, gains = [], defaultdict(list)
    for arm in ("learn0", "ask0"):
        trace = json.loads((folder / f"{arm}-{i}.json").read_bytes())
        if arm == "learn0":
            for test in trace["tests"]:
                segment = Fold(
                    *(test[k] for k in ("start", "end", "loss", "votes", "explanation"))
                )
                examples.append(
                    (
                        segment.votes,
                        fit.historical(record.task, record.evidence, segment),
                    )
                )
        delta = scores["timesfm"] - scores.pop(arm)[-1]
        if abs(delta) < 1e-8 or not trace["rounds"]:
            continue
        last = trace["rounds"][-1]
        keys = set()
        for op in last["operations"]:
            if op["status"] == "applied":
                e = op["effect"]
                keys.update(("kind/" + e["kind"], "job/" + last["owners"][e["source"]]))
        for key in sorted(keys):
            gains[key].append(delta)
    return examples, dict(gains)


def refit(training, signals):
    """The original hash order, held-out calibration third and block trust prior."""
    blocks = fit.order(training)
    rows = [signals[r.task.id] for r in training]
    examples = [item[0] for item in rows]
    weights = fit.weights(
        [x for j, b in enumerate(blocks) if j % 3 for i in b for x in examples[i]]
    )

    def threshold(ai):
        def negative(i):
            return max(
                [0.0]
                + [
                    v[-1] if ai else probability(v, weights)
                    for v, y in examples[i]
                    if not y
                ]
            )

        return fit.risk_cut([[negative(i) for i in block] for block in blocks[::3]])

    votes = defaultdict(list)
    for block in blocks:
        changes = defaultdict(list)
        for i in block:
            for k, deltas in rows[i][1].items():
                changes[k].extend(deltas)
        for k, deltas in changes.items():
            votes[k].append(float(np.mean(deltas)) > 0)
    trust = {k: round((4 + sum(v)) / (4 + len(v)), 8) for k, v in sorted(votes.items())}
    return {
        "weights": weights,
        "cut": threshold(False),
        "ai_cut": threshold(True),
        "trust": trust,
    }


def build(root=BUILD):
    rows = [r for r in data.load() if r.target]
    mapping = assignment(rows)
    joint.check_files(joint.RELEASE)
    joint.frozen_names()
    design = Path("build/stack/design.jsonl").read_bytes()
    if sha256(design).hexdigest() != replay.DESIGN["design.jsonl"]:
        raise ValueError("Design stack differs from PWD2")
    saved = {
        "design": [json.loads(s) for s in design.splitlines()],
        "heldout": joint.released()["tasks"],
    }
    manifest = json.loads(tracecheck.MANIFEST.read_bytes())
    signals, items = {}, {}
    design_rows = []
    for split, detail in saved.items():
        folder = root / split
        if tracecheck.fingerprint(folder) != manifest[split]:
            raise ValueError(f"{split} traces differ from PWD2")
        cohort = data.cohort(split)
        if split == "design":
            design_rows = cohort
        for i, (record, entry) in enumerate(zip(cohort, detail, strict=True)):
            name = record.task.id
            scores = _controls(record, split, i, entry, folder)
            signals[name] = _signals(record, i, scores, folder)
            items[name] = {
                "id": name,
                "split": split,
                "index": i,
                "fold": mapping[name][0],
                "block": list(mapping[name]),
                "scores": scores,
            }
    # A refit on the old design must recover all four pooled parameters.
    original = json.loads(POLICY.read_bytes())["43"]
    fitted = refit(design_rows, signals)
    if fitted != {k: original[k] for k in fitted}:
        raise ValueError("Unable to reproduce PWD2 design policy")
    for f in range(5):
        training = [r for r in rows if mapping[r.task.id][0] != f]
        held = [r for r in rows if mapping[r.task.id][0] == f]
        if not held or {data.group(r.task) for r in training} & {
            data.group(r.task) for r in held
        }:
            raise ValueError("Invalid training partition")
        policy = refit(training, signals)
        for r in held:
            items[r.task.id]["policy"] = policy
    OUT.mkdir(parents=True, exist_ok=True)
    for name, result in [
        ("history", [items[r.task.id] for r in rows]),
        ("full", refit(rows, signals)),
    ]:
        (OUT / f"{name}.json").write_text(
            json.dumps(result, indent=2, allow_nan=False) + "\n"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=BUILD)
    build(parser.parse_args().root)
