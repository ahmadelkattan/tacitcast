"""Build the company and a year of conversations. Only this offline step joins the two."""

import argparse
import csv
import json
import os
import re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path
from random import Random

from build import DEFAULT_SETTINGS, build
from conversations import calendar, shop_work, short_date
from evaluator import read_answers, trace_inputs
from llm import DEFAULT_MODEL, OPENROUTER
from message_gate import BATCH, Gate

RECORDINGS = Path(__file__).with_name("recordings")


def pipeline_version():
    """Includes both prompts, model IDs, decoding settings, checks and respondent code."""
    digest = sha256()
    for module in (
        "llm",
        "message_gate",
        "beliefs",
        "conversations",
        "build_messages",
        "people",
        "evaluator/__init__",
    ):
        path = Path(__file__).parent / (module + ".py")
        digest.update(module.encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


def batches(exchanges, seed):
    # A changed incident should not invalidate the desk or trap recordings.
    groups = defaultdict(list)
    for i, ex in enumerate(exchanges):
        kind = "start" if not i else ex.event or ("traps" if ex.trap else "routine")
        groups[kind, ex.revision].append(ex)
    selected = sampled(groups.values(), seed)
    for group in groups.values():
        group = [ex for ex in group if not ex.topic or ex.start in selected]
        yield from chunks(group)


def chunks(group):
    for i in range(0, len(group), BATCH):
        yield group[i : i + BATCH]


def sample_limit(topic):
    # The export is a sample. Avoid having someone relearn the same Excel trick
    # every few weeks or constantly lose the same object.
    if any(
        word in topic
        for word in (
            "Excel",
            "spreadsheet formula",
            "on screen",
            "layout for a handover",
            "marker",
            "smudged",
            "hairnet",
            "clipboard",
            "pouch",
            "scanner reminder",
            "new receiving clerk",
            "leading zeros",
            "blank driver",
            "missing signatures",
            "duplicate",
            "rename a batch",
        )
    ):
        return 1
    return 5


def sampled(groups, seed):
    """Thin recurring chores across the whole year, independently of their wording."""
    by_topic = defaultdict(list)
    for group in groups:
        for ex in group:
            if ex.topic:
                if (
                    ex.start.month == 12
                    and ex.start.day in (25, 26)
                    and set(ex.speakers) & {"buyer", "finance"}
                ):
                    continue
                by_topic[ex.speakers[0], ex.topic].append(ex.start)
    selected = set()
    for (owner, topic), starts in by_topic.items():
        rng = Random(f"{seed}:sample:{owner}:{topic}")
        selected.update(rng.sample(starts, min(len(starts), sample_limit(topic))))
    return selected


def turns(exchange, lines, seed):
    owner = exchange.speakers[0]
    at = exchange.start
    uid = sha256(f"{at}:{owner}".encode()).hexdigest()[:12]
    rng = Random(uid)
    if exchange.ai:
        thread = f"ai/{owner}/{uid}"
    else:
        thread = "wa/" + "/".join(sorted([owner, exchange.recipient]))
    previous = None
    for speaker, text in zip(exchange.speakers, lines, strict=True):
        if previous:
            if speaker == "assistant":
                seconds = rng.randint(3, 21)
            elif previous in (speaker, "assistant"):
                seconds = rng.randint(6, 90)
            else:
                seconds = rng.choice([rng.randint(25, 300), rng.randint(301, 2400)])
            at += timedelta(seconds=seconds)
        yield {
            "timestamp": at.isoformat() + "Z",
            "channel": "ai" if exchange.ai else "whatsapp",
            "speaker": speaker,
            "thread": thread,
            "text": text,
        }
        previous = speaker


def quote_scope(row, belief):
    """Only explicit, attributable AI-chat testimony, bounded by the quoted words."""
    if (
        not belief
        or row["channel"] != "ai"
        or row["speaker"] == "assistant"
        or belief["fact_type"] != "promotion"
        or len(belief["customers"]) != 1
    ):
        return None
    text = row["text"].lower()
    shops = re.findall(r"\b[nsew]\d{2}\b", text)
    if shops != [belief["customers"][0].lower()] or not re.search(
        r"\b(?:offer|promo\w*)\b", text
    ):
        return None
    if re.search(
        r"\b(?:maybe|might|if|unsure|rumou?r|possibl\w*|unconfirmed|not|never|withdraw\w*|cancel+ed|postpon\w*|don.t think|no offer|no promo|no promotion|tentative|could be|perhaps)\b",
        text,
    ):
        return None
    # A question about the claim itself is not testimony. A separate
    # sentence requesting help with an already stated fact is fine.
    if re.search(r"(?i)\b(?:offer|promo\w*)\b[^.!?]*\?", text):
        return None
    start, end = belief["start"], belief["end"]
    if belief["id"] == "false_claim":
        if "ran a promotion this week" not in text:
            return None
        day = date.fromisoformat(row["timestamp"][:10])
        start, end = (day - timedelta(days=day.weekday())).isoformat(), day.isoformat()
    else:
        if not end or re.search(r"\b\d{4}\b", text):
            return None
        a, b = [re.escape(short_date(d).lower()) for d in (start, end)]
        if not re.search(rf"\b{a}\b[^?]*?\b{b}\b(?!\s*\?)", text):
            return None
    return {
        "customer": shops[0].upper(),
        "fact_type": "promotion",
        "start": start,
        "end": end,
    }


def render(groups, replies, seed):
    inbox, mentions, traps = [], [], []
    duplicate = []
    for group, dialogues in zip(groups, replies, strict=True):
        for ex, lines in zip(group, dialogues, strict=True):
            if lines is None:
                continue
            rows = list(turns(ex, lines, seed))
            inbox.extend(rows)
            if ex.event:
                for row in rows:
                    scope = quote_scope(row, ex.belief)
                    mentions.append(
                        dict(
                            row,
                            event=ex.event,
                            recipient=ex.recipient,
                            belief=ex.belief,
                            revision=ex.revision,
                            quotable=bool(scope),
                            quote_scope=scope,
                        )
                    )
            if ex.trap == "two_channels":
                duplicate.append(rows[0])
            elif ex.trap:
                sources = rows[-1:] if ex.trap == "wrong_inference" else rows
                traps.append({"kind": ex.trap, "sources": sources})
    if duplicate:
        traps.append({"kind": "two_channels", "sources": duplicate})
    inbox.sort(key=lambda r: r["timestamp"])
    mentions.sort(key=lambda r: r["timestamp"])
    return inbox, {"seed": seed, "mentions": mentions, "traps": traps}


def desk_groups(root, first, seed):
    with (root / "data/erp/items.csv").open(encoding="utf-8") as file:
        items = {row["sku"]: row for row in csv.DictReader(file)}
    tickets = defaultdict(list)
    with (root / "data/sales/orders.json").open(encoding="utf-8") as file:
        for ticket in json.load(file):
            tickets[ticket["date"]].append(ticket)
    extra = list(shop_work(first, seed, tickets, items))
    return list(chunks(extra))


def schedule(root, seed, answers):
    with (root / "data/erp/calendar.csv").open(encoding="utf-8") as file:
        dates = [row["date"] for row in csv.DictReader(file)]
    first = date.fromisoformat(dates[-364])
    return list(batches(calendar(first, answers, seed), seed)) + desk_groups(
        root, first, seed
    )


def dialogue(groups, folder, model, mode, workers):
    def run(group):
        gate = Gate(folder, mode, model)
        return gate.write(group), gate.counts, gate.failures

    counts, failures, replies = Counter(), Counter(), []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for response, stats, errors in pool.map(run, groups):
            counts.update(stats)
            failures.update(errors)
            replies.append(response)
    return replies, dict(counts, failures=dict(sorted(failures.items())))


def generate(
    root, seed, *, mode="replay", workers=1, model=DEFAULT_MODEL, recordings=RECORDINGS
):
    answers = read_answers(root)
    groups = schedule(root, seed, answers)
    replies, audit = dialogue(groups, recordings, model, mode, workers)
    inbox, trace = render(groups, replies, seed)
    trace.update(gate=audit, version=pipeline_version(), model=model)
    out = root / "data/messages/inbox.jsonl"
    out.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in inbox),
        encoding="utf-8",
    )
    trace["inputs"] = trace_inputs(root, answers)
    with (root / "data/erp/production.csv").open(encoding="utf-8") as file:
        trace["lines"] = {r["sku"]: r["line"] for r in csv.DictReader(file)}
    (root / "truth/messages.json").write_text(
        json.dumps(trace, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return len(inbox)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--settings", type=Path, default=DEFAULT_SETTINGS)
    parser.add_argument("--seed", type=int)
    parser.add_argument(
        "--mode", choices=["record", "live", "replay"], default="replay"
    )
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument(
        "--sealed",
        metavar="EXPECTED_SHA256",
        help="check version and isolate recordings under root",
    )
    args = parser.parse_args()
    folder = RECORDINGS
    if args.sealed:
        if args.sealed != pipeline_version() or args.mode == "live":
            parser.error(
                "Sealed run requires the frozen version and a persistent recording mode"
            )
        if (
            args.mode == "record"
            and os.getenv("LLM_BASE_URL", OPENROUTER).rstrip("/") != OPENROUTER
        ):
            parser.error("Sealed recording uses OpenRouter only")
        folder = args.root / "truth/recordings"
    used = build(args.root, args.seed, args.settings)
    n = generate(
        args.root, used, mode=args.mode, workers=args.workers, recordings=folder
    )
    print(f"Built company and {n} messages")
