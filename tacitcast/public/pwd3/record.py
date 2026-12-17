"""Append-only evidence history with explicit changes of mind."""

from dataclasses import asdict, dataclass

import numpy as np

from effects import adjust
from loop.close import repair, replay
from loop.search import words

from .evidence import Candidate, compatible, confidence


@dataclass(frozen=True)
class Fact:
    op: Candidate
    learned: int
    score: float

    def summary(self):
        e = self.op.effect
        return {
            "source": e.source,
            "timing": e.window.source,
            "learned": self.learned,
            "kind": e.kind,
            "value": e.value,
            "unit": e.unit,
            "upper": e.upper,
            "shape": e.shape,
            "direction": e.direction,
            "window": {
                k: v
                for k, v in asdict(e.window).items()
                if v and k not in ("source", "quote")
            },
            "score": self.score,
        }

    def audit(self, docs):
        return {
            **self.summary(),
            "ticks": self.op.ticks,
            "replay_gain": self.op.replay_gain,
            "validation_ticks": self.op.n,
            "checks": [
                "quoted fields and units",
                "clock overlap",
                "scope",
                "history and replay" if past(self.op) else "unobservable future",
            ],
            "witnesses": [{"id": k, "quote": docs[k].text} for k in self.op.sources()],
        }


def past(op):
    return op.effect.kind == "correction"


def conflict(a, b):
    if past(a) != past(b) or a.fields() == b.fields():
        return False
    return bool(set(a.ticks) & set(b.ticks))


def relation(old, card, candidates, cards):
    """Test every arrival, including those without a usable operation."""
    relevant = [op for op in candidates if card["id"] in op.sources()]
    if any(conflict(old.op, op) for op in relevant):
        return "contradiction"
    if any(old.op.fields() == op.fields() for op in relevant):
        return "confirmation"
    src = cards[old.op.effect.source]
    event = (words(src["event"]) & words(card["event"])) - {
        "report",
        "change",
        "increase",
        "decrease",
    }
    if event and card["entity"] and card["clock"]:
        if card["negation"] or {src["sign"], card["sign"]} == {"up", "down"}:
            return "possible contradiction"
        if compatible(src, card):
            return "related, unverified"
    return "no link"


def masks(facts):
    return [f.op.effect for f in facts if past(f.op)]


def forecast(t, model, facts):
    x = model(repair(t, masks(facts), len(t.history)), len(t.future))
    for f in facts:
        if not past(f.op):
            mask = np.zeros(len(t.future), bool)
            mask[list(f.op.ticks)] = True
            x = adjust(x, mask, f.op.effect)
    return x


def stop_at(gains):
    """Positive evidence locks the round, negative reverts it. No test means continue."""
    for turn, (gain, n) in enumerate(gains, 1):
        if n and abs(gain) > 1e-8:
            return turn if gain > 0 else turn - 1
    return len(gains)


def update(t, turn, old, new, cards, candidates, model, weights):
    checks = [
        {
            "fact": f.summary(),
            "source": k,
            "relation": relation(f, cards[k], candidates, cards),
        }
        for f in old
        for k in new
    ]
    events = []
    questions = []
    for check in checks:
        if "contradiction" in check["relation"]:
            questions.append(
                {
                    "field": "confirmation",
                    "source": check["source"],
                    "against": check["fact"]["source"],
                }
            )
    facts = list(old)
    ranked = []
    for op in candidates:
        p = confidence(cards, op.sources(), weights, op)
        ranked.append(Fact(op, turn, p))
    ranked.sort(key=lambda f: (-f.score, -f.op.replay_gain, f.op.sources()))
    for proposal in ranked:
        op = proposal.op
        links = [cards[k] for k in op.sources()]
        decision = {
            "candidate": proposal.summary(),
            "replay_gain": op.replay_gain,
            "validation_ticks": op.n,
        }
        events.append(decision)
        if not all(c["entity"] and c["clock"] for c in links):
            decision["status"] = "inference: scope"
            continue
        if not links[0]["variable"] and op.effect.kind not in ("correction", "stop"):
            decision["status"] = "inference: variable"
            continue
        if len(links) > 1 and not compatible(*links):
            decision["status"] = "inference: unconfirmed join"
            continue
        if proposal.score < 0.5:
            decision["status"] = "inference: verifier"
            questions.append({"field": "confirmation", "source": op.effect.source})
            continue
        if op.n and op.replay_gain < 0:
            decision["status"] = "replay loss"
            continue
        if any(f.op.fields() == op.fields() for f in facts):
            decision["status"] = "already recorded"
            continue
        competing = [f for f in facts if conflict(f.op, op)]
        if competing:
            questions.append(
                {
                    "field": "confirmation",
                    "source": op.effect.source,
                    "against": competing[0].op.effect.source,
                }
            )
            decision["status"] = "contradiction: question"
            decision["against"] = [f.summary() for f in competing]
            # Do not let a changed opinion on old text masquerade as new evidence.
            if not set(new).intersection(op.sources()) or not past(op):
                continue
            # Replay both versions on identical untreated validation ticks.
            before, after, n = compare(t, model, facts, competing, proposal)
            decision["comparison"] = {
                "incumbent": before,
                "challenger": after,
                "ticks": n,
            }
            if not n or after <= max(0.0, before) + 1e-8:
                continue
        proposed = [f for f in facts if f not in competing] + [proposal]
        if past(op):
            try:
                repair(t, masks(proposed), len(t.history))
                gain, n = replay(t, masks(proposed), model)
            except ValueError:
                decision["status"] = "no viable repair"
                continue
            decision["joint_test"] = [round(gain, 10), n]
            if n and gain < 0:
                decision["status"] = "joint replay loss"
                continue
        if competing:
            decision["removed"] = [f.summary() for f in competing]
            decision["reason"] = "contradiction and paired replay"
        facts = proposed
        decision["status"] = "accepted"
    return facts, {"comparisons": checks, "decisions": events, "questions": questions}


def compare(t, model, facts, competing, proposal):
    """Replay two possible corrections on the same prefix and union exclusion mask."""
    from loop.detect import crps, origins

    groups = [
        masks(facts),
        masks([f for f in facts if f not in competing] + [proposal]),
    ]
    excluded = {i for f in [*facts, proposal] if past(f.op) for i in f.op.ticks}
    scores = [[], []]
    for a, b in origins(t):
        y = np.asarray(t.history[a:b])
        valid = np.array([i not in excluded for i in range(a, b)]) & np.isfinite(y)
        if not valid.any() or min(excluded) >= a:
            continue
        try:
            histories = [repair(t, group, a) for group in groups]
        except ValueError:
            continue
        baseline = crps(model(t.history[:a], b - a), y)
        scale = max(float(np.nanmean(np.abs(t.history[:a]))), 1e-8)
        for out, h in zip(scores, histories, strict=True):
            out.extend((baseline - crps(model(h, b - a), y))[valid] / scale)
    return (
        *(round(float(np.mean(v)), 10) if v else 0.0 for v in scores),
        len(scores[0]),
    )
