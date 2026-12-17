"""Reproduce the v2 design experiment, or prepare a joint release after both merges."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from itertools import combinations
from pathlib import Path

import numpy as np

from effects import KINDS

from ..data import SHA256, SPLIT, cohort, family, group
from ..forecast import _base, forecast_effects
from ..metrics import paired, score
from ..model import STACK_ROOT, StackClient, costs
from . import agent, direct
from .extract import extract
from .tape import Tape

BASES = ("seasonal", "bolt", "chronos2", "timesfm", "tirex")
BASE = "timesfm"
METHODS = ("direct", "dated", "agent", "review")
TIERS = ("stated", "history", "guess")
FREEZE = Path(__file__).with_name("frozen.json")
OUTPUT = Path("build/stack")
TIE = 0.0001


def frozen():
    settings = json.loads(FREEZE.read_text())
    if (
        settings["base"] != BASE
        or settings["repair"] != "linear"
        or settings["description"] is not False
    ):
        raise ValueError("Unexpected base or repair")
    if set(settings["trust"]) != set(KINDS) or any(
        v not in (0, 0.25, 0.5, 0.75) for v in settings["trust"].values()
    ):
        raise ValueError("Invalid trust grid")
    return settings


def transform(task, sources, proposals, trust, *, tiers=TIERS, method=None, repair="linear"):
    """The same method and sizing parameters are available for loop experiments."""
    selected = tuple(e for e in proposals if e.tier in tiers)
    return forecast_effects(task, selected, sources, method or Tape(BASE), trust, repair=repair)


def fit(repair="linear"):
    """Design only. One ordered pass over effect kinds. Include all design tasks."""
    rows = cohort()
    claims = [extract(r.task, r.evidence, StackClient())[0] for r in rows]
    trust = dict.fromkeys(KINDS, 0.0)
    trials = []
    for kind in KINDS:
        if not any(e.tier == "guess" and e.kind == kind for es in claims for e in es):
            continue
        candidates = {}
        blocks = set()
        for w in (0.0, 0.25, 0.5, 0.75):
            values = []
            for r, es in zip(rows, claims, strict=True):
                x, audit = transform(r.task, r.evidence, es, {**trust, kind: w}, repair=repair)
                if any(
                    a["status"] == "applied" and a.get("trust") and a["effect"]["kind"] == kind
                    for a in audit
                ):
                    blocks.add(group(r.task))
                values.append(score(x, r.target)["sCRPS"])
            candidates[w] = float(np.mean(values))
        if len(blocks) >= 3:
            trust[kind] = min(
                w for w, v in candidates.items() if v <= min(candidates.values()) + TIE
            )
        trials.append(
            {"kind": kind, "blocks": len(blocks), "grid": candidates, "selected": trust[kind]}
        )
    return trust, trials


def predict_row(task, evidence, trust, *, methods=METHODS, repair="linear"):
    """Called with a detached task and the gold list. No target parameter."""
    out = {"seasonal": _base(np.asarray(task.history), task, "seasonal", 1731)}
    audit = {}
    for name in BASES[1:]:
        out[name] = Tape(name)(task.history, len(task.future))
    for name in methods:
        for mode, sources in (("none", ()), ("gold", evidence)):
            key = name + "_" + mode
            client = StackClient()
            if name in ("direct", "dated"):
                x, trace = direct.predict(task, sources, client, dated=name == "dated")
            else:
                x, trace = agent.predict(task, sources, client, Tape(BASE), review=name == "review")
            out[key] = x
            audit[key] = dict(trace, calls=client.calls)
    reader = StackClient()
    es, errors = extract(task, evidence, reader)
    for count in (1, 2, 3):
        for tiers in combinations(TIERS, count):
            key = "+".join(tiers) if count < 3 else "stack"
            out[key], trace = transform(task, evidence, es, trust, tiers=tiers, repair=repair)
            audit[key] = trace
    audit["extraction"] = {"errors": errors, "calls": reader.calls}
    return out, audit


def summarize(rows, forecasts):
    """Score only complete, paired, finite outputs. Report every arm."""
    if (
        len(rows) != len(forecasts)
        or not rows
        or any(item.keys() != forecasts[0].keys() for item in forecasts)
    ):
        raise ValueError("Incomplete evaluation")
    scores = []
    for r, item in zip(rows, forecasts, strict=True):
        metrics = {}
        for name, x in item.items():
            raw = score(x, r.target, cap=False)
            metrics[name] = dict(**{k: min(5.0, v) for k, v in raw.items()}, uncapped=raw["sCRPS"])
        scores.append(metrics)
    means = {
        name: {k: float(np.mean([m[name][k] for m in scores])) for k in scores[0][name]}
        for name in scores[0]
    }
    return means, scores


def comparison(rows, scores, base, arm):
    before, after = (np.array([s[n]["sCRPS"] for s in scores]) for n in (base, arm))
    return dict(
        control=base,
        arm=arm,
        **paired([group(r.task) for r in rows], before, after),
        relative=float(1 - after.mean() / before.mean()) if before.mean() else 0.0,
        better=int((after < before).sum()),
        worse=int((after > before).sum()),
        ties=int((after == before).sum()),
    )


def leaders(table):
    controls = (*BASES, *(m + "_none" for m in METHODS))
    return (
        min(names, key=lambda k: table[k]["sCRPS"])
        for names in (controls, [m + "_gold" for m in METHODS])
    )


def decision(table, rows, scores, settings):
    # Check the frozen design controls AND any stronger observed comparison.
    best, ref = leaders(table)
    clear, near = [], []
    for name in dict.fromkeys((settings["control"], best)):
        comp = comparison(rows, scores, name, "stack")
        clear.append(dict(comp, passes=bool(comp["relative"] >= 0.05 and comp["interval"][0] > 0)))
    for name in dict.fromkeys((settings["comparator"], ref)):
        comp = comparison(rows, scores, name, "stack")
        near.append(dict(comp, passes=comp["gain"] >= -settings["margin"]))
    return {"clear": clear, "near": near, "passes": all(c["passes"] for c in clear + near)}


def calibration(table, trust):
    eligible = BASES[:-1]
    low = min(table[name]["sCRPS"] for name in eligible)
    chosen = next(k for k in eligible if table[k]["sCRPS"] <= low + TIE)
    if chosen != BASE:
        raise ValueError("Design choice no longer reproduced")
    control, comparator = leaders(table)
    return {
        "base": chosen,
        "control": control,
        "comparator": comparator,
        "margin": min(0.015, 0.05 * table[comparator]["sCRPS"]),
        "trust": trust,
        "description": False,
    }


def _sample_sensitivity(x, y, valid):
    """Diagnostic only. Fair CRPS assumes independent draws, unlike quantile ranks."""
    raw = score(x, y, cap=False)["sCRPS"]
    if valid > 1:
        n = len(x)
        spread = (2 * np.arange(n) + 1 - n) @ np.sort(x, axis=0) / n**2
        raw -= spread.mean() / ((n - 1) * np.abs(y).mean())
    return min(5.0, float(raw))


def _diagnostics(rows, forecasts, audits, scores):
    counts = Counter()
    for r, a in zip(rows, audits, strict=True):
        used = set()
        counts["extraction_errors"] += len(a["extraction"]["errors"])
        counts["non_background"] += len(r.evidence) - 1
        for item in a["stack"]:
            counts[item["status"]] += 1
            if item["status"] == "applied":
                e = item["effect"]
                counts[e["kind"]] += 1
                counts["uncertain"] += e["uncertain"]
                counts["tier/" + e["tier"]] += 1
                used.add(e["source"])
                for w in (e["window"], e["reference"]):
                    if w and w["source"]:
                        used.add(w["source"])
            else:
                counts["rejected/" + item["reason"]] += 1
        counts["linked"] += len(used & {s.id for s in r.evidence[1:]})
        counts["applied_tasks"] += bool(used)
        for arm in METHODS:
            for mode in ("none", "gold"):
                key = arm + "_" + mode
                trace = a[key]
                counts[key + "/fallback"] += bool(trace["fallback"])
                if "valid" in trace:
                    counts[key + "/valid"] += trace["valid"]
                    counts[key + "/short"] += trace["valid"] < direct.DRAWS
                    counts[key + "/attempts"] += trace["attempts"]
                else:
                    counts[key + "/edited"] += bool(trace.get("program")) and not trace["fallback"]
    cuts = {}
    for by, fn in [("family", family), ("variable", lambda t: t.variable)]:
        cuts[by] = {}
        for key in sorted({fn(r.task) for r in rows}):
            selected = [s for r, s in zip(rows, scores, strict=True) if fn(r.task) == key]
            cuts[by][key] = {
                "n": len(selected),
                **{
                    name: float(np.mean([s[name]["sCRPS"] for s in selected]))
                    for name in (BASE, "tirex", "stack")
                },
            }
    # Equal count sensitivity. Select the middle 25 ranks of 25 equal bins
    # (interpolate each pair bracketing the midpoint). DP keeps valid draws.
    small = {}
    for name in (BASE, "tirex", "stack", "review_gold", "agent_gold"):
        small[name] = float(
            np.mean(
                [
                    score(np.sort(f[name], axis=0).reshape(25, 4, -1)[:, 1:3].mean(1), r.target)[
                        "sCRPS"
                    ]
                    for r, f in zip(rows, forecasts, strict=True)
                ]
            )
        )
    fair = {}
    for method in ("direct", "dated"):
        for mode in ("none", "gold"):
            arm = method + "_" + mode
            fair[arm] = float(
                np.mean(
                    [
                        _sample_sensitivity(f[arm], r.target, a[arm]["valid"])
                        for r, f, a in zip(rows, forecasts, audits, strict=True)
                    ]
                )
            )
    drops = []
    for h in dict.fromkeys(group(r.task) for r in rows):
        idx = [i for i, r in enumerate(rows) if group(r.task) == h]
        delta = sum(scores[i][BASE]["sCRPS"] - scores[i]["stack"]["sCRPS"] for i in idx)
        drops.append({"ids": [rows[i].task.id for i in idx], "total_gain": delta})
    return {
        "counts": dict(counts),
        "cuts": cuts,
        "ranks25": small,
        "fair_sample_diagnostic": fair,
        "blocks": sorted(drops, key=lambda x: x["total_gain"]),
    }


def report(rows, results, *, settings=None, trials=None):
    forecasts, audits = zip(*results, strict=True)
    table, scores = summarize(rows, forecasts)
    if settings is None:
        settings = calibration(table, trials["linear"]["trust"])
        settings["repair"] = "linear"
        if table["stack"]["sCRPS"] > table["phase"]["sCRPS"] + TIE:
            raise ValueError("Selected repair no longer reproduced")
    summary = {
        "n": len(rows),
        "models": table,
        "choices": settings,
        "decision": decision(table, rows, scores, settings),
        "comparisons": [comparison(rows, scores, m + "_none", m + "_gold") for m in METHODS]
        + [comparison(rows, scores, BASE, k) for k in table if k.startswith("loop/")],
        "diagnostics": _diagnostics(rows, forecasts, audits, scores),
        "costs": costs(STACK_ROOT),
    }
    summary["comparisons"].append(comparison(rows, scores, BASE, "stack"))
    if trials:
        summary["trials"] = trials
        summary["comparisons"].append(comparison(rows, scores, "phase", "stack"))
        # Report all deletions, not only the two most influential groups.
        summary["diagnostics"]["leave_one_block_out"] = []
        for block in summary["diagnostics"]["blocks"]:
            keep = [i for i, r in enumerate(rows) if r.task.id not in block["ids"]]
            summary["diagnostics"]["leave_one_block_out"].append(
                {
                    "omitted": block["ids"],
                    "comparisons": [
                        comparison(
                            [rows[i] for i in keep], [scores[i] for i in keep], control, "stack"
                        )
                        for control in (settings["control"], settings["comparator"])
                    ],
                }
            )
        summary["diagnostics"]["review_unwrapped_fallback"] = {
            k: sum(bool(a[k]["fallback"]) for a in audits)
            for k in ("unwrapped_none", "unwrapped_gold")
        }
    detail = [
        {"id": r.task.id, "scores": s, "audit": a}
        for r, s, a in zip(rows, scores, audits, strict=True)
    ]
    return summary, detail


def design():
    rows = cohort()
    trials = {}
    for repair in ("phase", "linear"):
        trust, grid = fit(repair)
        trials[repair] = {"trust": trust, "trials": grid}
    results = []
    for r in rows:
        out, audit = predict_row(r.task, r.evidence, trials["linear"]["trust"])
        es, _ = extract(r.task, r.evidence, StackClient())
        out["phase"], audit["phase"] = transform(
            r.task, r.evidence, es, trials["phase"]["trust"], repair="phase"
        )
        # Post hoc format diagnostic. This never changes the frozen decision.
        for mode, sources in (("none", ()), ("gold", r.evidence)):
            key = "unwrapped_" + mode
            client = StackClient(unwrap_review=True)
            out[key], trace = agent.predict(r.task, sources, client, Tape(BASE), review=True)
            audit[key] = dict(trace, calls=client.calls)
        results.append((out, audit))
    return report(rows, results, trials=trials)


def example(task_id):
    r = next((r for r in cohort() if r.task.id == task_id), None)
    if r is None:
        raise ValueError("Use a design ID")
    task = r.task
    es, errors = extract(task, r.evidence, StackClient())
    base = Tape(BASE)(task.history, len(task.future))
    settings = frozen()
    after, audit = transform(task, r.evidence, es, settings["trust"], repair=settings["repair"])
    return {
        "id": task_id,
        "evidence": {s.id: s.text for s in r.evidence},
        "errors": errors,
        "audit": audit,
        "before": score(base, r.target),
        "after": score(after, r.target),
        "clock": [
            {"time": t, "usual": a, "adjusted": b, "actual": y}
            for t, a, b, y in zip(task.future, base.mean(0), after.mean(0), r.target, strict=True)
        ],
    }


def joint_release(loop_predictions, *, expected_arms):
    """Last lane only, after both merges. Values are arm -> task ID -> paths.

    Pass the separately frozen list of acquisition arms, including all rounds.
    Save digests before scoring. The local marker coordinates cooperating
    researchers, it cannot prevent access to public labels on another machine.
    """
    names = tuple(expected_arms)
    if (
        not names
        or not all(isinstance(k, str) and k.strip() for k in names)
        or len(names) != len(set(names))
        or set(names) != set(loop_predictions)
    ):
        raise ValueError("Expected the frozen acquisition arms")
    dest = OUTPUT / "heldout.json"
    marker = OUTPUT / "heldout-inputs.json"
    if dest.exists() or marker.exists():
        raise FileExistsError("Joint evaluation has already started")
    rows = cohort("heldout")
    ids = {r.task.id for r in rows}
    if any(set(arm) != ids for arm in loop_predictions.values()):
        raise ValueError("Expected the complete held-out set in every loop arm")
    settings = frozen()
    manifest = {
        "archive": SHA256,
        "split": sha256(SPLIT.read_bytes()).hexdigest(),
        "settings": sha256(FREEZE.read_bytes()).hexdigest(),
        "arms": names,
        "predictions": {},
    }
    results = []
    for r in rows:
        out, audit = predict_row(r.task, r.evidence, settings["trust"], repair=settings["repair"])
        for name in names:
            out["loop/" + name] = np.array(loop_predictions[name][r.task.id], float, copy=True)
        digests = {}
        for name, x in out.items():
            n = len(x) if x.ndim == 2 else 0
            is_direct = name.startswith(("direct_", "dated_"))
            if (
                x.shape != (n, len(r.task.future))
                or (n != 100 and not (is_direct and 1 <= n <= direct.DRAWS))
                or not (np.abs(x) < 1e100).all()
            ):
                raise ValueError("Expected finite paths and the full horizon in every arm")
            digests[name] = sha256(np.asarray(x, "<f8").tobytes()).hexdigest()
        manifest["predictions"][r.task.id] = digests
        json.dumps(audit, allow_nan=False)
        results.append((out, audit))
    costs(STACK_ROOT)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with marker.open("x") as stream:
        json.dump(manifest, stream, indent=2)
    summary, detail = report(rows, results, settings=settings)
    temp = dest.with_suffix(".tmp")
    with temp.open("x") as stream:
        json.dump(
            {"summary": summary, "tasks": detail, "inputs": manifest}, stream, allow_nan=False
        )
    temp.replace(dest)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--example")
    parser.add_argument(
        "--freeze", action="store_true", help="Write the initial design choices once"
    )
    args = parser.parse_args()
    if args.example:
        print(json.dumps(example(args.example), indent=2))
        return
    summary, detail = design()
    if args.freeze:
        with FREEZE.open("x") as stream:
            json.dump(summary["choices"], stream, indent=2)
            stream.write("\n")
    if summary["choices"] != frozen():
        raise ValueError("Design no longer reproduces frozen choices")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "design.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    (OUTPUT / "design.jsonl").write_text(
        "".join(json.dumps(t, allow_nan=False) + "\n" for t in detail)
    )
    print(
        json.dumps(
            {k: summary[k] for k in ("n", "models", "choices", "decision", "comparisons")}, indent=2
        )
    )


if __name__ == "__main__":
    main()
