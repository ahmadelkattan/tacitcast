"""Read the joint release and audit acquisition after prediction. Never score a held-out path here."""

import argparse
import json
from collections import Counter, defaultdict
from functools import lru_cache

import numpy as np

import llm
from loop.detect import Fold
from public import data
from public.audit import _dev_roles
from public.baselines import study
from public.metrics import score
from public.model import STACK_ROOT

from .clients import ROOT
from .fit import historical
from .inputs import BUILD
from .joint import ARCHIVED, collect, frozen_names, released, traces
from .people import _EDIT, Directory, chat
from .predict import VARIANTS
from .tracecheck import verify_traces

CONDITIONS = ["pool", "open", "local", "chat", "ask", "fixed", "prior"]
ABLATIONS = [
    "ai",
    "uncapped",
    "one",
    "five",
    "no_history",
    "no_corroboration",
    "no_cards",
]


def read_scores(split):
    if split == "heldout":
        rows = data.cohort(split)
        saved = released()
        detail, summary = saved["tasks"], saved["summary"]
        if saved["inputs"]["arms"] != frozen_names():
            raise ValueError("Unexpected release")
        scores = [t["scores"] for t in detail]
        models = summary["models"]
    elif split == "design":
        rows, paths = collect(split)
        detail = [
            json.loads(s)
            for s in (study.OUTPUT / "design.jsonl").read_text().splitlines()
        ]
        summary = json.loads((study.OUTPUT / "design.json").read_bytes())
        out = [{"loop/" + k: v[r.task.id] for k, v in paths.items()} for r in rows]
        loops, new = study.summarize(rows, out)
        models = {**summary["models"], **loops}
        scores = [t["scores"] | m for t, m in zip(detail, new, strict=True)]
    else:
        raise ValueError("Development cohorts only")
    for r, entry, m in zip(rows, detail, scores, strict=True):
        if r.task.id != entry["id"] or m["timesfm"] != m["loop/r0"]:
            raise ValueError("Mismatched scores")
    return rows, scores, models, summary


def dated(split, arm, rows):
    logs = traces(split, arm, len(rows))
    amounts = Counter(t["valid"] for t in logs)
    # Quantify unequal weights without another evaluation of held-out targets.
    tv = []
    raw = []
    for i, t in enumerate(logs):
        n = t["valid"]
        if n:
            counts = np.bincount(np.arange(100) * n // 100)
            tv.append(float(np.abs(counts / 100 - 1 / n).sum() / 2))
        if split == "design":
            x = np.load(BUILD / split / f"{arm}-{i}.npy", allow_pickle=False)[0]
            original = x[(100 * np.arange(n) + n - 1) // n] if n else x
            raw.append(score(original, rows[i].target)["sCRPS"])
    return {
        "valid": sum(n * k for n, k in amounts.items()),
        "attempts": sum(r["attempts"] for r in logs),
        "fallbacks": amounts[0],
        "counts": dict(sorted(amounts.items())),
        "unequal": sum(k for n, k in amounts.items() if n and 100 % n),
        "max_mass_shift": round(max(tv, default=0), 7),
        "unexpanded_design": float(np.mean(raw)) if raw else None,
    }


@lru_cache(maxsize=32000)
def receipt(stage, key):
    for root in (ROOT, STACK_ROOT, ARCHIVED):
        item = llm._cached(root / stage / (key + ".json"))
        if item:
            return item
    raise FileNotFoundError(key)


def bill(logs):
    count = Counter()
    for trace in logs:
        for req in trace["calls"] + trace.get("acquisition", []):
            stage, key = (
                (req["stage"], req["key"]) if isinstance(req, dict) else req[:2]
            )
            rec = receipt(stage, key)
            count["calls"] += 1
            count["calls/" + stage] += 1
            count["usd"] += rec["cost"]
            count["prompt"] += rec["prompt_tokens"]
            count["completion"] += rec["completion_tokens"]
    return dict(count)


def roles_for(rows):
    return _dev_roles(data.ARCHIVE, {r.task.id for r in rows})


def audit(split, rows, roles, arm):
    """Treat repeated reading as work. Credit support once per task and document."""
    logs = traces(split, arm, len(rows))
    counts = Counter()
    risk = defaultdict(list)
    for r, log in zip(rows, logs, strict=True):
        tid = r.task.id

        def role(k, tid=tid):
            return roles.get((tid, k), "outside")

        support = {s.id for s in r.messages if role(s.id) == "supporting"}
        counts["support_available"] += len(support)
        if arm in ("dated", "dated_control"):
            continue
        tests = log.get("tests", [])
        false = False
        for t in tests:
            truth = historical(
                r.task,
                r.evidence,
                Fold(*(t[k] for k in ("start", "end", "loss", "votes", "explanation"))),
            )
            counts["dated_positive"] += truth
            counts["historical"] += t["keep"]
            counts["true_positive"] += t["keep"] and truth
            false |= t["keep"] and not truth
        counts["any_false"] += false
        risk[data.group(r.task)].append(false)
        counts["history_first"] += bool(
            log.get("needs") and log["needs"][0]["kind"] == "correction"
        )
        seen = set()
        accepted = set()
        stages = [log] if arm == "gold" else log["rounds"]
        for j, a in enumerate(stages, 1):
            q = a.get("question")
            if q:
                directory = Directory(r.messages, budget=2)
                counts["taps"] += 1
                counts[f"taps_r{j}"] += 1
                counts["wrong_person"] += not support.intersection(
                    directory.holdings[q["person"]]
                )
                counts["reward_positive"] += q["reward"] > 0
                counts["reward"] += q["reward"]
                if q["source"]:
                    k = q["source"]
                    counts["reply/" + role(k)] += 1
                    counts["repeat"] += k in seen
                    counts["new_selected"] += k not in seen and k in a["evidence"]
                    counts["new_support"] += (
                        k not in seen and k in a["evidence"] and k in support
                    )
                else:
                    counts["unsure"] += 1
            opened = a.get("opened", [])
            counts["opens"] += len(opened)
            seen.update(opened)
            counts["edges"] += bool(a.get("edge"))
            counts["retained_rounds"] += 1
            counts["conflicts"] += len(a["extraction"]["conflicts"])
            counts["errors"] += len(a["extraction"]["errors"])
            for err in a["extraction"]["errors"]:
                counts["parse_error/" + err.split(" ", 1)[-1]] += 1
            counts["samples"] += a["extraction"]["samples"]
            counts.update("checks/" + v for v in a.get("checks", {}).values())
        counts["seen_support"] += len(support & seen)
        counts["unique_seen"] += len(seen)
        if not stages:
            continue
        end = stages[-1]
        for k in sorted(set(end.get("evidence", ()))):
            counts["kept/" + role(k)] += 1
        counts["tasks_with_support"] += bool(
            support.intersection(end.get("evidence", ()))
        )
        counts["tested"] += bool(end["validation_ticks"])
        for op in end["operations"]:
            if op["status"] != "applied":
                counts["rejected/" + op.get("reason", "unknown")] += 1
                continue
            e = op["effect"]
            links = {e["source"], e["window"]["source"]}
            accepted.update(links)
            counts["applied"] += 1
            counts["kind/" + e["kind"]] += 1
            counts["joined"] += len(links) > 1
            if arm != "gold":
                counts["resolved"] += len(links) > 1 and links <= support
                counts["all_support"] += links <= support
                counts["any_distractor"] += any(role(k) == "distractor" for k in links)
                counts["any_outside"] += any(role(k) == "outside" for k in links)
            if e["kind"] == "correction":
                counts["untested"] += not end["validation_ticks"]
        counts["applied_tasks"] += bool(accepted)
        counts["linked"] += len(accepted)
        if arm == "gold":
            counts["non_background_linked"] += len(accepted - {"A"})
        if arm != "gold":
            counts.update("applied/" + role(k) for k in sorted(accepted))
    return dict(
        **counts,
        **bill(logs),
        risk=float(np.mean([np.mean(v) for v in risk.values()])) if risk else None,
    )


def sensitivity(rows, scores, base, arm):
    blocks = defaultdict(list)
    for r, s in zip(rows, scores, strict=True):
        blocks[data.group(r.task)].append(
            (r.task.id, s[base]["sCRPS"] - s[arm]["sCRPS"])
        )
    saved = []
    for items in blocks.values():
        drop = sum(x for _, x in items)
        ids = {tid for tid, _ in items}
        keep = [
            (r, s) for r, s in zip(rows, scores, strict=True) if r.task.id not in ids
        ]
        result = study.comparison(*zip(*keep, strict=True), base, arm)
        saved.append(
            {
                "ids": sorted(ids),
                "removed_sum": drop,
                "gain": result["gain"],
                "interval": result["interval"],
            }
        )
    return sorted(saved, key=lambda v: v["removed_sum"], reverse=True)


def calculate(split):
    verify_traces(split)
    rows, scores, models, summary = read_scores(split)
    roles = roles_for(rows)
    audits = {
        k: audit(split, rows, roles, k)
        for k in [*VARIANTS, "gold", "dated", "dated_control"]
    }

    def compare(base, arm):
        return study.comparison(rows, scores, base, arm)

    def loss(k):
        return models[k]["sCRPS"]

    def share(k, ref="stack"):
        gap = loss("timesfm") - loss(ref)
        return (loss("timesfm") - loss(k)) / gap if gap > 0 else None

    pool = "loop/pool/r3"
    opening = "loop/open/r3"
    changes = {k: compare("timesfm", k) for k in models}
    steps = {
        k: [
            compare("timesfm" if j == 1 else f"loop/{k}/r{j - 1}", f"loop/{k}/r{j}")
            for j in (1, 2, 3)
        ]
        for k in VARIANTS
    }
    pairs = [
        ("stack", "loop/gold"),
        ("loop/dated_control", "loop/dated"),
        ("dated_none", "dated_gold"),
        ("tirex", "stack"),
        ("dated_gold", "stack"),
        ("loop/ask/r1", "loop/ask/r3"),
    ]
    pairs += [
        (f"loop/{k}/r3", pool)
        for k in [*ABLATIONS, "learn0", "learn11", "learn22", "open"]
    ]
    pairs += [
        (f"loop/{k}/r3", "loop/ask/r3")
        for k in ["ask0", "ask11", "ask22", "prior", "fixed"]
    ]
    primary = share(pool)
    beats_open = compare(opening, pool)
    rising = all(c["gain"] > 0 for c in steps["pool"])
    claims = {
        "stack": summary["decision"]["passes"],
        "recovery": primary,
        "new_reference": share(pool, "loop/gold"),
        "beats_open_on_mean": beats_open["gain"] > 0,
        "claim2": primary is not None
        and primary >= 0.5
        and changes[pool]["interval"][0] > 0
        and beats_open["interval"][0] > 0,
        "rising": rising,
        "claim3": rising and compare("loop/learn0/r3", pool)["interval"][0] > 0,
    }
    # Re-run the exact permitted transformation over the entire local corpus.
    edits = [
        len(_EDIT.findall(s.text)) for r in rows for s in r.messages if chat(s.text)
    ]
    sensitivity_pairs = [
        ("timesfm", "stack"),
        ("tirex", "stack"),
        ("timesfm", pool),
        (opening, pool),
        ("stack", "loop/gold"),
    ]
    return {
        "n": len(rows),
        "models": models,
        "changes": changes,
        "steps": steps,
        "decision": summary["decision"],
        "stack_diagnostics": {
            k: summary["diagnostics"][k]
            for k in ("counts", "ranks25", "fair_sample_diagnostic", "cuts")
        },
        "comparisons": [compare(*p) for p in pairs],
        "leave_one_out": {
            a + " vs " + b: sensitivity(rows, scores, a, b)
            for a, b in sensitivity_pairs
        },
        "claims": claims,
        "audit": audits,
        "chat": {
            "documents": len(edits),
            "edits": sum(edits),
            "unchanged": edits.count(0),
        },
        "dated": {k: dated(split, k, rows) for k in ("dated", "dated_control")},
        "recovery": {k: share(k) for k in models},
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("split", choices=("design", "heldout"))
    args = p.parse_args()
    result = calculate(args.split)
    path = BUILD / (args.split + "-analysis.json")
    path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(path, result["claims"])
