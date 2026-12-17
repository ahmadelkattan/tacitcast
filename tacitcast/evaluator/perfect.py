"""Translate dated answer-key beliefs, never the numerical interventions."""

import json
from copy import deepcopy
from hashlib import sha256

from evaluator import read_answers
from facts import Fact


def belief_at(record, on):
    """Latest complete report an individual could supply at the close of this day."""
    eligible = [r for r in (record, *record["revisions"]) if r["known_from"] <= on]
    return deepcopy(max(eligible, key=lambda r: r["known_from"])["belief"]) if eligible else None


def perfect_facts(root, *, source=None, oracle=False):
    """An offline ledger of all vintages, without the hidden incident labels."""
    return indexed_facts(root, source=source, oracle=oracle)[0]


def indexed_facts(root, *, source=None, oracle=False):
    """Keep the omission/scoring index separate from the assertions sent to replay."""
    answers = read_answers(root)
    facts, labels = [], {}
    for event in answers["events"]:
        if event["kind"] != "event" or not event.get("is_true", True):
            continue
        reports = [
            r
            for r in answers["knowledge"][event["id"]]
            if r.get("is_true", True) and (source is None or r["person"] == source)
        ]
        if not reports:
            continue
        # Both planner reports come from the corresponding rep. Collapse relays
        # of an identical belief, without moving the date of the original report.
        timeline = sorted(
            (v["known_from"], r["person"], v["belief"])
            for r in reports
            for v in (r, *r["revisions"])
        )
        previous = original = None
        for learned, person, belief in timeline:
            b = event if oracle else belief
            fields = (
                b["start"],
                None if event["fact_type"] == "lasting_change" else b["end"],
                tuple(b["places"]),
                tuple(b["customers"]),
                tuple(b["products"]),
            )
            if fields == previous:
                continue
            revision = previous is not None
            if revision:
                facts[-1] = facts[-1].withdraw(learned)
            # Only content known at reporting time can enter an identifier.
            payload = (person, learned, event["fact_type"], fields, b.get("direction"))
            token = sha256(json.dumps(payload).encode()).hexdigest()[:20]
            if token in labels:
                raise ValueError("Duplicate report identity")
            labels[token] = event["id"]
            facts.append(
                Fact(
                    id=token,
                    revision_of=original,
                    stage=event["stage"],
                    fact_type=event["fact_type"],
                    start=fields[0],
                    end=fields[1],
                    learned=learned,
                    source=person,
                    kind="answered",
                    confidence=1.0,
                    depot=fields[2][0] if len(fields[2]) == 1 else None,
                    customers=fields[3],
                    products=fields[4],
                    direction=b.get("direction"),
                )
            )
            previous = fields
            original = original or token
    return tuple(facts), labels
