"""Need cards, a memory of earlier adjudications, and a per-filing audit."""

import re
from collections import Counter
from dataclasses import dataclass, replace
from datetime import datetime

import numpy as np

from .. import form
from . import Ledger


def misses(series):
    """Three largest surprises under a lag-one persistence forecast, through issue time only."""
    h = np.asarray(series.history, float)
    diff = np.abs(np.diff(h))
    order = np.argsort(np.where(np.isfinite(diff), -diff, np.inf), kind="stable")
    return [series.past[i + 1] for i in order[:3] if np.isfinite(diff[i]) and diff[i] > 0]


def work(series):
    text = (series.variable + " " + series.description).casefold()
    if any(w in text for w in ("sales", "demand", "withdraw", "traffic", "count", "occupancy")):
        return "capacity", "Plan capacity. Look for changes to demand, hours, pricing or access."
    if any(w in text for w in ("sensor", "speed", "meter", "temperature", "power")):
        return "monitor", "Monitor operating conditions. Look for maintenance, calibration and physical limits."
    return "planning", "Plan for unusual readings. Check schedules, measurement faults and disruptions."


def better(series, counts):
    card = form.card(series)
    group, purpose = work(series)
    typical = [k for k, _ in Counter(counts.get(group, {})).most_common(3)]
    card.update(
        decision_example=purpose,
        commonly_reported=typical,
        biggest_persistence_misses=misses(series),
        gaps="Can a report explain those past surprises? What could interrupt the forecast, or leave it unchanged?",
    )
    return card


@dataclass(frozen=True)
class Gap:
    question: str
    window: tuple
    scope: str
    cause: str
    context: str


class Memory:
    """Only explicit feedback that an attempted explanation failed closes that retry."""

    def __init__(self):
        self.failed = set()

    @staticmethod
    def _key(gap):
        # Compare the same event and context even if the wording has changed order.
        tokens = re.findall(r"\w+", gap.context.casefold())
        return replace(gap, context=" ".join(sorted(set(tokens))))

    def remember(self, gap, helped):
        gap = self._key(gap)
        if helped:
            self.failed.discard(gap)
        else:
            self.failed.add(gap)

    def retry(self, gap):
        return self._key(gap) not in self.failed


def review(series, notes, card, memory=None, *, record=Ledger):
    """All notes and the series only. Keep the decision and its evidence for every call."""
    book = record(series, key=card.get("id", "S1"))
    log, accepted = [], []
    surprises = [
        datetime.fromisoformat(x).replace(tzinfo=None) for x in card.get("biggest_persistence_misses", misses(series))
    ]
    scope = card.get("forecast", {})
    start = datetime.fromisoformat(scope.get("from", series.future[0])).replace(tzinfo=None)
    last = datetime.fromisoformat(scope.get("to", series.future[-1])).replace(tzinfo=None)
    for n in notes:
        before = len(book.pieces)
        why = book.add(n)
        row = {"origin": n.origin, "decision": "aside", "reason": why or "no matching event"}
        keep, excluded = [], []
        for c in book.pieces[before:]:
            hit = any(c.start <= stamp < c.end for stamp in surprises) if c.end else False
            gap = Gap(series.variable, (c.start, c.end), series.entity, c.topic, n.claim_words)
            if memory and not memory.retry(gap):
                excluded.append("previously failed on this gap")
            elif c.start > last + book.clock.step or (
                c.end and c.end <= start and not hit and not c.what.startswith("readings_") and c.what != "unchanged"
            ):
                excluded.append("outside requested forecast and no past miss")
            else:
                keep.append(c)
        book.pieces[before:] = keep
        if excluded:
            row["reason"] = " / ".join(excluded)
            row["excluded"] = excluded
        accepted.append(keep)
        log.append(row)
    events = book.events()
    versions = {e.key: c.version() for c, e in book._groups()}
    for claims, row in zip(accepted, log, strict=True):
        if not claims:
            continue
        routes = []
        for c in claims:
            e = next((e for e in events if e.start == c.start), None)
            hit = any(c.start <= stamp < c.end for stamp in surprises) if c.end else False
            same = [x for x in book.pieces if not x.hedged and x.start == c.start and x.version() == c.version()]
            repeated = len(book.voices(same)) < len(same)
            if not e or c.hedged or c.origin not in e.texts or c.version() != versions[e.key]:
                route = (
                    "ask" if c.hedged or e and e.status == "conflict" else "aside",
                    "hedge, alternative or fragment",
                )
            elif e.status == "applied":
                route = ("keep", "independent support" + (" and a past surprise" if hit else ""))
            elif e.status in ("history disagrees", "outside clock", "no change", "outside history"):
                route = ("aside", e.status)
            else:
                route = ("ask", " ".join((e.status, *e.missing)))
            routes.append((route[0], route[1] + (" (repeated source counted once)" if repeated else "")))
        row.update(
            decision=min((k for k, _ in routes), key=("keep", "ask", "aside").index),
            reason=" / ".join(r for _, r in routes),
            relevant_to=card["name"],
            routes=routes,
        )
    return book, log
