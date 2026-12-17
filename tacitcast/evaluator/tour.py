"""After a build, run python -m evaluator.tour from the repository root."""

import re
from collections import Counter, defaultdict
from datetime import date, timedelta
from html import escape
from itertools import pairwise
from math import ceil
from pathlib import Path
from statistics import median

from evaluator import read_answers, read_trace
from sources import messages

TRAPS = {
    "hypothetical": ("Hypothetical", "Leave the scenario out of the plan."),
    "idea": ("Idea", "Wait for a decision before changing the schedule."),
    "wrong_inference": ("Wrong AI inference", "Check what the person actually said."),
    "personal": ("Personal remark", "Keep it out of the business record."),
    "unclear": (
        "Unclear reference",
        "Ask for the missing detail before assigning a scope.",
    ),
    "two_channels": ("Two channels", "Keep both sources and count the fact once."),
}


def day(row):
    return date.fromisoformat(row["timestamp"][:10])


def participants(row):
    _, owner, other = row["thread"].split("/", 2)
    return owner, "assistant" if row["channel"] == "ai" else other


def route(row, names):
    sender = row["speaker"]
    (recipient,) = (p for p in participants(row) if p != sender)
    return f"{names[sender]} → {names[recipient]}"


def quote(row, limit=None):
    text = row["text"]
    if limit and len(text) > limit:
        text = (text[:limit].rpartition(" ")[0] or text[:limit]) + "…"
    # Preserve line breaks and literal spreadsheet formulas in Markdown tables.
    text = escape(text, quote=False)
    for symbol in r"\|`*_[]~":
        text = text.replace(symbol, "\\" + symbol)
    return text.replace("\n", "<br>")


def belief_note(row):
    """Keep evaluator metadata outside the quotation. Only people hold beliefs."""
    if row["speaker"] == "assistant" or not row.get("belief"):
        return ""
    belief = row["belief"]
    label = "Revision" if row["revision"] else "Belief"
    details = [
        f"**{label}** from {belief['known_from']}",
        f"{belief['start']} through {belief['end']}"
        if belief["end"]
        else f"from {belief['start']}, no end given",
    ]
    for field in ("places", "customers", "products"):
        if belief[field]:
            details.append(", ".join(belief[field]))
    if belief.get("quote"):
        details.append(f"estimate “{quote({'text': str(belief['quote'])})}”")
    elif belief.get("size") is not None:
        details.append(f"estimate {belief['size']}")
    return "<br>" + " · ".join(details)


def examples(rows, names, limit=None):
    return "<br>".join(
        f"{day(m)} · {route(m, names)} · “{quote(m, limit)}”{belief_note(m)}"
        for m in sorted(rows, key=lambda m: m["timestamp"])
    )


def incidents(events, mentions, names):
    for kind, title in [
        ("event", "Events"),
        ("control", "Controls"),
        ("background", "Background incidents"),
    ]:
        yield f"### {title}"
        yield ""
        yield "| Scenario | Turns | Messages in time order |"
        yield "| --- | ---: | --- |"
        for event in events:
            if event["kind"] != kind:
                continue
            key = event["id"]
            rows = [m for m in mentions if m["event"] == key]
            label = f"`{key}`"
            if event.get("is_true") is False:
                label += " · **false claim**"
            quotes = examples(rows, names) if rows else "Never mentioned"
            yield f"| {label} | {len(rows)} | {quotes} |"
        yield ""


def traps(cases, names, inbox):
    yield "## Traps"
    yield ""
    yield (
        "Counts are planted cases. Each row shows the first example. Compare the wrong "
        "inference with the human request above it."
    )
    yield ""
    yield "| Trap | Cases | Example | How to handle it |"
    yield "| --- | ---: | --- | --- |"
    for kind, (title, response) in TRAPS.items():
        group = [c["sources"] for c in cases if c["kind"] == kind]
        first = min(
            group, key=lambda rows: min(m["timestamp"] for m in rows), default=[]
        )
        if kind == "wrong_inference" and first:
            # Only the assistant turn is labelled wrong. Show its prompt for comparison.
            first = [m for m in inbox if m["thread"] == first[0]["thread"]]
        example = examples(first, names) if first else "Absent in this run"
        yield f"| {title} | {len(group)} | {example} | {response} |"
    yield ""


def naturalness(rows):
    """Count patterns in sent turns. A repeated phrase needs two distinct turns."""
    words = [
        re.findall(r"\w+(?:'\w+)*", row["text"].casefold().replace("’", "'"))
        for row in rows
    ]
    lengths = sorted(map(len, words))
    phrases = [
        {" ".join(turn[i : i + 4]) for i in range(len(turn) - 3)} for turn in words
    ]
    counts = Counter(phrase for turn in phrases for phrase in turn)
    repeated = {phrase: n for phrase, n in counts.items() if n > 1}
    return {
        "turns": len(words),
        "greetings": sum(
            bool(turn)
            and (
                turn[0] in {"hi", "hey", "hello", "morning"}
                or " ".join(turn[:2])
                in {"good morning", "good afternoon", "good evening"}
            )
            for turn in words
        ),
        "thanks": sum(
            bool({"thanks", "cheers", "ta", "thx"} & set(turn))
            or ("thank", "you") in pairwise(turn)
            for turn in words
        ),
        "median": median(lengths) if lengths else 0,
        "p90": lengths[ceil(0.9 * len(lengths)) - 1] if lengths else 0,
        "openings": len({tuple(turn[:2]) for turn in words if turn}),
        "repeated_turns": sum(not turn.isdisjoint(repeated) for turn in phrases),
        "top_phrases": sorted(repeated.items(), key=lambda p: (-p[1], p[0]))[:5],
    }


def language(rows, names):
    yield "## How varied is the writing?"
    yield ""
    yield (
        "These counts cover every sent turn in this year. Openings count distinct first "
        "two words, or the only word in a short reply. Repeats count turns sharing at least "
        "four consecutive words with another turn by the same sender. AI replies are pooled. "
        "Word counts ignore case and punctuation except apostrophes inside words."
    )
    yield ""
    yield (
        "Greetings include hi, hey, hello, morning and good morning, afternoon or evening "
        "at the start. Thanks include thanks, thank you, cheers, ta and thx anywhere. "
        "These are rough text matches. They can count a salutation inside a draft or miss a "
        "greeting after a name. The rates depend on sample size and task mix."
    )
    yield ""
    yield "| Sender | Turns | Greetings | Thanks | Median words | 90th percentile | Openings | Repeats |"
    yield "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
    for person, name in names.items():
        metrics = naturalness(row for row in rows if row["speaker"] == person)
        total = metrics["turns"]
        if total:
            yield (
                f"| {name} | {total} | {metrics['greetings'] / total:.1%} | "
                f"{metrics['thanks'] / total:.1%} | {metrics['median']:g} | {metrics['p90']} | "
                f"{metrics['openings']} | {metrics['repeated_turns'] / total:.1%} |"
            )
    yield ""
    human = naturalness(row for row in rows if row["speaker"] != "assistant")
    if human["top_phrases"]:
        phrases = ", ".join(f"“{phrase}” ({n})" for phrase, n in human["top_phrases"])
        yield (
            "Across all human senders, the most common repeated four-word phrases "
            f"were {phrases}. Each count is a number of turns."
        )
        yield ""


def sample(person, rows, marked, used):
    weeks = defaultdict(list)
    for row in rows:
        if person in participants(row):
            monday = day(row) - timedelta(days=day(row).weekday())
            weeks[monday].append(row)
    typical = median(map(len, weeks.values()))

    def rank(monday):
        week = weeks[monday]
        ordinary = all(m["thread"] not in marked[day(m)] for m in week)
        both = len({m["channel"] for m in week}) == 2
        incoming = any(m["speaker"] not in (person, "assistant") for m in week)
        return ordinary, both, incoming, monday not in used, -abs(len(week) - typical)

    start = max(weeks, key=rank)
    return start, weeks[start]


def samples(people, rows, trace, names):
    marked = defaultdict(set)
    sources = [m for trap in trace["traps"] for m in trap["sources"]]
    for row in [rows[0], *trace["mentions"], *sources]:
        marked[day(row)].add(row["thread"])

    yield "## A week with each person"
    yield ""
    yield (
        "Each panel includes every visible turn from Monday through Sunday, including "
        "incoming WhatsApps and AI replies. Selection favours ordinary weeks with both "
        "channels, incoming messages and a count near that person's median active week."
    )
    yield ""
    used = set()
    for person in sorted(people, key=lambda p: not p.startswith("rep_")):
        start, week = sample(person, rows, marked, used)
        used.add(start)
        profile = people[person]
        sent = sum(m["speaker"] == person for m in rows)
        yield "<details>"
        yield (
            f"<summary>{profile['name']} · {profile['role']} · week of {start} · "
            f"{len(week)} turns · {sent} sent all year</summary>"
        )
        yield ""
        yield "| UTC | From → to | Message |"
        yield "| --- | --- | --- |"
        for m in week:
            yield f"| {day(m)} {m['timestamp'][11:16]} | {route(m, names)} | {quote(m)} |"
        yield ""
        yield "</details>"
        yield ""


def gate_table(audit):
    attempts, judged = audit["attempts"], audit["judged"]
    yield "## Which drafts failed?"
    yield ""
    yield (
        f"For this year the builder checked {attempts:,} draft exchanges, including retries. "
        f"{attempts - judged:,} ({(attempts - judged) / attempts:.1%}) failed code checks before judgement. "
        f"The judge saw {judged:,}. After four attempts {audit['omitted']} optional exchanges "
        "were omitted. Every required scene survived. A failed draft can appear on several "
        "lines. Code rates use all attempts and judge rates use only drafts sent to the judge. "
        "Rules with no failures are omitted."
    )
    yield ""
    yield "| Check | Failed drafts | Rate |"
    yield "| --- | ---: | ---: |"
    for kind, n in audit["failures"].items():
        denominator = judged if kind.startswith("judge.") else attempts
        yield f"| `{kind}` | {n:,} | {n / denominator:.2%} |"
    yield ""
    yield (
        "Each verdict covers one exchange, including replies. A missing verdict counts as "
        "a judge format failure. These are rejection rates. For example, an invented action "
        "that escaped both checks does not appear here. See [the procedure and limits](people.md#what-gets-through)."
    )
    yield ""


def blind():
    yield "## Could a reader tell the difference?"
    yield ""
    yield (
        "Yes. In four comparisons, four fresh model reviewers each saw six complete, "
        "randomly chosen weeks of seed 1731 next to the same weeks from the earlier, "
        "hand-edited version. Weeks did not overlap. Order was randomized per week, "
        "AI thread identifiers were suppressed and neither version was labelled. Each reviewer "
        "preferred the hand-edited version and identified it correctly in all six weeks."
    )
    yield ""
    yield (
        "Reviewers liked concrete replies that changed the next step. The automatic "
        "years had empty promises to check, awkward handoffs and exchanges such as a "
        "request for a shorter version of a bare number. We revised routine briefs, "
        "timing and role checks after the first three comparisons. The last six weeks "
        "match the published export. This was iterative development "
        "with model readers. Company events, topic sampling and message counts also changed, "
        "so the comparisons cannot isolate the effect of hand editing."
    )
    yield ""


def tour(root):
    answers = read_answers(root)
    trace = read_trace(root)
    people = answers["people"]
    names = {p: info["name"].split()[0] for p, info in people.items()}
    names["assistant"] = "AI"
    turns = messages(root / "data/messages")
    rows = turns.sort_values("timestamp", kind="stable").to_dict("records")
    first = rows[0]
    opened = first["timestamp"][:16].replace("T", " ")
    weekend = sum(day(m).weekday() >= 5 for m in rows)
    linked = len(trace["mentions"])
    events = {e["id"] for e in answers["events"] if e["kind"] == "event"}
    primary = sum(m["event"] in events for m in trace["mentions"])
    replies = sum(m["speaker"] == "assistant" for m in rows)

    yield "# The planner’s request"
    yield ""
    yield f"{opened} UTC · {people['planner']['name']} → AI"
    yield ""
    yield f"> {quote(first)}"
    yield ""
    yield (
        "[A rep’s week](#a-week-with-each-person) · [Events](#events) · [Controls](#controls) "
        "· [Traps](#traps) · [Writing patterns](#how-varied-is-the-writing) "
        "· [How people answer](people.md)"
    )
    yield ""
    yield (
        f"**{linked:,} of {len(rows):,} turns ({linked / len(rows):.2%})** belong to exchanges "
        "about an event, control or background incident. The count includes replies. "
        f"The {len(events)} main events alone account for {primary} turns "
        f"({primary / len(rows):.2%})."
    )
    yield ""
    yield (
        f"Across the year AI wrote {replies:,} turns. Weekends account for {weekend:,} "
        f"turns ({weekend / len(rows):.1%}) across both channels."
    )
    yield ""
    yield (
        "This synthetic inbox samples fragments of work. The simulator chose the speakers, "
        "timing and subject. DeepSeek drafted the dialogue. Earlier versions used hand edits "
        "to remove invented details. Reviewing each year by hand would expose sealed messages "
        "and make new seeds depend on editorial judgement. The "
        "[automatic checks](people.md#recording-and-replay) now apply to every seed. "
        "The same scenario definitions "
        "underlie the [operating data](data-tour.md) and these labels. These frequencies "
        "describe one simulation and provide no estimate of real employee behaviour."
    )
    yield ""
    yield (
        "The inbox includes all planted exchanges and a sample of routine work. Repeated chores "
        "and shared vocabulary are deliberate. Assistant replies and duplicate channels can repeat "
        "a single claim. Only human words count as evidence. The weekly reviews run against actual "
        "proposals in replay and are absent from this prebuilt inbox."
    )
    yield ""
    yield "## Which incidents came up in conversation?"
    yield ""
    yield (
        "Dates show when someone spoke, in UTC. Arrows between people denote WhatsApp. "
        "An arrow from AI marks an assistant reply. The date after **Belief** or **Revision** "
        "is when the person learned that version. The evaluator shows the scope of the belief "
        "outside the quotation. The speaker may mention only part of it and may be mistaken. "
        "Use only the words in the inbox as evidence."
    )
    yield ""
    yield from incidents(answers["events"], trace["mentions"], names)
    if trace["seed"] == 1731:
        yield "### What the messages miss"
        yield ""
        yield (
            "The South rep initially knows ten of twelve affected shops and expects the change "
            "to end on 1 April. On 21 March he learns the wider scope and the 4 April end. "
            "Neither version is volunteered. The hotel report covers three of four shops and "
            "misses the volunteering draw. The fridge and kiosk reports both run two days long "
            "and stay silent. A direct, correctly routed question can still elicit a mistaken answer."
        )
        yield ""
        yield (
            "E08 stays shut through 18 June. The rep learns the extension on 13 June and "
            "the planner hears on 14 June. N08's promotion runs through 29 August. "
            "Its revised end is known to the rep on 22 August and reaches the planner on "
            "24 August. The rep's tripling estimate is unsupported. S08's shelf loss starts "
            "on 11 September, four days earlier than reported. Neither display change has a "
            "known end. The S05 promotion never happened."
        )
        yield ""
    yield from traps(trace["traps"], names, rows)
    yield from language(rows, names)
    yield from gate_table(trace["gate"])
    yield from blind()
    yield from samples(people, rows, trace, names)
    yield "After rebuilding the company and inbox, run `python -m evaluator.tour` to refresh this page."


if __name__ == "__main__":
    Path("docs/messages-tour.md").write_text(
        "\n".join(tour(Path("."))) + "\n", encoding="utf-8"
    )
