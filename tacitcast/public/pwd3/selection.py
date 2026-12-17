"""Privileged diagnostics only. Freeze the search trajectory, re-read its last kept pile."""

import argparse
import re
from dataclasses import replace

import numpy as np

from effects import check
from loop.close import apply, shrink
from loop.extract import _bind, bind, canonical, extract, letter, vote
from loop.policy import corroborated
from loop.types import Source
from loop.verify import confirmed_rate, scope_error
from public.acquisition.people import role

from .io import (
    BUILD,
    Budget,
    Client,
    Model,
    batch,
    checked,
    guard,
    parse,
    read,
    receipt,
    save,
    series,
)


def nonclock(row):
    return (
        row.get("kind"),
        row.get("unit", "level"),
        row.get("value"),
        row.get("upper"),
        row.get("direction"),
        row.get("shape", "flat"),
    )


def retime(t, src, calls, windows):
    """Keep actual draws, repairs and sizes. Supply a window only for a unique non-clock match."""
    by = {letter(i): Source(s.id, canonical(s.text)) for i, s in enumerate(src)}
    ballots, extra = [], {}
    matches = 0
    for stage, key, _ in calls:
        one = []
        raw = parse(receipt(stage, key)["text"]).get("effects")
        if isinstance(raw, list) and len(raw) <= 6:
            for row in raw:
                if not isinstance(row, dict):
                    continue
                choices = [
                    item["window"]
                    for item in windows
                    if nonclock(row) == nonclock(item)
                ]
                try:
                    if (
                        len(choices) == 1
                        and choices[0]["quote"]
                        and isinstance(row.get("window"), dict)
                    ):
                        # Keep the original timing pointer (including same-document
                        # corroboration rules). Add only clock tokens, no event prose.
                        w = dict(choices[0])
                        quote = w.pop("quote")
                        pointer = row["window"].get("source", row["source"])
                        timing = by[pointer]
                        w["source"] = pointer
                        prior = extra.get(timing.id, timing)
                        doc = Source(timing.id, prior.text + "\n[" + quote + "]")
                        lookup = {**by, pointer: doc}
                        effect = _bind(t, dict(row, window=w), lookup)
                        # No added clock digit can serve as the claimed magnitude.
                        effect = replace(effect, quote=by[row["source"]].text)
                        check(
                            effect,
                            {s.id: s.text for s in lookup.values()},
                            frequency=t.frequency,
                        )
                        extra[doc.id] = doc
                        matches += 1
                        one.append(effect)
                        continue
                except (KeyError, ValueError, TypeError, OverflowError):
                    pass
                # A failed oracle match cannot remove an otherwise valid draw.
                try:
                    one.append(bind(t, row, by))
                except (KeyError, ValueError, TypeError, OverflowError):
                    pass
        if stage == "repair":
            ballots[0] = one
        else:
            ballots.append(one)
    proposals, conflicts = vote(t, ballots)
    return proposals, conflicts, list(extra.values()), matches


def close(t, model, policy, base, src, proposals, conflicts, extra=()):
    # Same final scope, corroboration, history, replay and shrink gates as PWD2.
    # No retrieval of witnesses from outside the filtered pile.
    owners = {s.id: role(s.text) for s in src}
    drift = confirmed_rate(t, src, src, proposals, conflicts)
    if drift:
        proposals = [e for e in proposals if e.shape != "drift"] + [drift[0]]
    keep = []
    for e in proposals:
        if scope_error(t, e):
            continue
        weak = e.source == e.window.source and (
            not e.window.start
            or re.search(
                r"\b(?:about|approximately|roughly|estimated)\b", e.quote, re.IGNORECASE
            )
        )
        if not weak or corroborated(e, src, owners):
            keep.append(e)
    x, trace = apply(t, [*src, *extra], keep, model)
    x, w = shrink(base, x, trace["operations"], policy["trust"], owners)
    return x, dict(trace, trust=w)


def run(arm, record=False, workers=6):
    guard(oracle=True)
    root = BUILD / "oracle"
    rows = read(BUILD / "inputs.json")
    selected = read(root / (arm + ".json"))
    pool = read(BUILD.parent / "loop" / "pool.json")
    model = Model(record)
    budget = Budget() if record else None
    out = root / ("selected-" + arm)
    out.mkdir(exist_ok=True)

    def work(i, row):
        client = Client(budget)
        t = series(row["series"])
        base = model(t.history, len(t.future))
        high = float(np.mean(np.std(base, axis=0))) >= 0.15 * max(
            float(np.nanmean(np.abs(t.history))), 1e-8
        )
        src = [Source(k, pool[k]) for k in selected[i]["kept"]]
        proposals, audit = extract(t, src, client, high=high)
        a, log = close(
            t, model, row["detector"], base, src, proposals, audit["conflicts"]
        )
        ops, conflicts, extra, n = retime(t, src, client.calls, selected[i]["windows"])
        b, adjusted = close(t, model, row["detector"], base, src, ops, conflicts, extra)
        if not n and not np.array_equal(a, b):
            raise ValueError("Non-clock change")
        save(
            out / f"{i}.json",
            {
                "kept": len(src),
                "audit": audit,
                "selection": log,
                "times": adjusted,
                "matched": n,
                "calls": client.calls,
            },
        )
        np.save(out / f"{i}.npy", checked([a, b], t, 2), allow_pickle=False)

    batch(work, rows, workers, budget)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("arm", choices=["current", "retrieval"])
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--record", action="store_true")
    run(**vars(p.parse_args()))
