"""Development only. Join completed predictions to measurements in a separate process."""

import argparse
import json
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
from pathlib import Path

import numpy as np

from public.metrics import score
from public.pwd4.io import read
from public.pwd4.judge import development

from .collect import DRAWS, STYLES, file, jobs
from .replay import manifest, verify
from .review import intake
from .tape import BUILD, ROOT, Tape

HERE = Path(__file__).parent
RESULTS = HERE / "results"


def summarize(rows, indices, values):
    """Ratio of paired sums. Quantify denominator concentration by omitting one history block."""
    base = np.array([rows[i][2]["scores"]["timesfm"] for i in indices])
    stack = np.array([rows[i][2]["scores"]["stack"] for i in indices])
    blocks = [tuple(rows[i][2]["block"]) for i in indices]
    gain = base - stack
    out = {
        "tasks": len(indices),
        "blocks": len(set(blocks)),
        "baseline": float(base.mean()),
        "stack": float(stack.mean()),
        "reference_gain": float(gain.sum()),
        "arms": {},
    }
    for name, x in values.items():
        diff = base - np.array(x)
        if diff.shape != gain.shape or not np.isfinite(diff).all():
            raise ValueError("Incomplete pairing")
        leave = []
        for omit in sorted(set(blocks)):
            mask = np.array([b != omit for b in blocks])
            if gain[mask].sum() > 0:
                leave.append(float(100 * diff[mask].sum() / gain[mask].sum()))
        out["arms"][name] = {
            "score": float(np.mean(x)),
            "share": float(100 * diff.sum() / gain.sum()) if gain.sum() > 0 else None,
            "better": int((diff > 1e-8).sum()),
            "worse": int((diff < -1e-8).sum()),
            "leave_one_block_range": [min(leave), max(leave)] if leave else [],
            "omissions_without_positive_gain": len(set(blocks)) - len(leave),
        }
    return out


def paired(rows, indices, values, a, b):
    """Descriptive paired block bootstrap. Draw histories, retaining all siblings."""
    groups = defaultdict(lambda: np.zeros(2))
    for j, i in enumerate(indices):
        m = rows[i][2]
        groups[tuple(m["block"])] += np.array(
            [values[b][j] - values[a][j], m["scores"]["timesfm"] - m["scores"]["stack"]]
        )
    pairs = np.array(list(groups.values()))
    rng = np.random.default_rng(814)
    res = pairs[rng.integers(len(pairs), size=(10000, len(pairs)))].sum(axis=1)
    positive = res[:, 1] > 0
    return {
        "points": float(100 * pairs[:, 0].sum() / pairs[:, 1].sum()) if pairs[:, 1].sum() > 0 else None,
        "interval": np.percentile(100 * res[positive, 0] / res[positive, 1], [2.5, 97.5]).tolist()
        if positive.any()
        else [],
        "discarded": int((~positive).sum()),
    }


def task_scores(path, row):
    with np.load(path, allow_pickle=False) as data:
        return {k: float(score(data[k], row.target)["sCRPS"]) for k in data.files}


def questions(rows):
    by_row = []
    for i, (_, r, m) in enumerate(rows):
        values = task_scores(BUILD / "listen" / f"{i}.npz", r)
        if not np.isclose(values["history"], m["scores"]["timesfm"], atol=1e-8, rtol=0):
            raise ValueError("Inputs do not align with reference")
        for thin in ("thin1", "thin2"):
            control = task_scores(BUILD / thin / f"{i}.npz", r)
            values.update({k: v for k, v in control.items() if k.startswith(thin)})
        values.update(task_scores(BUILD / "oracle" / f"{i}.npz", r))
        log = read(BUILD / "oracle" / f"{i}.json")
        by_row.append(
            {"index": i, "block": m["block"], "stack": m["scores"]["stack"], "asked": log["targeted"], "scores": values}
        )
    out = {}
    for cohort, ids in (("all", list(range(len(rows)))), ("dated", read(BUILD / "inputs/eligible.json"))):
        names = [
            "listen",
            *(
                f"{mode}_{arm}"
                for mode in (["full"] if cohort == "all" else ["full", "slice"])
                for arm in ("loop", "both", "general")
            ),
        ]
        if cohort == "all":
            names.extend(f"thin{k}_support{t}" for k in range(3) for t in (1, 2))
        series = {name: [by_row[i]["scores"][name] for i in ids] for name in names}
        table = summarize(rows, ids, series)
        table["specific"] = sum(by_row[i]["asked"] for i in ids)
        table["contrasts"] = {}
        for mode in ["full"] if cohort == "all" else ["full", "slice"]:
            for a, b in (("loop", "general"), ("loop", "both"), ("both", "general")):
                table["contrasts"][f"{mode}_{a}_minus_{b}"] = paired(rows, ids, series, f"{mode}_{a}", f"{mode}_{b}")
        out[cohort] = table
    return out, by_row


def ratios(counts):
    return {
        "counts": dict(counts),
        "recall": counts["hits"] / max(1, counts["available"]),
        "precision": counts["hits"] / max(1, counts["filed"]),
        "note_precision": counts["relevant_notes"] / max(1, counts["notes"]),
        "keep_precision": counts["relevant_kept"] / counts["keep"] if counts["keep"] else None,
    }


def cards(rows):
    requests = read(BUILD / "inputs/cards.json")
    ids = [r["i"] for r in requests]
    truth = read(Path("build/pwd4/inputs/known.json"))
    all_rows = []
    outcomes = defaultdict(list)
    counts = defaultdict(Counter)
    draws = defaultdict(list)
    for r in requests:
        i = r["i"]
        yes = set(truth[i])
        for name, style, draw in product(r["cards"], STYLES, DRAWS):
            tag = f"{i}-{name}-{style}-{draw}"
            log = read(BUILD / "review" / f"{tag}.json")
            notes = log["notes"]
            filed = {n["origin"] for n in notes}
            draws[i, name, style].append(filed)
            scores = task_scores(BUILD / "review" / f"{tag}.npz", rows[i][1])
            c = Counter(n["decision"] for n in notes)
            c.update(
                available=len(yes),
                texts=len(r["keys"]),
                filed=len(filed),
                hits=len(yes & filed),
                notes=len(notes),
                relevant_notes=sum(n["origin"] in yes for n in notes),
                relevant_kept=sum(n["origin"] in yes and n["decision"] == "keep" for n in notes),
                unread=log["unread"],
                empty=log["empty"],
            )
            counts[name].update(c)
            counts[name + "_" + style].update(c)
            for k, v in scores.items():
                outcomes[i, name, k].append(v)
                outcomes[i, name + "_" + style, k].append(v)
            all_rows.append(
                {
                    "index": i,
                    "fold": r["fold"],
                    "name": name,
                    "style": style,
                    "draw": draw,
                    "counts": dict(c),
                    "scores": scores,
                }
            )
    for (_, name, style), reps in draws.items():
        flips = len(set.union(*reps) - set.intersection(*reps))
        for key in (name, name + "_" + style):
            counts[key].update(flips=flips)
    values = {
        name + "_" + k: [float(np.mean(outcomes[i, name, k])) for i in ids]
        for name in counts
        for k in ("previous", "review")
    }
    result = summarize(rows, ids, values)
    result["filings"] = {k: ratios(c) for k, c in counts.items()}
    result["contrasts"] = {}
    for a, b in (
        ("diagnostic_review", "base_review"),
        ("better_review", "base_review"),
        ("diagnostic_previous", "base_previous"),
        ("better_previous", "base_previous"),
        ("base_review", "base_previous"),
        ("better_review", "better_previous"),
    ):
        result["contrasts"][a + "_minus_" + b] = paired(rows, ids, values, a, b)
    return result, all_rows


def native():
    rows = read(BUILD / "inputs/cards.json")
    truth = read(Path("build/pwd4/inputs/known.json"))
    pool = read(Path("build/loop/pool.json"))
    counts = Counter()
    tape = Tape()
    for r, k, c, s, d in jobs(rows, True):
        reply = file(tape, pool[k], k, r["cards"][c], s, d, True)
        notes, unread = intake(reply, k)
        ok = k in truth[r["i"]]
        counts.update(
            texts=1,
            available=int(ok),
            filed=int(bool(notes)),
            hits=int(ok and bool(notes)),
            notes=len(notes),
            relevant_notes=len(notes) * int(ok),
            unread=unread,
        )
    return ratios(counts)


def receipts():
    out = {}
    for path in sorted(ROOT.rglob("archive.jsonl")):
        calls = [json.loads(line)[1] for line in path.read_bytes().splitlines()]
        out[path.parent.name] = {
            "model": calls[0]["model"],
            "calls": len(calls),
            **{k: sum(c[k] for c in calls) for k in ("prompt_tokens", "completion_tokens", "cost", "edits")},
        }
    return out


def digests():
    """Bind all paths by value (ZIP metadata varies) and the human-readable trace of each run."""
    out = {}
    for folder in ("listen", "thin1", "thin2", "draft", "review", "oracle"):
        for path in sorted((BUILD / folder).glob("*.npz")):
            key = path.relative_to(BUILD).as_posix()
            with np.load(path, allow_pickle=False) as data:
                out[key] = {k: sha256(np.asarray(data[k], dtype="<f8").tobytes()).hexdigest() for k in data.files}
            out[key]["trace"] = sha256(path.with_suffix(".json").read_bytes()).hexdigest()
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rows = development()
    if len(rows) != 133:
        raise ValueError("Wrong task split")
    oracle, by_row = questions(rows)
    review, draws = cards(rows)
    summary = {
        "development": oracle,
        "cards": review,
        "draft": read(BUILD / "draft-summary.json"),
        "native": native(),
        "receipts": receipts(),
    }
    RESULTS.mkdir(exist_ok=True)
    for name, data in (("summary", summary), ("tasks", by_row), ("draws", draws), ("digests", digests())):
        dest = RESULTS / f"{name}.json"
        text = json.dumps(data, sort_keys=True, allow_nan=False, indent=2) + "\n"
        if args.check:
            if text != dest.read_text():
                raise ValueError(f"{name} did not reproduce")
        else:
            dest.write_text(text)
    if args.check:
        verify()
    else:
        (ROOT / "SHA256SUMS").write_text(manifest())
    print("Development only", len(rows), len(draws), "draws", Tape().spent)


if __name__ == "__main__":
    main()
