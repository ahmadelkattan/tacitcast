"""Development only. Join roles after forecasting, never inside a policy or submission."""

import argparse
import json
import tarfile
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO

from .data import ARCHIVE, _verify, load
from .evaluate import AUDIT, EMPTY
from .forecast import forecast
from .metrics import score
from .model import Client
from .record import context


def _dev_roles(path, ids):
    roles = {}
    with tarfile.open(fileobj=BytesIO(_verify(path.read_bytes())), mode="r|gz") as archive:
        for member in archive:
            if not member.isfile() or not member.name.startswith("Dr-CiK_public/tasks/"):
                continue
            if member.name.split("/")[-1].removesuffix(".json") not in ids:
                continue
            row = json.load(archive.extractfile(member))
            if not row["labels_public"] or row["benchmark_id"] not in ids:
                raise ValueError("Unexpected task in development audit")
            for doc in row["documents"]:
                key = row["benchmark_id"], sha256(doc["content"].encode()).hexdigest()
                if key in roles and roles[key] != doc["role"]:
                    raise ValueError("Ambiguous role")
                roles[key] = doc["role"]
    return roles


def summarize(rows, variables, roles):
    if len(rows) != len(variables) or {r["id"] for r in rows} != variables.keys():
        raise ValueError("Expected the complete development replay exactly once")
    facts, count = Counter(), Counter()
    gains = defaultdict(float)
    by_variable = defaultdict(list)
    gold, listen = {}, {}
    for entry in rows:
        key = entry["id"]
        union = set()
        for fact in entry["listen"]["facts"]:
            links = {roles[key, fact[k]["source"]] for k in ("start", "end", "effect") if fact[k]}
            facts["mixed" if len(links) > 1 else next(iter(links))] += 1
            union.update(links)
        baseline = entry["history"]["scores"]["sCRPS"]
        listen[key] = baseline - entry["listen"]["scores"]["sCRPS"]
        gold[key] = baseline - entry["gold"]["scores"]["sCRPS"]
        by_variable[variables[key]].append(gold[key])
        if union:
            group = "any_distractor" if "distractor" in union else "support_only"
            count[group] += 1
            gains[group] += (baseline - entry["listen"]["scores"]["sCRPS"]) / len(rows)
    largest = max(gold, key=gold.get)
    leaders = sorted(listen, key=listen.get, reverse=True)[:3]
    return {
        "top_three_listen": {k: listen[k] for k in leaders},
        "total_listen_gain": sum(listen.values()),
        "gold_ask_ties": sum(
            row["gold"]["scores"]["sCRPS"] == row["ask"]["scores"]["sCRPS"] for row in rows
        ),
        "listen_facts": dict(facts),
        "listen_tasks": dict(count),
        "listen_mean_contribution": dict(gains),
        "largest_gold_gain": {largest: gold[largest]},
        "gold_total_gain": sum(gold.values()),
        "gold_by_variable": {
            name: {"n": len(d), "mean_gain": sum(d) / len(d)} for name, d in by_variable.items()
        },
    }


def audit(path=ARCHIVE, results=AUDIT / "tasks.jsonl"):
    rows = [json.loads(line) for line in results.read_text().splitlines()]
    variables = {r.task.id: r.task.variable for r in load(path) if r.target}
    roles = _dev_roles(path, variables.keys())
    return summarize(rows, variables, roles)


def seed_check():
    """Post hoc Monte Carlo sensitivity, retaining every task and the original primary seed."""
    totals = {arm: [0.0] * 25 for arm in ("gold", "ask", "listen")}
    rows = [r for r in load() if r.target]
    for r in rows:
        results = {arm: context(r, arm, Client()) for arm in totals}
        for seed in range(25):
            baseline = score(forecast(r.task, EMPTY, seed=seed)[0], r.target)["sCRPS"]
            for arm, result in results.items():
                sample, _ = forecast(r.task, result, seed=seed)
                totals[arm][seed] += (baseline - score(sample, r.target)["sCRPS"]) / len(rows)
    return {arm: {"min": min(v), "max": max(v)} for arm, v in totals.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", action="store_true", help="Repeat with seeds zero through 24")
    print(json.dumps(seed_check() if parser.parse_args().seeds else audit(), indent=2))
