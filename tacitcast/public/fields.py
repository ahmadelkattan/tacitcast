"""Extract typed date and effect pointers. No free-form model value is executable."""

import math
import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from .data import Source
from .model import letter

# Whole tokens only. Never interpret part of a signed quantity, exponent, ID or decimal.
NUMBER = r"(?<![\w+.,/−-])\d+(?:\.\d+)?"
TOKENS = re.compile(
    r"(?P<date>\b\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}(?::\d{2})?)?\b)"
    r"|(?P<duration>(?<![\w+.,/−-])\d+\s+(?:seconds?|minutes?|hours?|days?|weeks?)\b)"
    r"|(?P<stop>\b(?:closed|closure|depleted|no withdrawals|zero readings|shutdown)\b)"
    rf"|(?P<share>{NUMBER}\s*%\s+of\s+(?:the\s+)?(?:usual|normal|typical|baseline)\b)"
    rf"|(?P<factor>{NUMBER}\s+times\s+(?:the\s+)?(?:number of\s+)?(?:usual|normal|typical|baseline)\b)"
    rf"|(?P<percent>{NUMBER}\s*%)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Field:
    kind: str
    token: str
    source: str
    quote: str
    position: int


@dataclass(frozen=True)
class Fact:
    route: str
    start: Field
    end: Field
    effect: Field | None = None

    def bounds(self):
        """Half-open. A named final date covers its day, a final timestamp its instant."""
        start = datetime.fromisoformat(self.start.token)
        if self.end.kind == "duration":
            count, unit = self.end.token.lower().split()
            stop = start + timedelta(**{unit.rstrip("s") + "s": int(count)})
        else:
            stop = datetime.fromisoformat(self.end.token)
            stop += timedelta(days=1) if len(self.end.token) == 10 else timedelta(microseconds=1)
        if stop <= start:
            raise ValueError("Empty event")
        return start, stop

    def fields(self):
        return [self.start, self.end] + ([self.effect] if self.effect else [])

    def check(self, sources):
        for f in self.fields():
            text = sources.get(f.source, "")
            match = TOKENS.match(text, f.position)
            quote = text[max(0, f.position - 135) : f.position + len(f.token) + 135]
            if (
                not match
                or match.lastgroup != f.kind
                or match.group() != f.token
                or quote != f.quote
                or f.position < 0
            ):
                raise ValueError("Field not grounded in a complete quoted source token")
        expected = {
            "mask": None,
            "limit": "stop",
            "factor": "factor",
            "share": "share",
            "up": "percent",
            "down": "percent",
        }
        if (
            self.start.kind != "date"
            or self.end.kind not in {"date", "duration"}
            or self.route not in expected
            or expected[self.route] != (self.effect.kind if self.effect else None)
        ):
            raise ValueError("Wrong field type")
        if self.route not in ("mask", "limit") and not math.isfinite(self.magnitude()):
            raise ValueError("Nonfinite change")
        if self.route == "factor" and not self.magnitude():
            raise ValueError("Zero multiplier is not a stated increase")
        if self.route == "down" and self.magnitude() > 100:
            raise ValueError("Invalid percent decrease")
        self.bounds()

    def magnitude(self):
        return float(re.match(r"\d+(?:\.\d+)?", self.effect.token).group())


def annotate(sources: tuple[Source, ...]):
    fields, lines = {}, []
    for source in sources:

        def mark(m, source=source):
            key = letter(len(fields))
            quote = source.text[max(0, m.start() - 135) : m.end() + 135]
            fields[key] = Field(m.lastgroup, m.group(), source.id, quote, m.start())
            return f"[{key}]{m.group()}"

        lines.append(TOKENS.sub(mark, source.text))
    return fields, lines


STRUCTURE = """You are locating context for one forecast. Each string is a separate source.
Use only letter tags in brackets directly BEFORE exact tokens. Return a JSON object with one key "facts", a list of zero to eight objects.
Each object must have exactly four named keys: route, start, end, effect.
route is one of mask, limit, factor, share, up, down. start is a date tag.
end is a date or duration tag. effect is the exact effect tag or "" if masking.
Example output for a past anomaly between [A] and [B]:
{"facts":[{"route":"mask","start":"A","end":"B","effect":""}]}
Example for a future event from [C] lasting [D] with [E] times usual:
{"facts":[{"route":"factor","start":"C","end":"D","effect":"E"}]}
If unsupported return {"facts":[]}. Never include entity names as values. Each interval needs explicit ISO dates or a start date and a stated duration.
A single day may repeat its date tag. Ignore the dates defining the data collection period.
Use mask (empty effect) for dated historical corruptions or transient events that distort
the baseline, one object per interval. Future routes require explicit effect tags:
limit for a full closure, depletion or zero service, factor for times usual, share for % of
usual, up/down for percentage increases/decreases BY that amount. No implicit multipliers,
qualitative changes, normal background, unrelated entities, other periods, speculative or
negated events, or false history. In a stipulated scenario follow its operative claim, not
a counterfactual comparison. Link adjacent pieces only when they concern the very same event.
Never output dates, quantities, prose or source text. Only route names and tag letters."""

CHECK = """Check each proposed fact independently. Output {"keep":["A"]} listing just the
proposal letters supported by the quoted text, or {"keep":[]} if none. Verify entity,
variable, dates, duration, direction, unit and applicability. Reject guesses, ambiguity,
other places, normal history, stale windows, hypothetical alternatives, negation, unrelated
dates or conflicting numbers. A stipulated scenario is valid. Mask only historical anomalies
or transitory distortions, limit means zero service, share means percent OF usual, factor
means times usual, up/down mean percentage changes BY. The event date and its explicitly
stated effect may be split across sources. No prose or numbers."""


def parse(row, fields, sources):
    if (
        not isinstance(row, dict)
        or set(row) != {"route", "start", "end", "effect"}
        or not all(isinstance(v, str) for v in row.values())
    ):
        raise ValueError("Expected route plus three tags")
    route, start, end, effect = (row[k] for k in ("route", "start", "end", "effect"))
    if start not in fields or end not in fields or (effect and effect not in fields):
        raise ValueError("Unknown field")
    fact = Fact(route, fields[start], fields[end], fields.get(effect))
    fact.check(sources)
    return fact


def structure(task, sources, client):
    fields, lines = annotate(sources)
    if not any(f.kind == "date" for f in fields.values()):
        return []
    info = {
        "entity": task.entity,
        "variable": task.variable,
        "frequency": task.frequency,
        "history": [task.past[0], task.past[-1]],
        "horizon": [task.future[0], task.future[-1]],
    }
    raw = client.choose("structure", STRUCTURE, dict(**info, sources=lines)).get("facts", [])
    if not isinstance(raw, list):
        return []
    proposals = {}
    texts = {s.id: s.text for s in sources}
    for row in raw[:8]:
        try:
            fact = parse(row, fields, texts)
            start, end = fact.bounds()
            domain = task.past if fact.route == "mask" else task.future
            if (
                end <= datetime.fromisoformat(domain[0])
                or start > datetime.fromisoformat(domain[-1])
                or (fact.route == "mask" and end > datetime.fromisoformat(task.future[0]))
            ):
                continue
        except (ValueError, OverflowError):
            continue
        proposals[letter(len(proposals))] = fact
    if not proposals:
        return []
    check = {
        k: {"route": f.route, "fields": [[t.token, t.quote] for t in f.fields()]}
        for k, f in proposals.items()
    }
    keep = client.choose("check", CHECK, dict(**info, proposals=check)).get("keep")
    return [f for k, f in proposals.items() if isinstance(keep, list) and k in keep]
