"""Prediction inputs and host attestation. All identity and receipt assumptions are simulations."""

import os
import re
import sys
from datetime import datetime
from pathlib import Path

from loop.ledger import Ledger as Earlier
from loop.pwd6 import ALL, Stamp, StudyRecord
from public.baselines.tape import Tape as Paths
from public.pwd4.io import read, series
from public.pwd4.stream import dated
from public.pwd5.forecast import filed, model
from public.pwd5.guard import guard as previous_guard

from .colleague import _publication

BUILD = Path("build/pwd6")
INPUT = Path("build/pwd5/inputs")
ROOT = Path("public/recordings/pwd6")
HERE = Path(__file__).parent
ISSUER = re.compile(
    r"^(?:FROM|ISSUER|ISSUED BY|AUTHOR|SENDER)\s*:\s*([^\n]+)",
    re.MULTILINE | re.IGNORECASE,
)
METRICS = {
    "electricity consumption": r"consumption|electricity|kilowatts?|power draw",
    "electricity usage": r"usage|electricity|kilowatts?|power draw",
    "occupancy rate": r"occupancy",
    "road occupancy rates": r"occupancy",
    "number of cash withdrawals": r"withdrawals?|cash dispensation",
    "traffic": r"traffic (?:volume|flow|count|density)|vehicle (?:count|density)",
    "sales volume": r"sales",
    "speed": r"speed|velocity",
    "temperature reading": r"temperature",
}


def guard(*, stream="strict", desks=False):
    if stream not in ("strict", "thin1", "thin2"):
        raise ValueError("Unexpected stream")
    previous_guard(
        "pwd6/pool.json",
        "pwd5/inputs/tasks.json",
        f"pwd5/inputs/{stream}.json",
        *(["pwd6/colleague.json", "pwd6/tape.lock"] if desks else []),
        desks=desks,
    )
    from public.pwd4.io import _called_from

    blocked = {
        "public.pwd6.prepare",
        "public.pwd6.opportunity",
        "public.pwd6.evaluate",
        "public.pwd6.analyze",
    }
    if blocked.intersection(sys.modules):
        raise PermissionError("Evaluator loaded")

    def audit(event, args):
        if event == "import" and args[0] in blocked:
            raise PermissionError("Evaluation unavailable")
        if event == "open" and isinstance(args[0], (bytes, str)):
            name = os.path.realpath(os.fsdecode(args[0]))
            if name.endswith("/pwd6/colleague.json") and not _called_from("public/pwd6/contact.py"):
                raise PermissionError("Private desk")
            if any(
                k in name
                for k in (
                    "/opportunities.json",
                    "/build/loop/pool.json",
                    "/pwd6/prepare.py",
                    "/pwd6/results/",
                    "/pwd6/opportunity.py",
                )
            ):
                raise PermissionError("Evaluation unavailable")

    sys.addaudithook(audit)


def inputs(stream="strict"):
    tasks = read(INPUT / "tasks.json")
    arrivals = read(INPUT / f"{stream}.json")
    pool = read(BUILD / "pool.json")
    if len(tasks) != 133 or len(arrivals) != 133:
        raise ValueError("Development rows only")
    for i, (row, keys) in enumerate(zip(tasks, arrivals, strict=True)):
        t = series(row)
        yield i, t, filed(t, keys, pool), pool


def numbers(write=False):
    reader = model(False)
    extra = Paths("timesfm", record=write, folder=ROOT / "paths")
    old = reader._chunk

    def chunk(h, n):
        try:
            return old(h, n)
        except FileNotFoundError:
            return extra(h, n)

    reader._chunk = chunk
    return reader


def source(t, n, text, assume=False):
    # A simulated signed operating notice. A header string is NOT authentication in real use.
    stamp = _publication(text)
    cut = datetime.fromisoformat(t.future[0])
    header = dated(text)
    if header and header[0] >= cut:
        stamp = header[1]
    if assume and not header and not stamp:
        stamp = cut  # Sensitivity only. No such receipt is observed.
    head = "\n".join(text.splitlines()[:12])
    name = ISSUER.search(head)
    office = name.group(1).strip() if name else head.split("\n")[0]
    primary = bool(name or re.search(r"\b(operations|engineering|department)\b", office, re.IGNORECASE))
    metric = METRICS.get(t.variable, re.escape(t.variable))
    matches = bool(re.search(rf"\b(?:{metric})\b", n.claim_words, re.IGNORECASE))
    primary = primary and matches and bool(stamp)
    # A modeled handoff at the end of the stated period. No inferred author identity for anonymous copies.
    return Stamp(
        "assistant",
        "issuer/" + office.casefold() if primary else "unknown",
        stamp,
        stamp,
        primary,
        primary,
        text,
        t.variable,
        t.variable,
    )


def record(t, notes, pool, mode="issuer", weight=1 / 3, owner=True, baseline=None):
    if mode == "pwd4":
        book = Earlier(t)
        for n in notes:
            book.add(n)
        return book
    if mode not in ("issuer", "corroborated", "assumed"):
        raise ValueError("Unknown rule")
    grants = {"owner": ALL} if owner else {}
    stamps = [source(t, n, pool[n.origin], mode == "assumed") for n in notes]
    if mode != "corroborated":
        grants.update({s.observer: ALL for s in stamps if s.firsthand})
    book = StudyRecord(t, grants=grants, weight=weight, baseline=baseline)
    for n, stamp in zip(notes, stamps, strict=True):
        book.file(n, stamp)
    return book


def trace(book):
    if isinstance(book, Earlier):
        return {"events": [e.summary() for e in book.events()]}
    return book.audit()
