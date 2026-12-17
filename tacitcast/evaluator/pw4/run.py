"""Chronological driver. Only wire messages, terms and extracted text cross the pipe."""

import json
import os
import subprocess
import sys
from contextlib import contextmanager
from dataclasses import asdict, replace

from company.commitment import ASK_AT, DEADLINE, QUESTION, Notice, at
from company.pw4.channel import Brief, file_text, say
from loop.pw4.desk import ARMS, Message

from .worlds import allocated, cases

MODES = ("human-rate", "default-rate", "oracle", "shared-topic")
BRANCHES = {
    "timely": "on-time",
    "stale": "stale",
    "late": "late",
    "wrong": "wrong",
    "correction": "corrected",
    "silent": "silent",
}


@contextmanager
def worker():
    # A fresh Python process has no harness globals, script, archive or credentials.
    process = subprocess.Popen(
        [sys.executable, "-B", "-m", "company.pw4.worker"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        env={"PATH": os.defpath, "PYTHONUTF8": "1"},
    )

    def send(op, **fields):
        process.stdin.write(json.dumps([op, fields], allow_nan=False) + "\n")
        process.stdin.flush()
        result = process.stdout.readline()
        if not result:
            raise RuntimeError("Decision worker stopped")
        return json.loads(result)

    try:
        yield send
    finally:
        process.stdin.close()
        process.stdout.close()
        process.wait(timeout=10)


def project(day, m):
    """Only the ERP is a structured allocation. No latent fields on a human message."""
    return asdict(
        Message(
            day.identifier(m.id),
            m.source,
            day.when(m.issued),
            day.when(m.received),
            m.text.replace(
                "6 November", f"{day.terms.delivery[-2:].lstrip('0')} November"
            ),
            day.identifier(m.replaces),
            day.identifier(m.question_id),
            allocated(m.allocation) if m.source == "erp" else None,
        )
    )


def conversation(day, start, mode, tape):
    """Schedule an actual question. Only the simulator handles private facts."""
    q, w = day.terms, day.world
    if not start["sent"] or start["owner"] != q.owner:
        return w, {}
    oracle = mode == "oracle"
    # Already volunteered? A repeat request can still elicit the same report.
    schedule = w.replies
    if oracle or any(m.id.endswith("/disclosure") for m in w.routine):
        schedule = (
            Notice(
                QUESTION + "/1",
                q.owner,
                at(11, 10),
                at(11, 15),
                "",
                question_id=QUESTION,
            ),
        )
    replies, private = [], {}
    for envelope in schedule:
        speaker = "S01" if oracle else q.owner
        known = [
            m
            for m in w.private
            if m.source == speaker and m.received <= envelope.issued
        ]
        if not known:
            continue
        sheet = max(known, key=lambda m: m.received)
        brief = Brief(
            start["question"],
            q.delivery,
            q.orders > 3 and mode != "shared-topic",
            start["prior_buy"],
            allocated(sheet.allocation),
            day.draw,
            bool(envelope.replaces),
        )
        words, key, kind = say(
            tape, brief, 0.07 if mode == "default-rate" else 0.43, perfect=oracle
        )
        replies.append(replace(envelope, text=words, allocation=None))
        private[day.identifier(envelope.id)] = {"kind": kind, "receipt": key}
        if kind == "clarify":
            break
    return replace(w, replies=tuple(replies)), private


def monday(day, mode, send, tape, *, ablate=False):
    """Two decision gates, then a post-lock history update. No costs or truth here."""
    q, w = day.terms, day.world
    terms = asdict(q)
    if mode == "shared-topic":
        # The same four orders exist. Here both parties understand which one
        # the buyer is calling about from their common work context.
        terms["shared_topic"] = True
    initial = send("begin", terms=terms)
    seen, audit, thread = set(), [], {}
    asked = None

    def advance(time):
        for m in w.view(time, asked=asked):
            if m.id in seen:
                continue
            seen.add(m.id)
            fields = project(day, m)
            reading = key = None
            if m.source == q.owner and not (ablate and not m.question_id):
                reading, key = file_text(tape, q.delivery, fields)
            version = send(
                "observe", at=fields["received"], message=fields, reading=reading
            )
            audit.append(
                {
                    "message": fields,
                    "reading": reading,
                    "receipt": key,
                    "version": version,
                    "saying": thread.get(fields["id"]),
                }
            )

    advance(ASK_AT)
    start = send("propose")
    if start["sent"]:
        asked = (start["owner"], ASK_AT)
        w, thread = conversation(day, start, mode, tape)
    advance(at(15, 45) if start["reserve"] else DEADLINE)
    final = send("close")
    next_day = at(9, days=1)
    advance(next_day)
    feedback = send("feedback", at=day.when(next_day))
    return {
        "terms": terms,
        "initial": initial,
        "feed": audit,
        "start": start,
        "final": final,
        "feedback": feedback,
        "checked": day.when(next_day),
    }


def collect(tape):
    """Finish every contact and prediction before the scorer joins any outcomes."""
    predictions = {}
    with worker() as send:
        for mode in MODES:
            for name, days in cases():
                for arm in ARMS:
                    send("new", arm=arm)
                    predictions[mode, name, arm] = [
                        monday(day, mode, send, tape) for day in days
                    ]
        send("new", arm="pwd6")
        pair = dict(cases())["timely"]
        ablated = [monday(day, MODES[0], send, tape, ablate=True) for day in pair]
        resets = {}
        for name, days in cases():
            for arm in ARMS:
                send("new", arm=arm)
                resets[name, arm] = monday(days[1], MODES[0], send, tape)
    return predictions, ablated, resets
