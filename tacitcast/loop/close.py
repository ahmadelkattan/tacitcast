"""Replay on observed history before accepting a proposed distortion."""

from dataclasses import asdict

import numpy as np

from effects import adjust, check

from .detect import crps, origins
from .extract import canonical, scope


def agrees(t, e):
    """Reject explicit past claims contradicted by readings, including signed drift."""
    if e.kind != "correction":
        return True
    y = np.array(t.history)
    ids = np.asarray(scope(t, e), int)
    rest = np.delete(y, ids)
    if not len(ids) or not np.isfinite(rest).any():
        return False
    # Censoring most of a series from a single alleged outage can leave
    # almost no baseline. Demand a measured rate or independent normal tail.
    if e.shape == "flat" and len(ids) > len(y) // 2 and ids[-1] == len(y) - 1:
        return False
    use = y[ids]
    if e.shape == "drift":
        drift = (
            e.value * (1 if e.direction == "up" else -1) * np.arange(1, len(ids) + 1)
        )
        return bool(
            np.nanmedian(abs(use - drift - np.nanmedian(rest)))
            < np.nanmedian(abs(use - np.nanmedian(rest)))
        )
    text = (e.quote + " " + e.window.quote).lower()
    if any(w in text for w in ("zero readings", "no withdrawals", "recorded zero")):
        return bool(np.mean(use == 0) >= 0.75)
    if any(
        w in text for w in ("higher than normal", "increased significantly", "spike")
    ):
        return bool(np.nanmax(use) > np.nanmedian(rest))
    if "lower than normal" in text:
        return bool(np.nanmedian(use) < np.nanmedian(rest))
    return bool(
        np.nanstd(use) > 0.25 * np.nanstd(rest)
        or abs(np.nanmedian(use) - np.nanmedian(rest)) > 0.5 * np.nanstd(rest)
    )


def repair(t, corrections, until):
    """Truncate first. Linear interpolation cannot borrow from a replay validation slice."""
    h = np.array(t.history[:until], float)
    masked = np.zeros(until, bool)
    for e in corrections:
        ids = np.asarray([i for i in scope(t, e) if i < until], int)
        if not len(ids):
            continue
        if e.shape == "drift":
            if not (np.diff(ids) == 1).all() or t.past[ids[0]].replace(
                "T", " "
            ) != e.window.start.replace("T", " "):
                raise ValueError("Missing drift origin")
            h[ids] -= (
                (1 if e.direction == "up" else -1)
                * e.value
                * np.arange(1, len(ids) + 1)
            )
        else:
            masked[ids] = True
    donors = np.flatnonzero(~masked & np.isfinite(h))
    if not len(donors):
        raise ValueError("No historical donors")
    if not masked.any():
        return h
    h[masked] = np.interp(np.flatnonzero(masked), donors, h[donors])
    return h[donors[0] :]


def replay(t, corrections, model):
    """Compare prefixes only on untreated observed ticks. No evidence of harm if untestable."""
    if not corrections:
        return 0.0, 0
    affected = {i for e in corrections for i in scope(t, e)}
    differences = []
    for a, b in origins(t):
        if not any(i < a for i in affected):
            continue
        y = np.asarray(t.history[a:b])
        valid = np.array([i not in affected for i in range(a, b)]) & np.isfinite(y)
        if not valid.any():
            continue
        try:
            clean = repair(t, corrections, a)
        except ValueError:
            continue
        x = model(t.history[:a], b - a)
        new = model(clean, b - a)
        delta = (crps(x, y) - crps(new, y))[valid]
        scale = max(float(np.nanmean(np.abs(t.history[:a]))), 1e-8)
        differences.extend(delta / scale)
    return (float(np.mean(differences)), len(differences)) if differences else (0.0, 0)


def apply(t, sources, proposals, model, *, history=True, validate=True):
    """Adapter compatible with the shared Effect and stack's linear repair."""
    texts = {s.id: canonical(s.text) for s in sources}
    used = {True: set(), False: set()}
    masks, forward, audit = [], [], []
    for e in proposals:
        entry = {"effect": asdict(e), "status": "rejected"}
        audit.append(entry)
        try:
            if e.tier != "stated":
                raise ValueError("Unconfirmed")
            check(e, texts, frequency=t.frequency)
            ids = scope(t, e)
            past = e.kind == "correction"
            if not ids or used[past].intersection(ids):
                raise ValueError("Empty or conflicting")
            if past:
                if history and not agrees(t, e):
                    raise ValueError("History contradicts claim")
                repair(t, masks + [e], len(t.history))
                masks.append(e)
            else:
                forward.append((e, ids))
            entry.update(status="applied", steps=ids)
            used[past].update(ids)
        except (ValueError, TypeError, OverflowError) as err:
            entry["reason"] = str(err)
    gain, n = replay(t, masks, model) if validate else (0.0, 0)
    if gain < 0:
        masks = []
        for a in audit:
            if a["effect"]["kind"] == "correction" and a["status"] == "applied":
                a.update(status="rejected", reason="Replay loss")
    paths = model(repair(t, masks, len(t.history)), len(t.future))
    for e, ids in forward:
        use = np.zeros(len(t.future), bool)
        use[list(ids)] = True
        paths = adjust(paths, use, e)
    return paths, {"operations": audit, "replay_gain": gain, "validation_ticks": n}


def shrink(base, x, operations, trust, owners):
    """Partial pooling by effect type and source class. Identity with no evidence."""
    values = []
    for op in operations:
        if op["status"] != "applied":
            continue
        e = op["effect"]
        values.append(
            trust.get("kind/" + e["kind"], 1.0)
            * trust.get("job/" + owners.get(e["source"], ""), 1.0)
        )
    w = float(min(values, default=1.0))
    return (x if w == 1 else base + w * (x - base)), w
