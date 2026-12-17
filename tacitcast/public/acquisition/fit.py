"""Offline design-only training. No entry point accepts a different split or labels."""

import argparse
import json
import re
from collections import defaultdict
from datetime import datetime
from hashlib import sha256
from pathlib import Path

import numpy as np

from loop.detect import diagnose, probability
from public.data import cohort, group
from public.metrics import score

from .clients import Numerical, Reader
from .inputs import BUILD, project

FILE = Path(__file__).with_name("policies.json")
ALPHA = 0.25
LEVELS = (0, 11, 22, 43)


def order(rows):
    by = defaultdict(list)
    for i, r in enumerate(rows):
        by[group(r.task)].append(i)
    return sorted(
        by.values(),
        key=lambda ids: sha256(
            ("loop/1731/" + ",".join(rows[i].task.id for i in ids)).encode()
        ).hexdigest(),
    )


def historical(t, evidence, fold):
    """Weak audit label: any dated distortion intersecting a scored segment.

    A time-free report cannot label any specific window. Only use non-background
    evidence. This proxy can be wrong, especially on repeated and linked events.
    """
    text = " ".join(s.text for s in evidence[1:])
    if not re.search(
        r"unrelia|malfunction|calibration|maintenance|glitch|error|bug|noisy|spike|deadline|higher than normal|unreasonable|offline|outdated|incorrect|distort|ren+ovation",
        text,
        re.IGNORECASE,
    ):
        return False
    first, last = t.past[fold.start], t.past[fold.end - 1]
    matches = re.finditer(r"\d{4}-\d\d-\d\d(?:[ T]\d\d:\d\d:\d\d)?", text)
    stamps = [(m.start(), m.end(), str(datetime.fromisoformat(m[0]))) for m in matches]
    for j, (_, end, stamp) in enumerate(stamps):
        if first <= stamp <= last:
            return True
        if (
            j + 1 < len(stamps)
            and stamp <= last
            and stamps[j + 1][2] >= first
            and re.fullmatch(
                r"\s*(?:to|through|until|and|–)\s*",
                text[end : stamps[j + 1][0]],
                re.IGNORECASE,
            )
        ):
            return True
        if (
            stamp < first
            and re.search(r"calibration|periodically", text, re.IGNORECASE)
            and stamp >= t.past[0]
        ):
            return True
    return False


def weights(examples):
    """Agreement weighting with a redundancy penalty and labelled reliability check."""
    x = np.array([v for v, _ in examples], float)
    y = np.array([v for _, v in examples])
    out = []
    for col in x.T:
        observed = np.isfinite(col)
        if not observed.any():
            out.append(1.0)
            continue
        votes = col[observed] >= 0.5
        a = x[observed]
        agreement = np.nanmean(
            np.where(np.isfinite(a), (a >= 0.5) == votes[:, None], np.nan)
        )
        # Downweight near-duplicates. Never infer independence from a majority.
        redundancy = sum(np.array_equal(col, c, equal_nan=True) for c in x.T)
        truth = y[observed]
        accuracy = np.mean(
            [
                (1 + np.sum((votes == b) & (truth == b))) / (2 + np.sum(truth == b))
                for b in (True, False)
            ]
        )
        out.append(float((0.5 + agreement) * max(0.05, accuracy - 0.4) / redundancy))
    return out


def risk_cut(blocks, alpha=ALPHA):
    """Monotone block loss = fraction of tasks with any false historical card."""
    if not blocks:
        return 1.0
    for cut in sorted({0.0, 1.0, *(v for block in blocks for v in block)}):
        loss = sum(sum(v > cut for v in b) / len(b) for b in blocks)
        if (1 + loss) / (1 + len(blocks)) <= alpha:
            return float(cut)
    return 1.0


def detectors(rows):
    model = Numerical()
    blocks = order(rows)
    examples = []
    for r in rows:
        t = project(r.task)
        folds = diagnose(t, model, Reader())[0]
        examples.append([(f.votes, historical(t, r.evidence, f)) for f in folds])
    result = {}
    for n in LEVELS:
        # Fixed assignment by block rank. Prefix fits are nested; no calibration
        # labels inform any weight in the same or a larger prefix.
        fit = [b for j, b in enumerate(blocks[:n]) if j % 3 != 0]
        calibration = blocks[:n:3]
        w = (
            weights([row for b in fit for i in b for row in examples[i]])
            if fit
            else [1.0] * 6
        )

        def negatives(i, ai, w=w):
            return max(
                [0.0]
                + [v[-1] if ai else probability(v, w) for v, y in examples[i] if not y]
            )

        def cut(ai, calibration=calibration, n=n, negatives=negatives):
            return (
                risk_cut([[negatives(i, ai) for i in b] for b in calibration])
                if n
                else 0.6
            )

        result[str(n)] = {
            "weights": w,
            "cut": cut(False),
            "ai_cut": cut(True),
            "fit_blocks": len(fit),
            "cal_blocks": len(calibration),
            "tasks": sum(map(len, blocks[:n])),
            "trust": {},
            "theta": [],
        }
    return result


def bandit(questions):
    """Fit a ridge correction to the value prior using logged randomized actions."""
    if not questions:
        return []
    x = np.array([q["features"] for q in questions])
    y = np.array([np.clip(q["reward"], -0.5, 0.5) - q["predicted"] for q in questions])
    w = np.array(
        [min(5.0, 1.0 / (q["probability"] * len(q["choices"]))) for q in questions]
    )
    return (
        np.linalg.solve((x.T * w) @ x + 8 * np.eye(x.shape[1]), (x.T * w) @ y)
        .round(10)
        .tolist()
    )


def fit(rows, initial):
    blocks = order(rows)
    root = BUILD / "fit"
    diagnostics = {}
    for n in LEVELS[1:]:
        questions = []
        results = defaultdict(list)
        for b in blocks[:n]:
            grouped = defaultdict(list)
            for i in b:
                # Frozen untrained rollouts for every prefix. No use of the
                # all-design detector, even when a short prefix is evaluated.
                for arm in ("learn0", "ask0"):
                    path = root / f"{arm}-{i}.json"
                    rounds = json.loads(path.read_text())["rounds"]
                    questions.extend(a["question"] for a in rounds if a["question"])
                    if not rounds:
                        continue
                    a = rounds[-1]
                    x = np.load(path.with_suffix(".npy"), allow_pickle=False)
                    change = (
                        score(x[0], rows[i].target)["sCRPS"]
                        - score(x[-1], rows[i].target)["sCRPS"]
                    )
                    if abs(change) < 1e-8:
                        continue
                    keys = set()
                    for op in a["operations"]:
                        if op["status"] != "applied":
                            continue
                        e = op["effect"]
                        keys.update(
                            ("kind/" + e["kind"], "job/" + a["owners"][e["source"]])
                        )
                    for k in sorted(keys):
                        grouped[k].append(change)
            for k, values in grouped.items():
                results[k].append(float(np.mean(values)))
        # Count each history block once per class. Prior of four successes,
        # no penalty in unseen classes. Negative results shrink toward history.
        trust = {
            k: round((4 + sum(v > 0 for v in values)) / (4 + len(values)), 8)
            for k, values in sorted(results.items())
        }
        initial[str(n)].update(theta=bandit(questions), trust=trust)
        diagnostics[n] = {
            "questions": len(questions),
            "positive": sum(q["reward"] > 0 for q in questions),
            "trust_blocks": dict(results),
        }
    return initial, diagnostics


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--detectors", action="store_true")
    p.add_argument("--freeze", action="store_true")
    args = p.parse_args()
    rows = cohort()
    base = detectors(rows)
    if args.detectors:
        (BUILD / "initial.json").write_text(json.dumps(base, indent=2) + "\n")
    else:
        fitted, diagnostics = fit(rows, base)
        (BUILD / "fit.json").write_text(json.dumps(diagnostics, indent=2) + "\n")
        if args.freeze:
            with FILE.open("x") as f:
                f.write(json.dumps(fitted, indent=2) + "\n")
        elif fitted != json.loads(FILE.read_text()):
            raise ValueError("Design parameters differ from freeze")
        print(json.dumps(diagnostics, indent=2))
