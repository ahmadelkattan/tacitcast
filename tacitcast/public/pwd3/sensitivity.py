"""Post hoc scale checks on the already frozen record. Never used for the draft."""

import re

import numpy as np

from effects import Effect, Window, resolve
from loop.close import repair
from public.acquisition.inputs import project
from public.metrics import paired, score

from .check import array_hash
from .io import BUILD, Model, checked, read, save
from .prepare import development


def unscaled(effect, t):
    """A normalized level needs an explicitly matching series scale or a conversion."""
    if effect["unit"] != "level" or effect["value"] is None:
        return False
    scale = re.compile(
        r"\b(?:normali[sz]ed|standardi[sz]ed|z[- ]?score)\b", re.IGNORECASE
    )
    text = effect["witnesses"][0]["quote"]
    return bool(scale.search(text) and not scale.search(t.description))


def veto(t, log, x, model):
    """Undo disjoint absolute levels with unsupported scale or incompatible past overlap."""
    result = x.copy()
    reasons = []
    for i, turn in enumerate(log["turns"], 1):
        for f in turn["record"]:
            if f["unit"] != "level" or f["value"] is None:
                continue
            mask = resolve(Window(**f["window"]), t.past, t.past[-1])
            past = np.asarray(t.history)[mask]
            # A constant spanning issue must lie within the observed overlap's range.
            if unscaled(f, t):
                cause = "scale"
            elif np.isfinite(past).any() and not np.nanmin(past) <= f[
                "value"
            ] <= np.nanmax(past):
                cause = "past range"
            else:
                continue
            corrections = [
                Effect(
                    "correction",
                    old["source"],
                    old["witnesses"][0]["quote"],
                    Window(**old["window"]),
                    unit=old["unit"],
                    shape=old["shape"],
                    direction=old["direction"],
                    value=old["value"],
                )
                for old in turn["record"]
                if old["kind"] == "correction"
            ]
            base = (
                model(repair(t, corrections, len(t.history)), len(t.future))
                if corrections
                else x[0]
            )
            reasons.append((i, cause))
            result[i][:, f["ticks"]] = base[:, f["ticks"]]
    return result, reasons


def build():
    rows, meta = development()
    blocks = [m["block"] for m in meta]
    model = Model()
    data = {}
    for arm in ("documents", "chat"):
        details = []
        for i, r in enumerate(rows):
            t = project(r.task)
            root = BUILD / "runs" / arm
            log = read(root / f"{i}.json")
            x = checked(np.load(root / f"{i}.npy", allow_pickle=False), t, 4)
            new, reasons = veto(t, log, x, model)
            chosen = log["stop"]
            alt = BUILD / "challenge" / arm
            series = checked(np.load(alt / f"{i}.npy", allow_pickle=False), t, 4)
            if not np.array_equal(series[0], x[0]):
                raise ValueError("Floor mismatch")
            details.append(
                {
                    "id": r.task.id,
                    "hash": array_hash(series),
                    "reasons": reasons,
                    "frozen": score(x[chosen], r.target)["sCRPS"],
                    "veto": score(new[chosen], r.target)["sCRPS"],
                    "alternative": [score(v, r.target)["sCRPS"] for v in series],
                }
            )
        vals = np.asarray([a["alternative"] for a in details])
        frozen = np.asarray([a["frozen"] for a in details])
        vetoed = np.asarray([a["veto"] for a in details])
        data[arm] = {
            "tasks": details,
            "replay_only": vals.mean(0).tolist(),
            "veto_mean": float(vetoed.mean()),
            "veto_gain": paired(blocks, frozen, vetoed),
            "replay_gain": paired(blocks, frozen, vals[:, -1]),
        }
        print(
            arm, vals.mean(0), vetoed.mean(), [a["id"] for a in details if a["reasons"]]
        )
    save(BUILD / "exploratory.json", data)


if __name__ == "__main__":
    build()
