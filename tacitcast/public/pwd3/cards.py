"""Role-free search pool and pointwise evidence. No source labels or task identifiers."""

import argparse
import re
from dataclasses import replace
from functools import lru_cache

from loop.detect import cards, diagnose
from loop.extract import SCHEMA, canonical
from loop.search import Index, aliases, words
from loop.types import Source
from public.acquisition.people import chat

from .io import BUILD, Budget, Client, Model, batch, guard, read, series

CARD = (
    """Check this single report against the exact series, not a component, neighbouring entity, another variable, or different clock. A device fault can affect its measurement. A maintenance closure can stop service. A changed load on one piece of equipment need not be a change of city demand.
Return one JSON object. Use short, verbatim, contiguous quotes copied from the original report for each of "entity","variable","time","past","future","direction","number". Empty string for an unstated field. For past or future quote the specific event, for time the most precise interval with dates if possible, for number include the unit and baseline. No ellipses. Also give:
"event": two to five topic words for joining fragments,
"side": "past", "future", "both" or "neither",
"sign": "up","down","zero","fault","none" or "unknown",
"judge": probability from 0 to 1 the report bears directly on this series during these times, penalizing alternative scenarios, contradictions and irrelevant quantities,
"effects": directly executable operations from this report alone, [] when incomplete. Identify any stated cumulative additive measurement error using the per-step rate. If the document reports two separate corrupted intervals, extract both. The only source letter is A. You can normalize calendar dates and spelled numbers to digits, do not invent values. Use this schema for effects:
"""
    + SCHEMA
)


def claim(t, source, client):
    return client.request("card", CARD, {**t.brief(), "A": source.text}, tokens=800)


def pool_for(chat_mode):
    texts = read(BUILD.parent / "loop" / "pool.json")
    return Index(Source(k, chat(v) if chat_mode else v) for k, v in texts.items())


def diagnose_needs(t, model, client):
    # All training and prediction pools use the same label-independent PWD2 detector.
    base = model(t.history, len(t.future))
    return cards(
        t, diagnose(t, model, client), base, {"weights": [1.0] * 6, "cut": 0.6}
    )


@lru_cache(maxsize=24000)
def cues(s):
    text = canonical(s.text).lower()
    timed = bool(re.search(r"\b\d\d:\d\d|\b\d+ (?:hours|days|minutes|seconds)\b", text))
    size = bool(
        re.search(
            r"\b\d+(?:\.\d+)?\s*(?:%|percent|times|units?\b|fold|per (?:day|hour))|unreliable|corrupt|depleted|malfunction|calibration|recorded zero|glitch|shutdown|distort|sensor error|data integrity",
            text,
        )
    )
    return words(text), timed, size


def shortlist(t, index, needs):
    # One common candidate set for the ablations. The record decides which six to read next.
    forward = next(n for n in needs if n.kind == "change")
    search = replace(forward, start=t.past[0], end=t.future[-1])
    terms = " ".join(n.terms for n in needs)
    return index.search(t, terms, set(), search, limit=18)


def next_batch(t, remaining, need, field):
    topic = words(need.terms) | aliases(t)

    def score(i):
        s = remaining[i]
        w, timed, size = cues(s)
        relevant = bool(w & topic)
        priority = {"date": timed, "size": size, "confirmation": timed and size}.get(
            field, False
        )
        return (
            2 * priority
            + int(relevant)
            + len(w & topic) / max(1, len(topic))
            - i / len(remaining)
        )

    return [
        remaining[i] for i in sorted(range(len(remaining)), key=score, reverse=True)[:6]
    ]


def warm(mode, workers, record):
    guard()
    index = pool_for(mode == "chat")
    rows = read(BUILD / ("hidden.json" if mode == "hidden" else "inputs.json"))
    model = Model(record)
    budget = Budget() if record else None

    def work(i, row):
        t = series(row["series"])
        client = Client(budget)
        needs, _ = diagnose_needs(t, model, client)
        for s in shortlist(t, index, needs):
            claim(t, s, client)

    batch(work, rows, workers, budget)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["documents", "chat", "hidden"])
    p.add_argument("--workers", type=int, default=5)
    p.add_argument("--record", action="store_true")
    warm(**vars(p.parse_args()))
