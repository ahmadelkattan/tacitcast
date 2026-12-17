"""Conservative document-local clock aliases for the checked PWD2 reader.

A normalized string is a derived view. Keep the source ID and the original
document for quotation. No date here comes from the forecast issue by default.
"""

import re
from calendar import monthrange
from datetime import date, datetime, timedelta

from effects import _duration, _time_check, resolve
from loop.extract import _bind, _window, canonical

_DAY = r"\d{4}-\d{2}-\d{2}"
_TIME = r"(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?"
_DATE = re.compile(rf"\b({_DAY})(?!\d)")
_STAMP = re.compile(rf"\b({_DAY})[ T]({_TIME})(?![\w:]|\.\d|[+-]\d\d:)")
_MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]
_NAMES = {k.lower(): i for i, m in enumerate(_MONTHS, 1) for k in (m, m[:3])}
_MONTH = "(?:" + "|".join(_NAMES) + r")\.?"
_NUM = r"\d{1,2}(?:st|nd|rd|th)?"
_RANGE = r"(?:[-–—]|to|through)"
_WEEK = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
_REL = r"today|tomorrow|yesterday|(?:next|last) (?:" + "|".join(_WEEK) + ")"
_HEADER = re.compile(
    rf"(?:(?:^|[.|;]|\b(?:document|message|issue|publication|report|memo)\s+)[ \t]*date"
    rf"|\b(?:date of (?:issue|report|publication)|issued|published|sent|posted|dated|written))"
    rf"[ \t]*(?::|=|on|at)?[ \t]*({_DAY})\b",
    re.IGNORECASE | re.MULTILINE,
)
_UNIT = r"(?:seconds?|minutes?|hours?|days?|weeks?)"
_SPAN = re.compile(rf"(?<![\w:.\-])\d+ {_UNIT}\b", re.IGNORECASE)
_COMPOUND = re.compile(
    rf"(?<![\w:.\-])\d+ {_UNIT}(?:(?: and | )\d+ {_UNIT})+\b",
    re.IGNORECASE,
)


def _calendar(text):
    """Expand only calendar expressions carrying their own explicit year."""

    def stamp(y, m, d):
        return date(
            int(y), _NAMES[m.lower().rstrip(".")], int(re.match(r"\d+", d)[0])
        ).isoformat()

    def convert(match):
        d = match.groupdict()
        try:
            a = stamp(d["year"], d["month"], d["a"])
            if not d.get("b"):
                return a
            b = stamp(d["year"], d["month"], d["b"])
            return a + " through " + b if a <= b else match[0]
        except ValueError:
            return match[0]

    days = rf"(?P<a>{_NUM})(?:\s*{_RANGE}\s*(?P<b>{_NUM}))?"
    month = rf"(?P<month>{_MONTH})"
    for pair in (month + r"\s+" + days, days + r"\s+" + month):
        text = re.sub(
            rf"\b{pair},?\s+(?P<year>\d{{4}})\b", convert, text, flags=re.IGNORECASE
        )

    def period(m):
        if re.search(r"\d(?:st|nd|rd|th)?\s+$", m.string[: m.start()], re.IGNORECASE):
            return m[0]
        year = int(m["year"])
        if not year:
            return m[0]
        if m["month"]:
            lo = hi = _NAMES[m["month"].lower().rstrip(".")]
        else:
            hi = int(m["q"]) * 3
            lo = hi - 2
        a = date(year, lo, 1)
        b = date(year, hi, monthrange(year, hi)[1])
        return f"{m[0]} ({a} through {b})"

    return re.sub(
        rf"\b(?:(?P<month>{_MONTH})|Q(?P<q>[1-4]))\s+(?P<year>\d{{4}})\b",
        period,
        text,
        flags=re.IGNORECASE,
    )


def _anchor(text):
    stamps = set(_HEADER.findall(text))
    if len(stamps) == 1:
        try:
            return date.fromisoformat(stamps.pop())
        except ValueError:
            pass
    return None


def _relative(token, anchor):
    if anchor is None:
        raise ValueError("Missing or ambiguous document date")
    token = token.lower()
    delta = {"yesterday": -1, "today": 0, "tomorrow": 1}.get(token)
    if delta is None:
        side, day = token.split()
        sign = 1 if side == "next" else -1
        delta = sign * ((sign * (_WEEK.index(day) - anchor.weekday())) % 7 or 7)
    return (anchor + timedelta(days=delta)).isoformat()


def _aliases(text):
    text = re.sub(
        r"\b(1[0-2]|[1-9])\s*([ap]\.?m\.?)\b", r"\1:00 \2", text, flags=re.IGNORECASE
    )
    text = re.sub(r"(?<![\w:])(\d):([0-5]\d)\b", r"0\1:\2", text)
    text = re.sub(r"\bnoon\b", "12:00", text, flags=re.IGNORECASE)
    text = re.sub(r"\bmidnight\b", "00:00", text, flags=re.IGNORECASE)
    text = re.sub(
        r"\b(\d+)\s*(secs?|mins?|hrs?|wks?)\b",
        lambda m: (
            m[1]
            + " "
            + {"s": "seconds", "m": "minutes", "h": "hours", "w": "weeks"}[
                m[2][0].lower()
            ]
        ),
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"\b(for |lasting |over |every |^)(?:a|an) (second|minute|hour|day|week)\b",
        r"\g<1>1 \2",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"\b(hourly|daily|weekly)\b",
        lambda m: (
            m[0]
            + " (every 1 "
            + {"hourly": "hour", "daily": "day", "weekly": "week"}[m[0].lower()]
            + ")"
        ),
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r"\bMonday (?:to|through) Friday\b",
        r"\g<0> (weekdays)",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"\bevery other day\b", "every 2 days", text, flags=re.IGNORECASE)
    # Split off calendar dates to avoid the legacy document-wide implicit
    # dating pass. A header can have a different date from an event.
    text = "".join(canonical(piece) for piece in _DATE.split(text))

    def compound(match):
        try:
            parts = [_duration(m[0]) for m in _SPAN.finditer(match[0])]
            total = sum(parts, timedelta())
            return f"{total.days * 86400 + total.seconds} seconds"
        except (ValueError, OverflowError):
            return match[0]

    return _COMPOUND.sub(compound, text)


def expand(text, t):
    """Build the reader view from one untouched source and a detached clock."""
    text = _aliases(_calendar(text))
    anchor = _anchor(text)
    if anchor:
        text = re.sub(
            rf"\b(?:{_REL})\b",
            lambda m: _relative(m[0], anchor),
            text,
            flags=re.IGNORECASE,
        )
    text = re.sub(
        rf"({_DAY})(?:T|,? (?:at|from|starting at) (?:exactly )?)({_TIME})",
        r"\1 \2",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        rf"(?<![\d:])({_TIME})(\s*{_RANGE}\s*)({_TIME}) on ({_DAY})\b",
        r"\4 \1\2\4 \3",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        rf"(?<![\d:])({_TIME})\s+(?:on|of)\s+({_DAY})\b",
        r"\2 \1",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        rf"({_DAY}) ({_TIME})(\s*{_RANGE}\s*)({_TIME})(?![\w:]|\.\d)",
        r"\1 \2\3\1 \4",
        text,
        flags=re.IGNORECASE,
    )
    days = set(_DATE.findall(text))
    if not days:
        days = {t.past[0][:10], t.future[-1][:10]}
    if len(days) != 1 or re.search(
        rf"\b(?:{_REL}|overnight|(?:next|following|previous|prior) day|daily|weekdays?|weekends?|every)\b",
        text,
        re.IGNORECASE,
    ):
        return text
    day = next(iter(days))

    def qualify(m):
        prefix = text[max(0, m.start() - 35) : m.start()]
        if re.search(
            rf"{_DAY}[ T]$|(?:duration|elapsed|length)[: ]*$", prefix, re.IGNORECASE
        ):
            return m[0]
        return day + " " + m[0]

    return re.sub(rf"(?<![\d:]){_TIME}(?![\w:]|\.\d|[+-]\d\d:)", qualify, text)


def _endpoint(value, key, text, t):
    token = value.strip()
    rel = re.fullmatch(rf"({_REL})(?: (?:at )?(.+))?", token, re.IGNORECASE)
    if rel:
        token = _relative(rel[1], _anchor(text)) + (" " + rel[2] if rel[2] else "")
    token = _aliases(_calendar(token))
    token = re.sub(
        rf"({_DAY})(?:T| at )({_TIME})", r"\1 \2", token, flags=re.IGNORECASE
    )
    if re.fullmatch(_TIME, token):
        # Clock-only input must have a unique date on the cited view. The
        # shared executor otherwise maps it to the next tick after issue.
        candidates = {
            m[0]
            for m in _STAMP.finditer(text)
            if datetime.fromisoformat(m[0]).time()
            == datetime.strptime(
                token, "%H:%M:%S" if len(token) == 8 else "%H:%M"
            ).time()
        }
        if len(candidates) != 1:
            raise ValueError("Ambiguous clock-only reference")
        return candidates.pop()
    if re.fullmatch(rf"{_DAY} {_TIME}", token):
        day, stamp = token.split()
        if (
            stamp in ("00:00", "00:00:00")
            and (key == "start" or t.frequency == "1 day")
            or stamp == "23:59:59"
            and key == "end"
        ) and re.search(rf"\b{day}\b(?![ T]\d\d:)", text):
            return day
    return token


def _span(value, text, key):
    token = _aliases(value.strip()).lower()
    duration = _duration(token)
    for m in _SPAN.finditer(text):
        # A frequency such as "daily" establishes a repeat interval only.
        before = text[max(0, m.start() - 40) : m.start()]
        recurrence = re.search(
            r"\b(?:every|each|per|repeat(?:s| interval)?|interval)[: ]+$",
            before,
            re.IGNORECASE,
        )
        if bool(recurrence) != (key == "repeat"):
            continue
        try:
            if _duration(m[0]) == duration:
                return m[0]
        except (ValueError, OverflowError):
            continue
    raise ValueError("Unconfirmed duration or repetition")


def _checked(t, row, lookup):
    timing = lookup[row["window"].get("source", row["source"])]
    text = timing.text
    w = dict(row["window"])
    for key in ("start", "end", "duration", "repeat"):
        if w.get(key) is not None and not isinstance(w[key], str):
            raise ValueError("Malformed clock token")
    for key in ("start", "end"):
        if w.get(key):
            w[key] = _endpoint(w[key], key, text, t)
    for key in ("duration", "repeat"):
        if w.get(key):
            w[key] = _span(w[key], text, key)
    window = _window(t, w, row["source"], lookup)
    _time_check(window, text, {timing.id: text})
    past = row["kind"] == "correction"
    if not (
        window.start
        or window.end
        or window.hours
        or past
        and row.get("shape") == "zeros"
    ):
        raise ValueError("No window")
    if not past and not (
        window.hours or window.start and (window.end or window.duration)
    ):
        raise ValueError("Unbounded forecast window")
    mask = resolve(window, t.past if past else t.future, t.past[-1])
    if not mask.any():
        raise ValueError("Outside clock")
    return {**row, "window": w}


def bind_time(t, row, lookup):
    """Bind the explicit time pointer and retain every non-time validation."""
    if not isinstance(row, dict) or not isinstance(row.get("window"), dict):
        raise TypeError("Expected effect and window")
    return _bind(t, _checked(t, row, lookup), lookup)


def resolved(t, row, lookup):
    """Test clock evidence and nonempty scope, independent of magnitude."""
    try:
        _checked(t, row, lookup)
        return True
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, OverflowError):
        return False
