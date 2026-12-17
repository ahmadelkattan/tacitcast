"""Contextual linear reward estimates with logged, full-support exploration."""

import re
from hashlib import sha256

import numpy as np

JOBS = (
    "banking",
    "events",
    "grid",
    "maintenance",
    "operations",
    "sales",
    "systems",
    "transport",
    "weather",
)
TOPICS = (
    "atm|cash|withdraw",
    "festival|holiday|celebration|event",
    "power|electri|grid",
    "mainten|outage|error|fault|repair|calibrat",
    "operat|schedule|closure",
    "sale|store|price",
    "cpu|firmware|software|server",
    "road|traffic|occupancy|speed",
    "weather|heat|irradiance|cloud|temperature",
)
COST = 0.002


def features(card, job):
    cues = dict(zip(JOBS, TOPICS, strict=True)).get(job, re.escape(job))
    matches = lambda text: float(bool(re.search(cues, text, re.IGNORECASE)))
    return [
        1.0,
        min(card.value, 1.0),
        float(card.kind == "correction"),
        matches(card.variable),
        matches(card.terms + " " + card.question),
        float(bool(card.parent)),
        *[float(job == j) for j in JOBS],
    ]


def choose(card, roster, theta, turn, *, fixed=False):
    if not roster:
        return None
    actions = []
    for person, job in roster:
        x = features(card, job)
        prior = min(card.value, 1.0) * (0.04 + 0.45 * x[3] + 0.25 * x[4]) - COST
        q = prior + (float(np.dot(theta, x)) if theta and not fixed else 0.0)
        actions.append({"person": person, "job": job, "features": x, "predicted": q})
    if max(a["predicted"] for a in actions) <= 0:
        return None
    if fixed:
        probs = np.eye(len(actions))[np.argmax([a["predicted"] for a in actions])]
    else:
        logits = np.array([a["predicted"] for a in actions]) / 0.035
        w = np.exp(logits - logits.max())
        probs = 0.85 * w / w.sum() + 0.15 / len(w)
    seed = int.from_bytes(
        sha256(f"1731/{card.query()}/{turn}".encode()).digest()[:8], "big"
    )
    for a, p in zip(actions, probs, strict=True):
        a["probability"] = float(p)
    chosen = actions[np.random.default_rng(seed).choice(len(actions), p=probs)]
    return dict(**chosen, choices=actions, query=card.query())
