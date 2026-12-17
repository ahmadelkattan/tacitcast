"""Forecast side. Notes arrive, the record settles them, and the forecast changes.

A world is an arrival list: which texts reach the person's assistant for each
task, in which order. The assistant's replies replay from recordings. The loop
itself makes no model call: it reads the notes with code and applies them.
"""

import argparse
from dataclasses import asdict, fields
from pathlib import Path

import numpy as np

from loop.ledger import Ledger, Rules
from loop.types import Source

from . import assistant, person
from .io import (
    BUILD,
    Budget,
    Client,
    Model,
    batch,
    checked,
    guard,
    identity,
    read,
    save,
    series,
)


def options(text):
    """`votes=0,subject=0` style switches for ablations."""
    values = {}
    kinds = {f.name: type(f.default) for f in fields(Rules)}
    for part in filter(None, (text or "").split(",")):
        key, value = part.split("=")
        values[key] = value not in ("0", "false", "False") if kinds[key] is bool else kinds[key](value)
    return Rules(**values)


def run(
    world="own", name=None, habit="plain", model="cheap", rules="", record=False, workers=6, limit=0.5,
    rounds=0, who="model", silent=0.0, confused=0.0, strong_person=False, strong_relay=False, rows="", answer_tool=False,
    tool=2, root=BUILD,
):
    """Round 0 is TimesFM, round 1 the record after the notes, and each further round asks the person.

    `root` is the folder of the task set: its `inputs` hold the detached series and the arrival lists, and its
    `runs` take the forecasts. The person stand-in holds the task's true texts (`true.json`). In a strict world
    they hold only those that were written in time (`known.json`): a document dated after the forecast began
    is not something a person could have answered from.
    """
    root = Path(root)
    guard(root=root, world=world)
    tasks = read(root / "inputs" / "tasks.json")
    arrivals = read(root / "inputs" / f"{world}.json")
    pool = read(BUILD.parent / "loop" / "pool.json")
    # The person's own documents. The person stand-in opens them itself; nothing here holds which they are.
    desk = person.Desk(root, world, pool, read) if rounds else None
    numbers = Model(record)
    budget = Budget() if record else None
    if budget:
        budget.limit = min(budget.limit, budget.spent + limit)
    chosen = options(rules)
    folder = root / "runs" / (name or world)
    kind = {"strong": model == "strong", "alt": model == "other", "strict": not chosen.shapes, "tool": tool}

    only = {int(x) for x in rows.split(",") if x}
    settings = {
        "world": world, "habit": habit, "assistant": model, "rules": rules, "rounds": rounds, "who": who,
        "person": "strong" if strong_person else "cheap", "relay": "strong" if strong_relay else model,
        "silent": silent, "confused": confused, "answer_tool": answer_tool, **({"tool": tool} if tool != 2 else {}),
        "record": asdict(chosen),  # every switch of the record as this run used it, defaults included
    }  # fmt: skip

    def work(i, row):
        if only and i not in only:
            return
        t = series(row["series"])
        client = Client(budget)
        base = numbers(t.history, len(t.future))
        try:
            ledger = Ledger(t, chosen)
        except ValueError as error:
            # The record refuses a clock it cannot read. The forecast is then the forecaster's own at every stage.
            trace = {
                "settings": settings, "series": identity(t), "texts": len(arrivals[i]), "notes": 0, "kept": 0, "aside": {},
                "unused": {}, "first": [], "events": [], "asked": [], "questions": [], "stop": 1 + rounds, "calls": [],
                "refused": str(error),
            }  # fmt: skip
            save(folder / f"{i}.json", trace)
            np.save(folder / f"{i}.npy", checked(np.array([base] * (2 + rounds)), t, 2 + rounds), allow_pickle=False)
            return
        filed, mine = 0, []
        for key in arrivals[i]:
            notes = assistant.fill(t, Source(key, pool[key]), client, habit=habit, **kind)
            filed += len(notes)
            for note in notes:
                ledger.add(note)

        def reply(question):
            """The person stand-in answers. Nothing here reaches the record except through `ledger.add` or `.answer`."""
            if who == "code":
                if not mine:
                    mine.extend(desk.filed(i, t, lambda s: assistant.fill(t, s, client, habit=habit, **kind)))
                told = person.exact(t, question, mine)
                ledger.answer(question["id"], **told)
                return {"answer": {k: str(v) for k, v in told.items() if v not in (None, "")}, "how": "code", "filed": 1}
            words, how = desk.answer(i, t, question, arrivals[i], client, silent=silent, confused=confused, strong=strong_person)
            passing = {**kind, "strong": True} if strong_relay else kind
            notes = assistant.relay(t, question, words, client, habit=habit, own_tool=answer_tool, **passing) if how != "silent" else []
            for note in notes:
                ledger.add(note)
            if not notes:
                ledger.answer(question["id"], reply="unsure")  # asked once; not asked again
            kept = [{k: v for k, v in asdict(n).items() if v not in ("", None) and k != "origin"} for n in notes]
            return {"answer": words, "how": how, "filed": len(notes), "note": kept[0] if kept else None}

        def forecast():
            events = ledger.events()
            return events, ledger.forecast(numbers, events) if any(e.status == "applied" or e.belief for e in events) else base

        events, after = forecast()
        paths, first, asked = [base, after], [e.summary() for e in events], []
        for n in range(rounds):
            questions = ledger.questions(limit=chosen.asks)
            for q in questions:
                asked.append({"round": n + 2, **{k: q[k] for k in ("id", "missing", "worth", "question")}, **reply(q)})
            if questions:
                events, after = forecast()
            paths.append(after)
        reasons = {}
        for _, reason in ledger.aside:
            reasons[reason] = reasons.get(reason, 0) + 1
        trace = {
            "settings": settings,
            "series": identity(t),
            "texts": len(arrivals[i]),
            "notes": filed,
            "kept": sum(not p.hedged for p in ledger.pieces),
            **({"hedged": sum(p.hedged for p in ledger.pieces)} if any(p.hedged for p in ledger.pieces) else {}),
            "aside": reasons,
            "unused": ledger.unused(),
            "first": first,
            "events": [e.summary() for e in events],
            "asked": asked,
            "questions": ledger.questions(),
            "stop": len(paths) - 1,
            "calls": client.calls,
        }
        save(folder / f"{i}.json", trace)
        np.save(folder / f"{i}.npy", checked(np.array(paths), t, len(paths)), allow_pickle=False)

    batch(work, tasks, workers, budget)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("world", choices=["true", "own", "stream", "strict", "pooled"])
    p.add_argument("--name")
    p.add_argument("--habit", default="plain", choices=list(assistant.HABITS))
    p.add_argument("--model", default="cheap", choices=["cheap", "strong", "other"])
    p.add_argument("--rules", default="")
    p.add_argument("--record", action="store_true")
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--limit", type=float, default=0.5)
    p.add_argument("--rounds", type=int, default=0, help="rounds of asking after the notes")
    p.add_argument("--who", default="model", choices=["model", "code"], help="who answers: a model, or code for an upper bound")
    p.add_argument("--silent", type=float, default=0.0, help="share of questions the person does not answer")
    p.add_argument("--confused", type=float, default=0.0, help="share answered from look-alike papers")
    p.add_argument("--strong-person", action="store_true", help="the person stand-in uses the strong model")
    p.add_argument("--strong-relay", action="store_true", help="the assistant passes answers on with the strong model")
    p.add_argument("--rows", default="", help="development sampling: only these task rows")
    p.add_argument("--answer-tool", action="store_true", help="answers are passed on through the answer tool (round 6 on)")
    p.add_argument("--tool", type=int, default=2, choices=[2, 3], help="the note tool's version (3 was tested in round 7 and not adopted)")
    p.add_argument("--root", default=str(BUILD), help="the task set's folder (default: the unlocked development tasks)")
    run(**vars(p.parse_args()))
