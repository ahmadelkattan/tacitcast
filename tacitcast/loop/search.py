"""Small inverted index, source checks and iterative query refinement."""

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from functools import lru_cache

from .extract import canonical, letter
from .types import Source

_STOP = {
    "a",
    "by",
    "an",
    "for",
    "the",
    "and",
    "of",
    "on",
    "or",
    "that",
    "to",
    "from",
    "at",
    "through",
    "in",
    "per",
    "this",
    "was",
    "were",
    "are",
    "is",
    "with",
    "these",
    "those",
    "what",
    "there",
    "will",
    "any",
    "be",
    "data",
    "report",
    "date",
    "operation",
    "operational",
    "recorded",
    "during",
    "being",
    "without",
    "about",
    "as",
    "has",
    "have",
    "last",
    "all",
    "only",
    "time",
    "forecast",
    "normal",
    "subject",
    "department",
    "information",
}
_WORD = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_DATE = re.compile(r"\b\d{4}-\d\d-\d\d\b")
_AMOUNT = re.compile(
    r"\b(?:\d+(?:\.\d+)?\s*(?:times|%|per ?cent|units|[x×]|fold)|depleted|closed|closure|offline|no withdrawals|zero readings|calibration|drift|unreliable|noisy|spike|distort\w*)",
    re.IGNORECASE,
)
_CLOCK = re.compile(r"\b\d\d:\d\d|\b\d+ (?:day|hour|minute|second)s?\b")
_VARIABLES = (
    ("traffic", "vehicles", "flow", "congestion", "motorists", "occupancy", "freeway"),
    (
        "electricity",
        "electrical",
        "load",
        "power",
        "energy",
        "consumption",
        "grid",
        "kw",
    ),
    ("cash", "atm", "withdrawals", "transaction", "transactions", "banking", "teller"),
    ("usage", "cpu", "processor", "utilization", "server", "load"),
    ("occupancy", "sensor", "readings", "drift", "calibration", "measurement"),
    ("sales", "orders", "retail", "customers", "units", "purchase"),
    ("speed", "velocity", "ship", "knots", "vessel"),
    ("temperature", "thermometer", "readings", "degrees"),
    ("irradiance", "solar", "radiation", "cloud", "cloudy", "clear", "weather"),
)


def words(s):
    return {w for w in _WORD.findall(s.lower()) if w not in _STOP and len(w) > 1}


def aliases(t):
    direct = words(t.variable)
    # Match specific nouns before a generic word like usage.
    extra = set()
    for family in _VARIABLES:
        if family[0] in direct or family[1] in direct and family[1] != "sensor":
            extra.update(family)
    return direct | extra


@lru_cache(maxsize=16384)
def info(s):
    clean = canonical(s.text)
    return (
        words(clean),
        set(_DATE.findall(clean)),
        bool(_AMOUNT.search(clean)),
        bool(_CLOCK.search(clean)),
    )


class Index:
    """The pool is text only. Search never sees membership, benchmark names or file order."""

    def __init__(self, sources):
        self._rank = lru_cache(maxsize=1800)(self._rank)
        self.by_id = {s.id: s for s in sources}
        self.postings = defaultdict(list)
        for key, s in self.by_id.items():
            for word in info(s)[0]:
                self.postings[word].append(key)

    def search(self, t, query, seen, card=None, limit=6):
        return list(self._rank(t, query, frozenset(seen), card, limit))

    def _rank(self, t, query, seen, card, limit):
        entity = words(t.entity)
        variable = words(t.variable)
        terms = words(query)
        topic = aliases(t)
        start, end = (card.start, card.end) if card else (t.past[0], t.future[-1])
        dates = {s[:10] for s in t.past + t.future if start <= s <= end}
        hits = Counter()
        for w in sorted(entity | variable | terms | dates):
            postings = self.postings.get(w, ())
            idf = math.log((1 + len(self.by_id)) / (1 + len(postings))) + 0.25
            gain = (2 if w in entity else 1) * idf
            for key in postings:
                hits[key] += gain

        def score(key):
            w, ds, size, clock = info(self.by_id[key])
            rank = hits[key] / math.sqrt(max(len(w), 20))
            if card:
                doc = self.by_id[key]
                if not entity.intersection(w):
                    return 100.0, key
                # Favour a number that could actually settle the question.
                text = canonical(doc.text)
                if re.search(
                    r"\b\d+(?:\.\d+)? (?:times|units (?:for )?(?:per|every|each))|\d+% of|\b(?:unreliable|withdrawals? (?:fell|dropped) to zero)\b",
                    text,
                    re.IGNORECASE,
                ):
                    rank += 3.5
                if re.search(
                    r"\b(?:no impact|unaffected|remained (?:stable|unchanged)|no effect|did not affect|other than|unrelated to)\b",
                    text,
                    re.IGNORECASE,
                ):
                    rank -= 2.5
                if entity <= w:
                    rank += 2.0
                if dates & ds and clock:
                    rank += 1.0
                rank += (
                    3 * len(w & entity) / max(1, len(entity))
                    + 1.5 * bool(w & topic)
                    + 2 * size
                    + clock
                )
                rank += 2 * bool(ds & dates) - 2 * bool(ds and not ds & dates)
                rank += len(w & terms) / max(len(terms), 1)
            return -rank, key

        result = []
        for key in sorted(hits.keys() - seen, key=score):
            s = self.by_id[key]
            if card and check_source(t, s):
                continue
            result.append(s)
            if len(result) == limit:
                break
        return tuple(result)


def check_source(t, s):
    w, dates, size, clock = info(s)
    entity = words(t.entity)
    identifiers = {v for v in entity if any(c.isdigit() for c in v)}
    if (
        identifiers
        and not identifiers & w
        or entity
        and len(entity & w) < max(1, math.ceil(0.5 * len(entity)))
    ):
        return "off-entity"
    if dates and not any(t.past[0][:10] <= d <= t.future[-1][:10] for d in dates):
        return "off-window"
    # A dated upstream event can explain an effect without naming its variable.
    if not w & aliases(t) and not (
        clock
        and w
        & words(
            "event temperature heat wave heatwave closure outage festival maintenance incident malfunction malfunctioned fault failure discrepancy"
        )
    ):
        return "off-variable"
    if not (
        dates
        or size
        or clock
        or w & words("incident failure changes event demand capacity outage surge")
    ):
        return "irrelevant"
    return ""


PROMPT = """Find evidence affecting the target during history or the forecast. Select up to three reports by letter. Prefer precise applicable times, doses, recurrence, outages, unusually distorted past readings and sizes. Trace back from an effect to the same event's cause, time and amount. Reject a different entity or variable, routine process notes, an incompatible date, or a conflicting description of history. Return {"keep":["B"],"link":"a short causal link just read","next":"up to eight search terms to find the missing link","missing":"cause, time, size, confirmation or none"}. If no relevant sources, keep none. A link is a search lead only."""
OPEN = """You are a research agent for a time series forecast. Read the results of your search. Choose up to three sources most useful for improving the forecast, including dated historical distortions and quantified future events. Return {"keep":["A","C"],"next":"your next search query"} or an empty list and a revised search query."""
PLAN = """Plan a single search query for external information to improve this time series forecast. Give relevant concrete search terms beyond the entity and variable. Return {"next":"query"}."""


@dataclass(frozen=True)
class Read:
    selected: tuple[Source, ...]
    refine: str
    link: str
    missing: str
    checks: dict


def read(t, results, client, card=None, *, opened=False, lead="", reply=False):
    by = {letter(i): s for i, s in enumerate(results)}
    data = {
        **t.brief(),
        "results": {k: s.text for k, s in by.items()},
        "recent_history": [
            round(float(v), 5) if math.isfinite(v) else None for v in t.history[-180:]
        ],
    }
    if card:
        data["need"] = card.query()
        data["lead"] = lead
    raw = client.request(
        "open" if opened else "search", OPEN if opened else PROMPT, data, tokens=350
    )
    keep = raw.get("keep", [])
    chosen = {}
    checks = {}
    if isinstance(keep, list):
        for k in keep[:3]:
            if not isinstance(k, str) or k not in by:
                continue
            s = by[k]
            reason = "" if opened else check_source(t, s)
            if (
                reply
                and reason == "off-entity"
                and not any(z.isdigit() for z in t.entity)
            ):
                # The custodian quotes a single fragment. A properly scoped
                # question can supply the missing subject, never a conflicting ID.
                reason = check_source(t, Source(s.id, t.entity + " " + s.text))
            checks[s.id] = reason or "selected"
            if not reason:
                chosen[s.id] = s
    next_terms = raw.get("next", "")
    if isinstance(next_terms, list):
        next_terms = " ".join(map(str, next_terms))
    return Read(
        tuple(chosen.values()),
        str(next_terms)[:155],
        str(raw.get("link", ""))[:180],
        str(raw.get("missing", ""))[:40],
        checks,
    )


def refine(card, result):
    """Refine the next question. The link text is never included in executable evidence."""
    need = result.missing
    if not result.refine:
        return card
    return replace(
        card,
        terms=result.refine,
        parent=result.selected[0].id if result.selected else "",
        question="Confirm the " + need + " for this event with dated figures.",
    )
