"""Offline PW2e worked example. Selected scenarios, no model or annual scoring."""

import argparse
import json
from dataclasses import asdict, replace
from fractions import Fraction
from pathlib import Path

from company.commitment import (
    ASK_AT,
    BELIEFS,
    DAY,
    DEADLINE,
    DECISION,
    EVENT,
    LEAD,
    QUESTION,
    TERMS,
    TEXT,
    WORLDS,
    Notice,
    deliveries,
)
from company.lot import price

SELECTION = (
    "Fictional teaching case. We chose a one-off chilled order because the customer can "
    "know the award before it reaches our order book. The contrasting replies are scripted "
    "to expose timing and mistakes. They give no frequencies, annual saving or test of the loop."
)


def units(cents):
    return round(float(cents / 100), 6)


def pencil():
    """Named contrasts, not a parameter search. Each starts from the first row."""
    lot, signal = TERMS, BELIEFS
    resale = replace(lot, salvage=55)
    for name, terms, beliefs, before in [
        ("Reference", lot, signal, True),
        ("Extra 5", replace(lot, extra=5), signal, True),
        ("Extra 20", replace(lot, extra=20), signal, True),
        ("Cover 130", replace(lot, cover=130), signal, True),
        ("Lot 40", replace(lot, size=40), signal, True),
        ("Credit .55 on day 8, life 7", resale, signal, True),
        ("Credit .55 on day 8, life 14", replace(resale, life=14), signal, True),
        ("Miss costs .78", replace(lot, shortage=78), signal, True),
        ("Write-off .90", replace(lot, writeoff=90), signal, True),
        ("Prior .74", lot, replace(signal, prior=Fraction(74, 100)), True),
        ("Prior .80", lot, replace(signal, prior=Fraction(80, 100)), True),
        ("Known award", lot, replace(signal, prior=1), True),
        ("Hint after lock", lot, signal, False),
        ("No timely answer possible", lot, replace(signal, timely=0), True),
        ("Uninformative reply", lot, replace(signal, accuracy=Fraction(1, 2)), True),
        ("Perfect timely reply", lot, replace(signal, accuracy=1, timely=1, late=0), True),
    ]:
        now, perfect, question = price(terms, beliefs, open_now=before)
        yield {
            "contrast": name,
            "if_awarded": units(terms.gain(True)),
            "otherwise": units(terms.gain(False)),
            "best_now": units(now),
            "perfect": units(perfect),
            "question": units(question),
            "ask": question > beliefs.fee,
        }


def read(records, through):
    """Same source, same information, whether volunteered or solicited."""
    # Receipt determines availability. Resolve the delivered versions in issue
    # order so a delayed original cannot overrule its named correction.
    visible = sorted((r for r in records if r.received <= through), key=lambda r: r.issued)
    book = next((r for r in visible if r.source == "erp"), None)
    if book:
        return replace(BELIEFS, prior=int(book.allocation.awarded())), None
    hint = any(r.source == "rep_se" and not r.question_id and r.allocation is None for r in visible)
    signal = BELIEFS if hint else replace(BELIEFS, prior=Fraction(1, 10))
    active = None
    aliases = set()
    for message in visible:
        if message.source != "rep_se" or message.question_id not in (QUESTION, None):
            continue
        if message.allocation is None:
            continue
        if (active is None and message.replaces is None) or message.replaces in aliases:
            active = message
            aliases = {message.id}
        elif active and (message.issued, message.allocation) == (active.issued, active.allocation):
            # One rep, one bid, one statement delivered on two channels.
            # A correction can name either copy. Never count them as two votes.
            aliases.add(message.id)
    if active:
        # A second read of this very sheet cannot supply an independent signal.
        probability = signal.posterior(active.allocation.awarded())
        signal = replace(signal, prior=probability, timely=0, late=0)
    return signal, active.id if active else None


def assess(records):
    signal, _ = read(records, ASK_AT)
    current, perfect, question = price(TERMS, signal)
    return {
        "prior": float(signal.prior),
        "best_now": units(current),
        "perfect": units(perfect),
        "question": units(question),
        "ask": question > signal.fee,
    }


def plan(records):
    """Apply one confirmed reply at most. A revision replaces its named predecessor."""
    signal, active = read(records, DEADLINE)
    probability = signal.prior
    buy = TERMS.expected(probability) > 0
    return {
        "probability": float(probability),
        "reply_id": active,
        "commit": buy,
        "calendar": list(deliveries(buy)),
    }


def settle(order, award):
    """Only now reveal demand. Count new stock from the dated receipts."""
    cases = sum(row["made"] for row in order["calendar"] if row["day"] <= DAY)
    if cases != TERMS.size * order["commit"]:
        raise ValueError("Committed batch unavailable at service")
    missed, left, cost = TERMS.settle(order["commit"], award.awarded())
    return {
        "available": TERMS.cover + cases,
        "missed": missed,
        "leftover": left,
        "cost": units(cost),
    }


def replay(world):
    """Pair two feasible choices on the same disclosures, clock and demand."""
    initial = world.view(ASK_AT)
    estimate = assess(initial)
    asked = ("rep_se", ASK_AT) if estimate["ask"] else None
    common = world.view(DEADLINE)
    with_call = world.view(DEADLINE, asked=asked)
    baseline, revised = plan(common), plan(with_call)
    versions = [
        dict(at=r.received, **plan(world.view(r.received, asked=asked)))
        for r in with_call
        if r.question_id
    ]
    before = settle(baseline, world.award)
    after = settle(revised, world.award)
    fee = units(BELIEFS.fee) if asked else 0
    gross = round(before["cost"] - after["cost"], 6)
    loss = None
    if asked:
        # Replay the same policy with the report fixed. Preserve all routine disclosures.
        correct = Notice(
            f"{QUESTION}/1", "rep_se", DEADLINE, DEADLINE, "", world.award, question_id=QUESTION
        )
        ideal = settle(plan([*common, correct]), world.award)
        loss = round(after["cost"] - ideal["cost"], 6)
    return {
        "case": world.name,
        "event_id": EVENT,
        "decision_id": DECISION,
        "deadline_id": f"{DECISION}/lock",
        "deadline": DEADLINE,
        "service": DAY,
        "lead_days": LEAD.days,
        "sku": "J01",
        "customer": "S01",
        "planner": "planner",
        "buyer": "buyer",
        "person": "rep_se",
        "terms": asdict(TERMS),
        "opportunity": ASK_AT,
        "outcome_id": f"{DECISION}/service",
        "routine": [asdict(r) for r in sorted(world.routine, key=lambda m: m.received)],
        "private": [asdict(r) for r in world.private],
        "visible_at_ask": [r.id for r in initial],
        "common_at_lock": [r.id for r in common],
        "estimate": estimate,
        "question_id": QUESTION,
        "question": TEXT,
        "sent": ASK_AT if asked else None,
        "replies": [asdict(r) for r in world.replies] if asked else [],
        "versions": versions,
        "without": baseline | before,
        "with_inquiry": revised | after,
        "demand": TERMS.usual + TERMS.extra * world.award.awarded(),
        "gross": gross,
        "fee": fee,
        "net": round(gross - fee, 6),
        "loss_vs_timely_correct": loss,
    }


def export():
    return {
        "schema": "pw2e.v1",
        "selection": SELECTION,
        "units": "case prices",
        "terms_cost_units": "hundredths of a case price",
        "signal": {
            "accuracy": float(BELIEFS.accuracy),
            "timely": float(BELIEFS.timely),
            "late": float(BELIEFS.late),
            "silent": float(1 - BELIEFS.timely - BELIEFS.late),
            "fee": units(BELIEFS.fee),
        },
        "cases": [replay(world) for world in WORLDS],
        "contrasts": list(pencil()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--map", action="store_true", help="show the sensitivity calculations")
    mode.add_argument("--json", action="store_true", help="export the complete evaluator trace")
    mode.add_argument("--case", choices=[w.name for w in WORLDS], help="inspect one reply variant")
    mode.add_argument("--page", type=Path, help="write the interactive offline page")
    args = parser.parse_args()
    data = export()
    if args.json or args.case:
        if args.case:
            data["cases"] = [c for c in data["cases"] if c["case"] == args.case]
        print(json.dumps(data, default=lambda d: d.isoformat(), indent=2))
    elif args.page:
        template = Path(__file__).with_name("commitment.html").read_text()
        payload = json.dumps(data, default=lambda d: d.isoformat()).replace("<", r"\u003c")
        args.page.write_text(template.replace("/*DATA*/", payload))
    elif args.map:
        print(SELECTION)
        print(*data["contrasts"][0], sep=" | ")
        for row in data["contrasts"]:
            print(*row.values(), sep=" | ")
    else:
        print(SELECTION)
        print("Hold 110 or order another 30 by", DEADLINE.isoformat())
        print(TEXT)
        print("Case           No ask   Inquiry   Before fee   Gross     Net    Loss vs correct")
        for c in data["cases"]:
            loss = c["loss_vs_timely_correct"]
            comparison = "—" if loss is None else f"{loss:.2f}"
            print(
                f"{c['case']:13} {c['without']['available']:7} {c['with_inquiry']['available']:9}"
                f" {c['estimate']['question']:11.2f} {c['gross']:+8.2f} {c['net']:+7.2f}"
                f" {comparison:>10}"
            )


if __name__ == "__main__":
    main()
