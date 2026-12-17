"""Development only. Paired, task-weighted analysis after predictions are complete."""

import argparse
import json
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from math import ceil
from pathlib import Path

import numpy as np

from .evaluate import BUILD, EPS, RESULTS, load, rows, screen, task

DRAWS = 10000
PEOPLE = ("colleague", "oracle")
RECORDS = ("issuer", "pwd4", "restatement", "issuerR", "pwd4R")
REFS = ("stack", "gold")


def effects(d):
    return {
        "gain": float(d.mean()),
        "help": int((d > EPS).sum()),
        "harm": int((d < -EPS).sum()),
        "tie": int((np.abs(d) <= EPS).sum()),
    }


def interval(values):
    return np.percentile(values, [2.5, 97.5]).tolist() if len(values) else []


class Blocks:
    def __init__(self, blocks):
        unique = list(dict.fromkeys(blocks))
        self.cluster = np.array([unique.index(k) for k in blocks])
        self.n = len(unique)
        ids = np.random.default_rng(20261215).integers(self.n, size=(DRAWS, self.n))
        self.counts = np.zeros_like(ids)
        np.add.at(self.counts, (np.arange(DRAWS)[:, None], ids), 1)
        self.sizes = np.bincount(self.cluster)
        self.weights = self.counts @ self.sizes

    def mean(self, d):
        return (self.counts @ np.bincount(self.cluster, weights=d)) / self.weights

    def power(self, d, delta=0.005):
        # Linearized influence of resampling one entire history block for the task-weighted mean.
        centered = np.bincount(self.cluster, weights=d - d.mean()) / self.sizes.mean()
        sd = float(centered.std(ddof=1))
        return {
            "cluster_sd": sd,
            "independent_blocks": ceil((2.801585 * sd / delta) ** 2) if sd else None,
            "active_blocks": len(set(self.cluster[np.abs(d) > EPS].tolist())),
        }


def ratio(gain, reference, boot, refboot):
    positive = refboot > 0
    return {
        "percent": float(100 * gain / reference) if reference > 0 else None,
        "interval": interval(100 * boot[positive] / refboot[positive]),
        "zero": int(np.count_nonzero(refboot == 0)),
        "negative": int(np.count_nonzero(refboot < 0)),
    }


def receipts():
    result = {}
    for path in sorted(Path("public/recordings/pwd6").glob("*/archive.jsonl")):
        data = [json.loads(line)[1] for line in path.read_bytes().splitlines()]
        result[path.parent.name] = {
            "calls": len(data),
            "model": data[0]["model"],
            "usd": str(sum(Decimal(str(r["cost"])) for r in data)),
            **{k: sum(r[k] for r in data) for k in ("prompt_tokens", "completion_tokens", "edits")},
        }
    return result


def tasks():
    folder = BUILD / "comparison"
    for i, row, meta, op in rows():
        losses, changes, digests = task(folder / f"{i}.npz", row, meta)
        for sensitivity in ("restatement", "routed"):
            extra, moved, hashes = task(BUILD / sensitivity / f"{i}.npz", row, meta)
            if hashes["history"] != digests["history"]:
                raise ValueError(f"{sensitivity} changed history")
            losses.update(extra)
            changes.update(moved)
            digests.update(hashes)
        for ref in REFS:
            losses[ref] = meta["scores"][ref]
        path = folder / f"{i}.json"
        log = load(path)
        q = log["colleague"]["target"]["question"]
        if q != log["oracle"]["target"]["question"]:
            raise ValueError("Question differs across people")
        if (
            abs(
                losses["pwd4_listen"]
                - load(Path("public/pwd5/results/tasks.json"))[i]["scores"]["thin0_support2"]
            )
            > EPS
        ):
            raise ValueError("Frozen listener changed")
        exchanges = {}
        for p in PEOPLE:
            data = log[p]
            if q["id"] == "general" and data["ordinary"] != data["target"]:
                raise ValueError("Changed fallback")
            for m in RECORDS[:2]:
                if data["records"][m + "_both"]["reply_id"] != data["ordinary"]["reply_id"]:
                    raise ValueError("Ordinary reply was not reused")
            exchanges[p] = {}
            for a in ("ordinary", "target"):
                chat = data[a]
                exchanges[p][a] = {
                    "words": len(chat["words"].split()),
                    "truncated": chat["truncated"],
                    "bad": chat["invalid"] or chat["bad_relay"],
                    "invalid_edit": not data["direct_" + a]["valid"],
                    "reply": chat["reply_id"],
                    "relay": chat["relay_id"],
                    "direct": data["direct_" + a]["id"],
                }
        yield {
            "row": i,
            "block": meta["block"],
            "scores": losses,
            "changed": changes,
            "paths": digests,
            "eligible": {k: v["eligible"] for k, v in op.items()},
            "question": q.get("missing", "fallback"),
            "trace": sha256(path.read_bytes()).hexdigest(),
            "exchanges": exchanges,
        }


def describe(data):
    blocks = Blocks([tuple(r["block"]) for r in data])
    if len(data) != 133 or blocks.n != 57:
        raise ValueError("Unexpected rotation")
    values = {k: np.array([r["scores"][k] for r in data]) for k in data[0]["scores"]}
    base = values["history"]
    out = {
        "population": "Dr-CiK development",
        "tasks": len(data),
        "blocks": blocks.n,
        "arms": {},
        "contrasts": {},
        "specific": dict(Counter(r["question"] for r in data)),
        "receipts": receipts(),
        "communication": {},
    }
    b = {k: blocks.mean(base - v) for k, v in values.items()}
    for k, v in values.items():
        d = base - v
        info = {"loss": float(v.mean()), **effects(d), "interval": interval(b[k])}
        if k not in REFS:
            who = k.split("_")[0] if k.split("_")[0] in PEOPLE else "listener"
            eligible = np.array([r["eligible"][who] for r in data])
            changed = np.array([r["changed"][k] for r in data])
            info.update(
                changes=int(changed.sum()),
                eligible=int(eligible.sum()),
                used=int((eligible & changed).sum()),
                questions=int(who in PEOPLE),
            )
        for ref in REFS:
            info[ref] = ratio(d.mean(), (base - values[ref]).mean(), b[k], b[ref])
        out["arms"][k] = info

    def compare(a, z):
        d = values[a] - values[z]
        out["contrasts"][a + " vs " + z] = {
            **effects(d),
            "interval": interval(b[z] - b[a]),
            "wins": np.flatnonzero(d > EPS).tolist(),
            "losses": np.flatnonzero(d < -EPS).tolist(),
            **blocks.power(d),
        }

    for p in PEOPLE:
        for a in ("ordinary", "target"):
            chat = [r["exchanges"][p][a] for r in data]
            out["communication"][p + "_" + a] = {
                k: sum(r[k] for r in chat) for k in ("words", "truncated", "bad", "invalid_edit")
            }
        for reader in RECORDS:
            prefix = p + "_" + reader + "_"
            for a, z in (
                ("ordinary", "target"),
                ("ordinary", "both"),
                ("both", "target"),
            ):
                compare(prefix + a, prefix + z)
            for a in ("ordinary", "target"):
                compare(prefix + a, p + "_direct_" + a)
        compare(p + "_direct_ordinary", p + "_direct_target")
        for a in ("ordinary", "both", "target"):
            compare(p + "_pwd4_" + a, p + "_issuer_" + a)
    return out


def main(write=False):
    data = list(tasks())
    summary = describe(data)
    summary["coverage"] = {k: screen(k) for k in ("strict", "thin1", "thin2")}
    native = load(BUILD / "native.json")
    summary["native"] = native
    for name, value in (("summary", summary), ("tasks", data)):
        file = RESULTS / f"{name}.json"
        contents = json.dumps(value, sort_keys=True, allow_nan=False, indent=2) + "\n"
        if write:
            RESULTS.mkdir(exist_ok=True)
            file.write_text(contents)
        elif file.read_text() != contents:
            raise ValueError(f"{name} changed")
    print("Dr-CiK development", len(data), "tasks", summary["receipts"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--write", action="store_true")
    main(**vars(p.parse_args()))
