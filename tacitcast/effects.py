"""One effect vocabulary for a scoped company series and public forecast paths.

The application layer authenticates sources and resolves clocks before adjust.
The vocabulary and settled shifts / extrema follow Liu et al., GIFT-Eval-CTX,
https://arxiv.org/html/2610.17794v2#A2 and Appendix D.1.
"""

import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import pairwise

import numpy as np

from routes import apply_change, apply_limit, relative_factor


@dataclass(frozen=True)
class Window:
    """Inclusive endpoints or half-open duration. Week starts Monday, hours [lo, hi)."""

    start: str | None = None
    end: str | None = None
    duration: str | None = None
    weekdays: tuple[int, ...] = ()
    hours: tuple[int, ...] = ()
    source: str | None = None
    quote: str | None = None
    repeat: str | None = None

    def __post_init__(self):
        for name in ("start", "end", "duration", "source", "quote", "repeat"):
            v = getattr(self, name)
            if v is not None and (not isinstance(v, str) or not v.strip()):
                raise ValueError("Invalid clock text or attribution")
        if (self.end and self.duration) or (self.repeat and not self.duration):
            raise ValueError("Use an inclusive end or a repeating or single duration")
        for key in ("weekdays", "hours"):
            values = getattr(self, key)
            if not isinstance(values, (list, tuple)) or any(type(i) is not int for i in values):
                raise ValueError("Invalid recurrence")
            object.__setattr__(self, key, tuple(values))
        if not set(self.weekdays) <= set(range(7)) or (
            self.hours and (len(self.hours) != 2 or not 0 <= self.hours[0] < self.hours[1] <= 24)
        ):
            raise ValueError("Invalid weekdays or clock hours")
        if (self.source is None) != (self.quote is None):
            raise ValueError("A linked window requires source and quote")


KINDS = (
    "trend",
    "seasonality",
    "bounds",
    "excursion",
    "mean_shift",
    "seasonal_change",
    "stop",
    "correction",
    "direction",
)


@dataclass(frozen=True)
class Effect:
    kind: str
    source: str
    quote: str
    window: Window = Window()
    tier: str = "stated"
    unit: str = "level"
    value: float | None = None
    upper: float | None = None
    direction: str | None = None
    shape: str = "flat"
    uncertain: bool = False
    reference: Window | None = None

    def __post_init__(self):
        if self.kind not in KINDS or self.tier not in ("stated", "history", "guess", "computed"):
            raise ValueError("Unsupported kind or provenance")
        if not all(isinstance(s, str) and s.strip() for s in (self.source, self.quote)):
            raise ValueError("Missing attribution")
        if not isinstance(self.window, Window) or (
            self.reference is not None and not isinstance(self.reference, Window)
        ):
            raise ValueError("Expected typed windows")
        if self.unit not in ("level", "offset", "share", "factor", "percent", "direction"):
            raise ValueError("Unsupported units")
        if (
            self.direction not in (None, "up", "down")
            or type(self.uncertain) is not bool
            or self.shape not in ("flat", "ramp", "impulse", "settle", "bump", "zeros", "drift")
        ):
            raise ValueError("Invalid shape or direction")
        for v in (self.value, self.upper):
            if v is not None and (type(v) not in (int, float) or not abs(v) < 1e100):
                raise ValueError("Expected finite numerical magnitude")
        if self.kind == "bounds":
            if self.unit != "level" or self.value is None and self.upper is None:
                raise ValueError("A bound needs a level")
            if self.value is not None and self.upper is not None and self.value > self.upper:
                raise ValueError("Reversed range")
        elif self.upper is not None:
            raise ValueError("Upper is only for bounds")
        if self.unit in ("offset", "percent", "direction") and not self.direction:
            raise ValueError("Missing direction")
        if self.value is not None and self.unit != "level" and self.value < 0:
            raise ValueError("Use a nonnegative magnitude and a direction")
        if self.unit == "percent" and self.direction == "down" and (self.value or 0) > 100:
            raise ValueError("Invalid decrease")


def _structured(paths, ids, effect):
    """Apply a decoded settled level or extremum to a contiguous interval."""
    x = paths.copy()
    a, b = ids[0], ids[-1]
    if len(ids) != b - a + 1 or effect.value is None or effect.unit != "level":
        raise ValueError("Expected contiguous interval and level")
    if effect.shape == "settle":
        n = len(ids)
        if n > 1:
            w = np.linspace(0, 1, n)
            x[:, ids] = x[:, a, None] * (1 - w) + effect.value * w
        x[:, b:] = effect.value
    else:
        if not effect.direction:
            raise ValueError("An excursion needs direction")
        sign = 1 if effect.direction == "up" else -1
        limit = sign * effect.value
        y = np.minimum(sign * x[:, ids], limit)
        if len(ids) == 1:
            y[:] = limit
        elif len(ids) > 2:
            tent = 1 - np.abs(np.linspace(-1, 1, len(ids)))
            gap = (limit - y[:, 1:-1]) / tent[1:-1]
            y += gap.min(axis=1, keepdims=True) * tent
        # A two-cell event has no interior. Only clipping is identifiable.
        x[:, ids] = sign * y
    return x


def adjust(paths, mask, effect, *, trust=None, scale=None):
    """Numerical executor for checked effects. No strings are executed.

    Keep marginal ranks. A relative effect scales the entire expected profile.
    A level translates the marginal distribution. The uncertainty allowance is
    uniform over ranks with half-width half the uncertain displacement.
    """
    x = np.asarray(paths, dtype=float)
    use = np.asarray(mask)
    if (
        x.ndim != 2
        or not x.size
        or not np.isfinite(x).all()
        or use.dtype != np.bool_
        or use.shape != (x.shape[1],)
        or not use.any()
    ):
        raise ValueError("Expected finite paths and a nonempty horizon mask")
    ids = np.flatnonzero(use)
    e = effect
    if e.tier == "guess":
        if type(trust) not in (int, float) or not 0 <= trust <= 1:
            raise ValueError("Uncalibrated guess")
        if trust == 0:
            return x.copy()
    else:
        trust = 1.0
    if e.shape in ("settle", "bump"):
        if e.tier != "computed":
            raise ValueError("Requires decoded structured annotation")
        return _structured(x, ids, e)
    if e.kind == "stop":
        if e.tier == "guess":
            raise ValueError("A stop cannot be guessed")
        return apply_limit(x, use, lower=0, upper=0)
    if e.kind == "bounds":
        y = apply_limit(x, use, lower=e.value, upper=e.upper)
    else:
        if e.kind == "correction" or e.value is None and e.unit != "direction":
            raise ValueError("Resolve historical effects before forecast adjustment")
        sign = 1 if e.direction == "up" else -1
        if e.unit == "level":
            y = apply_change(x, use, offset=e.value - x.mean(axis=0))
        elif e.unit == "offset":
            y = apply_change(x, use, offset=sign * e.value)
        elif e.unit == "direction":
            if scale is None or not np.isfinite(scale) or scale < 0:
                raise ValueError("Direction requires a historical scale")
            y = apply_change(x, use, offset=sign * scale)
        else:
            factor = relative_factor(e.unit, e.value, e.direction)
            if e.kind == "seasonal_change":
                center = x.mean()
                y = apply_change(x, use, factor=factor, offset=(1 - factor) * center)
            else:
                y = apply_change(x, use, factor=factor)
    weight = np.full(x.shape[1], float(trust))
    if e.shape == "ramp" or e.kind == "trend" and e.shape == "flat":
        weight[ids] *= np.arange(1, len(ids) + 1) / len(ids)
    if e.shape == "impulse":
        weight[ids[1:]] = 0
    out = x + weight * (y - x)
    if e.uncertain or e.tier == "guess":
        delta = np.abs(out.mean(0) - x.mean(0))
        ranks = np.argsort(np.argsort(out, axis=0, kind="stable"), axis=0, kind="stable")
        out += ((ranks + 0.5) / len(x) - 0.5) * delta
    if not np.isfinite(out).all():
        raise ValueError("Invalid adjusted paths")
    return out


_DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_COUNTS = [
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
]


def _duration(token):
    number, unit = token.lower().split()
    n = _COUNTS.index(number) if number in _COUNTS else int(number)
    units = unit.rstrip("s") + "s"
    if n <= 0 or units not in ("seconds", "minutes", "hours", "days", "weeks"):
        raise ValueError("Invalid duration")
    return timedelta(**{units: n})


def _anchor(token, cutoff):
    """Clock-only means next occurrence after cutoff. Next weekday is strictly later."""
    value = token.casefold()
    if value.startswith("next "):
        name = value[5:]
        delta = (_DAYS.index(name) - cutoff.weekday()) % 7 or 7
        return datetime.combine(cutoff.date() + timedelta(days=delta), datetime.min.time()), True
    if value in ("today", "tomorrow", "yesterday"):
        delta = {"today": 0, "tomorrow": 1, "yesterday": -1}[value]
        return datetime.combine(cutoff.date() + timedelta(days=delta), datetime.min.time()), True
    if re.fullmatch(r"\d{2}:\d{2}(:\d{2})?", value):
        dt = datetime.fromisoformat(f"{cutoff.date()}T{value}")
        return dt + timedelta(days=int(dt <= cutoff)), False
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}([ t]\d{2}:\d{2}(:\d{2})?)?", value):
        raise ValueError("Unsupported time")
    return datetime.fromisoformat(value), len(token) == 10


def resolve(window, stamps, cutoff):
    """Resolve relative and recurring windows on actual task timestamps."""
    stamps = tuple(datetime.fromisoformat(t) if isinstance(t, str) else t for t in stamps)
    if not stamps or any(a >= b for a, b in pairwise(stamps)):
        raise ValueError("Clock must be increasing")
    if isinstance(cutoff, str):
        cutoff = datetime.fromisoformat(cutoff)
    start = _anchor(window.start, cutoff)[0] if window.start else stamps[0]
    stop = None
    if window.end:
        end, day = _anchor(window.end, cutoff)
        stop = end + (timedelta(days=1) if day else timedelta(microseconds=1))
        if stop <= start:
            raise ValueError("Empty window")
    duration = _duration(window.duration) if window.duration else None
    repeat = _duration(window.repeat) if window.repeat else None
    if repeat and repeat < duration:
        raise ValueError("Overlapping recurrence")

    def matches(t):
        if t < start or stop and t >= stop:
            return False
        if window.weekdays and t.weekday() not in window.weekdays:
            return False
        if window.hours and not window.hours[0] <= t.hour < window.hours[1]:
            return False
        elapsed = t - start
        return not duration or (elapsed % repeat if repeat else elapsed) < duration

    return np.array([matches(t) for t in stamps], bool)


def _quote(texts, source, quote):
    text = texts.get(source, "")
    if not isinstance(quote, str) or not quote.strip() or quote not in text:
        raise ValueError("Missing or fabricated quote")
    # Reject cuts through numbers, identifiers, times and unit suffixes.
    start = text.index(quote)
    end = start + len(quote)
    if start and quote[0].isdigit() and re.match(r"[\w.,:+/−-]", text[start - 1]):
        raise ValueError("Truncated start of quantity")
    if quote.rstrip()[-1].isdigit() and re.match(
        r"[\w:/]|[.,]\d|\s*(%|percent|times|×|x\b|seconds?\b|minutes?\b|hours?\b|days?\b|weeks?\b|months?\b|years?\b|readings?\b)",
        text[end:],
        re.IGNORECASE,
    ):
        raise ValueError("Truncated end of quantity")
    if re.search(r"(%|percent|per cent)\s*$", quote, re.IGNORECASE) and re.match(
        r"\s*of\b", text[end:], re.IGNORECASE
    ):
        raise ValueError("Truncated percent reference")
    return quote.casefold()


def _time_check(window, evidence, texts):
    text = _quote(texts, window.source, window.quote) if window.source else evidence
    for v in (window.start, window.end, window.duration, window.repeat):
        if not v:
            continue
        token = (
            re.escape(v.casefold()).replace("t", "[ t]")
            if re.match(r"^\d{4}-", v)
            else re.escape(v.casefold())
        )
        # A partial clock or date cannot stand in for a longer timestamp.
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
            token += r"(?![ t]\d\d:)"
        if re.fullmatch(r"\d{2}:\d{2}(:\d{2})?", v):
            token = r"(?<!\d{4}-\d{2}-\d{2}[ t])(?<!\d:)" + token
        if not re.search(r"(?<![\w.])" + token + r"(?!\w|:\d|\.\d|[+-]\d\d:|\s*(?:am|pm)\b)", text):
            raise ValueError("Unsupported clock token")
    if window.hours:
        a, b = window.hours
        if not (
            (a, b) == (6, 12)
            and "morning" in text
            or all(
                re.search(
                    rf"(?<!\d{{4}}-\d{{2}}-\d{{2}}[ t])(?<!\d:)\b{h:02d}:00(?!\w|:\d|\s*(?:am|pm)\b)",
                    text,
                )
                for h in (a, b)
            )
        ):
            raise ValueError("Unquoted daily hours")
    if window.weekdays and not (
        set(window.weekdays) == set(range(5))
        and "weekday" in text
        or set(window.weekdays) == {5, 6}
        and "weekend" in text
        or all(_DAYS[d] in text for d in window.weekdays)
    ):
        raise ValueError("Unquoted recurrence")


_NUMBER = re.compile(
    r"(?<![\w.,:+/−-])([+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)(?![\d:/]|[.,]\d|[eE][+-]?\d|[-/]\d)"
)


def _number(text, unit, value):
    # Exclude clock/date/identifier fragments and units unrelated to a size.
    for m in _NUMBER.finditer(text):
        if float(m[1].replace(",", "")) != value:
            continue
        suffix = text[m.end() :].lstrip()
        percent = re.match(r"(?:%|percent\b|per cent\b)", suffix)
        factor = re.match(r"(?:[x×]|times\b|[- ]?fold\b)", suffix)
        if unit == "factor" and factor:
            return
        if unit in ("percent", "share") and percent:
            of = bool(re.match(r"\s*of\b", suffix[percent.end() :]))
            if of == (unit == "share"):
                return
        if unit in ("level", "offset") and not (
            percent
            or factor
            or re.match(
                r"(?:seconds?|minutes?|hours?|days?|weeks?|months?|years?|readings?)\b", suffix
            )
            or re.match(r"\w", text[m.end() :])
        ):
            return
    raise ValueError("Number and unit absent from cited quote")


def check(effect, texts, *, frequency=None):
    """Validate an untrusted public proposal before any conversion or arithmetic."""
    e = effect
    text = _quote(texts, e.source, e.quote)
    _time_check(e.window, text, texts)
    if e.kind == "bounds" and (e.tier != "stated" or e.uncertain or e.shape != "flat"):
        raise ValueError("Only hard stated limits are executable")
    if e.tier == "computed" or e.shape in ("settle", "bump"):
        raise ValueError("Only a deterministic adapter can provide computed values")
    if e.unit in ("factor", "share") and e.value is not None and e.direction:
        usual = 1 if e.unit == "factor" else 100
        if (e.value > usual and e.direction == "down") or (e.value < usual and e.direction == "up"):
            raise ValueError("Direction conflicts with the stated ratio")
    if e.kind in ("correction", "stop"):
        if e.tier != "stated" or e.reference is not None:
            raise ValueError("A stop or a correction requires direct evidence")
        if e.kind == "stop":
            if (
                e.uncertain
                or e.shape != "flat"
                or e.value is not None
                or not re.search(
                    r"\b(closed|closure|shut(?:down)?|depleted|zero readings|no withdrawals|offline|no service)\b",
                    text,
                )
            ):
                raise ValueError("No direct stop")
            if re.search(r"\b(?:not|never|won't|no longer)\b", texts[e.source].casefold()):
                raise ValueError("Possible negation")
        elif e.shape == "drift":
            if e.unit != "offset" or e.value is None or not e.window.start:
                raise ValueError("Missing drift rate or start")
            _number(text, e.unit, e.value)
            periods = ["step", "reading", "observation"]
            if frequency:
                periods.append(frequency.removeprefix("1 "))
            if not any(
                re.search(r"\b(?:per|every|each)\s+" + re.escape(period) + r"\b", text)
                for period in periods
            ):
                raise ValueError("Missing rate at the series frequency")
        elif e.value is not None or e.shape not in ("flat", "zeros"):
            raise ValueError("Invalid historical mask")
        elif e.shape == "zeros" and not re.search(
            r"\b(zero|offline|no withdrawals|no sales|closed|maintenance)\b", text
        ):
            raise ValueError("No past stop")
        elif not (e.window.start or e.window.end or e.window.hours or e.shape == "zeros"):
            raise ValueError("Unscoped historical mask")
        return
    if e.shape in ("zeros", "drift"):
        raise ValueError("Invalid forecast shape")
    if e.tier == "history":
        if (
            e.reference is None
            or not (e.reference.start or e.reference.end or e.reference.hours)
            or e.unit != "level"
            or e.value is not None
        ):
            raise ValueError("Expected historical reference without proposed number")
        _time_check(e.reference, text, texts)
        return
    if e.reference is not None:
        raise ValueError("Unexpected historical reference")
    if e.unit == "direction":
        if e.tier != "guess" or e.value is not None:
            raise ValueError("A qualitative direction requires calibration")
    elif e.value is None and e.kind != "bounds":
        raise ValueError("Missing magnitude")
    if e.tier == "stated":
        for v in (e.value, e.upper):
            if v is not None:
                _number(text, e.unit, v)
