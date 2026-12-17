"""Evaluator side. Fit only on training blocks, export only coefficients to workers."""

import json
from hashlib import sha256

import numpy as np

from loop.extract import canonical
from public.acquisition.analysis import roles_for
from public.acquisition.inputs import project

from .folds import assignment
from .io import BUILD, identity, read, save
from .people import _AMOUNT, _CONFIRM, _STAMP, _TIME, features
from .prepare import development


def fit(rows):
    """Fixed ridge penalty, unpenalized intercept. Rows are (features, binary response, mass)."""
    X, y, w = zip(*rows, strict=True)
    X = np.column_stack([np.ones(len(y)), np.asarray(X, float)])
    w = np.asarray(w)
    theta = np.zeros(X.shape[1])
    ridge = np.diag([0.0] + [4.0] * (len(theta) - 1))
    for _ in range(30):
        p = 1 / (1 + np.exp(-np.clip(X @ theta, -40, 40)))
        h = (X.T * (w * p * (1 - p))) @ X + ridge
        step = np.linalg.solve(h, X.T @ (w * (p - y)) + ridge @ theta)
        theta -= step
        if np.max(abs(step)) < 1e-10:
            break
    return theta.round(8).tolist()


def train(example_sets, blocks, holdout):
    if len(blocks) != len(example_sets) or holdout not in (*range(5), None):
        raise ValueError("Check partitions")
    train_ids = [i for i, b in enumerate(blocks) if b[0] != holdout]
    if not train_ids or (holdout is not None and len(train_ids) == len(blocks)):
        raise ValueError("Missing partition")
    params = {}
    stats = {}
    for name in ("verifier", "routing"):
        examples = [x for i in train_ids for x in example_sets[i][name]]
        params[name] = fit(examples)
        stats[name] = {
            "n": len(examples),
            "positives": sum(int(x[1]) for x in examples),
        }
    return params, {"train": train_ids, **stats}


def routing(t, mapping, expected, pool, topic):
    result = []
    for person, entry in mapping.items():
        job = entry["job"]
        text = "\n".join(canonical(pool[k]) for k in entry["keys"])
        for field, cue in (
            ("date", _TIME.search(text) or _STAMP.search(text)),
            ("size", _AMOUNT.search(text)),
            ("confirmation", _CONFIRM.search(text)),
        ):
            # Directly supervise an answerability proxy. No outcome optimization.
            result.append(
                (
                    features(t, field, topic, job)[1:],
                    bool(cue and expected[person]),
                    1.0,
                )
            )
    return result


def build():
    rows, _ = development()
    mapping = assignment(rows)
    roles = roles_for(rows)
    people = read(BUILD / "people.json")
    expected = read(BUILD / "labels" / "people.json")
    pool = read(BUILD.parent / "loop" / "pool.json")
    examples = []
    for i, r in enumerate(rows):
        t = project(r.task)
        ex = read(BUILD / "examples" / f"{i}.json")
        if ex["input"] != identity(t):
            raise ValueError("Misaligned features")
        doc = []
        for item in ex["rows"]:
            truth = roles.get((r.task.id, item["key"])) == "supporting"
            doc.extend((x, truth, 1 / len(item["x"])) for x in item["x"])
        ask = routing(t, people[i], expected[i], pool, ex["topics"][0])
        examples.append({"verifier": doc, "routing": ask})
    splits = [mapping[r.task.id] for r in rows]
    configs = []
    audits = []
    for fold in [*range(5), None]:
        params, stats = train(examples, splits, fold)
        audits.append(
            dict(
                stats,
                held=fold,
                digest=sha256(json.dumps(params, sort_keys=True).encode()).hexdigest(),
            )
        )
        configs.append(params)
    save(BUILD / "training" / "audit.json", audits)
    save(BUILD / "weights.json", [configs[f] for f, _ in splits])
    save(BUILD / "final.json", configs[-1])
    print(
        "Fits by excluded fold, then all blocks",
        [(len(x["train"]), x["verifier"], x["routing"]) for x in audits],
    )


if __name__ == "__main__":
    build()
