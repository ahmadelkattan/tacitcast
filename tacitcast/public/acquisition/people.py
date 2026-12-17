"""Evaluator-side custodians and controlled chat renderings of detached documents.

The worker gets the roster and an answer channel. Keep the directory, documents
and audit on the evaluator side. A job is inferred from wording alone.
"""

import re
from collections import Counter, defaultdict
from functools import lru_cache

from loop.types import Source

_JOBS = {
    "maintenance": r"maintenance|technicians?|repairs?|repaired|calibration|malfunctions?|"
    r"faulty|outages?|renovations?|defective|glitch|drift",
    "events": r"organizers?|festivals?|concerts?|parades?|celebrations?|attendees|"
    r"visitors?|tickets?|admissions?|conferences?|exhibitions?|special events?",
    "transport": r"traffic|transportation|transit|arterial|highways?|roads?|vehicles?|"
    r"freeways?|vessels?|ships?|marine|fleet|overpass|bypass",
    "grid": r"grid|electricity|power|utilities|electrical|energy|kilowatts?|kwh?",
    "banking": r"banking|banks?|atms?|cash|withdrawals?|dispensing|teller|transactions?",
    "systems": r"cpu|processors?|servers?|data center|software|computing|firmware|"
    r"computer|databases?|network|patch|thread|memory",
    "weather": r"weather|irradiance|atmospheric|climate|heat ?waves?|solar|"
    r"meteorolog\w+|rainfall|humidity|temperatures?",
    "sales": r"sales|purchases?|retail|revenue|customers?|inventory|promotions?|"
    r"discounts?|restaurant|merchandise|stores?|shoppers?",
}
_JOB_WORD = re.compile(
    r"\b(?:" + "|".join(f"(?P<{job}>{terms})" for job, terms in _JOBS.items()) + r")\b",
    re.IGNORECASE,
)


@lru_cache(maxsize=16384)
def role(text):
    """Give extra weight to the sender, title and subject near the top."""
    scores = Counter()
    for hit in _JOB_WORD.finditer(text):
        scores[hit.lastgroup] += 3 if hit.start() < 240 else 1
    return scores.most_common(1)[0][0] if scores else "operations"


# Keep identifiers, names, qualifications and quantities intact. Change only
# complete lowercase phrases on this list. Even headings remain in the thread.
_EDITS = {
    "does not": "doesn't",
    "did not": "didn't",
    "do not": "don't",
    "is not": "isn't",
    "are not": "aren't",
    "was not": "wasn't",
    "were not": "weren't",
    "has not": "hasn't",
    "have not": "haven't",
    "will not": "won't",
    "cannot": "can't",
    "it is": "it's",
    "there is": "there's",
    "we are": "we're",
    "we will": "we'll",
    "prior to": "before",
    "subsequent to": "after",
    "in order to": "to",
    "due to the fact that": "because",
    "as a result of": "because of",
    "in the event that": "if",
    "the remainder of": "the rest of",
    "approximately": "about",
    "commenced": "started",
    "utilized": "used",
    "utilizing": "using",
    "focuses exclusively on": "only covers",
    "focuses strictly on": "only covers",
}
_EDIT = re.compile(
    r"(?<![\w'-])(?:" + "|".join(map(re.escape, _EDITS)) + r")(?![\w'-])"
)
# Split between lines or full sentences. Keep the contents of every turn.
_BREAK = re.compile(r"\s*\n\s*|(?<=[a-z][.!?])[ \t]+(?=[A-Z])")
_INTRO = "Can you send the details?\nSure, here's what I have\n"
_PROTECTED = re.compile(r"\b[A-Z][\w-]*|[+-]?\d+(?:[.,:/-]\d+)*%?")


def chat(text):
    """Render a short exchange and a series of messages from the same source."""
    turns = _BREAK.split(text.strip())
    rendered = _INTRO + "\n".join(
        _EDIT.sub(lambda m: _EDITS[m[0]], turn) for turn in turns
    )
    check_chat(text, rendered)
    return rendered


def check_chat(original, rendered):
    """Check all spans, including untouched text, against a closed edit grammar.

    Reject inserted, removed or reordered turns even when numeric values match.
    This checks the specified transformation, not arbitrary paraphrases or truth.
    """
    if not rendered.startswith(_INTRO):
        raise ValueError("Unexpected chat header")
    body = rendered[len(_INTRO) :]
    if _PROTECTED.findall(original) != _PROTECTED.findall(body):
        raise ValueError("Changed name, date or quantity")
    turns = _BREAK.split(original.strip())
    messages = body.split("\n")
    if len(turns) != len(messages):
        raise ValueError("Changed turn count")
    for source, message in zip(turns, messages, strict=True):
        before = after = 0
        for match in _EDIT.finditer(source):
            expected = source[before : match.start()] + _EDITS[match[0]]
            if not message.startswith(expected, after):
                raise ValueError("Changed claim or wording")
            before, after = match.end(), after + len(expected)
        if source[before:] != message[after:]:
            raise ValueError("Changed claim or wording")


_FUNCTION_WORDS = (
    "the and for any are this that was with when what where which whose who can from until "
    "between through about has have your you our give please need may how much many exact "
    "days day hours hour time dates date start end duration window size impact effect change "
    "expected forecast history data normal usual number there than into"
)
_STOP = frozenset(_FUNCTION_WORDS.split())
_WORD = re.compile(r"\b[a-z0-9]+(?:-[a-z0-9]+)*\b")
_ISO = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
_MONTHS = [
    "jan",
    "feb",
    "mar",
    "apr",
    "may",
    "jun",
    "jul",
    "aug",
    "sep",
    "oct",
    "nov",
    "dec",
]
_NAMED = re.compile(
    r"\b(" + "|".join(_MONTHS) + r")[a-z]*\.? (\d{1,2})(?:st|nd|rd|th)?,? (\d{4})\b",
    re.IGNORECASE,
)
_AMOUNT = re.compile(
    r"\b(?:\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten)\s*"
    r"(?:%|×|x\b|(?:times|percent|fold|kwh?|degrees?|per|units?)\b)"
    r"|\b(?:closed|closure|depleted|shutdown|zero|offline|no withdrawals|doubled|tripled)\b",
    re.IGNORECASE,
)
_DURATION = re.compile(
    r"\b\d+[ -](?:seconds?|minutes?|hours?|days?|weeks?)\b", re.IGNORECASE
)
_LIMIT = 500


def _terms(text):
    return {
        t
        for t in _WORD.findall(text.casefold())
        if not t[0].isdigit() and (len(t) > 2 or any(c.isdigit() for c in t))
    } - _STOP


def _dates(text):
    days = set(_ISO.findall(text))
    for month, day, year in _NAMED.findall(text):
        days.add(f"{year}-{_MONTHS.index(month.lower()) + 1:02d}-{int(day):02d}")
    return days


def _excerpts(text):
    """Contiguous whole sentences or lines only. Never cut a number to fit."""
    bounds = [0, *(m.end() for m in _BREAK.finditer(text)), len(text)]
    for i, start in enumerate(bounds[:-1]):
        # Give enough room for consecutive dates, values and qualifications.
        for end in reversed(bounds[i + 1 : i + 5]):
            excerpt = text[start:end].strip()
            if 0 < len(excerpt) <= _LIMIT:
                yield excerpt
                break


def _reply(sources, query):
    """Local lexical search within *one person's* files. No cross-person index."""
    words, days = _terms(query), sorted(_dates(query))
    # Need.query puts the entity and variable before the requested interval.
    # An explicit device ID should not be answered from a different device.
    scope = words & _terms(_ISO.split(query, maxsplit=1)[0])
    identifiers = {w for w in scope if any(c.isdigit() for c in w)}
    terms = [_terms(s.text) for s in sources]
    frequency = Counter(w for doc in terms for w in words & doc)
    # Rare entity words or identifiers often distinguish similar incidents.
    weight = {w: 1 + (len(sources) - n) / len(sources) for w, n in frequency.items()}

    def overlap(tokens):
        return sum(weight[w] for w in sorted(words & tokens))

    best, answer = 0, None
    for source, doc in zip(sources, terms, strict=True):
        common = overlap(doc)
        if not common or (identifiers and identifiers.isdisjoint(doc)):
            continue
        for excerpt in _excerpts(source.text):
            local = overlap(_terms(excerpt))
            if not local:
                continue
            observed = _dates(excerpt)
            timing = 0
            if days and observed:
                timing = 3 if any(days[0] <= d <= days[-1] for d in observed) else -3
            amount = (
                3 if _AMOUNT.search(excerpt) else int(bool(_DURATION.search(excerpt)))
            )
            value = common + local + timing + amount
            if value > best:
                best, answer = value, Source(source.id, excerpt)
    return answer


class Directory:
    """One local custodian per inferred job. Each can be asked at most once."""

    def __init__(self, sources, budget=3):
        if type(budget) is not int or budget < 0:
            raise ValueError("Expected a nonnegative question budget")
        files = defaultdict(list)
        seen = set()
        for source in sorted(sources, key=lambda s: s.id):
            if source.id in seen:
                raise ValueError("Duplicate document ID")
            seen.add(source.id)
            files[role(source.text)].append(source)
        self.roster = tuple((f"p{i}", job) for i, job in enumerate(sorted(files)))
        self._files = {p: tuple(files[job]) for p, job in self.roster}
        self.holdings = {
            p: tuple(s.id for s in docs) for p, docs in self._files.items()
        }
        self._budget = budget
        self._asked = set()
        self.audit = []

    def answer(self, person, query):
        if len(self._asked) >= self._budget:
            raise ValueError("Question budget exhausted")
        if person not in self._files or person in self._asked:
            raise ValueError("Unknown or already interrupted custodian")
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Expected a question")
        self._asked.add(person)
        reply = _reply(self._files[person], query)
        self.audit.append(
            {
                "person": person,
                "query": query,
                "cost_taps": 1,
                "source": reply.id if reply else None,
            }
        )
        return reply
