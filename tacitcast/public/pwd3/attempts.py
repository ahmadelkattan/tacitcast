"""Evaluator-only audit of a finished PWD2 run against the supplied reader.

An agreement means identical executable fields and tick indices. Neither a
matching source nor the truth of the operation follows from this comparison.
A missing reference is unknown. A draw can pass validation but be replaced by
a repair before voting, so we distinguish drawn, balloted, voted and applied.
"""

import json

from loop.extract import bind, canonical, fields, letter, vote
from loop.types import Source

from .io import parse


def _applied(trace):
    for op in trace["operations"]:
        if op["status"] == "applied":
            e = op["effect"]
            yield (
                e["kind"],
                tuple(op["steps"]),
                e["unit"],
                e["value"],
                e["upper"],
                e["direction"],
                e["shape"],
            )


def _rows(receipt):
    """Match the frozen Reader and extract.parse handling of malformed output."""
    text = receipt["text"] if isinstance(receipt, dict) else receipt
    rows = parse(text).get("effects")
    return rows if isinstance(rows, list) and len(rows) <= 6 else []


def _round_calls(log):
    calls = []
    for stage, key, _ in log["calls"]:
        if stage == "search":
            calls.append([])
        elif stage in ("extract", "repair"):
            if not calls:
                raise ValueError("Extraction before first search")
            calls[-1].append((stage, key))
    return calls


def _samples(t, i, calls, lookup, receipt, audit):
    attempts, raw, ballots, clocks = 0, set(), [], []
    for stage, key in calls:
        sample = []
        for j, row in enumerate(_rows(receipt(stage, key))):
            attempts += 1
            try:
                effect = bind(t, row, lookup)
            except (TypeError, KeyError, ValueError, OverflowError) as err:
                if str(err) == "Unsupported clock token":
                    window = row["window"]
                    clocks.append(
                        {
                            "round": i,
                            "stage": stage,
                            "key": key,
                            "index": j,
                            "source": lookup[row["source"]].id,
                            "timing": lookup[window.get("source", row["source"])].id,
                            "pointers": {k: v.id for k, v in lookup.items()},
                            "window": window,
                            "row": row,
                        }
                    )
            else:
                raw.add(fields(t, effect))
                sample.append(effect)
        if stage == "repair":
            if len(ballots) != 1:
                raise ValueError("Expected repair of first sample")
            ballots[0] = sample
        else:
            ballots.append(sample)

    expected = [
        int(err.split(" ", 1)[0])
        for err in audit["errors"]
        if err.endswith(" Unsupported clock token")
    ]
    parsed = [
        [{"source": e.source, "fields": fields(t, e)} for e in b] for b in ballots
    ]
    if (
        [c["index"] for c in clocks] != expected
        or len(ballots) != audit["samples"]
        or json.loads(json.dumps(parsed))
        != json.loads(json.dumps(audit.get("ballots", [])))
    ):
        raise ValueError(f"Round {i} does not reproduce the logged ballots and clocks")
    balloted = {fields(t, e) for b in ballots for e in b}
    voted = {fields(t, e) for e in vote(t, ballots)[0]}
    return attempts, clocks, raw, balloted, voted


def _unique(clocks):
    # A pointer letter may change between calls. Use the actual timing source.
    return len(
        {
            (
                c["timing"],
                json.dumps(
                    {k: v for k, v in c["window"].items() if k != "source"},
                    sort_keys=True,
                ),
            )
            for c in clocks
        }
    )


def inspect_trace(t, log, gold, receipt, pool):
    """Audit the pooled listener without further model calls or rescoring.

    receipt(stage, key) supplies recorded response text or its receipt. pool maps IDs
    to verbatim source text. Each count uses distinct reference operations.
    Rejected means a validated match missed execution that same round.
    Lost means applied previously but missing at the end. These may overlap.
    """
    refs = list(_applied(gold))
    lookup, clocks, rounds = {}, [], []
    seen, final, attempts = {}, set(), 0

    def measures(raw, balloted, voted, applied, lost):
        return {
            "matched": raw,
            "ballot_matches": balloted,
            "vote_matches": voted,
            "rejected": raw - applied,
            "lost": lost,
            "applied": applied,
        }

    def counts(sets):
        return {k: sum(f in v for f in refs) if refs else None for k, v in sets.items()}

    pairs = zip(log["rounds"], _round_calls(log), strict=True)
    for i, (turn, calls) in enumerate(pairs, 1):
        # The edge preserves reader order even when JSON object keys are sorted.
        # Extra drift witnesses in 'evidence' were never put before the reader.
        selected = turn.get("edge", {}).get("to")
        if selected is None:
            selected = [k for k, v in turn["checks"].items() if v == "selected"]
        for key in selected:
            if key not in lookup:
                lookup[key] = Source(key, canonical(pool[key]))
        by_letter = {letter(j): s for j, s in enumerate(lookup.values())}
        n, failures, raw, balloted, voted = _samples(
            t, i, calls, by_letter, receipt, turn["extraction"]
        )
        attempts += n
        clocks.extend(failures)
        applied = set(_applied(turn))
        flags = measures(raw, balloted, voted, applied, final - applied)
        final = applied
        for k, v in flags.items():
            seen.setdefault(k, set()).update(v)
        rounds.append(
            {
                "round": i,
                "attempts": n,
                "unsupported": len(failures),
                "unique_clocks": _unique(failures),
                **counts(flags),
                "by_reference": [
                    {k: ref in v for k, v in flags.items()} for ref in refs
                ],
            }
        )

    if not seen:
        seen = measures(set(), set(), set(), set(), set())
    seen.update(lost=seen["applied"] - final, final=final)
    return {
        "reference": len(refs),
        **counts(seen),
        "attempts": attempts,
        "unsupported": len(clocks),
        "unique_clocks": _unique(clocks),
        "rounds": rounds,
        "clocks": clocks,
    }
