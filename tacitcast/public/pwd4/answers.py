"""Component test of the answer path: a claim is on record, the person answers in words, what does the record hold?

`prepare` and `score` are evaluator side and may read the company's truth and the expectations. `run` is forecast
side and reads only build/pwd4/inputs/answers.json (the series, the claim on record and the person's words),
nothing else. The person's words are written by templates, not by a model.
"""

import argparse
import json
from collections import Counter
from dataclasses import asdict
from datetime import date, datetime, timedelta
from pathlib import Path

from loop import form
from loop.ledger import Ledger, Rules

from . import assistant
from .io import BUILD, Budget, Client, batch, guard, read, save, series
from .listen import options

FORMS = (
    "yes", "yes_restated", "no", "no_window", "end_corrected", "one_day",
    "other_kind", "size_corrected", "ends_at_zero", "dont_know", "no_but_same", "another_stretch",
)  # fmt: skip
SIZES = (1.3, 1.5, 2.0)
DAY = timedelta(days=1)


def say(d, style):
    if style == 0:
        return d.isoformat()
    text = f"{d.day} {d:%B}"
    return text if style == 1 else f"{d:%A} {text}"


def pick(rows):
    """One true, bounded report per event, with a start soon after it is said and an end inside the window."""
    seen = set()
    out = []
    for r in rows:
        e = r["expect"]
        if r["kind_of_case"] != "report" or not e["true"] or e["end"] is None:
            continue
        day = date.fromisoformat(r["timestamp"][:10])
        s = date.fromisoformat(e["start"])
        t = date.fromisoformat(e["end"])
        if not (0 <= (s - day).days < 21 and 1 <= (t - s).days <= 20 and (t - day).days < 27):
            continue
        key = (r["seed"], e["event"], r["store"])
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out


def claim(S, what, first, last, factor=None):
    out = {
        "series": "S1", "subject_words": S, "what": what, "claim_words": "from a text", "status": "scheduled",
        "start_words": first.isoformat(), "end_words": last.isoformat(), "origin": "text-1",
    }  # fmt: skip
    if factor is not None:
        out |= {"size_words": f"{factor:g} times the usual level", "size_means": "times_usual"}
    return out


def cases_for(row, series_dict, j):
    """Twelve (case, expect) pairs for one event, in FORMS order."""
    e = row["expect"]
    S = series_dict["entity"]
    A = date.fromisoformat(e["start"])
    B = date.fromisoformat(e["end"])  # the last day, inclusive
    K = e["what"]
    higher = K == "higher"
    f = SIZES[j % 3]
    style = j % 3
    a, b = say(A, style), say(B, style)
    day = date.fromisoformat(row["timestamp"][:10])
    fx = f"{f:g}"
    T = claim(S, K, A, B, f if higher else None)
    after = lambda d: (d + DAY).isoformat()
    applied = {"want": "applied", "kind": K, "start": A.isoformat(), "end": after(B), "factor": f if higher else None}
    blank = {"kind": None, "start": None, "end": None, "factor": None}
    d = min(3 + j % 4, 27 - (B - day).days)
    B2 = B + timedelta(days=d)
    b2 = say(B2, style)
    A3 = A + timedelta(days=3)
    corrected = (
        f"Partly. It starts on {a} as stated, but it ends on {b}, not on {b2}.",
        f"No, not quite. It starts on {a} as stated, but it ends on {b}, not on {b2}.",
        f"Yes, but it ends on {b}, not on {b2}. It does start on {a}.",
    )[j % 3]
    if K == "stops":
        restated = f"Yes. {S} is closed from {a} until {b}, so it orders nothing then."
        other = f"No. {S} is not just ordering less then. It is closed from {a} until {b}, so its orders drop to zero for the whole stretch."
        same = f"No. {S} is closed from {a} until {b} and orders nothing then, as stated."
        size = (
            claim(S, "lower", A, B, 0.3),
            f"Partly. {S} does order less from {a} until {b}, but about 0.7 times its usual level, not 0.3 times.",
            {"want": "applied", "kind": "lower", "start": A.isoformat(), "end": after(B), "factor": 0.7},
        )
    else:
        restated = f"Yes. {S} orders about {fx} times its usual level from {a} until {b}."
        other = f"No, the opposite. From {a} until {b} {S} orders about {fx} times its usual level."
        same = f"No. {S} orders about {fx} times its usual level from {a} until {b}, as stated."
        size = (
            claim(S, "higher", A, B, 3.0),
            f"Partly. {S} does order more from {a} until {b}, but about {fx} times its usual level, not 3 times.",
            {"want": "applied", "kind": "higher", "start": A.isoformat(), "end": after(B), "factor": f},
        )
    parts = [
        ("yes", T, "Yes, that is right.", applied),
        ("yes_restated", T, restated, applied),
        ("no", T, f"No. Nothing like that is planned for {S}.", {"want": "none"}),
        ("no_window", T, f"No. From {a} until {b} {S} orders as usual.", {"want": "none"}),
        ("end_corrected", claim(S, K, A, B2, f if higher else None), corrected, applied),
        (
            "one_day",
            claim(S, K, A, A3, f if higher else None),
            f"Yes, on {say(A, 2)} only. It is not expected to continue until {say(A3, style)}.",
            applied | {"end": after(A)},
        ),
        ("other_kind", claim(S, "lower", A, B, 0.5), other, applied),
        ("size_corrected", *size),
        (
            "ends_at_zero",
            claim(S, "stops", A, B),
            f"No. {S}'s orders do not drop to zero on {a}. They fall away gradually from {a} and only reach zero on {b}.",
            {"want": "no_stop"},
        ),
        ("dont_know", T, "I don't know. I have nothing on that.", {"want": "open"}),
        ("no_but_same", T, same, applied | {"want": "not_denied"}),
        (
            "another_stretch",
            T,
            f"No, not then. It happens a week later, from {say(A + 7 * DAY, style)} until {say(B + 7 * DAY, style)}.",
            {"want": "none", "moved": (A + 7 * DAY).isoformat()},
        ),
    ]
    out = []
    for form_name, c, words, want in parts:
        key = f"{row['id']}:{form_name}"
        case = {"id": key, "series": series_dict, "claim": c, "answer": words}
        expect = {"id": key, "form": form_name, **blank, **want, "day": A.isoformat()}
        out.append((case, expect))
    return out


def prepare():
    paths = (BUILD / "inputs" / "company.json", BUILD / "company" / "answers.json")
    if not all(p.exists() for p in paths):
        raise FileNotFoundError("Run `python -m public.pwd4.company prepare` first")
    inputs = {c["id"]: c for c in read(paths[0])}
    events = pick(read(paths[1]))
    cases, expects = [], []
    for j, row in enumerate(events):
        for case, expect in cases_for(row, inputs[row["id"]]["series"], j):
            cases.append(case)
            expects.append(expect)
    save(BUILD / "inputs" / "answers.json", cases)
    save(BUILD / "answers" / "expect.json", expects)
    print(f"{len(events)} events, {len(cases)} cases")
    print(dict(Counter(e["form"] for e in expects)))


def run(tool="answer", model="cheap", habit="plain", record=False, workers=8, limit=0.3):
    guard()
    cases = read(BUILD / "inputs" / "answers.json")
    budget = Budget() if record else None
    if budget:
        budget.limit = min(budget.limit, budget.spent + limit)
    out = {}

    def work(i, case):
        t = series(case["series"])
        client = Client(budget)
        ledger = Ledger(t, Rules())
        ledger.add(form.Note(**case["claim"]))
        q = next((x for x in ledger.questions(limit=2) if x["id"].startswith("F")), None)
        if q is None:
            out[case["id"]] = {"asked": False}
            return
        notes = assistant.relay(
            t, q, case["answer"], client, habit=habit, own_tool=tool == "answer",
            strong=model == "strong", alt=model == "other",
        )  # fmt: skip
        out[case["id"]] = {
            "asked": True,
            "question": {k: q[k] for k in ("id", "missing", "question")},
            "notes": [asdict(n) for n in notes],
        }

    batch(work, cases, workers, budget)
    save(BUILD / "fills" / f"answers-{tool}-{habit}-{model}.json", out)


def judge(case, expect, notes, rules):
    """Rebuild the record, let the person answer and say whether it holds the right thing."""
    t = series(case["series"])
    ledger = Ledger(t, rules)
    ledger.add(form.Note(**case["claim"]))
    q = next((x for x in ledger.questions(limit=2) if x["id"].startswith("F")), None)
    if q is None:
        return {"id": case["id"], "form": expect["form"], "asked": False}
    for d in notes:
        ledger.add(form.Note(**d))
    if not notes:
        ledger.answer(q["id"], reply="unsure")
    events = ledger.events()
    day = datetime.fromisoformat(expect["day"])
    applied = [e for e in events if e.family == "forward" and e.status == "applied"]

    def covers(e):
        return e.start <= day < (e.end or e.start + DAY)

    asked_event = next((e for e in events if e.key == q["id"]), None)
    denied = asked_event is not None and asked_event.status == "denied by the person"
    want = expect["want"]
    row = {"id": case["id"], "form": expect["form"], "asked": True}
    if want == "applied":
        one = len(applied) == 1
        e = applied[0] if one else None
        kind = one and e.what == expect["kind"]
        start = one and e.start == datetime.fromisoformat(expect["start"])
        end = one and e.end == datetime.fromisoformat(expect["end"])
        size = one and (
            expect["factor"] is None
            or (e.factor is not None and abs(e.factor - expect["factor"]) <= 0.05 * expect["factor"])
        )
        row |= {"kind_right": kind, "start_right": start, "end_right": end, "size_right": size}
        right = bool(kind and start and end and size)
    elif want == "none":
        right = not any(covers(e) for e in applied)
    elif want == "no_stop":
        right = not any(e.what == "stops" and covers(e) for e in applied)
    elif want == "open":
        right = not any(covers(e) for e in applied) and not denied
    else:  # not_denied
        right = asked_event is not None and not denied
    row |= {
        "right": right,
        "reply": notes[0]["reply"] if notes else "",
        "applied": any(covers(e) for e in applied),
        "denied": denied,
    }
    if expect["form"] == "another_stretch":
        row["moved"] = any(e.start == datetime.fromisoformat(expect["moved"]) for e in applied)
    return row


def score(tool="answer", model="cheap", habit="plain", rules="", name=None):
    cases = read(BUILD / "inputs" / "answers.json")
    expects = {e["id"]: e for e in read(BUILD / "answers" / "expect.json")}
    fills = read(BUILD / "fills" / f"answers-{tool}-{habit}-{model}.json")
    chosen = options(rules)
    rows = [judge(c, expects[c["id"]], fills[c["id"]].get("notes", []), chosen) for c in cases]
    asked = [r for r in rows if r["asked"]]
    by_form = {}
    for name_ in FORMS:
        mine = [r for r in rows if r["form"] == name_]
        got = [r for r in mine if r["asked"]]
        by_form[name_] = {
            "n": len(mine),
            "asked": len(got),
            "right": sum(r["right"] for r in got),
            "applied": sum(r["applied"] for r in got),
            "denied": sum(r["denied"] for r in got),
            "replies": dict(Counter(r["reply"] for r in got)),
        }
    marks = [r for r in asked if "kind_right" in r]
    out = {
        "settings": {"tool": tool, "model": model, "habit": habit, "rules": rules},
        "cases": len(rows),
        "asked": len(asked),
        "right": sum(r["right"] for r in asked),
        "share_right": sum(r["right"] for r in asked) / len(asked) if asked else 0.0,
        "by_form": by_form,
        "parts": {
            **{k: sum(r[k] for r in marks) for k in ("kind_right", "start_right", "end_right", "size_right")},
            "n": len(marks),
        },
        "moved": sum(r["moved"] for r in asked if r["form"] == "another_stretch"),
        "rows": rows,
    }
    path = Path(__file__).parent / "results" / f"answers-{name or f'{tool}-{habit}-{model}'}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=["prepare", "run", "score"])
    p.add_argument("--tool", default="answer", choices=["answer", "note"])
    p.add_argument("--model", default="cheap", choices=["cheap", "strong", "other"])
    p.add_argument("--habit", default="plain", choices=list(assistant.HABITS))
    p.add_argument("--record", action="store_true")
    p.add_argument("--limit", type=float, default=0.3)
    p.add_argument("--rules", default="")
    p.add_argument("--name")
    a = p.parse_args()
    if a.step == "prepare":
        prepare()
    elif a.step == "run":
        run(a.tool, a.model, a.habit, a.record, limit=a.limit)
    else:
        score(a.tool, a.model, a.habit, a.rules, a.name)
