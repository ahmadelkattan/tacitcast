"""Host credentials and field-level evidence, independent of the forecast and question."""

import re
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256

from ..form import Note
from ..pwd5 import Claim

ALL = frozenset({"start", "end", "kind", "size", "shape", "adjudicate"})
MATERIAL = ALL - {"adjudicate"}
EFFECTS = {
    "stops",
    "higher",
    "lower",
    "level",
    "readings_wrong",
    "readings_drift_up",
    "readings_drift_down",
    "unchanged",
}


def digest(*values):
    return sha256(repr(values).encode()).hexdigest()[:20]


def norm(text):
    return " ".join(text.casefold().split())


def contains(text, words):
    if not words:
        return True
    # In particular, "14" cannot be attested by "114", "14.8" or "14%".
    x = norm(words)
    left = r"(?<![\w.-])" if x[0].isalnum() else ""
    right = r"(?!\w|[-.]\d|%)" if x[-1].isdigit() else r"(?!\w)" if x[-1].isalnum() else ""
    return bool(re.search(left + re.escape(x) + right, norm(text)))


def explicit(text):
    return not re.search(
        r"\b(not|cannot|never|unlikely|possibly|probably|maybe|might|could|if|unless|either|or|unsure|uncertain)\b"
        r"|\bmay\b(?! \d)|n['’]t\b",
        text,
        re.IGNORECASE,
    )


def quoted(note, text):
    # Validate material spans against locally held source text.
    if text is None or not note.claim_words.strip():
        return False
    return all(
        contains(text, words)
        for words in (
            note.subject_words,
            note.claim_words,
            note.start_words,
            note.end_words,
            note.length_words,
            note.size_words,
            note.text_date_words,
        )
    )


@dataclass(frozen=True)
class Stamp:
    """Host-supplied. Never deserialize this from a model's note."""

    sender: str
    observer: str
    published: datetime | None
    received: datetime | None
    firsthand: bool
    verified: bool
    text: str | None
    metric: str
    unit: str
    incident: str = ""


@dataclass(frozen=True)
class Entry:
    note: Note
    stamp: Stamp
    claim: Claim | None
    reason: str
    fields: frozenset[str] = frozenset()

    def audit(self):
        s = self.stamp
        return {
            "sender": s.sender,
            "observer": s.observer,
            "document": self.note.origin,
            "published": str(s.published),
            "received": str(s.received),
            "firsthand": s.firsthand,
            "verified": s.verified,
            "reason": self.reason,
            "fields": sorted(self.fields),
            "quote": self.note.claim_words,
            "start": str(self.claim.start) if self.claim else None,
            "end": str(self.claim.end) if self.claim else None,
        }


def material(c):
    return MATERIAL if c.what in {"higher", "lower", "level"} or "drift" in c.what else MATERIAL - {"size"}


def stated(c):
    return material(c).difference(c.needs())


def identity(c):
    # Grouping is a candidate link. Even within an incident, values must agree separately.
    return c.start, c.topic


def values(c):
    return {
        "start": c.start,
        "end": c.end,
        "kind": c.what,
        "shape": (c.ramp, c.point, c.instant),
        "size": (c.factor, c.level, c.per_tick),
    }


def voices(entries):
    """Connected components of repeated quotations OR common observers, including transitive copies."""
    groups = []
    for item in entries:
        s = item.stamp
        if not s.verified or not s.firsthand:
            continue
        observer = s.observer if s.verified else ""
        tokens = {
            ("observer", observer),
            ("doc", item.note.origin),
            ("text", norm(s.text or "")),
        }
        quote = tuple(re.findall(r"\w+", item.note.claim_words.casefold()))
        if quote:
            tokens.add(("quote", quote))
        other = []
        for g in groups:
            if tokens & g:
                tokens.update(g)
            else:
                other.append(g)
        groups = other + [tokens]
    return len(groups) or int(bool(entries))


def field_reply(field, value, text):
    """Require one unqualified answer. Do not rely on a relay's selected substring."""
    if not isinstance(value, str) or not explicit(value) or not value.strip():
        return False
    if text is not None:
        if not contains(text, value) or not explicit(text):
            return False
        rest = norm(text).replace(norm(value), " ", 1).strip(" .!,")
        if not re.fullmatch(
            r"(?:(?:it|the|at|is|was|ends?|ending|time|level|amount|restart|until|by|yes)\s*)*",
            rest,
        ):
            return False
    if field == "end":
        return bool(
            re.fullmatch(
                r"(?:(?:it )?ends? (?:at )?|at |until )?(?:noon|midnight|"
                r"(?:\d{4}-\d{2}-\d{2}[ t])?\d{1,2}:\d{2}(?::\d{2})?(?: ?[ap]m)?|\d{4}-\d{2}-\d{2})[.]?",
                norm(value),
            )
        )
    return not re.search(r"\b(?:then|before|after|about|up to|around|between)\b", norm(value))
