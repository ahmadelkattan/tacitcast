"""Evaluator side. One development task from a text arriving to the forecast change, printed step by step.

    python -m public.pwd4.walk 49                    # row 49 of the unlocked tasks, in the strict stream
    python -m public.pwd4.walk 49 --run own-r7       # the same task in another published run

It reads the saved trace of a published run, replays the assistant's recorded notes for the texts behind each
forecast change, and reads the task's scores from the run's result file. It makes no model call, and it opens
no locked task: the rows are those of the unlocked development tasks.
"""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from loop import form
from loop.types import Source

from . import assistant, study
from .io import BUILD, Client, read, series

RESULTS = Path(__file__).with_name("results")
SHOWN = ("what", "status", "subject_words", "claim_words", "start_words", "end_words", "length_words", "size_words", "size_means", "text_date_words")


def excerpt(text, words, width=420):
    """The part of a text around the copied words."""
    flat = " ".join(text.split())
    at = flat.find(" ".join(words.split())[:60]) if words else -1
    lo = max(0, max(at, 0) - width // 3)
    return ("…" if lo else "") + flat[lo : lo + width] + ("…" if lo + width < len(flat) else "")


def event(e):
    size = ", ".join(f"{k} {e[k]}" for k in ("factor", "level", "per_tick") if e.get(k) is not None) or "no size"
    lines = [f"   {e['key']}: {e['what']}, {e['start']} to {e['end']}, {e['ticks']} readings, {size}"]
    lines.append(f"      status: {e['status']}; weight of the texts behind it: {e['support']} ({len(e['texts'])} texts)")
    if e["missing"]:
        lines.append(f"      still missing: {', '.join(e['missing'])}")
    lines += [f"      read by code, {how}" for how in e["how"]]
    return lines


def walk(row, run="strict-r7"):
    how = study.development()[run]
    trace = read(BUILD / "runs" / run / f"{row}.json")
    t = series(read(BUILD / "inputs" / "tasks.json")[row]["series"])
    pool = read(BUILD.parent / "loop" / "pool.json")
    score = json.loads((RESULTS / f"run-{run}.json").read_text())["per_task"][row]
    out = [f"Row {row} of the unlocked development tasks, published run {run}", ""]

    card = form.card(t)
    out += ["1. What the loop makes readable about the series it tracks", f"   name: {card['name']}", f"   about: {card['about']}"]
    out += [f"   readings: every {card['readings']['every']}, from {card['readings']['from']} to {card['readings']['to']}"]
    out += [f"   forecast: from {card['forecast']['from']} to {card['forecast']['to']}", "   wanted:"]
    out += [f"      - {line}" for line in card["wanted"]] + [""]

    out += [f"2. {trace['texts']} texts reach the person's assistant. It files {trace['notes']} notes through the write tool."]
    out += [f"   The record keeps {trace['kept']} and sets the others aside:"]
    out += [f"      {count} {reason}" for reason, count in trace["aside"].items()] + [""]

    first = [e for e in trace["first"] if e["status"] == "applied"] or trace["first"]
    if first:
        client = Client(None)
        key = first[0]["texts"][0]
        kind = {"strong": how.get("model") == "strong", "alt": how.get("model") == "other"}
        notes = assistant.fill(t, Source(key, pool[key]), client, habit=how.get("habit", "plain"), **kind)
        mine = [n for n in notes if n.what == first[0]["what"]] or notes
        out += [f"3. One of those texts ({key[:8]}), and the note filed from it"]
        if mine:
            note = asdict(mine[0])
            out += [f"   text: {excerpt(pool[key], note['claim_words'])}", "   note:"]
            out += [f"      {k}: {note[k]}" for k in SHOWN if note[k] not in ("", None)]
        out += [""]

    out += ["4. The record with no question asked"]
    for e in trace["first"]:
        out += event(e)
    out += [""]

    if trace["asked"]:
        out += ["5. What the record asks, and what comes back"]
        for a in trace["asked"]:
            out += [f"   question {a['id']} (about: {a['missing']}): {a['question']}", f"   the person: {a['answer']}"]
            if a.get("note"):
                out += ["   the assistant passes it on through the answer tool:"]
                out += [f"      {k}: {v}" for k, v in a["note"].items() if k != "claim_words"]
        out += ["", "6. The record after the answers"]
        for e in trace["events"]:
            out += event(e)
        out += [""]

    out += ["7. The forecast (scaled CRPS over the forecast window, lower is better; joined to the outcome afterwards)"]
    out += [f"   the forecaster alone          {score['timesfm']:.3f}", f"   the loop, no question asked   {score['loop']:.3f}"]
    out += [f"   the loop, after asking        {score['last']:.3f}", f"   the supplied reader, for scale {score['reader']:.3f}"]
    return "\n".join(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("row", type=int)
    p.add_argument("--run", default="strict-r7", choices=sorted(study.development()))
    a = p.parse_args()
    print(walk(a.row, a.run))
