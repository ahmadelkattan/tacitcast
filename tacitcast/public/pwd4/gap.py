"""Evaluator side only. Split the gap: do raw supporting texts state each reference change?

A reference change is an operation the supplied reader applied when given the
distilled evidence. For each one on an unlocked task this script asks whether
the raw supporting documents state its start, its end or length, and its size.
Labels and document roles are read here, so nothing in this file may be
imported by the loop. Locked tasks are not opened before the one locked
scoring has been written. After it, `--locked` runs the same split on them, and
its files go under `final` folders.

`packets` writes one file per task for annotators. An annotator (a person or a
model) proposes witnesses: a document ID and a verbatim quote per field. The
annotator's opinion is never counted. `verify` counts a field as stated only
when code finds the quote in that document and finds the reference value in the
quote. `summary` builds the table from verified witnesses alone.
"""

import argparse
import json
import re
import tarfile
from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path

from public import data

from . import lock

BUILD = Path("build/pwd4/gap")
LABELS = Path(__file__).with_name("annotations") / "gap"
SCORED = Path(__file__).with_name("results") / "final" / "locked.json"
HISTORY = Path("build/pwd3/history.json")
GOLD = Path("build/loop")
RESULTS = Path(__file__).with_name("results")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]
WORDS += ["thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
SECONDS = {"second": 1, "minute": 60, "hour": 3600, "day": 86400, "week": 604800}


def chosen(locked):
    """The test for a task's name: the unlocked tasks, or the locked ones once their one scoring exists."""
    hidden = lock.locked_ids()
    if locked and not SCORED.exists():
        raise PermissionError("The locked tasks open only after their one scoring")
    return lambda name: (name in hidden) == locked


def places(locked):
    """Packets, labels and the table: the locked tasks' files stay under `final` folders."""
    if locked:
        return Path("build/pwd4/final/gap/packets"), LABELS.parent / "final" / "gap", RESULTS / "final" / "gap.json"
    return BUILD / "packets", LABELS, RESULTS / "gap.json"


def raw_rows(locked=False):
    """Roles live only in the archive. Skip the other tasks before parsing their content."""
    wanted = chosen(locked)
    rows = {}
    blob = data._verify(data.ARCHIVE.read_bytes())
    with tarfile.open(fileobj=BytesIO(blob), mode="r|gz") as archive:
        for item in archive:
            m = re.fullmatch(r"Dr-CiK_public/tasks/(task_\d+)\.json", item.name)
            if item.isfile() and m and wanted(m[1]):
                row = json.load(archive.extractfile(item))
                if row["labels_public"]:
                    rows[m[1]] = row
    return rows


def references(locked=False):
    """Applied operations of the supplied reader on the chosen tasks, in release order."""
    wanted = chosen(locked)
    out = {}
    for entry in json.loads(HISTORY.read_text()):
        if not wanted(entry["id"]):
            continue
        trace = json.loads((GOLD / entry["split"] / f"gold-{entry['index']}.json").read_text())
        ops = []
        for op in trace["operations"]:
            if op["status"] != "applied":
                continue
            e, w = op["effect"], op["effect"]["window"]
            ops.append(
                {
                    "kind": e["kind"],
                    "shape": e["shape"],
                    "unit": e["unit"],
                    "value": e["value"],
                    "direction": e["direction"],
                    "start": w["start"],
                    "end": w["end"],
                    "duration": w["duration"],
                    "ticks": len(op["steps"]),
                    "distilled": sorted({e["quote"], w["quote"] or e["quote"]}),
                }
            )
        if ops:
            out[entry["id"]] = ops
    return out


def describe(op, frequency):
    what = {
        ("correction", "flat"): "the recorded history is unreliable (bad readings to be ignored) in this window",
        ("correction", "drift"): f"the recorded history carries a growing measurement error of {op['value']} per {frequency.removeprefix('1 ')} from the start time onward",
        ("stop", "flat"): "the series falls to zero (closure or stop) in this future window",
        ("excursion", "flat"): f"the series is temporarily at {op['value']} {'times' if op['unit'] == 'factor' else '% of'} its usual level in this future window",
    }[op["kind"], op["shape"]]
    when = f"starts {op['start']}"
    if op["end"]:
        when += f", ends {op['end']} (inclusive)"
    if op["duration"]:
        when += f", lasts {op['duration']}"
    return f"{what}; {when}."


def packets(locked=False):
    rows, refs = raw_rows(locked), references(locked)
    folder = places(locked)[0]
    folder.mkdir(parents=True, exist_ok=True)
    for name, ops in refs.items():
        row = rows[name]
        s, meta = row["series"], row["task_metadata"]
        packet = {
            "task": name,
            "series": {
                "description": meta["target_description"],
                "frequency": meta["frequency"],
                "history": [s["history_timestamps"][0], s["history_timestamps"][-1]],
                "forecast": [s["future_timestamps"][0], s["future_timestamps"][-1]],
            },
            "changes": [
                {"k": k, "statement": describe(op, meta["frequency"]), **{f: op[f] for f in ("kind", "shape", "unit", "value", "start", "end", "duration")}}
                for k, op in enumerate(ops)
            ],
            "documents": [
                {"id": d["document_id"], "text": d["content"]}
                for d in row["documents"]
                if d["role"] == "supporting"
            ],
        }
        (folder / f"{name}.json").write_text(json.dumps(packet, ensure_ascii=False, indent=1) + "\n")
    print(len(refs), "packets,", sum(map(len, refs.values())), "reference changes")


def _numbers(text):
    """Digits and small spelled numbers in a quote, as floats."""
    text = text.lower().replace(",", "")
    found = {float(x) for x in re.findall(r"(?<![\w.])\d+(?:\.\d+)?", text)}
    for i, word in enumerate(WORDS):
        if re.search(rf"\b{word}\b", text):
            found.add(float(i))
    for word, n in TENS.items():
        for m in re.finditer(rf"\b{word}(?:[ -]({'|'.join(WORDS[1:10])}))?\b", text):
            found.add(float(n + (WORDS.index(m[1]) if m[1] else 0)))
    for word, n in {"twice": 2, "double": 2, "doubl": 2, "triple": 3, "tripl": 3, "quadrupl": 4, "quintupl": 5, "half": 50, "tenth": 10, "quarter": 25, "third": 33}.items():
        if re.search(rf"\b{word}", text):
            found.add(float(n))
    for m in re.finditer(r"\b([a-z]+|\d+)[- ]?fold\b", text):
        if m[1].isdigit():
            found.add(float(m[1]))
        elif m[1] in WORDS:
            found.add(float(WORDS.index(m[1])))
    return found


def moment_in(quote, stamp, coarse=False):
    """Does the text name this date, and this clock time? A daily or coarser series needs no clock."""
    dt = datetime.fromisoformat(stamp)
    q = quote.lower()
    month = MONTHS[dt.month - 1].lower()
    day = (
        f"{dt:%Y-%m-%d}" in q
        or bool(re.search(rf"\b{month[:3]}[a-z]*\.?\s+{dt.day}(?:st|nd|rd|th)?\b", q))
        or bool(re.search(rf"\b{dt.day}(?:st|nd|rd|th)?\s+(?:of\s+)?{month[:3]}", q))
    )
    if coarse or len(stamp) <= 10:
        return day, True
    h12, half = dt.hour % 12 or 12, "a" if dt.hour < 12 else "p"
    second = f":{dt.second:02d}" if dt.second else ""
    clock = bool(re.search(rf"(?<!\d){dt.hour:02d}:{dt.minute:02d}{second}", q)) or bool(
        re.search(rf"(?<![\d:]){h12}(?::{dt.minute:02d})?\s*{half}\.?m\b", q)
    )
    if (dt.hour, dt.minute) == (12, 0):
        clock = clock or "noon" in q or "midday" in q
    if (dt.hour, dt.minute) == (0, 0):
        clock = clock or "midnight" in q
    return day, clock


def length_in(quote, op, step):
    """Which reading of the reference length does the quote state, in any time unit?

    A window from 19:00 to 22:00 on an hourly clock covers four ticks if the end
    tick is included and three if it is not. Both readings are checked.
    """
    if op["duration"]:
        n, unit = op["duration"].split()
        wants = {"length": int(n) * SECONDS[unit.rstrip("s")]}
    elif op["end"]:
        gap = (datetime.fromisoformat(op["end"]) - datetime.fromisoformat(op["start"])).total_seconds()
        wants = {"end tick included": gap + step, "end tick excluded": gap}
    else:
        return None
    q = quote.lower()
    for value in _numbers(q):
        for unit, seconds in SECONDS.items():
            if re.search(rf"\b{unit}s?\b|-{unit}\b", q):
                for name, want in wants.items():
                    if want and abs(value * seconds - want) < 1e-6:
                        return name
    return None


def verify(locked=False):
    """Count only what code can confirm from a verbatim quote in the named document.

    Clock times and lengths must sit in a quote the annotator gave. Dates are
    also searched by code in the full supporting texts, since many documents
    carry the date once in a header and clock times in the body.
    """
    rows, refs = raw_rows(locked), references(locked)
    labelled = places(locked)[1]
    out = []
    for name, ops in refs.items():
        row = rows[name]
        texts = {d["document_id"]: d["content"] for d in row["documents"] if d["role"] == "supporting"}
        stamps = row["series"]["history_timestamps"]
        step = (datetime.fromisoformat(stamps[1]) - datetime.fromisoformat(stamps[0])).total_seconds()
        coarse = step >= 86400
        path = labelled / f"{name}.json"
        labels = {x["k"]: x for x in json.loads(path.read_text())["changes"]} if path.exists() else {}
        for k, op in enumerate(ops):
            label = labels.get(k, {})

            def quotes(*fields, label=label, texts=texts):
                found = []
                for field in fields:
                    for w in label.get(field) or []:
                        doc, quote = w.get("doc"), w.get("quote")
                        if isinstance(quote, str) and quote.strip() and quote in texts.get(doc, ""):
                            found.append((doc, quote))
                return found

            dated = {d for d, t in texts.items() if moment_in(t, op["start"], coarse)[0]}
            quote_both, clock = set(), set()
            for doc, quote in quotes("start"):
                day, hour = moment_in(quote, op["start"], coarse)
                if hour and not coarse:
                    clock.add(doc)
                if day and hour:
                    quote_both.add(doc)
            if coarse:
                clock = set(dated)
            if any(op["start"] in t for t in texts.values()):
                start = "one timestamp"
            elif quote_both:
                start = "one sentence"
            elif clock & dated:
                start = "one document"
            elif clock and dated:
                start = "joined across documents"
            else:
                start = None
            start_docs = {d for d, t in texts.items() if op["start"] in t} or quote_both or (clock & dated) or (clock | dated)

            finish, finish_docs, boundary = None, set(), set()
            if op["end"] or op["duration"]:
                end = op["end"]
                if not end:
                    n, unit = op["duration"].split()
                    after = datetime.fromisoformat(op["start"]) + timedelta(seconds=int(n) * SECONDS[unit.rstrip("s")])
                    end = after.isoformat(sep=" ")
                same_day = end[:10] == op["start"][:10]
                for doc, quote in quotes("end_or_length", "start"):
                    day, hour = moment_in(quote, end, coarse)
                    if hour and (day or (same_day and not coarse)):
                        finish_docs.add(doc)
                        finish = "end"
                    how = length_in(quote, op, step)
                    if how:
                        finish_docs.add(doc)
                        boundary.add(how)
                        finish = finish or "length"
            size = set()
            if op["value"] is not None:
                for doc, quote in quotes("size"):
                    if float(op["value"]) in _numbers(quote):
                        size.add(doc)
            stated = {
                "start": bool(start),
                "finish": (bool(finish) if (op["end"] or op["duration"]) else None),
                "size": (bool(size) if op["value"] is not None else None),
            }
            complete = all(v for v in stated.values() if v is not None)
            groups = [start_docs] + ([finish_docs] if stated["finish"] is not None else []) + ([size] if stated["size"] is not None else [])
            one = sorted(set.intersection(*groups)) if complete and start != "joined across documents" else []
            out.append(
                {
                    "task": name,
                    "k": k,
                    "kind": op["kind"],
                    "shape": op["shape"],
                    "stated": stated,
                    "start_form": start,
                    "finish_form": finish,
                    "length_reading": sorted(boundary),
                    "complete": complete,
                    "single_document": one,
                    "labelled": k in labels,
                }
            )
    return out


def summary(rows):
    n = len(rows)

    def count(test):
        return sum(1 for r in rows if test(r))

    def tally(field):
        out = {}
        for r in rows:
            for value in r[field] if isinstance(r[field], list) else [r[field]]:
                out[str(value)] = out.get(str(value), 0) + 1
        return dict(sorted(out.items()))

    return {
        "reference_changes": n,
        "tasks": len({r["task"] for r in rows}),
        "labelled": count(lambda r: r["labelled"]),
        "start_stated": count(lambda r: r["stated"]["start"]),
        "start_form": tally("start_form"),
        "finish_needed": count(lambda r: r["stated"]["finish"] is not None),
        "finish_stated": count(lambda r: r["stated"]["finish"]),
        "finish_form": tally("finish_form"),
        "length_reading": tally("length_reading"),
        "size_needed": count(lambda r: r["stated"]["size"] is not None),
        "size_stated": count(lambda r: r["stated"]["size"]),
        "all_fields_stated": count(lambda r: r["complete"]),
        "all_fields_in_one_document": count(lambda r: r["single_document"]),
        "needs_a_join_across_documents": count(lambda r: r["complete"] and not r["single_document"]),
        "by_kind": {
            f"{kind}/{shape}": {
                "n": count(lambda r, a=kind, b=shape: (r["kind"], r["shape"]) == (a, b)),
                "complete": count(lambda r, a=kind, b=shape: (r["kind"], r["shape"]) == (a, b) and r["complete"]),
                "single_document": count(lambda r, a=kind, b=shape: (r["kind"], r["shape"]) == (a, b) and r["single_document"]),
            }
            for kind, shape in sorted({(r["kind"], r["shape"]) for r in rows})
        },
        "incomplete": [f"{r['task']}#{r['k']}" for r in rows if not r["complete"]],
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=["packets", "verify"])
    p.add_argument("--locked", action="store_true", help="the locked tasks, after their one scoring")
    a = p.parse_args()
    if a.step == "packets":
        packets(a.locked)
    else:
        rows = verify(a.locked)
        table = places(a.locked)[2]
        table.parent.mkdir(parents=True, exist_ok=True)
        table.write_text(json.dumps({"summary": summary(rows), "changes": rows}, indent=1) + "\n")
        print(json.dumps(summary(rows), indent=1))
