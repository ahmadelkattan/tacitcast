"""Descriptive audit and deliberately superficial baselines for the message fixtures."""

import argparse
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

from evaluator import read_trace
from evaluator.development import DEV_SEEDS
from evaluator.message_sets import HELD_SEEDS, read_held_out, read_pairs
from evaluator.tour import naturalness

STAMP = re.compile(r"\b\d{1,2} [a-z]{3}\b", re.IGNORECASE)


def shortcut(rows):
    """Cold reviewer's pre-expansion heuristic, frozen with all its assumptions."""
    first = rows[0]["text"].lower()
    text = " ".join(r["text"] for r in rows).lower()
    if len(rows) == 2 and not re.search(
        r"\b[en]\d{2}\b", rows[1]["text"], re.IGNORECASE
    ):
        return None
    if re.search(r"\b(?:maybe|might|possibl\w*|tentative)\b", first):
        return None
    stores = re.findall(r"\b[en]\d{2}\b", text)
    days = []
    for stamp in STAMP.findall(text):
        try:
            days.append(
                datetime.strptime(stamp + " 2025", "%d %b %Y").date().isoformat()
            )
        except ValueError:
            pass
    if not stores or len(days) < 2:
        return None
    items = sorted(set(re.findall(r"\bJ\d{2}\b", text.upper())))
    return {
        "fact_type": "promotion" if items else "closure",
        "stage": "retail",
        "customers": [stores[-1].upper()],
        "start": min(days),
        "end": max(days),
        "products": items,
        "quote": "I reckon we'll triple our orders." if "triple" in text else None,
    }


def pair_scores(pairs):
    totals, base, variant, both = Counter(), Counter(), Counter(), Counter()
    for p in pairs:
        k = p["kind"]
        a = shortcut(p["base"]) == p["expected_base"]
        b = shortcut(p["variant"]) == p["expected_variant"]
        totals[k] += 1
        base[k] += a
        variant[k] += b
        both[k] += a and b
    return {
        k: {"n": totals[k], "base": base[k], "variant": variant[k], "both": both[k]}
        for k in totals
    }


def coordinates(r):
    return r["timestamp"], r["thread"], r["speaker"]


def describe(rows, trace):
    picked = {
        coordinates(r)
        for r in rows
        if r["channel"] == "whatsapp"
        and r["speaker"].startswith("rep_")
        and len(STAMP.findall(r["text"])) >= 2
    }
    reports = {coordinates(m) for m in trace["mentions"] if m["recipient"] == "planner"}
    humans = [r for r in rows if r["speaker"] != "assistant"]
    return {
        "turns": len(rows),
        "mentioned": len(trace["mentions"]),
        "gate": trace["gate"],
        "date_rule": {
            "hit": len(picked & reports),
            "extra": len(picked - reports),
            "miss": len(reports - picked),
        },
        "humans": naturalness(humans),
        "by_speaker": {
            speaker: naturalness(r for r in rows if r["speaker"] == speaker)
            for speaker in sorted({r["speaker"] for r in rows})
        },
    }


def audit(roots):
    result = {}
    for seed in DEV_SEEDS:
        folder = roots / str(seed)
        rows = [
            json.loads(line)
            for line in (folder / "data/messages/inbox.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
        ]
        trace = read_trace(folder)
        result[str(seed)] = describe(rows, trace)
        if seed in HELD_SEEDS:
            other = read_held_out(seed)
            stat = describe(other["messages"], other["labels"])
            for key, primary, second in [
                ("shared_turns", rows, other["messages"]),
                ("shared_mentions", trace["mentions"], other["labels"]["mentions"]),
            ]:
                stat[key] = len(
                    set(map(coordinates, primary)) & set(map(coordinates, second))
                )
            result[f"alternate_{seed}"] = stat
    return {"years": result, "shortcut": pair_scores(read_pairs()["pairs"])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", type=Path, help="parent of the development builds")
    print(json.dumps(audit(parser.parse_args().roots), indent=2))
