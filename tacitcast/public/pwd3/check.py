"""Integrity checks shared by the draft writer and development evaluator."""

import json
from hashlib import sha256
from pathlib import Path

import numpy as np

from public.acquisition.tracecheck import canonical

from .io import BUILD, HERE, checked, identity, read
from .predict import digest
from .record import stop_at


def verify_fits():
    for line in (HERE / "fits.sha256").read_text().splitlines():
        h, filename = line.split("  ")
        if sha256(Path(filename).read_bytes()).hexdigest() != h:
            raise ValueError(f"Unfrozen parameters in {filename}")


def fingerprint(log):
    return sha256(
        json.dumps(canonical(log), sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def array_hash(x):
    return sha256(np.asarray(x, dtype="<f8").tobytes()).hexdigest()


def verify_record(turns):
    old = []
    for i, turn in enumerate(turns, 1):
        need = {(digest(f), k) for f in old for k in turn["new"]}
        if turn["round"] != i or need != {
            (digest(pair["fact"]), pair["source"]) for pair in turn["comparisons"]
        }:
            raise ValueError("Missing comparisons with accepted evidence")
        for a in turn["comparisons"]:
            if "contradiction" in a["relation"] and not any(
                q["source"] == a["source"] and q["field"] == "confirmation"
                for q in turn["questions"]
            ):
                raise ValueError("Unlogged dispute")
        for d in turn["decisions"]:
            if d["status"] != "accepted":
                continue
            if "removed" in d:
                test = d["comparison"]
                if not (
                    test["ticks"] > 0
                    and test["challenger"] > max(0, test["incumbent"])
                    and d["reason"] == "contradiction and paired replay"
                ):
                    raise ValueError("Missing paired replay")
                for f in d["removed"]:
                    old.remove(f)
            if d["candidate"]["learned"] != i:
                raise ValueError("Wrong provenance")
            old.append(d["candidate"])
        if old != [
            {
                k: v
                for k, v in f.items()
                if k
                not in (
                    "witnesses",
                    "validation_ticks",
                    "replay_gain",
                    "checks",
                    "ticks",
                )
            }
            for f in turn["record"]
        ]:
            raise ValueError("Unlogged evidence change")


def load_run(arm, t, params, i, *, hidden=False):
    path = BUILD / ("draft" if hidden else "runs") / arm
    if any(
        p.is_symlink()
        for p in (path.parent, path, path / f"{i}.json", path / f"{i}.npy")
    ):
        raise ValueError("Linked prediction input")
    log = read(path / f"{i}.json")
    if (log["arm"], log["series"], log["fit"]) != (arm, identity(t), digest(params)):
        raise ValueError("Series, arm or parameter mismatch")
    x = checked(np.load(path / f"{i}.npy", allow_pickle=False), t, 4)
    if len(log["turns"]) != 3 or log["stop"] != stop_at(
        [a["backtest"] for a in log["turns"]]
    ):
        raise ValueError("Incorrect stop")
    if arm not in ("open", "no_record"):
        verify_record(log["turns"])
    return x, log
