"""One reading of detached evidence. No reranking, critique or model retries."""

import math
from dataclasses import fields, replace
from datetime import datetime

from effects import Effect, Window

PROMPT = """Read the forecast description, clock, ordered history and separate evidence strings as a forecaster. Return {"effects":[...]} with at most 12 actionable changes, or an empty list. Use the context's causal reasoning, entity, direction and timing. Reject distractors, wrong places, negations, duplicate claims, old or typical alternatives superseded by a specific scenario. Distinguish an exceptional period from the data collection dates. Use only these fields:
kind: correction (mask past distortion, one window per interval), stop (future zero), bounds (value lower and/or upper, only real limits), mean_shift, excursion (temporary), trend, seasonality, seasonal_change (amplitude), direction (sign alone).
source: supplied key of the evidence with the magnitude or main claim. All source quotes are attached automatically. Use a separate window.source for linked timing in another item.
window: object with optional start, end (inclusive), duration (instead of end, e.g. "6 hours"), repeat (e.g. "14 days" with duration), weekdays (Monday=0 ... Sunday=6), hours (pair [from,inclusiveEndPlusOne] of integer hours), source. Copy dates and clock or relative expressions verbatim (ISO, HH:MM, next Tuesday). One day repeats its date for end. Omit window for whole forecast horizon. A correction ALWAYS needs a historical window, except for correction shape "zeros" meaning the reported system was offline and ONLY past zero readings should be masked. Do not remove ordinary history. Correction with shape "drift" removes a quoted additive sensor error per step using a stated offset and direction. Otherwise correction/stop need no number.
tier: stated (default, exact number in source, includes corrections and stops), history (code measures the mean of a specific past analog, include reference with same fields as window, leave value empty), guess (model estimate for qualitative changes, including direction-only).
unit: level (new absolute level in original units), offset (absolute change BY), factor (times usual), share (percentage OF usual), percent (percentage change BY), direction (no magnitude, sized from history). For percent, offset or direction include direction "up" or "down". Use unit "direction" only with kind "direction" and tier "guess". Include a positive numeric value for share, factor, percent or offset, in original units, e.g. 40 for 40% of usual. Use history for referenced past periods, guess if no literal size or referenced period. Keep direction-only information. Never invent a date or use a conditional peak as a permanent step. Avoid re-applying shifts already reflected in the latest history.
shape: flat (default), ramp (reach target at window end), impulse (first step only). uncertain: true for approximate or uncertain magnitude. Omit unused fields. Before answering check that the cited text actually contains each number and that historical masks refer to past rather than future data. Use a single date as both start and end for a one-day event without a stated duration. If the faulty readings were high, noisy or unreliable, use a plain correction, never zeros unless explicitly zero. Stop is exactly zero across the window, never "return to normal" or "will eventually stop". A referenced past analog must identify an explicit matching period, e.g. return to the regime since a specific timestamp. Use separate window.source for dates even on corrections. Give a best estimate for an unusual qualitative event if the history supports it, ALWAYS with tier guess. Never silently treat such estimates as stated. For example:
a future office closure: {"kind":"stop","source":"B","window":{"start":"2025-03-05","end":"2025-03-05"}}
a new expected reduction without size: {"kind":"direction","unit":"direction","direction":"down","source":"C","tier":"guess"}
expected return to the level seen on March 2: {"kind":"mean_shift","source":"A","tier":"history","reference":{"start":"2025-03-02","end":"2025-03-02"}}
one fifth of normal explicitly written as 20%: {"kind":"excursion","unit":"share","value":20,"source":"D"}
For twice normal with dates in a different source: {"effects":[{"kind":"excursion","unit":"factor","value":2,"source":"E3","window":{"source":"E2","start":"2025-01-03","duration":"2 days"}}]}"""


def parse(row, texts):
    """The model selects source handles. Code binds the complete original evidence."""

    def link(d):
        if not isinstance(d, dict):
            raise TypeError("Malformed effect or window")
        data = dict(d)
        if "source" in d:
            if not isinstance(d["source"], str) or d["source"] not in texts:
                raise ValueError("Unknown source")
            data["quote"] = texts[d["source"]]
        return data

    data = link(row)
    if not data.keys() <= {f.name for f in fields(Effect)}:
        raise ValueError("Unknown effect field")
    if data.get("tier") == "computed":
        raise ValueError("Reserved for deterministic adapters")
    for field in ("reference", "window"):
        if field in data:
            data[field] = Window(**link(data[field]))
    return Effect(**data)


def _bind(e, task):
    """Replace redundant clock fields by their canonical, verifiable form."""
    w = e.window
    if e.kind == "correction" and w.start and w.end == task.past[-1] and w.end != w.start:
        w = replace(w, end=None)  # correction never extends beyond the cutoff
    if (
        w.hours
        and not w.start
        and w.repeat == "1 day"
        and w.duration in (f"{w.hours[1] - w.hours[0]} hours", "1 hour")
        and (w.duration != "1 hour" or w.hours[1] - w.hours[0] == 1)
        and "every day" in (w.quote or e.quote).casefold()
    ):
        w = replace(w, duration=None, repeat=None)
    # A dated regime that began in the history and persists through issue.
    # Its historical mean can be computed without asking for a size.
    if (
        e.kind == "mean_shift"
        and e.unit == "level"
        and e.tier == "stated"
        and e.value is None
        and w.start
        and not w.end
        and not w.duration
        and datetime.fromisoformat(w.start) <= datetime.fromisoformat(task.past[-1])
    ):
        return replace(e, reference=w, window=Window(), tier="history")
    return replace(e, window=w)


def extract(task, sources, client, *, with_description=False):
    if not sources:
        return (), ()
    texts = {s.id: s.text for s in sources}
    if len(texts) != len(sources):
        raise ValueError("Duplicate source ID")
    data = {
        **({"description": task.description} if with_description else {}),
        "frequency": task.frequency,
        "past": [task.past[0], task.past[-1]],
        "future": [task.future[0], task.future[-1]],
        "history": [float(f"{v:.6g}") if math.isfinite(v) else None for v in task.history],
        "sources": texts,
    }
    rows = client.request("effects", PROMPT, data, tokens=4500).get("effects")
    if not isinstance(rows, list) or len(rows) > 12:
        return (), ("Invalid effect list",)
    result, errors = [], []
    for i, row in enumerate(rows):
        try:
            result.append(_bind(parse(row, texts), task))
        except (ValueError, TypeError, OverflowError) as exc:
            errors.append(f"{i}: {exc}")
    return tuple(result), tuple(errors)
