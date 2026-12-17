"""Source-bound field consensus. Neither the judge nor the acquisition policy sets a number."""

import re
from collections import Counter
from dataclasses import replace
from datetime import datetime
from functools import lru_cache

from effects import Effect, Window, check, resolve

from .clock import check_clock, dated, normalize
from .types import Source

SCHEMA = """Each source has a letter. Return {"effects":[...]} with at most six directly attested operations. Each operation has keys:
kind: correction (past transient distortion, fault, glitch or exceptional spike only), stop (future zero service only), excursion (temporary change), bounds (explicit expected range), mean_shift, trend or seasonal_change.
source: letter stating the magnitude, zero or fault. window: {source: letter providing timing, start: exact timestamp, duration: exact duration OR end: last timestamp inclusive}. Dates must be copied literally including all seconds. Never calculate an end from a duration. For recurrence add repeat e.g. "14 days". For daily periods use hours:[start hour,end hour exclusive]. One interval per object. For correction to history end omit end. For maintenance without exact dates but explicit zero readings, use correction with shape "zeros" and window {}. For a measured additive sensor calibration drift use correction shape "drift", unit "offset", direction "up" or "down" and value=rate per step. Otherwise omit shape. No horizon-long default, numerical estimates, implicit dates or inferred values.
For future effects except stop: unit is factor (times usual), share (% OF usual), percent (% change BY), offset (absolute change BY), or level (actual value). value is the exact number, e.g. 40 for 40% of usual. For bounds set value=low, upper=high. Include direction for offset or percent. No other fields. Ignore collection periods, irrelevant quantities, off-target claims, ideas, purely qualitative signs, hypotheticals, contradicted numbers and alternatives superseded by a specific event. A stipulated scenario is operative. Do not mask an ongoing regime. Omit unsupported effects. Examples:
{"kind":"excursion","unit":"factor","value":2,"source":"B","window":{"source":"A","start":"2026-03-07 17:00:00","duration":"3 hours"}}
{"kind":"correction","source":"C","window":{"source":"D","start":"2026-03-01 02:00:00","end":"2026-03-02 14:00:00"}}
{"kind":"stop","source":"A","window":{"source":"B","start":"2026-03-09","duration":"4 days"}}"""
PROMPTS = (
    "Extract dated adjustments to a forecast. Join timing and a number across fragments of the same event. Inspect past readings for stated distortions, then forecast events. ",
    "Act as a time-series auditor. Start with a literal size or documented corruption and trace back to its linked dates. Account for all separately documented intervals. Omit guesses. ",
)
_UNITS = r"seconds?|minutes?|hours?|days?|weeks?"
_NEG = re.compile(
    r"\b(?:might|may (?:be|have|rise|fall|change|increase|decrease|drop|occur)|hypothetical|if (?:approved|demand|confirmed|we|they|the|this|it|conditions)|could (?:be|potentially|rise|fall|increase|decrease|drop)|no fault|no drift|(?:is|was|were|has|had|does|did|are|would|could|should)n['’]t|won['’]t|unconfirmed|propos(?:ed|al)|would have|would typically|idea only|did not (?:occur|increase|affect)|no (?:such |actual )?(?:fault|disruption|change)|not (?:closed|offline|depleted|affected|increased))\b",
    re.IGNORECASE,
)
_FAULT = re.compile(
    r"\b(?:unrelia\w+|unreason\w+|distort\w*|corrupt\w*|fault\w*|malfunction\w*|outage\w*|anomal\w*|offline|maintenance|glitch\w*|spik\w*|noise|noisy|inflated|inaccurat\w*|incorrect|drift|deadline\w*|errors?|calibration|bugs?|zero|higher than normal|unusual|sensor failure|excessive)\b",
    re.IGNORECASE,
)


_MONTH = r"January|February|March|April|May|June|July|August|September|October|November|December"
_NAMED = re.compile(
    r"\b(" + _MONTH + r") (\d{1,2})(?:th|st|nd|rd)?,? (\d{4})\b", re.IGNORECASE
)


def _day(m):
    try:
        index = _MONTH.lower().split("|").index(m[1].lower()) + 1
        return datetime(int(m[3]), index, int(m[2])).date().isoformat()
    except ValueError:
        return m[0]


@lru_cache(maxsize=16384)
def canonical(text):
    """Only deterministic, unit-bearing normalizations. Keep the original by ID."""
    text = _NAMED.sub(_day, text)
    text = re.sub(
        r"(\d{4}-\d\d-\d\d),? (?:at|from) (?:exactly )?(\d\d:\d\d)",
        r"\1 \2",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"\b(?:every|each) (?:sixty|60)[ -]minutes?(?: duration)?\b",
        "every hour",
        text,
        flags=re.IGNORECASE,
    )
    text = normalize(text)
    text = re.sub(rf"\b(\d+)-({_UNITS})\b", r"\1 \2", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(\d+)(?:[ -]?fold)\b", r"\1 times", text, flags=re.IGNORECASE)
    text = re.sub(
        r"\b(twice|double|triple|quadruple|quintuple)\b(?!-)",
        lambda m: (
            str(
                {"twice": 2, "double": 2, "triple": 3, "quadruple": 4, "quintuple": 5}[
                    m[0].lower()
                ]
            )
            + " times"
        ),
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"(?<=\d)\s*[–—]\s*(?=\d+(?:\.\d+)?\s+(?:units|kW|MW|sales|orders)\b)",
        " to ",
        text,
    )
    return dated(text)


def letter(i):
    if i >= 26:
        raise ValueError("Too many sources")
    return chr(65 + i)


def _window(t, raw, main, lookup):
    if not isinstance(raw, dict) or "quote" in raw:
        raise ValueError("Untrusted window")
    w = dict(raw)
    timing = lookup[w.pop("source", main)]
    # Match exact day-only shorthand only to an explicit midnight on a daily series.
    for field in ("start", "end"):
        token = w.get(field)
        if token and isinstance(token, str) and t.frequency == "1 day":
            if len(token) == 10 and token + " 00:00:00" in timing.text:
                w[field] = token + " 00:00:00"
            elif (
                token.endswith(" 00:00:00")
                and token not in timing.text
                and token[:10] in timing.text
            ):
                w[field] = token[:10]
    return check_clock(Window(**w, source=timing.id, quote=timing.text))


def _bind(t, row, lookup):
    if not isinstance(row, dict) or not set(row) <= {
        "kind",
        "source",
        "window",
        "shape",
        "direction",
        "unit",
        "value",
        "upper",
        "tier",
    }:
        raise ValueError("Unsupported field")
    data = dict(row)
    if data.pop("tier", "stated") != "stated":
        raise ValueError("Inference")
    main = data.pop("source")
    source = lookup[main]
    w = _window(t, data.pop("window"), main, lookup)
    if data.get("shape", "flat") not in ("flat", "drift", "zeros", "ramp"):
        raise ValueError("Unconfirmed shape")
    e = Effect(**data, source=source.id, quote=source.text, window=w)
    if e.kind in ("direction", "seasonality") or e.unit == "direction":
        raise ValueError("No direct size")
    if _NEG.search(e.quote) or _NEG.search(w.quote):
        raise ValueError("Possible non-event")
    if e.unit in ("offset", "percent") and e.shape != "drift":
        cues = {
            "up": r"increas\w*|rose|rise\w*|rising|surge\w*|grow\w*|jump\w*|gain\w*|higher|up",
            "down": r"decreas\w*|fell|fall\w*|reduc\w*|drop\w*|declin\w*|lower|down|cut",
        }
        if not re.search(r"\b(?:" + cues[e.direction] + r")\b", e.quote, re.IGNORECASE):
            raise ValueError("Unconfirmed direction")
    if e.kind == "correction":
        if (
            w.end
            and w.end == t.past[-1]
            and w.start
            and w.start != w.end
            and w.end not in w.quote
        ):
            w = replace(w, end=None)
            e = replace(e, window=w)
        if not _FAULT.search(e.quote + " " + w.quote):
            raise ValueError("No historical distortion")
        if (
            w.start
            and not w.end
            and not w.duration
            and e.shape != "drift"
            and not re.search(
                r"\b(since|ongoing|continues|still|starting from)\b",
                w.quote,
                re.IGNORECASE,
            )
        ):
            raise ValueError("No confirmation of ongoing fault")
    elif not ((w.start and (w.end or w.duration)) or w.hours):
        raise ValueError("Unbounded forecast window")
    elif (
        e.unit == "level"
        and e.kind != "stop"
        and not re.search(
            r"\b(?:range|between|band|bound|minimum|maximum|floor|cap|level|reached|rise to|fall to|peak|limit)\b",
            e.quote,
            re.IGNORECASE,
        )
    ):
        raise ValueError("No explicit level")
    if e.unit in ("factor", "share") and re.search(
        r"\b(?:times|fold) (?:lower|less|decrease)\b", e.quote, re.IGNORECASE
    ):
        raise ValueError("Ambiguous inverse")
    if e.shape == "drift" and not re.search(
        r"\b(?:drift|calibration|additive|bias)\b",
        e.quote + " " + w.quote,
        re.IGNORECASE,
    ):
        raise ValueError("No calibration error")
    check(e, {s.id: s.text for s in lookup.values()}, frequency=t.frequency)
    ids = scope(t, e)
    if not ids:
        raise ValueError("Outside clock")
    if e.kind == "correction" and (
        len(ids) == len(t.past)
        or "data was recorded from" in w.quote.lower()
        and not _FAULT.search(w.quote)
    ):
        raise ValueError("Collection period")
    return e


def bind(t, row, lookup):
    """Repair a misplaced pointer only for an unambiguous exact match."""
    try:
        return _bind(t, row, lookup)
    except ValueError as exc:
        if str(exc) not in (
            "Unsupported clock token",
            "Number and unit absent from cited quote",
        ):
            raise
        # The magnitude source itself can carry the dates. A calibration
        # rate may be split from the dated problem. Never change a value.
        w = row.get("window", {})
        start = w.get("start")
        if not isinstance(start, str):
            raise
        drift = row.get("shape") == "drift"
        candidates = []
        for k, src in lookup.items():
            if start not in src.text or (k != row["source"] and not drift):
                continue
            for key in lookup if drift else [row["source"]]:
                item = {**row, "source": key, "window": {**w, "source": k}}
                if (
                    drift
                    and w.get("end") == t.future[0]
                    and any(
                        t.future[0] in s.text and "repair" in s.text.lower()
                        for s in lookup.values()
                    )
                ):
                    item["window"].pop("end")
                try:
                    candidates.append(_bind(t, item, lookup))
                except (ValueError, TypeError, KeyError, OverflowError):
                    pass
        if len(candidates) != 1:
            raise
        return candidates[0]


def scope(t, e):
    history = e.kind == "correction"
    clock = t.past if history else t.future
    mask = resolve(e.window, clock, t.past[-1])
    return tuple(
        i
        for i, yes in enumerate(mask)
        if yes and (e.shape != "zeros" or t.history[i] == 0)
    )


def fields(t, e):
    return (e.kind, scope(t, e), e.unit, e.value, e.upper, e.direction, e.shape)


def vote(t, ballots):
    """Count one vote per sample per field. Never compose an unobserved operation."""
    selected, conflicts = [], []
    seen = set()
    cooccur = [{fields(t, p) for p in sample} for sample in ballots]
    for proposals in ballots:
        for e in proposals:
            f = fields(t, e)
            if f in seen:
                continue
            seen.add(f)
            related = []
            for sample in ballots:
                options = set()
                for p in sample:
                    if (p.kind == "correction") != (e.kind == "correction"):
                        continue
                    other = fields(t, p)
                    # Distinct dates from one claim are competing alternatives
                    # unless a ballot explicitly identified separate events.
                    if set(f[1]).intersection(other[1]) or (
                        e.source == p.source
                        and not any({f, other} <= row for row in cooccur)
                    ):
                        options.add(other)
                related.append(options)
            support = [Counter() for _ in f]
            for options in related:
                for j, col in enumerate(support):
                    col.update({v[j] for v in options})
            # A missing vote can be outweighed. A substantive competing value cannot.
            split = [
                k
                for k, col in zip(
                    ("kind", "steps", "unit", "value", "upper", "direction", "shape"),
                    support,
                    strict=True,
                )
                if len(col) > 1
            ]
            if split or any(
                c[v] <= len(ballots) // 2 for v, c in zip(f, support, strict=True)
            ):
                conflicts.append(
                    {
                        "source": e.source,
                        "kind": e.kind,
                        "fields": split or ["presence"],
                        "status": "inference",
                    }
                )
            else:
                selected.append(e)
    return selected, conflicts


def extract(t, sources, client, mode="adaptive", *, high=False):
    if not sources:
        return [], {"samples": 0, "errors": [], "conflicts": []}
    lookup = {letter(i): Source(s.id, canonical(s.text)) for i, s in enumerate(sources)}
    data = {
        "frequency": t.frequency,
        "past": [t.past[0], t.past[-1]],
        "future": [t.future[0], t.future[-1]],
        "sources": {k: s.text for k, s in lookup.items()},
    }
    errors = []

    def parse(response):
        rows = response.get("effects")
        if not isinstance(rows, list) or len(rows) > 6:
            errors.append("Invalid effect list")
            return []
        result = []
        for i, row in enumerate(rows):
            try:
                result.append(bind(t, row, lookup))
            except (TypeError, KeyError, ValueError, OverflowError) as err:
                errors.append(f"{i} {str(err)[:110]}")
        return result

    def draw(i):
        raw = client.request(
            "extract",
            PROMPTS[i % 2] + SCHEMA,
            data,
            sample=i,
            tokens=1200,
            alt=i in (1, 3),
        )
        parsed = parse(raw)
        if i == 0 and errors:
            repaired = client.request(
                "repair",
                "Correct these validation errors once. Return the complete list, keeping valid operations. "
                + SCHEMA,
                {**data, "attempt": raw, "errors": errors.copy()},
                tokens=1200,
            )
            parsed = parse(repaired)
        return parsed

    ballots = [draw(0)]
    # The first draw can abstain on a conspicuous high-value amount.
    strong = any(
        re.search(
            r"\b(?:times|depleted|closed|calibration|unreliable|offline)\b|\d\s*%",
            s.text,
            re.IGNORECASE,
        )
        for s in lookup.values()
    )
    if (
        mode == "five"
        or mode == "adaptive"
        and (
            errors
            or high
            and (ballots[0] or strong)
            or any(
                e.shape == "drift" or e.kind == "stop" or len(scope(t, e)) >= 2
                for e in ballots[0]
            )
        )
    ):
        ballots.extend([draw(1), draw(2)])
        if mode == "five" or vote(t, ballots)[1]:
            ballots.extend([draw(3), draw(4)])
    chosen, conflicts = vote(t, ballots)
    return chosen, {
        "samples": len(ballots),
        "errors": errors,
        "conflicts": conflicts,
        "ballots": [
            [{"source": e.source, "fields": fields(t, e)} for e in b] for b in ballots
        ],
    }
