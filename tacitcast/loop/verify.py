"""Last-mile scope checks. A selected report is not evidence for every number in it."""

import re

import numpy as np

from effects import Effect, Window, check

from .extract import _NEG, canonical
from .search import aliases, words

_UNRELATED = re.compile(
    r"\b(?:storage|MB|GB|latency|index points|dashboard|display|degrees? (?:Celsius|Fahrenheit)|noise level|pixel|log size)\b",
    re.IGNORECASE,
)
_REGION = re.compile(
    r"\b(?:neighbou?ring|adjacent|surrounding cities|nearby city|other cities|tourism|tourist|revenues?|foot traffic)\b",
    re.IGNORECASE,
)


def scope_error(t, e):
    if not t.entity:
        return ""  # supplied evidence has no separate profile
    entity = words(t.entity)
    content = words(e.quote)
    unique = {w for w in entity if any(c.isdigit() for c in w)}
    if (
        unique
        and not unique & content
        or not unique
        and len(entity) <= 3
        and not entity <= content
    ):
        return "off-entity"
    if (
        e.kind == "stop"
        and "offline" in e.quote.lower()
        and not re.search(
            r"\b(?:zero|no (?:service|withdrawals|data|readings)|inaccessible|closed|depleted|stops? (?:recording|capturing))\b",
            e.quote,
            re.IGNORECASE,
        )
    ):
        return "unconfirmed zero"
    if e.value is not None:
        anchors = list(
            re.finditer(
                r"(?<![\d.])" + re.escape(f"{e.value:g}") + r"(?:\.0+)?(?!\d|\.\d)",
                e.quote,
            )
        )
        near = [e.quote[max(0, m.start() - 155) : m.end() + 155] for m in anchors]
        if e.shape == "drift" and any(_UNRELATED.search(s) for s in near):
            return "off-variable"
        if e.unit in ("factor", "share", "percent") and near:
            if all(_REGION.search(s) and not _REGION.search(t.variable) for s in near):
                return "off-variable"
            if not any(words(s) & aliases(t) for s in near):
                return "off-variable"
    return ""


_RATE = re.compile(
    r"\b(\d+(?:\.\d+)?) units? (?:for )?(?:every|each|per) (hour|minute|day|second)\b",
    re.IGNORECASE,
)
_ONSET = re.compile(
    r"(?:from|on|since|starting at) (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)", re.IGNORECASE
)


def confirmed_rate(t, selected, opened, proposals, conflicts, *, history=True):
    """Trace a cumulative instrument error to a literal per-step increment.

    Require a dated integrity incident, an explicit increasing rate, and either
    the same report or two agreeing reports. Never choose between conflicting
    rates by trying them on the forecast.
    """
    if not selected or not t.entity:
        return None
    if conflicts or any(e.shape == "drift" for e in proposals):
        return None
    if any(e.kind == "correction" and e.shape != "drift" for e in proposals):
        return None
    rates = {}
    starts = {}
    chosen = {s.id for s in selected}
    for s in opened:
        text = canonical(s.text)
        if (
            not words(t.entity) <= words(text)
            or _UNRELATED.search(text)
            or _NEG.search(text)
        ):
            continue
        if not re.search(
            r"discrepancy|compromised|integrity loss|malfunction|calibration|drift|fault",
            text,
            re.IGNORECASE,
        ):
            continue
        if s.id in chosen:
            for m in _ONSET.finditer(text):
                if m[1] in t.past and re.search(
                    r"began|compromised|failure|starting|malfunction",
                    text,
                    re.IGNORECASE,
                ):
                    starts.setdefault(m[1], {})[s.id] = text
        if re.search(r"increment|increases|growth", text, re.IGNORECASE) and re.search(
            r"drift|cumulative shift|additive trend", text, re.IGNORECASE
        ):
            for m in _RATE.finditer(text):
                if t.frequency == "1 " + m[2].lower():
                    rates.setdefault(float(m[1]), {})[s.id] = text
    if len(starts) != 1 or len(rates) != 1:
        return None
    date, locations = next(iter(starts.items()))
    direct = [v for v, ids in rates.items() if ids.keys() & locations.keys()]
    if len(direct) == 1:
        value = direct[0]
        source = timing = min(rates[value].keys() & locations.keys())
    else:
        supported = [v for v, ids in rates.items() if len(ids) >= 2]
        if direct or len(supported) != 1:
            return None
        value = supported[0]
        source, timing = min(rates[value]), min(locations)
    if re.search(
        r"\b(until|ended|through|ceased|reverted|resolved)\b",
        locations[timing],
        re.IGNORECASE,
    ):
        return None
    # Require consistent movement across comparable phases in the observed series.
    y = np.asarray(t.history[t.past.index(date) :])
    lag = t.period
    if history and (
        len(y) < 2 * lag
        or not 0.5 * value < np.nanmedian(y[lag:] - y[:-lag]) / lag < 1.5 * value
    ):
        return None
    w = Window(start=date, source=timing, quote=locations[timing])
    e = Effect(
        "correction",
        source,
        rates[value][source],
        w,
        unit="offset",
        shape="drift",
        value=value,
        direction="up",
    )
    try:
        check(e, {source: e.quote, timing: w.quote}, frequency=t.frequency)
    except ValueError:
        return None
    return e, sorted({timing, *rates[value]})
