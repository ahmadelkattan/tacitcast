"""Checked claim cards and operation candidates. Text and forecasts in, no evaluation data."""

import math
import re
from dataclasses import dataclass

from effects import Effect, _number
from loop.close import agrees, repair, replay
from loop.extract import _NEG, bind, canonical, letter, scope
from loop.search import aliases, words
from loop.types import Source
from loop.verify import scope_error

from .cards import claim
from .clock import bind_time, expand, resolved
from .prerank import query

FIELDS = ("entity", "variable", "time", "past", "future", "direction", "number")
NEGATED = re.compile(
    r"\b(?:will|would|did|does|do|is|was|were|has|have|shall|could|should|can)\s+(?:certainly |actually |definitely )?not\s+(?:be |have |cause |experience )?(?:increas|decreas|chang|affect|alter|impair|drop|ris|fall|reduc|clos|shut|record|stop|impact|distort|corrupt|grow|deplet|surge)|\b(?:never|no longer) (?:increas|decreas|corrupt|affect|clos|stop)|\bno (?:measurable |direct )?(?:change|impact|effect|influence)\b",
    re.IGNORECASE,
)
NUMERIC = re.compile(
    r"\d+(?:\.\d+)?\s*(?:%|percent|times|units?\b|fold|per (?:day|hour))|unreliable|corrupt|depleted|malfunction|calibration|recorded zero|glitch|shutdown|distort|sensor error|data integrity",
    re.IGNORECASE,
)
DAY = re.compile(r"\b\d{4}-\d\d-\d\d\b")
TIME = re.compile(r"\b\d\d:\d\d|\b\d+ (?:hours|days|minutes|seconds)\b")
ERRORS = (ValueError, TypeError, KeyError, OverflowError, IndexError, AttributeError)


def tokens(text):
    return set(re.findall(r"[a-z0-9]+", text.lower())) - {
        "a",
        "the",
        "of",
        "on",
        "for",
        "in",
        "and",
        "at",
        "to",
    }


def quoted(s, raw):
    return {
        k: x
        for k in FIELDS
        if isinstance(x := raw.get(k), str) and x.strip() and x in s.text
    }


def check_card(t, s, raw, ranker, *, timing=True):
    quotes = quoted(s, raw)
    text = expand(s.text, t) if timing else canonical(s.text)
    target = tokens(t.entity)
    present = tokens(s.text)
    ids = {k for k in target if any(c.isdigit() for c in k)}
    coverage = len(target & present) / max(1, len(target))
    exact = bool(ids <= present and coverage >= 0.5)
    dates = set(DAY.findall(text))
    clock = not dates or any(t.past[0][:10] <= d <= t.future[-1][:10] for d in dates)
    variable = bool(aliases(t) & words(text))
    amount = bool(NUMERIC.search(text))
    judge = raw.get("judge")
    judge = float(judge) if type(judge) in (float, int) and 0 <= judge <= 1 else 0.0
    rank = ranker(query(t), s.text)
    side = raw.get("side")
    sign = raw.get("sign")
    event = str(raw.get("event", ""))[:90]
    operations = raw.get("effects")
    return {
        "id": s.id,
        "quotes": quotes,
        "unquoted": [k for k in FIELDS if raw.get(k) and k not in quotes],
        "event": event,
        "side": side if side in ("past", "future", "both") else "neither",
        "sign": sign if sign in ("up", "down", "zero", "fault", "none") else "unknown",
        "entity": exact,
        "coverage": coverage,
        "variable": variable,
        "clock": clock,
        "dated": bool(dates),
        "time": bool(TIME.search(text) or quotes.get("time")),
        "amount": amount,
        "negation": bool(NEGATED.search(text) or _NEG.search(text)),
        "judge": judge,
        "logit": rank,
        "effects": operations
        if isinstance(operations, list) and len(operations) <= 6
        else [],
    }


def get_card(t, s, client, ranker, *, timing=True):
    return check_card(t, s, claim(t, s, client), ranker, timing=timing)


def compatible(a, b):
    if a["id"] == b["id"] or not all(c["entity"] and c["clock"] for c in (a, b)):
        return False
    if {a["side"], b["side"]} == {"past", "future"} or {a["sign"], b["sign"]} == {
        "up",
        "down",
    }:
        return False
    shared = (words(a["event"]) & words(b["event"])) - {
        "change",
        "increase",
        "decrease",
        "report",
        "update",
        "event",
    }
    left = set(DAY.findall(canonical(a["quotes"].get("time", ""))))
    right = set(DAY.findall(canonical(b["quotes"].get("time", ""))))
    if left and right and not left & right:
        return False
    return bool(
        shared
        or (
            left & right
            and a["sign"] == b["sign"]
            and a["sign"] in ("up", "down", "zero", "fault")
        )
    )


def evidence_views(t, docs, timing):
    return {
        letter(i): Source(s.id, expand(s.text, t) if timing else canonical(s.text))
        for i, s in enumerate(docs)
    }


@dataclass(frozen=True)
class Candidate:
    effect: Effect
    ticks: tuple
    replay_gain: float
    n: int

    def sources(self):
        return tuple(dict.fromkeys((self.effect.source, self.effect.window.source)))

    def fields(self):
        e = self.effect
        return (e.kind, self.ticks, e.unit, e.value, e.upper, e.direction, e.shape)


def validate(t, row, docs, model, *, timing=True):
    """Only deterministic transformations of original text can support execution."""
    lookup = evidence_views(t, docs, timing)
    e = (bind_time if timing else bind)(t, row, lookup)
    if NEGATED.search(e.quote) or NEGATED.search(e.window.quote):
        raise ValueError("Negated or unrelated event")
    if reason := scope_error(t, e):
        raise ValueError(reason)
    # Calendar expansion cannot create quantitative support.
    original = next(s for s in docs if s.id == e.source)
    for v in (e.value, e.upper):
        if v is not None:
            _number(canonical(original.text).casefold(), e.unit, v)
    ids = scope(t, e)
    if e.kind == "correction":
        if not agrees(t, e):
            raise ValueError("Observed history disagrees")
        repair(t, [e], len(t.history))
        gain, n = replay(t, [e], model)
    else:
        gain, n = 0.0, 0
    return Candidate(e, ids, round(gain, 10), n)


def proposals(t, rows, docs, model, *, timing=True):
    candidates, failures = [], []
    for row in rows:
        try:
            candidates.append(validate(t, row, docs, model, timing=timing))
        except ERRORS as err:
            failures.append(
                {
                    "row": row,
                    "reason": str(err)[:110],
                    "unresolved": not resolved(t, row, evidence_views(t, docs, timing)),
                }
            )
    return candidates, failures


def features(card, others, candidate=None):
    """No ID, words, source membership, position, benchmark name or target values."""
    shared = sum(compatible(card, b) for b in others)
    replayed = candidate and candidate.n > 0
    return list(
        map(
            float,
            [
                card["coverage"],
                card["entity"],
                card["variable"],
                card["clock"],
                card["time"],
                card["dated"],
                card["amount"],
                card["negation"],
                bool(card["quotes"].get("number")),
                bool(card["quotes"].get("past")),
                bool(card["quotes"].get("future")),
                min(shared, 3) / 3,
                card["judge"],
                math.tanh(card["logit"] / 5),
                candidate is not None,
                bool(replayed),
                math.tanh(candidate.replay_gain * 10) if replayed else 0.0,
            ],
        )
    )


def probability(weights, x):
    if len(weights) != len(x) + 1:
        raise ValueError("Incompatible verifier")
    z = weights[0] + sum(a * b for a, b in zip(weights[1:], x, strict=True))
    return round(1 / (1 + math.exp(-max(-50.0, min(50.0, z)))), 8)


def confidence(cards, used, weights, candidate=None):
    scores = []
    for k in used:
        c = cards[k]
        other = [b for b in cards.values() if b["id"] != k]
        x = features(c, other, candidate)
        if weights is None:
            # Explicit scope, document fit and corroboration only.
            s = (
                0.25 * c["coverage"]
                + 0.20 * c["variable"]
                + 0.15 * c["clock"]
                + 0.20 * c["time"]
                + 0.10 * c["amount"]
                + 0.10 * x[11]
            )
        else:
            s = probability(weights, x)
        scores.append(s)
    return min(scores)
