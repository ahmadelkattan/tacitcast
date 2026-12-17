"""The write tool the loop exposes: its name, its description and its fields.

In use, a person's own assistant notices context and calls this tool. The loop
does not control that assistant. It controls only what is written here and what
`card` makes readable about a tracked series. The assistant copies words; code
reads every date and number from the copied words (see `loop.ledger`).
"""

import json
import re
from dataclasses import dataclass, fields

NAME = "forecast_note"

DESCRIPTION = (
    "File a note when a text bears on a tracked series: something that could change it in the future, "
    "something that explains odd or wrong readings in its past, or one piece of such a story. "
    "Texts often carry only one piece: only when it happened, only how long it lasted, only how big it was, or only its cause. "
    "File that piece. The record joins pieces from different texts. "
    "One note per event, and one per separate stretch of time. "
    "Copy one unbroken stretch of the text, with no ellipsis, into every field ending in _words, "
    "and leave a field empty when the text does not say. "
    "Never work out a date or a number the text does not state. "
    "File nothing when the text is about a different place or device than the tracked one."
)

WHAT = {
    "stops": "falls to zero for a time: closed, offline, shut down, no service",
    "higher": "the real level is higher than usual for a time",
    "lower": "the real level is lower than usual for a time",
    "level": "the real level sits at a stated value for a time",
    "limit": "the real level cannot go above or below a stated value",
    "readings_wrong": "recorded past values are wrong or unreliable for a stretch: a fault, a logging error, test data",
    "readings_drift_up": "recorded values carry an error that keeps growing and pushes them up, such as a calibration drift",
    "readings_drift_down": "recorded values carry an error that keeps growing and pushes them down",
    "event": "something happens at a stated time that could move the series, but the text does not say which way: "
    "weather, an incident, a launch, a repair",
}

STATUS = {
    "happened": "it took place, or is under way",
    "scheduled": "it is planned or announced",
    "possible": "it may happen: a forecast, a rumour, a what-if, a comparison with another case",
    "cancelled": "the text says it did not or will not happen",
}

MEANS = {
    "times_usual": "N times the usual level",
    "percent_of_usual": "N percent of the usual level",
    "percent_more": "N percent above the usual level",
    "percent_less": "N percent below the usual level",
    "level": "a value in the series' own units",
    "change": "a rise or fall by N of the series' own units",
    "per_time": "an error growing by N per stretch of time; the stretch is in size_words",
}

FIELDS = {
    "series": "The id of the tracked series this note is about.",
    "subject_words": "Exact words from the text naming the place, device or thing affected.",
    "what": WHAT,
    "claim_words": "The sentence that states it, word for word.",
    "topic_words": "Two to five words from the text naming the event or its cause, so that pieces can be joined.",
    "status": STATUS,
    "start_words": "Exact words saying when it starts. Include the date and the clock time when both are written together.",
    "end_words": "Exact words saying when it ends, if written.",
    "length_words": "Exact words saying how long it lasts, if written.",
    "start": "Your reading of the start as YYYY-MM-DDTHH:MM:SS, only as far as the text states it. Else empty.",
    "end": "Your reading of the end, in the same form. Else empty.",
    "text_date_words": "Exact words giving the date of the text itself, such as a dateline or a header, if any.",
    "size_words": "Exact words stating the size, with its unit and what it is compared with.",
    "size": "The number in size_words, as a number. Else null.",
    "size_means": MEANS,
    "confidence": "From 0 to 1: how sure you are that the text says this about this series.",
}

ANSWER_FIELDS = {
    "answers": "When this note carries the person's answer to one of the open questions on the card, that question's id. "
    "Else empty. In an answer, fill the other fields from the person's own words: what really happens, "
    "when it starts and ends, how long it lasts and how big it is. Leave a field empty when the person did not say.",
    "reply": {
        "yes": "the person confirms what the question states",
        "no": "the person says it is wrong, or that it does not apply to this series",
        "unsure": "the person does not know",
    },
}

# ---- the answer tool (round 6): a person's answer has parts, so it gets a tool of its own ----

ANSWER_NAME = "forecast_answer"

ANSWER_DESCRIPTION = (
    "Pass on the person's answer to one of the open questions on the card. "
    "Say whether the person confirms what the question states, and fill the other fields with what the person says "
    "really happens then. People often confirm one part and correct another: fewer days, other hours, another size, "
    "another kind of change. That is 'partly', and the fields carry the person's version. "
    "When the person says it does not happen, reply 'no'; if they say what happens instead, put that in the fields, "
    "and if they do not, leave the other fields empty. "
    "One call answers one question, about the stretch of time that question names. "
    "If the person also describes another stretch, leave it out of this call. "
    "Copy one unbroken stretch of the person's words, with no ellipsis, into every field ending in _words, "
    "and leave a field empty when the person did not say. Never work out a date or a number the person did not state."
)

REPLY = {
    "yes": "the person confirms all of what the question states",
    "partly": "the person confirms part of it and corrects or limits the rest",
    "no": "the person says it is wrong, or that it does not happen to this series",
    "unsure": "the person does not know",
}

SAID = {
    **WHAT,
    "stops": "the series itself is at zero, or nearly, through the whole stretch: closed, offline, shut down, no service. "
    "A fall that only reaches zero at the end is 'lower'",
    "event": "something happens then that could move the series, but the person does not say which way",
}

ANSWER_TOOL_FIELDS = {
    "series": "The id of the tracked series.",
    "answers": "The id of the open question this answers.",
    "reply": REPLY,
    "what": {"about": "What the person says happens to the tracked series then. Empty when they say only yes, no or that they do not know.", **SAID},
    "claim_words": "The person's sentence that states it, word for word.",
    "start_words": "The person's exact words for when it starts.",
    "end_words": "The person's exact words for when it ends.",
    "length_words": "The person's exact words for how long it lasts, if said.",
    "size_words": "The person's exact words for the size, with its unit and what it is compared with.",
    "size_means": MEANS,
}


def schema(name, description, table, required=()):
    """A tool as assistants are used to seeing one: a name, a description and a JSON schema of its input.

    A field with named choices becomes an enum, and its description lists what each choice means.
    """
    properties = {}
    for key, about in table.items():
        if isinstance(about, dict):
            choices = {k: v for k, v in about.items() if k != "about"}
            lines = "; ".join(f"{k}: {v}" for k, v in choices.items())
            properties[key] = {"type": "string", "enum": list(choices), "description": " ".join(filter(None, (about.get("about"), lines)))}
        else:
            properties[key] = {"type": "string", "description": about}
    return {"name": name, "description": description, "input_schema": {"type": "object", "properties": properties, "required": list(required)}}


def answer_tool():
    """What an assistant sees of the answer tool."""
    return schema(ANSWER_NAME, ANSWER_DESCRIPTION, ANSWER_TOOL_FIELDS, required=("series", "answers", "reply"))


WANTED = (
    "planned closures, outages or maintenance inside the forecast window",
    "events that raise or lower the level inside the forecast window, with their size and hours",
    "faults that made readings wrong inside the reading window, with the affected times",
    "a meter or sensor error that grows over time, with its rate and when it began",
)

# ---- the note tool, version 3 (round 7): a schema like the answer tool, without the fields nothing read ----
#
# Versions 1 and 2 were shown as a home-made table of fields. Version 3 is what assistants are used to: a name, a
# description and a JSON schema. Three fields are gone because no code read them (`topic_words`, `size`,
# `confidence`). Two definitions changed where notes went wrong on other data: "stops" is about the tracked
# series itself, and words that say a change lasts go in the end field. The description is unchanged. The text
# of version 2 stays above, so that every earlier round replays from its recordings.

NOTE_WHAT = {
    **WHAT,
    "stops": "the tracked series itself is at zero, or nearly, for a time: closed, offline, shut down, no service. "
    "When something else closes and the tracked series only falls, that is 'lower'",
}

NOTE_FIELDS = {
    "series": FIELDS["series"],
    "subject_words": FIELDS["subject_words"],
    "what": NOTE_WHAT,
    "claim_words": FIELDS["claim_words"],
    "status": STATUS,
    "start_words": FIELDS["start_words"],
    "end_words": "Exact words saying when it ends, if written. When the text says it does not end, "
    "such as 'permanently' or 'until further notice', copy those words here.",
    "length_words": FIELDS["length_words"],
    "start": FIELDS["start"],
    "end": FIELDS["end"],
    "text_date_words": FIELDS["text_date_words"],
    "size_words": FIELDS["size_words"],
    "size_means": MEANS,
}

NOTE_WANTED = (
    *WANTED,
    "one-off events inside the reading window that made the real level unusually high or low for a time, with their times",
)

VERSIONS = (2, 3)


def tool(answering=False, version=2):
    """What an assistant sees of the note tool. Nothing else about the loop is visible to it.

    Version 2 is the table rounds 1 to 6 showed, with two answer fields once the card carries open questions.
    Version 3 is a schema, and answers go through the answer tool.
    """
    if version == 3:
        return schema(NAME, DESCRIPTION, NOTE_FIELDS, required=("series", "what", "claim_words", "status"))
    return {"name": NAME, "description": DESCRIPTION, "fields": {**FIELDS, **ANSWER_FIELDS} if answering else FIELDS}


def card(series, key="S1", questions=(), version=2):
    """What the loop makes readable about one tracked series and what it still needs."""
    return {
        "id": key,
        "name": f"{series.entity}: {series.variable}",
        "about": series.description,
        "readings": {"every": series.frequency, "from": series.past[0], "to": series.past[-1]},
        "forecast": {"from": series.future[0], "to": series.future[-1]},
        "wanted": list(NOTE_WANTED if version == 3 else WANTED),
        "open_questions": list(questions),
    }


@dataclass(frozen=True)
class Note:
    """One tool call as received. Strings are stripped, unknown fields dropped, nothing is trusted."""

    series: str = ""
    subject_words: str = ""
    what: str = ""
    claim_words: str = ""
    topic_words: str = ""
    status: str = ""
    start_words: str = ""
    end_words: str = ""
    length_words: str = ""
    start: str = ""
    end: str = ""
    text_date_words: str = ""
    size_words: str = ""
    size: float | None = None
    size_means: str = ""
    confidence: float | None = None
    answers: str = ""
    reply: str = ""
    origin: str = ""


CHOICES = {"what": WHAT, "status": STATUS, "size_means": MEANS, "reply": REPLY}
# Other words assistants use for a status. A word that is none of these is read as "possible": an unknown
# status is no witness that something happened.
STATUS_WORDS = {
    "canceled": "cancelled", "called_off": "cancelled", "planned": "scheduled", "announced": "scheduled", "upcoming": "scheduled",
    "ongoing": "happened", "occurred": "happened", "confirmed": "happened", "in_progress": "happened", "under_way": "happened",
    "completed": "happened", "past": "happened",
}  # fmt: skip
LONGEST = 1000  # characters kept of any one field: no stretch of copied words is longer, and reading time stays bounded


def _slug(text):
    return re.sub(r"[\s-]+", "_", text.strip().casefold())


def _choice(value, options):
    """One choice, however it was written: its name, a one-entry table such as {"higher": true}, or a one-item list."""
    if isinstance(value, list) and len(value) == 1:
        value = value[0]
    if isinstance(value, dict):
        named = [k for k, v in value.items() if isinstance(k, str) and v not in (False, None, "", 0, [], {})]
        named += [v for v in value.values() if isinstance(v, str)]
        hits = {_slug(x) for x in named} & set(options)
        if not hits and len(value) == 1:
            hits = {_slug(k) for k in value if isinstance(k, str)} & set(options)  # {"higher": null}
        return hits.pop() if len(hits) == 1 else ""
    if not isinstance(value, str):
        return ""
    return _slug(value) if _slug(value) in options else value.strip()


def _unwrap(call):
    """A call may arrive wrapped, under any name: {"tool": ..., "fields": {...}}, {"name": ..., "arguments": "{...}"},
    {"forecast_note": {...}}. When the call itself says nothing and holds exactly one table, the table is the call."""
    for _ in range(3):
        if not isinstance(call, dict) or "what" in call or "answers" in call:
            return call
        inner = []
        for value in call.values():
            if isinstance(value, str) and value.lstrip().startswith("{"):
                try:
                    value = json.loads(value)
                except ValueError:
                    continue
            if isinstance(value, dict):
                inner.append(value)
        if len(inner) != 1:
            return call
        call = {**{k: v for k, v in call.items() if not isinstance(v, dict)}, **inner[0]}
    return call


def calls(reply):
    """The tool calls in one reply, wherever the assistant put them."""
    if isinstance(reply, dict) and not any(k in reply for k in ("notes", "tool_calls", "calls")):
        reply = next((reply[k] for k in ("json", "output", "response", "result") if isinstance(reply.get(k), (dict, list))), reply)
    if isinstance(reply, list):
        return reply
    if not isinstance(reply, dict):
        return []
    found = []
    for key in ("notes", "tool_calls", "calls"):  # all of them, when an assistant fills more than one
        value = reply.get(key)
        if isinstance(value, str) and value.lstrip()[:1] in ("[", "{"):
            try:
                value = json.loads(value)  # the list written out as a string
            except ValueError:
                continue
        if isinstance(value, dict):
            found.append(value)
        elif isinstance(value, list):
            found += value
    return found


def parse(call, origin="", strict=False):
    """Coerce one tool call. Returns None when it is not a usable note at all.

    Assistants write the same call in several shapes. All of them are read, and nothing in a note is trusted
    for being well formed. `strict` reads only the one shape the first three rounds read.
    """
    if not strict:
        call = _unwrap(call)
    if not isinstance(call, dict):
        return None
    values = {}
    for f in fields(Note):
        v = call.get(f.name)
        if not strict and f.name in CHOICES:
            values[f.name] = _choice(v, CHOICES[f.name])
            continue
        if not strict and isinstance(v, list) and len(v) == 1:
            v = v[0]
        if f.name in ("size", "confidence"):
            if isinstance(v, str):
                try:
                    v = float(v.replace(",", ""))
                except ValueError:
                    v = None
            ok = type(v) in (int, float) and abs(v) < 1e100
            values[f.name] = float(v) if ok else None
        else:
            values[f.name] = v.strip()[:LONGEST] if isinstance(v, str) else ""
    values["origin"] = origin
    note = Note(**values)
    if note.answers:
        # An answer may be a bare yes or no. What it says beyond that is optional.
        return note if note.reply in REPLY or note.what in WHAT else None
    if note.what not in WHAT or not (note.claim_words or note.start_words or note.size_words):
        return None
    if note.status not in STATUS:
        word = _slug(note.status)
        status = "happened" if strict or not word else STATUS_WORDS.get(word, "possible")
        note = Note(**{**values, "status": status})
    return note


def notes(reply, origin="", strict=False):
    """All usable notes in one assistant reply, at most eight."""
    if strict:
        found = reply.get("notes") if isinstance(reply, dict) else None
        found = found if isinstance(found, list) else []
    else:
        found = calls(reply)
    return [n for n in (parse(c, origin, strict) for c in found[:8]) if n]


def unread(reply, strict=False):
    """How many of a reply's calls could not be read as notes, so that what is dropped is counted, not hidden."""
    found = (reply.get("notes") if isinstance(reply, dict) else None) if strict else calls(reply)
    found = found if isinstance(found, list) else []
    return sum(parse(c, "", strict) is None for c in found)
