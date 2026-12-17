"""Offline evaluation and evidence audit. Run from the repository root."""

import argparse
import json
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from .data import load
from .fields import TOKENS
from .forecast import forecast
from .harness import Result
from .metrics import paired, score
from .model import Client, costs
from .record import context

ARMS = ("history", "gold", "ask", "listen")
BASES = ("naive", "seasonal")
EMPTY = Result((), (), ())
AUDIT = Path("build/public")


def _aggregate(scores):
    means = {k: float(np.mean([row[k] for row in scores])) for k in scores[0]}
    means["se"] = float(np.std([row["sCRPS"] for row in scores], ddof=1) / np.sqrt(len(scores)))
    return means


def evaluate(records, example=None):
    rows = [r for r in records if r.target]
    if example:
        rows = [r for r in rows if r.task.id == example]
    if not rows:
        raise ValueError("Choose a public development task")
    AUDIT.mkdir(parents=True, exist_ok=True)
    by_method = {m: {a: [] for a in ARMS} for m in BASES}
    coverage = Counter()
    audit = []
    for r in rows:
        task = r.task
        entry = {"id": task.id}
        for arm in ARMS:
            client = Client()
            result = EMPTY if arm == "history" else context(r, arm, client)
            predictions, applied = forecast(task, result)
            scores = score(predictions, r.target)
            by_method["naive"][arm].append(scores)
            alt, _ = forecast(task, result, "seasonal")
            by_method["seasonal"][arm].append(score(alt, r.target))
            entry[arm] = {
                "questions": result.audit,
                "calls": client.calls,
                "facts": [asdict(f) for f in applied],
                "scores": scores,
                "seasonal": by_method["seasonal"][arm][-1],
                "raw_sCRPS": score(predictions, r.target, cap=False)["sCRPS"],
            }
            if example:
                entry[arm]["path_mean"] = predictions.mean(0).tolist()
            if applied:
                coverage[arm + "_tasks"] += 1
            if arm == "gold":
                linked = {field.source for fact in applied for field in fact.fields()}
                coverage["items"] += len(r.evidence)
                coverage["non_background"] += len(r.evidence) - 1
                coverage["linked"] += len(linked)
                coverage.update(f.route for f in applied)
                for source in r.evidence[1:]:
                    kinds = {m.lastgroup for m in TOKENS.finditer(source.text)}
                    if not kinds:
                        coverage["no_field"] += 1
                    elif source.id not in linked:
                        coverage["unused_candidate"] += 1
                entry[arm]["unused"] = [s.id for s in r.evidence if s.id not in linked]
        audit.append(entry)
    if example:
        item = rows[0]
        return {
            "task": asdict(item.task),
            "evidence": [asdict(e) for e in item.evidence],
            "audit": audit[0],
        }
    summary = {"tasks": len(rows), "coverage": dict(coverage), "recordings": costs()}
    summary["burden"] = {}
    for arm in ARMS:
        calls = [c for entry in audit for c in entry[arm]["calls"]]
        taps = [q for entry in audit for q in entry[arm]["questions"]]
        summary["burden"][arm] = {
            "taps": len(taps),
            "unsure": sum(not q["source"] for q in taps),
            "requests": len(calls),
            "recorded_usd_with_repeats": sum(c["recorded_usd"] for c in calls),
            "uncapped": float(np.mean([entry[arm]["raw_sCRPS"] for entry in audit])),
        }
    history = [r.task.history for r in rows]
    for method, arms in by_method.items():
        table = {}
        base = np.array([s["sCRPS"] for s in arms["history"]])
        for arm, scores in arms.items():
            current = np.array([s["sCRPS"] for s in scores])
            table[arm] = dict(
                **_aggregate(scores),
                **paired(history, base, current),
                better=int((current < base).sum()),
                worse=int((current > base).sum()),
                capped=int((current == 5).sum()),
            )
        summary[method] = table
    summary["diagnostics"] = {}
    for route in ("mask", "limit", "share", "factor", "up", "down"):
        differences = []
        for r, entry in zip(rows, audit, strict=True):
            if not any(f["route"] == route for f in entry["gold"]["facts"]):
                continue
            result = context(r, "gold", Client())
            without = replace(result, facts=tuple(f for f in result.facts if f.route != route))
            other = score(forecast(r.task, without)[0], r.target)
            differences.append(other["sCRPS"] - entry["gold"]["scores"]["sCRPS"])
        if differences:
            summary["diagnostics"][route] = {
                "tasks": len(differences),
                "contribution": sum(differences) / len(rows),
            }
    (AUDIT / "tasks.jsonl").write_text(
        "".join(json.dumps(a, allow_nan=False) + "\n" for a in audit)
    )
    (AUDIT / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--example", help="Print one development trace instead")
    print(json.dumps(evaluate(load(), parser.parse_args().example), indent=2, allow_nan=False))
