"""The one scoring of the locked check set, and the same table for the development tasks.

This is the only module that may open the locked tasks: `lock.check_set` refuses every other caller. Each
step is its own process, so a forecasting run never shares a process with a step that reads targets.

    python -m public.pwd4.final freeze           # first: digests of the loop and the list of arms, committed
    python -m public.pwd4.final prepare          # evaluator: detached inputs and arrival lists
    python -m public.pwd4.final run --record     # forecasting: every frozen arm, model calls recorded
    python -m public.pwd4.final run              # the same again offline: every saved path must come out identical
    python -m public.pwd4.final score            # evaluator: the targets are read here
    python -m public.pwd4.final score --set development   # the same table for the unlocked tasks

`--set rehearsal` runs the same three steps on a dozen development tasks, to prove the pipeline before the
one locked run. For the 80 tasks whose outcomes are not public there is a draft, which is never sent:

    python -m public.pwd4.final human-prepare
    python -m public.pwd4.final human-run [--record]
    python -m public.pwd4.final human

Every locked step checks `frozen.json` first and stops when a watched file has changed since the freeze. A
change after the freeze has to be entered with `amend`, with its reason, and is listed in the results. The
locked table is written once: a later scoring that gives other numbers is refused unless an amendment
explains it.
"""

import argparse
import json
import os
import random
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import date
from hashlib import sha256
from pathlib import Path

import numpy as np

from loop.ledger import Rules
from public.acquisition.analysis import roles_for
from public.acquisition.inputs import project
from public.data import load
from public.metrics import paired
from public.pwd3.io import read, save

from . import judge, lock, stream, study

HERE = Path(__file__).parent
FROZEN = HERE / "frozen.json"
BUILD = Path("build/pwd4")
ROOTS = {"development": BUILD, "locked": BUILD / "final", "human": BUILD / "human", "rehearsal": BUILD / "rehearsal"}
OUT = {
    "development": HERE / "results" / "development.json",
    "locked": HERE / "results" / "final" / "locked.json",
    "rehearsal": BUILD / "rehearsal" / "score.json",  # a check of the pipeline, not a result
}
RELEASED = Path("public/pwd3/results/tasks.jsonl")
FIT = HERE / "results" / "fit.json"
PRIMARY = f"strict-r{study.FINAL}"
# A dozen development tasks for which every assistant's notes are recorded, drawn with a fixed seed.
REHEARSAL = tuple(sorted(random.Random("pwd4-rehearsal").sample(study.STRONG, 12)))
WATCHED = (
    "assistant.py", "person.py", "listen.py", "io.py", "stream.py", "pooled.py", "old.py", "fit.py", "study.py",
    "judge.py", "lock.py", "locked.json", "final.py",
)  # fmt: skip
# Paired comparisons, fixed before scoring: (name, the arm it is measured against, the arm). A positive
# gain means the arm's error is lower than the error of the arm it is measured against.
COMPARISONS = (
    ("primary after asking, against TimesFM", "timesfm", f"{PRIMARY}:asked2"),
    ("primary at zero questions, against TimesFM", "timesfm", f"{PRIMARY}:zero"),
    ("primary after asking, against the supplied stack", "supplied_stack", f"{PRIMARY}:asked2"),
    ("what asking adds in the primary world", f"{PRIMARY}:zero", f"{PRIMARY}:asked2"),
    ("what look-alike texts cost at zero questions", "true-r7:zero", "own-r7:zero"),
    ("new loop against PWD3's listener on the same pooled search, no asking", "pwd3_listener_refit:stopped", "pooled-r7:zero"),
    ("new loop on the pooled search against open search, no asking", "pwd3_open_search:stopped", "pooled-r7:zero"),
    ("new loop against PWD3's reader on the same true texts, no asking", "pwd3_reader_true_texts:stopped", "true-r7:zero"),
    ("terse assistant against the plain one, after asking", f"{PRIMARY}:asked2", "strict-r7-terse:asked2"),
    ("eager assistant against the plain one, after asking", f"{PRIMARY}:asked2", "strict-r7-eager:asked2"),
    ("other model family against the plain assistant, after asking", f"{PRIMARY}:asked2", "strict-r7-other:asked2"),
    ("strong assistant against the plain one on the same third, after asking", "strict-r7-plain-third:asked2", "strict-r7-strong:asked2"),
    ("strong assistant against the plain one on the same third, zero questions", "strict-r7-plain-third:zero", "strict-r7-strong:zero"),
    ("a person silent on 30% of questions against the careful one", f"{PRIMARY}:asked2", "strict-r7-silent:asked2"),
    ("asking a careless person against not asking", f"{PRIMARY}:zero", "strict-r7-careless:asked2"),
    ("asking a confused person against not asking", f"{PRIMARY}:zero", "strict-r7-confused:asked2"),
    ("round 8, dropped: a bare no does not remove an agreed claim; careful person", f"{PRIMARY}:asked2", "strict-r8-weigh:asked2"),
    ("the same rule with a careless person", "strict-r7-careless:asked2", "strict-r8-weigh-careless:asked2"),
    ("the same rule with a confused person", "strict-r7-confused:asked2", "strict-r8-weigh-confused:asked2"),
    ("round 8, dropped: agreed claims are not put to the person; careful person", f"{PRIMARY}:asked2", "strict-r8-settled:asked2"),
)
# Lanes for the recorded run: one lane runs in order, lanes run side by side. Arms that share model calls
# sit in one lane, so no call is paid for twice. Dollars each arm may add; a run that reaches its cap stops
# and can be started again, because every reply already paid for is kept.
LIMITS = {
    "own-r7": 0.6, "strict-r7": 0.3, "pooled-r7": 0.3, "strict-r7-terse": 0.6, "strict-r7-eager": 0.6,
    "strict-r7-other": 1.0, "strict-r7-strong": 1.4, "strict-r7-confused": 0.4,
}  # fmt: skip
LIMIT, OLD_LIMIT = 0.15, 0.6


def digests():
    """SHA-256 of every file of the loop and of the harness files that shape a run, by path from the repository's top."""
    top = HERE.resolve().parents[1]
    files = sorted((top / "loop").glob("*.py")) + [HERE.resolve() / name for name in WATCHED]
    return {p.relative_to(top).as_posix(): sha256(p.read_bytes()).hexdigest() for p in files}


def freeze():
    """Write the freeze. Refuses once the locked set has been prepared."""
    if ROOTS["locked"].exists() or FROZEN.exists():
        raise SystemExit("Already frozen, or the locked set was already prepared")
    frozen = {
        "date": date.today().isoformat(),
        "rule": "Written and committed before the locked check set is opened. Every locked step of public.pwd4.final "
        "stops when a listed file differs, unless the change is entered under amendments with its reason.",
        "primary": PRIMARY,
        "headline": "share of the supplied stack's gain in the primary world after two asking rounds, with the "
        "zero-question figure beside it; and the same as a share of the fair ceiling's gain (the final loop on true texts at zero questions)",
        "record": asdict(Rules()),
        "files": digests(),
        "arms": study.locked(),
        "comparisons": [list(c) for c in COMPARISONS],
        "human_draft": {"world": "pooled", "rules": "", "rounds": 0, "habit": "plain", "model": "cheap"},
        "amendments": [],
    }
    FROZEN.write_text(json.dumps(frozen, indent=1) + "\n")
    print("frozen", len(frozen["files"]), "files,", len(frozen["arms"]), "arms")


def verify():
    frozen = read(FROZEN)
    want = dict(frozen["files"])
    for change in frozen["amendments"]:
        want[change["file"]] = change["sha256"]
    have = digests()
    moved = sorted(p for p in want if have.get(p) != want[p]) + sorted(p for p in have if p not in want)
    if moved:
        raise SystemExit("Changed since the freeze: " + ", ".join(moved))
    if json.loads(json.dumps(study.locked())) != frozen["arms"]:
        raise SystemExit("The list of arms differs from the freeze")
    if json.loads(json.dumps(asdict(Rules()))) != frozen["record"]:
        raise SystemExit("The record's switches differ from the freeze")
    if [list(c) for c in COMPARISONS] != frozen["comparisons"]:
        raise SystemExit("The comparisons differ from the freeze")
    return frozen


def amend(path, why):
    """Enter a change made after the freeze. The reason is published with the results."""
    frozen = read(FROZEN)
    path = Path(path).as_posix()
    if path not in digests():
        raise SystemExit("Not a watched file")
    frozen["amendments"].append({"file": path, "sha256": digests()[path], "why": why, "date": date.today().isoformat()})
    FROZEN.write_text(json.dumps(frozen, indent=1) + "\n")


def rows_of(which):
    """(row index in PWD3's order, record, PWD3's metadata) for one set."""
    if which == "development":
        return judge.development()
    if which == "rehearsal":
        rows = judge.development()
        return [rows[n] for n in REHEARSAL]
    rows = [r for r in load() if r.target]
    meta = read(judge.OLD / "history.json")
    if [r.task.id for r in rows] != [m["id"] for m in meta]:
        raise ValueError("Development order")
    keep = {r.task.id for r in lock.check_set(rows)}
    return [(i, r, m) for i, (r, m) in enumerate(zip(rows, meta, strict=True)) if r.task.id in keep]


def prepare(which="locked"):
    """Detached inputs for one set. `true` and `known` use roles and are for the person stand-in and the ceiling."""
    if which == "locked":
        verify()
    root = ROOTS[which]
    rows = rows_of(which)
    roles = roles_for([r for _, r, _ in rows])
    inputs, own, true = [], [], []
    for i, r, _ in rows:
        inputs.append({"row": i, "series": asdict(project(r.task))})
        ids = sorted({s.id for s in r.messages})
        own.append(ids)
        true.append([k for k in ids if roles[r.task.id, k] == "supporting"])
    save(root / "inputs" / "tasks.json", inputs)
    save(root / "inputs" / "own.json", own)
    save(root / "inputs" / "true.json", true)
    n = len(rows)
    save(root / "inputs" / "third.json", sorted(random.Random("pwd4-locked-third").sample(range(n), n // 3)))
    save(root / "fit" / "weights.json", read(BUILD / "fit" / "weights.json"))  # PWD3's parts, fitted on unlocked tasks only
    counts = stream.prepare(root)
    print(n, "tasks,", sum(map(len, own)), "own texts,", sum(map(len, true)), "true texts")
    return counts


def _env():
    return {**os.environ, "CUDA_VISIBLE_DEVICES": "", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"}


def _call(args, record):
    env = _env()
    if record and env.get("PUBLIC_MODEL_PYTHON"):
        args = [env["PUBLIC_MODEL_PYTHON"], *args[1:]]  # the forecaster lives in its own environment
    else:
        env = {k: v for k, v in env.items() if k not in ("OPENROUTER_API_KEY", "LLM_API_KEY")}  # offline: no key in reach
    done = subprocess.run(args, env=env, capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(" ".join(args[2:6]) + ": " + done.stdout[-300:] + done.stderr[-900:])


def _lanes(arms):
    plain = [n for n, r in arms.items() if r.get("habit", "plain") == "plain" and r.get("model", "cheap") == "cheap"]
    first = ["own-r7", "strict-r7", "true-r7", "pooled-r7"]
    plain = [n for n in first if n in plain] + [n for n in plain if n not in first]
    others = [[n] for n in arms if n not in plain]
    return [plain, *others]


def _saved(root):
    """Digest of every saved array of paths under a set's runs."""
    return {p.relative_to(root).as_posix(): sha256(p.read_bytes()).hexdigest() for p in sorted(root.glob("runs/*/*.npy")) + sorted(root.glob("old/*/*.npy"))}


def run(which="locked", record=False, jobs=4, only=()):
    """Every frozen arm on one set. With `record` it may call models. Without, it must replay, and give the same paths."""
    if which == "locked":
        verify()
    root = ROOTS[which]
    third = read(root / "inputs" / "third.json")
    arms = {n: ({**r, "rows": third} if r.get("rows") == "third" else r) for n, r in study.locked().items()}
    unknown = [n for n in only if n not in arms and n not in ("documents", "ceiling")]
    if unknown:
        raise SystemExit("Not an arm: " + ", ".join(unknown))
    python = sys.executable
    before = None if record else _saved(root)

    def old(arm):
        _call([python, "-m", "public.pwd4.old", arm, "--root", str(root), *(["--record", "--limit", str(OLD_LIMIT)] if record else [])], record)
        print("done   ", "old " + arm, flush=True)

    def lane(names):
        for name in names:
            if only and name not in only:
                continue
            limit = LIMITS.get(name, LIMIT) if record else None
            _call(study.command(name, arms[name], root=root, record=record, limit=limit), record)
            print("done   ", name, flush=True)

    _call([python, "-m", "public.pwd4.pooled", "--root", str(root), *(["--record"] if record else [])], record)
    lanes = _lanes(arms) if record else [[n] for n in arms]
    work = [lambda names=names: lane(names) for names in lanes]
    work += [lambda arm=arm: old(arm) for arm in ("documents", "ceiling") if not only or arm in only]
    errors = []
    with ThreadPoolExecutor(jobs) as pool:
        for job in [pool.submit(w) for w in work]:
            try:
                job.result()
            except RuntimeError as error:
                errors.append(str(error))
                print("FAILED ", str(error)[:700], flush=True)
    if errors:
        raise SystemExit(f"{len(errors)} arms failed")
    if before is not None:
        after = _saved(root)
        moved = sorted(k for k in after if before.get(k) != after[k])
        print(f"offline: {len(after)} saved arrays, {len(moved)} differ from the recorded run")
        if moved:
            raise SystemExit("The offline rerun gave other paths: " + ", ".join(moved[:8]))


def _stages(folder, rows):
    """Per-task scores by stage for one run of the new loop, on the tasks it covers, with its trace counts."""
    index = [n for n in range(len(rows)) if (folder / f"{n}.npy").exists()]
    if not index:
        return None
    part = [rows[n] for n in index]
    runs = judge.curves(folder, part, index)
    for n, ((_, _, m), r) in zip(index, zip(part, runs, strict=True)):
        if abs(r["rounds"][0] - m["scores"]["timesfm"]) > 1e-9:
            raise ValueError(f"Mismatched floor at {n} in {folder}")
    depth = min(len(r["rounds"]) for r in runs)
    stages = {"zero": [r["rounds"][1] for r in runs]}
    for k in range(2, depth):
        stages[f"asked{k - 1}"] = [r["rounds"][k] for r in runs]
    logs = [read(folder / f"{n}.json") for n in index]
    asked = [a for log in logs for a in log.get("asked", [])]
    status, aside, unused = Counter(), Counter(), Counter()
    for log in logs:
        status.update(e["status"] for e in log["events"])
        aside.update(log["aside"])
        unused.update(log.get("unused", {}))
    last = list(stages)[-1]
    counts = {
        "questions_per_task": len(asked) / len(index),
        "questions_per_task_after_round": {str(k): sum(a["round"] <= k for a in asked) / len(index) for k in sorted({a["round"] for a in asked})},
        "questions_by_kind": dict(sorted(Counter(a["missing"] for a in asked).items())),
        "answers_by_how": dict(sorted(Counter(a["how"] for a in asked).items())),
        "answers_not_filed": sum(not a["filed"] for a in asked),
        "texts": sum(log["texts"] for log in logs),
        "notes": sum(log["notes"] for log in logs),
        "notes_kept": sum(log["kept"] for log in logs),
        "notes_set_aside": dict(aside.most_common()),
        "claims_on_record_that_feed_no_event": dict(unused.most_common()),
        "tasks_with_such_claims": sum(bool(log.get("unused")) for log in logs),
        "events": dict(sorted(status.items())),
        "tasks_changed_at_zero_questions": sum(any(e["status"] == "applied" for e in log["first"]) for log in logs),
        "tasks_changed": sum(any(e["status"] == "applied" for e in log["events"]) for log in logs),
        "worse_after_asking": int(sum(b - a > 1e-9 for a, b in zip(stages["zero"], stages[last], strict=True))),
        "better_after_asking": int(sum(a - b > 1e-9 for a, b in zip(stages["zero"], stages[last], strict=True))),
        "open_questions_left": sum(len(log["questions"]) for log in logs),
        "series_the_record_refused": sum("refused" in log for log in logs),
        "settings": logs[0].get("settings", {}),
    }
    return index, stages, counts


def _old(folder, rows, fit=None):
    """PWD3's listener or reader: first round, last round, and where its own rule stopped."""
    if not (folder / "0.npy").exists():
        return None
    runs = judge.curves(folder, rows)
    for n, ((_, _, m), r) in enumerate(zip(rows, runs, strict=True)):
        if abs(r["rounds"][0] - m["scores"]["timesfm"]) > 1e-9:
            raise ValueError(f"Mismatched floor at {n} in {folder}")
        if fit and read(folder / f"{n}.json").get("fit") != fit:
            raise ValueError(f"{folder} was not run with the fit made on unlocked tasks")
    return {
        "first": [r["rounds"][1] for r in runs],
        "last": [r["rounds"][-1] for r in runs],
        "stopped": [r["rounds"][r["stop"]] for r in runs],
    }


def share(history, base, arm, top):
    """The part of a reference's gain over TimesFM that an arm recovers, with an interval for the ratio.

    History blocks are drawn with replacement and the ratio is taken on each draw, so the interval carries
    the uncertainty of both gains. Draws where the reference gains nothing are counted and left out.
    """
    groups = {}
    for h, b, a, t in zip(history, base, arm, top, strict=True):
        g = groups.setdefault(tuple(h), [0.0, 0.0])
        g[0] += b - a
        g[1] += b - t
    totals = np.array(list(groups.values()))
    draws = np.random.default_rng(1731).integers(len(groups), size=(10000, len(groups)))
    up, down = totals[draws, 0].sum(1), totals[draws, 1].sum(1)
    ok = down > 1e-12
    whole = totals[:, 1].sum()
    return {
        "share": float(totals[:, 0].sum() / whole) if whole > 1e-12 else None,  # no share of a gain that is not there
        "interval": np.quantile(up[ok] / down[ok], [0.025, 0.975]).tolist() if ok.any() else None,
        "draws_left_out": int((~ok).sum()),
    }


def score(which="locked"):
    """The table. For the locked set this is the one place its targets are read."""
    frozen = verify() if which == "locked" else None
    root = ROOTS[which]
    rows = rows_of(which)
    ids = [r.task.id for _, r, _ in rows]
    published = {}
    for line in RELEASED.read_text().splitlines():
        row = json.loads(line)
        if row["id"] in set(ids):
            published[row["id"]] = row
    for (_, r, m), tid in zip(rows, ids, strict=True):
        for mine, theirs in (("timesfm", "timesfm"), ("stack", "stack"), ("gold", "gold")):
            if abs(m["scores"][mine] - published[tid]["scores"][theirs]) > 1e-8:
                raise ValueError("PWD3's released scores differ from its history file")
    base = [m["scores"]["timesfm"] for _, _, m in rows]
    stack = [m["scores"]["stack"] for _, _, m in rows]
    whole = {
        "timesfm": base,
        "supplied_stack": stack,
        "supplied_reader": [m["scores"]["gold"] for _, _, m in rows],
        "pwd3_open_search:first": [published[t]["arms"]["open"]["raw"][1] for t in ids],
        "pwd3_open_search:stopped": [published[t]["arms"]["open"]["stopped"][-1] for t in ids],
        "pwd3_listener_cv:first": [published[t]["arms"]["documents"]["raw"][1] for t in ids],
        "pwd3_listener_cv:stopped": [published[t]["arms"]["documents"]["stopped"][-1] for t in ids],
    }
    notes = {
        "pwd3_open_search": "PWD3's open-search arm as released: no fitted part, stopped by its own history-only rule",
        "pwd3_listener_cv": "PWD3's listener as released: five-fold fits that saw other locked tasks",
    }
    separate = which != "development"  # a set with its own folder and one fit made on unlocked tasks
    fit = read(FIT)["digest"] if separate else None
    if separate and sha256(json.dumps(read(root / "fit" / "weights.json"), sort_keys=True).encode()).hexdigest() != fit:
        raise ValueError("This set's fit is not the one made on unlocked tasks")
    refit = _old(root / "old" / "documents", rows, fit) if separate else None
    if refit:
        whole.update({f"pwd3_listener_refit:{k}": v for k, v in refit.items()})
        notes["pwd3_listener_refit"] = "PWD3's listener on the pooled search, verifier refitted on unlocked tasks only"
    reader = _old(root / "old" / "ceiling", rows, fit) if separate else _old(BUILD / "ceiling", rows)
    if reader:
        whole.update({f"pwd3_reader_true_texts:{k}": v for k, v in reader.items()})
        notes["pwd3_reader_true_texts"] = "PWD3's reader given only the true raw texts (round 0's fair ceiling)" + (
            ", verifier refitted on unlocked tasks only" if separate else ", PWD3's fold fits"
        )
    names = list(study.development() if which == "development" else study.locked())
    loops, counts = {}, {}
    for name in names:
        found = _stages(root / "runs" / name, rows)
        if found is None:
            continue
        index, stages, count = found
        counts[name] = count
        if len(index) == len(rows):
            whole.update({f"{name}:{k}": v for k, v in stages.items()})
        else:
            loops[name] = (index, stages)
    ceiling = whole.get("true-r7:zero")
    blocks = [m["block"] for _, _, m in rows]

    def entry(values, index=None):
        part = rows if index is None else [rows[n] for n in index]
        take = (lambda x: x) if index is None else (lambda x: [x[n] for n in index])
        t = judge.table(part, {"x": values})
        out = {"tasks": len(part), **t["arms"]["x"]}
        out["share_of_stack_gain_interval"] = share(take(blocks), take(base), values, take(stack))["interval"]
        if ceiling:
            top = share(take(blocks), take(base), values, take(ceiling))
            out["share_of_fair_ceiling_gain"], out["share_of_fair_ceiling_gain_interval"] = top["share"], top["interval"]
        if reader:
            out["share_of_pwd3_reader_on_true_texts_gain"] = share(take(blocks), take(base), values, take(reader["stopped"]))["share"]
        if index is not None:
            out["timesfm"], out["supplied_stack"], out["supplied_reader"] = t["timesfm"], t["supplied_stack"], t["supplied_reader"]
        clean = {k: (float(v) if isinstance(v, (np.floating, float)) else v) for k, v in out.items()}
        return {k: (None if isinstance(v, float) and not np.isfinite(v) else v) for k, v in clean.items()}

    out = {
        "set": which,
        "tasks": len(rows),
        "blocks": len({tuple(b) for b in blocks}),
        "primary": PRIMARY,
        "notes": notes,
        "arms": {k: entry(v) for k, v in whole.items()},
        "samples": {f"{name}:{k}": entry(v, index) for name, (index, stages) in loops.items() for k, v in stages.items()},
        "counts": counts,
        "comparisons": {},
    }
    flat = {f"{name}:{k}": (index, v) for name, (index, stages) in loops.items() for k, v in stages.items()}
    for label, a, b in COMPARISONS:
        if a in whole and b in whole:
            gain = paired(blocks, whole[a], whole[b])
        elif a in flat and b in flat and flat[a][0] == flat[b][0]:
            gain = paired([blocks[n] for n in flat[a][0]], flat[a][1], flat[b][1])
        else:
            continue
        out["comparisons"][label] = {"against": a, "arm": b, "gain": gain["gain"], "interval": gain["interval"], "blocks": gain["groups"]}
    arms = out["arms"]
    if f"{PRIMARY}:asked2" in arms:
        pick = lambda a: {k: a[k] for k in a if k.startswith(("score", "share_of_stack", "share_of_fair", "gain", "interval", "better", "worse"))}
        out["headline"] = {
            "after_asking": pick(arms[f"{PRIMARY}:asked2"]),
            "zero_questions": pick(arms[f"{PRIMARY}:zero"]),
            "questions_per_task": counts[PRIMARY]["questions_per_task"],
        }
    out["by_round"] = {
        str(k): {stage: arms[f"own-r{k}:{stage}"]["share_of_stack_gain"] for stage in ("zero", "asked1", "asked2") if f"own-r{k}:{stage}" in arms}
        for k in study.OFF
        if f"own-r{k}:zero" in arms
    }
    out["per_task"] = [
        {"id": tid, "block": list(blocks[n]), **{k: v[n] for k, v in whole.items()}, **{k: v[index.index(n)] for k, (index, v) in flat.items() if n in index}}
        for n, tid in enumerate(ids)
    ]
    if frozen:
        out["frozen"] = {"date": frozen["date"], "amendments": frozen["amendments"]}
    file = OUT[which]
    if which == "locked" and file.exists():
        earlier = read(file)
        same = json.loads(json.dumps(out["arms"])) == earlier["arms"] and json.loads(json.dumps(out["samples"])) == earlier["samples"]
        if not same and len(frozen["amendments"]) <= len(earlier["frozen"]["amendments"]):
            raise SystemExit("The locked set was already scored and this scoring differs. Enter an amendment with the reason first.")
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    show(out)
    return out


def show(out):
    def pct(x):
        return "      " if x is None else f"{100 * x:6.1f}"

    def span(x):
        return "" if not x else f"[{100 * x[0]:.0f}, {100 * x[1]:.0f}]"

    print(f"{out['set']}: {out['tasks']} tasks in {out['blocks']} blocks")
    print(f"{'arm':44s} {'score':>7s} {'stack%':>6s} {'':>12s} {'ceil%':>6s}  gain over TimesFM [interval]   better/worse")
    for name, a in {**out["arms"], **out["samples"]}.items():
        tag = name + (f" (n={a['tasks']})" if a["tasks"] != out["tasks"] else "")
        print(
            f"{tag:44s} {a['score']:7.4f} {pct(a['share_of_stack_gain'])} {span(a.get('share_of_stack_gain_interval')):>12s} "
            f"{pct(a.get('share_of_fair_ceiling_gain'))}  {a['gain']:+.4f} [{a['interval'][0]:+.4f}, {a['interval'][1]:+.4f}]   {a['better']}/{a['worse']}"
        )
    for label, c in out["comparisons"].items():
        print(f"{label}: {c['gain']:+.4f} [{c['interval'][0]:+.4f}, {c['interval'][1]:+.4f}]")
    for name in (PRIMARY, "own-r7", "true-r7", "pooled-r7"):
        if name in out["counts"]:
            c = out["counts"][name]
            print(name, "questions a task", round(c["questions_per_task"], 2), c["questions_by_kind"], "worse/better after asking", c["worse_after_asking"], c["better_after_asking"])
    print("by round (own texts, share of the stack's gain):", {k: {s: round(100 * v, 1) for s, v in row.items()} for k, row in out["by_round"].items()})


TIME = "about another period, or its time cannot be read"


def human_prepare():
    """Detached inputs for the 80 tasks with no public outcome. No label exists to read."""
    from public.pwd3.prepare import hidden_input

    verify()
    root = ROOTS["human"]
    rows = [r for r in load() if not r.target]
    if len(rows) != 80:
        raise ValueError("Expected 80 tasks without a public outcome")
    save(root / "inputs" / "tasks.json", [{"row": j, "series": hidden_input(r.task)} for j, r in enumerate(rows)])
    save(root / "inputs" / "true.json", [[] for _ in rows])  # there is no person to ask
    print(len(rows), "tasks")


def human_run(record=False):
    frozen = verify()
    root, how = ROOTS["human"], frozen["human_draft"]
    python = sys.executable
    _call([python, "-m", "public.pwd4.pooled", "--root", str(root), *(["--record"] if record else [])], record)
    args = study.command("draft", {**how, "strong_person": False, "answer_tool": True}, root=root, record=record, limit=0.4 if record else None)
    _call(args, record)


def human():
    """Build the draft file and count what the listener did. The file stays local. It is never sent."""
    from public.acquisition.inputs import hidden_series
    from public.acquisition.submission import _files
    from public.submission import METADATA, validate

    verify()
    root = ROOTS["human"]
    records = load()
    rows = [r for r in records if not r.target]
    dest = Path("build/submissions/context-loop-pwd4")
    dest.mkdir(parents=True, exist_ok=True)
    file, meta = _files(dest)
    status, aside, kinds, unused = Counter(), Counter(), Counter(), Counter()
    changed = notes = kept = texts = refused = 0
    clocks = {}
    with file.open("w") as out:
        for j, r in enumerate(rows):
            t = hidden_series(r.task)
            log = read(root / "runs" / "draft" / f"{j}.json")
            x = np.load(root / "runs" / "draft" / f"{j}.npy", allow_pickle=False)
            if x.shape != (2, 100, len(t.future)):
                raise ValueError("Unexpected draft paths")
            moved = int(not np.array_equal(x[0], x[1]))
            changed += moved
            texts += log["texts"]
            notes += log["notes"]
            kept += log["kept"]
            aside.update(log["aside"])
            unused.update(log.get("unused", {}))
            status.update(e["status"] for e in log["events"])
            kinds.update(q["missing"] for q in log["questions"])
            clock = clocks.setdefault(t.frequency, {"tasks": 0, "changed": 0, "notes": 0, "kept": 0, "set_aside_for_time": 0})
            clock["tasks"] += 1
            clock["changed"] += moved
            clock["notes"] += log["notes"]
            clock["kept"] += log["kept"]
            clock["set_aside_for_time"] += log["aside"].get(TIME, 0)
            refused += "refused" in log
            print(json.dumps({"benchmark_id": r.task.id, "samples": x[1].tolist()}, allow_nan=False, separators=(",", ":")), file=out)
    digest = validate(file, records)
    info = {
        **METADATA,
        "method": "Context loop PWD4 / notes through a write tool, a checked record, pooled search, no questions",
        "type": "agentic",
        "base_model": "TimesFM 2.5 200M",
        "notes": "Forecasting only. A stand-in assistant (DeepSeek V4 Flash) files notes from the eighteen texts a search of the "
        "pooled corpus returns. Code reads times and sizes from the copied words, a record joins and votes, and settled events "
        "change the sample paths. No questions are asked: there is no person to answer. No test feedback.",
    }
    save(meta, info)
    summary = {
        "sha256": digest,
        "tasks": len(rows),
        "tasks_changed": changed,
        "texts_read": texts,
        "notes_filed": notes,
        "notes_kept": kept,
        "notes_set_aside": dict(aside.most_common()),
        "notes_set_aside_for_time": aside.get(TIME, 0),
        "claims_on_record_that_feed_no_event": dict(unused.most_common()),
        "events": dict(sorted(status.items())),
        "open_questions_nobody_can_answer": dict(sorted(kinds.items())),
        "by_clock": dict(sorted(clocks.items())),
        "series_the_record_refused": refused,
        "sent": False,
    }
    (HERE / "results" / "final").mkdir(parents=True, exist_ok=True)
    (HERE / "results" / "final" / "draft.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=["freeze", "amend", "prepare", "run", "score", "human-prepare", "human-run", "human"])
    p.add_argument("rest", nargs="*")
    p.add_argument("--set", default="locked", choices=["locked", "development", "rehearsal"])
    p.add_argument("--record", action="store_true")
    p.add_argument("--jobs", type=int, default=4)
    args = p.parse_args()
    if args.step == "freeze":
        freeze()
    elif args.step == "amend":
        amend(*args.rest)
    elif args.step == "prepare":
        prepare(args.set)
    elif args.step == "run":
        run(args.set, args.record, args.jobs, tuple(args.rest))
    elif args.step == "score":
        score(args.set)
    elif args.step == "human-prepare":
        human_prepare()
    elif args.step == "human-run":
        human_run(args.record)
    else:
        human()
