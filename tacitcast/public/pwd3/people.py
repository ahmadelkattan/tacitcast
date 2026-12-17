"""Simulated replies and routing features. The responder sees its own files only."""

import re
from hashlib import sha256

from loop.ask import JOBS
from loop.extract import canonical
from loop.search import aliases

_FIELDS = ("date", "size", "confirmation")
_EXPERTISE = {
    "banking": r"atm|withdraw|cash|teller|dispens|bank|transaction",
    "events": r"event|festival|concert|parade|holiday|celebration|conference|ticket",
    "grid": r"electric|power|energy|grid|kwh?|megawatt|utilit",
    "maintenance": r"fault|error|glitch|outage|sensor|calibrat|repair|drift|malfunction|mainten|distort|renovat",
    "operations": r"schedule|clos|operat|shift|suspension|opening|shutdown",
    "sales": r"revenue|sale|retail|order|promotion|discount|shop|price|purchase|store",
    "systems": r"cpu|software|server|firmware|bug|processor|comput|memory|patch|network",
    "transport": r"traffic|occupancy|speed|freeway|vehicle|congestion|road|ship|flow|vessel|transit",
    "weather": r"weather|solar|heat|irradiance|radiation|cloud|temperature|climate",
}
_SPECIALISTS = {
    "date": {"operations", "events", "maintenance"},
    "size": {"sales", "banking", "grid", "transport", "systems", "weather"},
    "confirmation": {"maintenance", "operations", "systems"},
}


def features(t, field, topic, job):
    """Interactions of the missing field with expertise. No person identifier."""
    match = re.compile(r"\b(?:" + _EXPERTISE[job] + r")\w*\b", re.IGNORECASE).search
    direct = bool(match(t.variable))
    related = bool(match(" ".join(sorted(aliases(t)))))
    subject = bool(match(topic))
    return [
        1.0,
        float(direct),
        float(related),
        float(subject),
        float(job in _SPECIALISTS[field]),
        *[float(job == j) for j in JOBS],
        *[float(field == f and flag) for f in _FIELDS for flag in (direct, subject)],
    ]


def prior(t, field, topic, job):
    """Fixed routing rule. Prefer a named incident specialist, then the domain."""
    _, direct, related, subject, specialist, *_ = features(t, field, topic, job)
    return 0.3 * direct + 0.1 * related + 0.45 * subject + 0.15 * specialist


_STAMP = re.compile(r"\b\d{4}-\d\d-\d\d\b")
_TIME = re.compile(
    r"\b(?:\d{1,2}:\d\d|\d+ (?:day|hour|second|minute|week)s?|tomorrow|yesterday|"
    r"every (?:weekday|weekend|day|hour)|(?:mon|tues|wednes|thurs|fri|satur|sun)day)\b"
)
_AMOUNT = re.compile(
    r"\b\d+(?:\.\d+)?\s*(?:%|×|x\b|(?:percent|times|fold|per|units?|kw[h]?|degrees?)\b)"
    r"|\b(?:closed|depleted|offline|shutdown|zero|no withdrawals|doubled|tripled)\b"
)
_CONFIRM = re.compile(
    r"\b(?:confirm\w*|verifi\w*|investigat\w*|observ\w*|incident|measured|"
    r"malfunction\w*|drift|fault\w*|repair\w*|calibrat\w*|correct\w*)\b"
)
_FUNCTION_WORDS = (
    "the and for any are this that was from until between through about has have your you "
    "give please need may how much many when what which date size time window exact there "
    "duration dates impact effect change expected forecast number normal history with data "
    "confirm confirmation days hours minutes daily hourly"
)
_STOP = frozenset(_FUNCTION_WORDS.split())


def _terms(text):
    # Preserve bare numeric identifiers, but do not reward coincidences in dates or times.
    text = re.sub(r"\d{1,2}:\d\d(?::\d\d)?", " ", _STAMP.sub(" ", text.casefold()))
    return {
        token
        for token in re.findall(r"\b[a-z0-9]+(?:-[a-z0-9]+)*\b", text)
        if len(token) > 2 or any(c.isdigit() for c in token)
    } - _STOP


def _rank(sources, field, question, seen):
    terms = _terms(question)
    dates = sorted(_STAMP.findall(question))
    ranked = []
    for source in sources:
        text = canonical(source.text).casefold()
        overlap = terms & _terms(text)
        if not overlap:
            continue
        days = _STAMP.findall(text)
        timing = any(dates[0] <= day <= dates[-1] for day in days) if dates else False
        cue = {
            "date": int(bool(days)) + int(bool(_TIME.search(text))),
            "size": 2 * int(bool(_AMOUNT.search(text))),
            "confirmation": 2 * int(bool(_CONFIRM.search(text))),
        }[field]
        score = 2 * cue + timing + len(overlap) / max(1, len(terms))
        rank = (source.id in seen, -score, source.id)
        ranked.append((rank, source))
    return [s for _, s in sorted(ranked)]


def _draw(person, query):
    """Use a shared seeded draw for identical questions in different policies."""
    h = sha256(f"1731/reply/{person}/{query}".encode()).digest()
    return int.from_bytes(h[:8], "big") / 2**64


class Directory:
    """Supply only roster and answer to the policy. Misses also spend a tap.

    An uncertain person abstains. A mistake is returning a different held
    document, which may still be useful, or abstaining if there is no other
    one. No response rewrites numbers, borrows a document or invents text.
    """

    def __init__(self, mapping, pool):
        self.roster = tuple((p, mapping[p]["job"]) for p in sorted(mapping))
        self._files = {}
        owned = set()
        for person, job in self.roster:
            entry = mapping[person]
            keys = entry["keys"]
            if (
                set(entry) != {"job", "keys"}
                or job not in JOBS
                or not keys
                or len(set(keys)) != len(keys)
                or owned.intersection(keys)
                or any(pool[k].id != k for k in keys)
            ):
                raise ValueError("Invalid detached holdings")
            owned.update(keys)
            self._files[person] = tuple(pool[k] for k in keys)
        self._asked = set()
        self.audit = []

    def answer(self, person, query, seen):
        if len(self._asked) >= 2:
            raise ValueError("Two-tap budget exhausted")
        if person not in self._files or person in self._asked:
            raise ValueError("Unknown or previously asked person")
        field, _, body = query.strip().partition(" ")
        if field not in _FIELDS or not body.strip():
            raise ValueError("Expected missing field and topic")
        self._asked.add(person)
        files = self._files[person]
        draw = _draw(person, query)
        uncertain, mistake = draw < 0.12, 0.12 <= draw < 0.20
        ranked = _rank(files, field, body, seen)
        reply = None
        if uncertain:
            status = "uncertain"
        elif not ranked:
            status = "no_match"
        elif mistake:
            alternatives = [s for s in files if s.id != ranked[0].id]
            if alternatives:
                reply = min(alternatives, key=lambda s: (s.id in seen, s.id))
            status = "mistake" if reply else "no_alternative"
        else:
            reply = ranked[0]
            status = "answered"
        self.audit.append(
            {
                "person": person,
                "job": dict(self.roster)[person],
                "query": query,
                "field": field,
                "status": status,
                "source": reply.id if reply else None,
                "repeat": bool(reply and reply.id in seen),
                "uncertain": uncertain,
                "mistake": mistake,
                "cost_taps": 1,
            }
        )
        return reply
