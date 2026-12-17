"""One question per arm. Only the PWD4 Desk opens a person's papers."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

from loop import form as old
from loop.pwd5 import form
from public.pwd4.io import checked, read, save, series
from public.pwd4.person import Desk

from .forecast import filed, general, listen, model
from .guard import guard
from .tape import BUILD, Tape

RELAY = (
    "Relay the person's answer faithfully to the forecasting tool. Output JSON with reply "
    "(yes, no, partly, unsure) about the specific question, plus notes, a list of zero or more "
    "forecast_note arguments for what the person positively asserts. For an open question, use "
    "partly if informative. File no denied events. Use only what the person says. "
    "Do not fill times, durations or amounts from the question. Use the tracking name for the subject. "
    "If the answer is pure confirmation or denial leave notes empty."
)


class Channel:
    def __init__(self, tape):
        self.tape = tape
        self.invalid = False

    def request(self, stage, instruction, data, **kw):
        raw = self.tape.request(stage, instruction, data, **kw)
        self.invalid = not isinstance(raw.get("answer"), str) or not raw["answer"].strip()
        return raw


def conversation(desk, tape, i, t, q):
    channel = Channel(tape)
    words, _ = desk.answer(i, t, q, [], channel, strong=True)
    data = {"tracking": old.card(t), "tool": form.tool(), "question": q["question"], "answer": words}
    reply = tape.request("relay", RELAY, data, tokens=900)
    return {"question": q["question"], "words": words, "relay": reply, "invalid": channel.invalid}


def accept(book, q, chat):
    reply = chat["relay"]
    details = [n for c in old.calls(reply)[:8] if (n := form.parse(c, "account")) and not n.answers and not n.reply]
    says = reply.get("reply")
    if not isinstance(says, str) or says not in old.REPLY:
        says = "unsure"
    if says == "unsure":
        return
    if q["id"] != "general":
        # A question-specific statement can confirm a report. A person only counts once.
        n = details[0] if details else form.Note()
        book.respond(book.person, replace(n, answers=q["id"], reply=says))
        # A restatement or narrowing already entered the record via respond.
        # Filing it again as a separate event can conflict with itself.
        if details and any(e.key == q["id"] and e.said in ("confirmed", "narrowed") for e in book.events()):
            details = details[1:]
    for n in details:
        if n.start_words:
            book.supply(book.person, n)


def run(record=False, write=False, workers=24, take=None, limit=8.0, collect=False):
    guard("pwd5/inputs/tasks.json", "pwd5/inputs/eligible.json", "pwd5/inputs/strict.json", desks=True)
    tasks = [series(d) for d in read(BUILD / "inputs/tasks.json")]
    sliced = set(read(BUILD / "inputs/eligible.json"))
    arrivals = read(BUILD / "inputs/strict.json")
    pool = read(Path("build/loop/pool.json"))
    desks = {mode: Desk(BUILD / mode, "strict", pool, read) for mode in ("full", "slice")}
    numbers = model(write)
    folder = BUILD / "oracle"
    folder.mkdir(exist_ok=True, parents=True)
    with Tape(record, limit) as tape, ThreadPoolExecutor(workers) as executor:

        def work(i):
            t = tasks[i]
            notes = filed(t, arrivals[i], pool)
            q0 = general(t)
            qs = listen(t, notes).questions(1)
            q1 = qs[0] if qs else q0
            log = {"targeted": bool(qs)}
            paths = {}
            for mode, desk in desks.items():
                if mode == "slice" and i not in sliced:
                    continue
                broad = conversation(desk, tape, i, t, q0)
                chosen = conversation(desk, tape, i, t, q1) if qs else broad
                log[mode] = {"general": broad, "loop": chosen}
                if collect:
                    continue
                for name, question, chat, entries in (
                    ("general", q0, broad, []),
                    ("both", q0, broad, notes),
                    ("loop", q1, chosen, notes),
                ):
                    book = listen(t, entries)
                    if question["id"] != "general" and book.questions(1) != qs:
                        raise ValueError("unstable question")
                    accept(book, question, chat)
                    events = book.events()
                    paths[mode + "_" + name] = checked([book.forecast(numbers, events)], t, 1)[0]
                    log[mode][name + "_events"] = [e.summary() for e in events]
                    log[mode][name + "_aside"] = [reason for n, reason in book.aside if n.origin == "account"]
            if not collect:
                save(folder / f"{i}.json", log)
                np.savez_compressed(folder / f"{i}.npz", **paths)
            return [log[mode][arm]["invalid"] for mode in desks if mode in log for arm in ("general", "loop")]

        attempted = bad = 0
        todo = list(range(len(tasks)))[:take]
        for j in range(0, len(todo), 20):
            for flags in executor.map(work, todo[j : j + 20]):
                attempted += len(flags)
                bad += sum(flags)
            print(attempted, "arm replies,", bad, "unusable, cumulative $", round(tape.spent, 6), flush=True)
            if attempted >= 20 and bad / attempted > 0.25:
                raise RuntimeError("unusable answer channel")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--record", action="store_true")
    p.add_argument("--write", action="store_true")
    p.add_argument("--collect", action="store_true")
    p.add_argument("--take", type=int)
    p.add_argument("--limit", type=float, default=8.0)
    p.add_argument("--workers", type=int, default=1)
    run(**vars(p.parse_args()))
