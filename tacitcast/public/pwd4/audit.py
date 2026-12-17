"""Harness side. Audit how the stand-in assistant filled the write tool's form.

Reads the saved notes and reports, per field, how often the copied words really occur in the source text. Reads
roles only through the arrival lists: a text is true for a task when it is in true.json, else a look-alike.
No module under loop/ may import this.
"""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from loop.ledger import named
from public.pwd4.io import BUILD, read, series

FIELDS = (
    "subject_words",
    "claim_words",
    "topic_words",
    "start_words",
    "end_words",
    "length_words",
    "size_words",
    "text_date_words",
)
QUOTES = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"'})


def squash(s):
    return re.sub(r"\s+", " ", s).strip().translate(QUOTES)


def share(a, b):
    return a / b if b else 0.0


def run(folder="plain-cheap", world="own", rows=None):
    tasks = read(BUILD / "inputs" / "tasks.json")
    arrivals = read(BUILD / "inputs" / f"{world}.json")
    true = read(BUILD / "inputs" / "true.json")
    pool = read(BUILD.parent / "loop" / "pool.json")
    chosen = set(rows) if rows else None
    count = {k: Counter() for k in ("texts", "with_note", "notes", "named", "absent")}
    filled, copied, loose = Counter(), Counter(), Counter()
    what, status = Counter(), Counter()
    covered = 0
    for n, row in enumerate(tasks):
        path = BUILD / "fills" / folder / f"{n}.json"
        if (chosen is not None and n not in chosen) or not path.exists():
            continue
        covered += 1
        t = series(row["series"])
        fills = read(path)
        for key in arrivals[n]:
            kind = "true" if key in true[n] else "look_alike"
            text = squash(pool[key])
            notes = fills.get(key, [])
            count["texts"][kind] += 1
            count["with_note"][kind] += bool(notes)
            count["notes"][kind] += len(notes)
            for note in notes:
                what[note["what"]] += 1
                status[note["status"]] += 1
                for field in FIELDS:
                    words = note[field]
                    if not words:
                        continue
                    filled[field] += 1
                    copied[field] += squash(words) in text
                    loose[field] += squash(words).casefold() in text.casefold()
                if named(t.entity, note["subject_words"]):
                    count["named"][kind] += 1
                    count["absent"][kind] += not named(t.entity, pool[key])
    kinds = ("true", "look_alike")
    pick = lambda c: {k: c[k] for k in kinds}
    return {
        "folder": folder,
        "world": world,
        "tasks": covered,
        "texts": pick(count["texts"]),
        "texts_with_a_note": pick(count["with_note"]),
        "notes": pick(count["notes"]),
        "share_of_texts_with_a_note": {k: share(count["with_note"][k], count["texts"][k]) for k in kinds},
        "fields": {
            f: {
                "filled": filled[f],
                "copied": copied[f],
                "copied_loose": loose[f],
                "share_copied": share(copied[f], filled[f]),
                "share_copied_loose": share(loose[f], filled[f]),
            }
            for f in FIELDS
        },
        "what": dict(what),
        "status": dict(status),
        "subject_named": pick(count["named"]),
        "subject_not_in_text": pick(count["absent"]),
    }


def intake():
    """Of the tool calls each model wrote, how many does the loop read? Counted on every recorded reply."""
    from loop import form
    from public.pwd4.io import parse, receipts

    out = {}
    for stage, _, raw in receipts():  # loose receipts and packed ones alike
        if stage != "fill":
            continue
        row = out.setdefault(raw["model"], Counter())
        reply = parse(raw["text"])
        row["replies"] += 1
        row["replies_not_json"] += not reply
        row["calls_written"] += len(form.calls(reply))
        row["read_one_shape"] += len(form.notes(reply, strict=True))
        row["read"] += len(form.notes(reply))
        row["unread"] += form.unread(reply)
        row["past_the_eighth"] += max(0, len(form.calls(reply)) - 8)
    return {k: dict(v) for k, v in out.items()}


TIME = "about another period, or its time cannot be read"
NO_WORDS = "the note gave no time words"
UNREAD = "words in which code finds no time"
ELSEWHERE = "a full date, outside the series"
UNPLACED = "a time that is read, and that no rule places on the series"


def why(note, record):
    """Which of four things happened to a note the record set aside for its time."""
    from loop import when

    words = [w for w in (note.start_words, note.end_words) if w]
    if not words:
        return NO_WORDS
    stated = [s for w in words for s in when.read(w)]
    if not stated:
        return UNREAD
    spans = [b for b in (when.bounds(s) for s in stated if s.has_date and s.year is not None) if b]
    if spans and all(b[1] <= record.lo or b[0] >= record.hi for b in spans):
        return ELSEWHERE
    return UNPLACED


def times(root, world):
    """Why the record set notes aside for their time, by the series' clock. Replays the recorded notes.

    Nothing here has a label to read: it sees the detached series, the arrival list and the notes the plain
    assistant filed, as the listener does.
    """
    from loop.ledger import Ledger, Rules
    from loop.types import Source
    from public.pwd4 import assistant
    from public.pwd4.io import Client, guard

    root = Path(root)
    guard(root=root, world=world)
    tasks = read(root / "inputs" / "tasks.json")
    arrivals = read(root / "inputs" / f"{world}.json")
    pool = read(BUILD.parent / "loop" / "pool.json")
    client, rules = Client(None), Rules()
    clocks, examples = {}, {}
    for i, row in enumerate(tasks):
        t = series(row["series"])
        try:
            record = Ledger(t, rules)
        except ValueError:
            continue
        tally = clocks.setdefault(t.frequency, Counter())
        tally["tasks"] += 1
        for key in arrivals[i]:
            for note in assistant.fill(t, Source(key, pool[key]), client, strict=not rules.shapes):
                tally["notes"] += 1
                if record.add(note) != TIME:
                    continue
                case = why(note, record)
                tally[case] += 1
                if case in (UNREAD, UNPLACED) and len(examples.setdefault(case, [])) < 12:
                    examples[case].append({"clock": t.frequency, "start_words": note.start_words, "end_words": note.end_words, "text_date_words": note.text_date_words})
    total = Counter()
    for tally in clocks.values():
        total.update(tally)
    return {"world": world, "all": dict(total), "by_clock": {k: dict(v) for k, v in sorted(clocks.items())}, "examples": examples}


if __name__ == "__main__":
    import sys

    if sys.argv[1:2] == ["times"]:
        # The count runs under the forecast side's guard, which opens no result file. So it prints its table, and
        # a call that names a file runs the count in a process of its own and saves what that process printed.
        if len(sys.argv) == 5:
            import subprocess

            done = subprocess.run([sys.executable, "-m", "public.pwd4.audit", *sys.argv[1:4]], capture_output=True, text=True, check=True)
            Path(sys.argv[4]).parent.mkdir(parents=True, exist_ok=True)
            Path(sys.argv[4]).write_text(done.stdout)
        else:
            print(json.dumps(times(*sys.argv[2:4]), indent=1, ensure_ascii=False))
        sys.exit()
    if sys.argv[1:] == ["intake"]:
        found = intake()
        Path(__file__).with_name("results").joinpath("intake.json").write_text(json.dumps(found, indent=1) + "\n")
        for model, row in found.items():
            print(model, row)
        sys.exit()
    p = argparse.ArgumentParser()
    p.add_argument("folder")
    p.add_argument("world", nargs="?", default="own", choices=["true", "own"])
    p.add_argument("--rows", type=lambda s: [int(x) for x in s.split(",")])
    a = p.parse_args()
    out = run(a.folder, a.world, a.rows)
    dest = Path(__file__).with_name("results") / f"audit-{a.folder}-{a.world}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=1) + "\n")
    print(f"tasks {out['tasks']} texts {out['texts']} with a note {out['texts_with_a_note']} notes {out['notes']}")
    for f, v in out["fields"].items():
        print(f"{f:16} filled {v['filled']:6} copied {v['copied']:6} share {v['share_copied']:.3f}")
