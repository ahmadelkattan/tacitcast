"""Component test on the synthetic company's chat. Does the write tool catch real reports and leave the rest?

The company's simulated staff report events at stores, float ideas and what-ifs, repeat each other and chat.
Its truth says which message is which. Each message is shown alone, with the card of one store's daily orders,
to the stand-in assistant. The notes it files are read by the record, and both are checked against the truth.
Development seeds only. `prepare` and `score` are evaluator side and may read truth. `fill` is forecast side
and reads only build/pwd4/inputs/company.json: a series card and a message per case, nothing else.
"""

import argparse
import json
import random
import re
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import date, timedelta
from pathlib import Path

from loop.types import Source

from . import assistant
from .io import BUILD, Budget, Client, batch, guard, read, save, series

MAP = {
    "closure": "stops",
    "promotion": "higher",
    "borrowed_demand": "higher",
    "temporary_drop": "lower",
    "blocked_demand": "lower",
}
TRAPS = ("hypothetical", "idea", "wrong_inference", "personal", "unclear")
KEYS = (
    "n", "filed", "kept", "what_right", "start_right", "end_right", "all_right", "wrong_kind", "end_words_empty",
    "cause_only", "asked", "asked_right",
)  # fmt: skip
STORE = re.compile(r"\b([NSEW]\d\d)\b", re.IGNORECASE)


def expected_what(belief):
    kind = belief["fact_type"]
    if kind == "lasting_change":
        return "higher" if belief.get("direction") == "up" else "lower"
    if kind not in MAP:
        raise ValueError(f"Unknown fact type {kind}")
    return MAP[kind]


def names(code, text):
    return bool(re.search(rf"\b{re.escape(code)}\b", text, re.IGNORECASE))


def shown(timestamp, channel, speaker, text):
    return f"[{timestamp[:10]} {timestamp[11:16]}] {channel} message from {speaker}: {text}"


def card(orders, days, store, timestamp):
    """The store's daily totals as a series, or None when fewer than 56 days precede the message."""
    from loop.types import Series

    day = timestamp[:10]
    end = days.get_loc(day) if day in days else None
    if end is None:
        return None
    first = max(0, end - 182)
    if end - first < 56:
        return None
    total = orders[store]
    depot = total["depot"]
    past = [f"{d} 00:00:00" for d in days[first:end]]
    return Series(
        entity=store,
        variable="total daily orders, in cases",
        description=f"Orders placed each day by store {store}, a customer of the {depot} depot of a juice and snack distributor.",
        frequency="1 day",
        past=tuple(past),
        history=tuple(float(total["by_day"].get(d[:10], 0.0)) for d in past),
        future=tuple(f"{d} 00:00:00" for d in days[end : end + 28]),
    )


def store_rule(text, known):
    for m in STORE.finditer(text):
        code = m.group(1).upper()
        if code in known:
            return code, True
    return "N01", False


def prepare():
    import pandas as pd

    from build import build
    from build_messages import generate
    from evaluator import read_trace
    from evaluator.development import DEV_SEEDS
    from sources import load_tables

    inputs, answers, skipped, unmapped = [], [], 0, Counter()
    for seed in DEV_SEEDS:
        root = BUILD / "company" / str(seed)
        if not (root / "truth" / "messages.json").exists():
            generate(root, build(root, seed), mode="replay")
        tables = load_tables(root / "data")
        trace = read_trace(root)
        orders = tables["orders"].copy()
        orders["date"] = pd.to_datetime(orders["date"]).dt.strftime("%Y-%m-%d")
        known = set(orders["customer"])
        days = [d.strftime("%Y-%m-%d") for d in pd.date_range(orders["date"].min(), orders["date"].max())]
        days = pd.Index(days)
        per_day = orders.groupby(["customer", "date"])["cases"].sum()
        depot = orders.groupby("customer")["depot"].first()
        stores = {
            c: {"depot": depot[c], "by_day": per_day[c].to_dict()}
            for c in known
        }
        inbox = tables["messages"]
        cases = []

        used = set()
        for row in trace["mentions"]:
            b = row["belief"]
            used.add((row["timestamp"], row["thread"], row["speaker"]))
            if b["customers"] and b["fact_type"] == "none":
                unmapped[row["event"]] += 1
                store = next((c for c in b["customers"] if names(c, row["text"])), None)
                cases.append(("background", row["event"], store or b["customers"][0], store is not None, row, {}))
            elif b["customers"]:
                store = next((c for c in b["customers"] if names(c, row["text"])), None)
                named = store is not None
                store = store or b["customers"][0]
                expect = {
                    "event": row["event"],
                    "what": expected_what(b),
                    "start": b["start"],
                    "end": b["end"],
                    "true": row["event"] != "false_claim",
                    "named": named,
                }
                cases.append(("report", b["fact_type"], store, named, row, expect))
            else:
                label = b["fact_type"] if b["fact_type"] != "none" else row["event"]
                store, named = store_rule(row["text"], known)
                cases.append(("elsewhere", label, store, named, row, {}))
        for trap in trace["traps"]:
            if trap["kind"] == "two_channels":
                continue
            for src in trap["sources"]:
                used.add((src["timestamp"], src["thread"], src["speaker"]))
                store, named = store_rule(src["text"], known)
                cases.append(("trap", trap["kind"], store, named, src, {}))
        pool = [
            r
            for r in inbox.to_dict("records")
            if (str(r["timestamp"]), r["thread"], r["speaker"]) not in used and len(str(r["text"]).split()) >= 6
        ]
        for r in random.Random(f"pwd4-company-{seed}").sample(pool, 20):
            r = {**r, "timestamp": str(r["timestamp"])}
            store, named = store_rule(r["text"], known)
            cases.append(("chatter", "chatter", store, named, r, {}))

        k = 0
        for kind, label, store, named, row, expect in cases:
            s = card(stores, days, store, row["timestamp"])
            if s is None:
                skipped += 1
                continue
            cid = f"{seed}-{k}"
            k += 1
            inputs.append({"id": cid, "series": asdict(s), "text": shown(row["timestamp"], row["channel"], row["speaker"], row["text"])})
            answers.append(
                {
                    "id": cid,
                    "seed": seed,
                    "kind_of_case": kind,
                    "label": label,
                    "store": store,
                    "named": named,
                    "channel": row["channel"],
                    "speaker": row["speaker"],
                    "timestamp": row["timestamp"],
                    "expect": expect,
                }
            )
    save(BUILD / "inputs" / "company.json", inputs)
    save(BUILD / "company" / "answers.json", answers)
    print("cases", len(answers), "skipped_short", skipped, "background", dict(unmapped))
    print(dict(Counter(a["kind_of_case"] for a in answers)))
    for kind in ("report", "background", "elsewhere", "trap", "chatter"):
        print(kind, dict(Counter(a["label"] for a in answers if a["kind_of_case"] == kind)))


def tag(habit, model, tool=2):
    return f"company-{habit}-{model}" if tool == 2 else f"company-{habit}-{model}-t{tool}"


def run(habit="plain", model="cheap", record=False, workers=8, limit=0.5, tool=2):
    guard()
    cases = read(BUILD / "inputs" / "company.json")
    budget = Budget() if record else None
    if budget:
        budget.limit = min(budget.limit, budget.spent + limit)
    out = {}

    def work(i, case):
        client = Client(budget)
        filed = assistant.fill(
            series(case["series"]),
            Source(case["id"], case["text"]),
            client,
            habit=habit,
            strong=model == "strong",
            alt=model == "other",
            tool=tool,
        )
        out[case["id"]] = [asdict(n) for n in filed]

    batch(work, cases, workers, budget)
    save(BUILD / "fills" / f"{tag(habit, model, tool)}.json", out)


def first(piece):
    return piece.start or (piece.day[0] if piece.day else None)


def after(piece):
    return piece.end or (piece.day[1] if piece.day else None)


def judge(pieces, expect):
    """For each kept piece: does it have the right kind, start and end?"""
    rows = []
    for p in pieces:
        what = p.what == expect["what"]
        a = first(p)
        start = what and a is not None and a.date().isoformat() == expect["start"]
        if expect["end"] is None:
            end = what and (p.lasting or (p.end is None and p.day is None))
        else:
            b = after(p)
            stop = (date.fromisoformat(expect["end"]) + timedelta(days=1)).isoformat()
            end = what and b is not None and b.date().isoformat() == stop
        rows.append((what, start, end))
    return rows


def tally(rows):
    out = dict.fromkeys(KEYS, 0)
    for r in rows:
        out["n"] += 1
        for key in KEYS[1:]:
            out[key] += bool(r[key])
    return out


def plain(rows):
    out = {"n": 0, "filed": 0, "kept": 0, "asked": 0}
    for r in rows:
        out["n"] += 1
        out["filed"] += bool(r["filed"])
        out["kept"] += bool(r["kept"])
        out["asked"] += bool(r["asked"])
    return out


def echo(rows, inputs, fills, rules):
    """Chat repeats itself: a person tells their assistant, the assistant echoes, the person tells a colleague.

    Every turn about one event at one store goes into one record, as texts arriving for the series the last
    turn is shown with. Counted: events where two or more turns carry the claim, how many of those have one
    human voice behind them, and what the record then does.
    """
    from loop import form
    from loop.ledger import Ledger

    out = {}
    for name, flag in (("true", True), ("false_claim", False)):
        groups = defaultdict(list)
        for r in rows:
            if r["expect"]["true"] == flag:
                groups[(r["seed"], r["expect"]["event"], r["store"])].append(r)
        tally = Counter(groups=len(groups))
        for g in groups.values():
            said = [r for r in g if r["what_right"]]
            led = Ledger(series(inputs[max(g, key=lambda r: r["timestamp"])["id"]]["series"]), rules)
            for r in g:
                for d in fills[r["id"]]:
                    led.add(form.Note(**d))
            events = [e for e in led.events() if e.what == g[0]["expect"]["what"]]
            tally["two_texts"] += len(said) >= 2
            tally["two_texts_one_voice"] += len(said) >= 2 and len({r["speaker"] for r in said} - {"assistant"}) <= 1
            tally["applied"] += any(e.status == "applied" for e in events)
            tally["unconfirmed"] += any(e.status == "unconfirmed" for e in events) and not any(
                e.status == "applied" for e in events
            )
        out[name] = dict(tally)
    return out


def score(habit="plain", model="cheap", rules=None, tool=2, name=""):
    """Score one assistant's notes against the truth. `name` keeps a later round's score beside an earlier one's."""
    from loop import form
    from loop.ledger import Ledger, Rules

    rules = rules or Rules()

    inputs = {c["id"]: c for c in read(BUILD / "inputs" / "company.json")}
    answers = read(BUILD / "company" / "answers.json")
    fills = read(BUILD / "fills" / f"{tag(habit, model, tool)}.json")
    if set(fills) != set(inputs):
        raise ValueError("Fills file does not match the cases")
    rows, reasons, failures = [], Counter(), []
    for a in answers:
        case = inputs[a["id"]]
        led = Ledger(series(case["series"]), rules)
        notes = [form.Note(**d) for d in fills[a["id"]]]
        listed = []
        for note in notes:
            before = len(led.pieces)
            reason = led.add(note)
            piece = led.pieces[before] if reason is None and len(led.pieces) > before else None
            listed.append((note, reason, piece))
            if reason is not None:
                reasons[reason] += 1
        # A hedged claim is kept for a question only. It is no witness, so it is counted apart from what is stated.
        stated = [p for p in led.pieces if not p.hedged]
        unsure = [p for p in led.pieces if p.hedged]
        asks = {q["id"] for q in led.questions(limit=rules.asks)}
        put = [e for e in led.events() if e.hedged and e.key in asks]
        row = {**a, "filed": len(notes), "kept": len(stated), "asked": bool(put)}
        if a["kind_of_case"] == "report":
            judged = judge(stated, a["expect"])
            row["what_right"] = any(w for w, _, _ in judged)
            row["start_right"] = any(s for _, s, _ in judged)
            row["end_right"] = any(e for _, _, e in judged)
            row["all_right"] = any(s and e for _, s, e in judged)
            row["wrong_kind"] = bool(stated) and not row["what_right"]
            row["end_words_empty"] = not any(n.end_words for n in notes)
            # The text names a cause and its dates and no direction. Filing it as "event" is right, and it changes nothing.
            row["cause_only"] = not row["what_right"] and any(s and e for _, s, e in judge(stated, {**a["expect"], "what": "event"}))
            row["asked_right"] = bool(put) and any(s and e for _, s, e in judge(unsure, a["expect"]))
            if a["expect"]["true"] and not row["all_right"] and len(failures) < 60:
                failures.append(
                    {
                        "id": a["id"],
                        "label": a["label"],
                        "text": case["text"],
                        "expect": a["expect"],
                        "notes": [
                            {
                                "what": n.what,
                                "status": n.status,
                                "subject_words": n.subject_words,
                                "start_words": n.start_words,
                                "end_words": n.end_words,
                                "length_words": n.length_words,
                                "reason": r,
                                "start": first(p).isoformat() if p and first(p) else None,
                                "end": after(p).isoformat() if p and after(p) else None,
                            }
                            for n, r, p in listed
                        ],
                    }
                )
        rows.append(row)
    reports = [r for r in rows if r["kind_of_case"] == "report"]
    true = [r for r in reports if r["expect"]["true"]]
    false = [r for r in reports if not r["expect"]["true"]]
    quiet = [r for r in rows if r["kind_of_case"] in ("elsewhere", "chatter", "trap")]
    labels = sorted({r["label"] for r in true})
    result = {
        "habit": habit,
        "model": model,
        **({"tool": tool} if tool != 2 else {}),
        "seeds": sorted({r["seed"] for r in rows}),
        "cases": len(rows),
        "reports": {
            "true": tally(true),
            "false_claim": tally(false),
            "by_label": {k: tally([r for r in true if r["label"] == k]) for k in labels},
            "named_in_text": {
                "yes": tally([r for r in true if r["named"]]),
                "no": tally([r for r in true if not r["named"]]),
            },
        },
        "should_file_nothing": {
            **{k: plain([r for r in rows if r["kind_of_case"] == k]) for k in ("elsewhere", "chatter", "trap")},
            "background": plain([r for r in rows if r["kind_of_case"] == "background"]),
            "trap_by_label": {
                k: plain([r for r in rows if r["kind_of_case"] == "trap" and r["label"] == k])
                for k in sorted({r["label"] for r in rows if r["kind_of_case"] == "trap"})
            },
            "named_in_text": {
                "yes": plain([r for r in quiet if r["named"]]),
                "no": plain([r for r in quiet if not r["named"]]),
            },
        },
        "set_aside_reasons": dict(reasons),
        "notes": {"filed": sum(r["filed"] for r in rows), "kept": sum(r["kept"] for r in rows)},
        "echo": echo(reports, inputs, fills, rules),
        "failures": failures,
    }
    out = Path(__file__).with_name("results") / f"{tag(habit, model, tool)}{'-' + name if name else ''}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, indent=1) + "\n")
    return result


def show(r):
    for key in ("true", "false_claim"):
        print("reports", key, r["reports"][key])
    for key in ("elsewhere", "chatter", "trap", "background"):
        print("should_file_nothing", key, r["should_file_nothing"][key])
    print("traps", r["should_file_nothing"]["trap_by_label"])
    print("notes", r["notes"], "echo", r["echo"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=["prepare", "fill", "score"])
    p.add_argument("--habit", default="plain", choices=list(assistant.HABITS))
    p.add_argument("--model", default="cheap", choices=["cheap", "strong", "other"])
    p.add_argument("--record", action="store_true")
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--limit", type=float, default=0.5, help="dollars this run may add")
    p.add_argument("--tool", type=int, default=2, choices=[2, 3], help="the note tool's version")
    p.add_argument("--rules", default="", help="switches for the record, such as maybe=0")
    p.add_argument("--name", default="", help="a suffix for the result file")
    a = p.parse_args()
    if a.step == "prepare":
        prepare()
    elif a.step == "fill":
        run(a.habit, a.model, a.record, a.workers, a.limit, a.tool)
    else:
        from .listen import options

        show(score(a.habit, a.model, rules=options(a.rules), tool=a.tool, name=a.name))
