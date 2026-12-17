"""A second place for the tie rule, on FreshRetailNet-50K stockouts (CC BY 4.0, not republished).

For each store and product with exactly one stockout day in its 90-day reading window, code files the true
note (the day it was out of stock) and one overlapping wrong note, as a look-alike text would. The record is
built from the reading window only; the next week is never opened; no forecast is made. Counted: which claim
the record lets stand. The wrong note starts on another day than the true one: two claims that share a start
are joined into one event and never tie. In the control both notes are wrong, about days in stock.
"""

import json
from datetime import timedelta
from pathlib import Path

import numpy as np

from loop import form
from loop.ledger import Ledger, Rules
from loop.types import Series
from public import retail

from . import stockout

RESULT = Path("public/pwd4/results/ties.json")
GROUP = "one stockout day in 90"
RIVALS = {  # the wrong claim's stretch, as day offsets (first, last) from the true stockout day D, inclusive
    "three days ending on it": (-2, 0),
    "three days around it": (-1, 1),
    "five days around it": (-2, 2),
}
CONTROL = -10  # for the control, both claims are moved this many days: no stockout happened there
ARMS = {"arbiter": Rules(), "no arbiter": Rules(arbiter=False)}


def rival(entity, dates, true_note, k, first, last):
    """A wrong note about the same thing, over a stretch that overlaps the true day."""
    return form.Note(
        series=true_note.series,
        subject_words=true_note.subject_words,
        what=true_note.what,
        claim_words=f"{entity} was out of stock from {dates[k + first]} through {dates[k + last]}.",
        topic_words=true_note.topic_words,
        status=true_note.status,
        start_words=dates[k + first],
        end_words=f"through {dates[k + last]}",
        origin="rival",
    )


def moved(entity, dates, note, k, first, last, origin):
    """A note like the given one, over another stretch of days."""
    a, b = dates[k + first], dates[k + last]
    return form.Note(
        series=note.series,
        subject_words=note.subject_words,
        what=note.what,
        claim_words=f"{entity} was out of stock " + (f"on {a}." if first == last else f"from {a} through {b}."),
        topic_words=note.topic_words,
        status=note.status,
        start_words=a,
        end_words="" if first == last else f"through {b}",
        origin=origin,
    )


def outcome(t, pair, rules):
    """Which of the two claims the record lets stand."""
    ledger = Ledger(t, rules)
    for note in pair:
        ledger.add(note)
    applied = [e for e in ledger.events() if e.status == "applied"]
    first = any(pair[0].origin in e.texts for e in applied)
    second = any(pair[1].origin in e.texts for e in applied)
    if first and second:
        return "both stand"
    if first:
        return "first stands"
    if second:
        return "second stands"
    return "neither"


def tally(table, key, value):
    table[key][value] = table[key].get(value, 0) + 1


def run():
    train, _, out = retail._hourly_panel("train", retail.ROOT)
    hours_out = out.sum(axis=2)
    days = hours_out >= stockout.OUT_HOURS
    rows = stockout.chosen(days)[GROUP]
    first_day = retail.CLOSE - timedelta(days=89)
    dates = [(first_day + timedelta(days=k)).isoformat() for k in range(90 + stockout.HORIZON)]
    result = {
        "true against wrong": {name: {arm: {} for arm in ARMS} for name in RIVALS},
        "both wrong": {name: {arm: {} for arm in ARMS} for name in RIVALS},
        "true note alone": {},
    }
    skipped = 0
    for row in rows:
        store, product = train.pairs[row]
        entity = f"Product {product} at store {store}"
        t = Series(
            entity, "daily sales", "Normalised daily sales of one fresh product at one store.", "1 day",
            tuple(f"{d} 00:00:00" for d in dates[:90]), tuple(map(float, train.sales[row])),
            tuple(f"{d} 00:00:00" for d in dates[90:]),
        )  # fmt: skip
        found = stockout.notes(entity, dates, hours_out[row])
        if len(found) != 1:
            skipped += 1
            continue
        (true_note,) = found
        k = int(np.flatnonzero(days[row][:90])[0])
        for name, (first, last) in RIVALS.items():
            for arm, rules in ARMS.items():
                pair = (true_note, rival(entity, dates, true_note, k, first, last))
                tally(result["true against wrong"][name], arm, outcome(t, pair, rules))
            if days[row][k + CONTROL + first : k + CONTROL + last + 1].any():
                continue
            for arm, rules in ARMS.items():
                pair = (
                    moved(entity, dates, true_note, k + CONTROL, 0, 0, "day"),
                    moved(entity, dates, true_note, k + CONTROL, first, last, "rival"),
                )
                tally(result["both wrong"][name], arm, outcome(t, pair, rules))
        ledger = Ledger(t, Rules())
        ledger.add(true_note)
        (event,) = ledger.events()
        result["true note alone"][event.status] = result["true note alone"].get(event.status, 0) + 1
    return {"seed": stockout.SEED, "pairs": len(rows), "skipped": skipped, **result}


if __name__ == "__main__":
    report = run()
    RESULT.write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report, indent=1))
