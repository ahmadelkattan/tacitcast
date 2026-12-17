"""Read stated times with a calendar and place them on a series clock. Standard library only."""

import calendar
import math
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta

MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
GRAINS = ("year", "quarter", "month", "week", "weekend", "day", "hour", "minute", "second")
PARTS = {"morning": (6, 6), "afternoon": (12, 6), "evening": (18, 4), "night": (22, 8)}
HOLIDAYS = {
    "new_year": ("new year's day", "new years day"),
    "new_year_eve": ("new year's eve", "new years eve"),
    "mlk": ("martin luther king jr. day", "mlk day"),
    "presidents": ("presidents' day", "presidents day", "washington's birthday"),
    "valentines": ("valentine's day", "valentines day"),
    "good_friday": ("good friday",),
    "easter": ("easter sunday", "easter"),
    "memorial": ("memorial day",),
    "juneteenth": ("juneteenth",),
    "independence": ("independence day", "the fourth of july", "fourth of july"),
    "labor": ("labor day",),
    "columbus": ("columbus day", "indigenous peoples' day"),
    "halloween": ("halloween",),
    "veterans": ("veterans day",),
    "thanksgiving": ("thanksgiving day", "thanksgiving"),
    "black_friday": ("black friday",),
    "christmas_eve": ("christmas eve",),
    "christmas": ("christmas day", "christmas"),
}


def _alt(words):
    return "|".join(sorted(words, key=len, reverse=True))


def _key(name):
    return " ".join(name.lower().replace("’", "'").replace("'", "").split())


_HOLIDAY_KEY = {_key(n): k for k, names in HOLIDAYS.items() for n in names}
_ONE9 = "one|two|three|four|five|six|seven|eight|nine"
_TEEN = "ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen"
_TENS = "twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety"
_B100 = rf"(?:(?:{_TENS})(?:[\s-]+(?:{_ONE9}))?|{_TEEN}|{_ONE9}|zero)"
_B1000 = rf"(?:(?:{_ONE9}|{_TEEN}|a)\s+hundred(?:\s+(?:and\s+)?{_B100})?|{_B100})"
WORDNUM = rf"(?:(?:{_B1000}|a)\s+thousand(?:\s+(?:and\s+)?{_B1000})?|{_B1000})"
_COUNT = rf"(?:\d+(?:\.\d+)?|\b{WORDNUM}\b)"
_VALUE = {w: i for i, w in enumerate(["zero", *_ONE9.split("|"), *_TEEN.split("|")])}
_VALUE.update({w: 20 + 10 * i for i, w in enumerate(_TENS.split("|"))})


def number_value(text: str) -> float | None:
    """The value of digits or spelled-out words such as 'twenty-five'. None when neither."""
    try:
        value = float(text.replace(",", ""))
        return value if math.isfinite(value) else None  # digits too long to be a number
    except ValueError:
        pass
    total = current = 0
    seen = False
    for word in re.findall(r"[a-z]+", text.lower()):
        if word in _VALUE:
            current += _VALUE[word]
        elif word == "hundred":
            current = max(current, 1) * 100
        elif word == "thousand":
            total += max(current, 1) * 1000
            current = 0
        elif word not in ("and", "a"):
            return None
        seen = True
    return float(total + current) if seen else None


@dataclass(frozen=True)
class Stated:
    """One time expression as written. None means the words do not say it."""

    text: str
    at: int
    year: int | None = None
    month: int | None = None
    day: int | None = None
    hour: int | None = None
    minute: int | None = None
    second: int | None = None
    weekday: int | None = None
    grain: str = "day"
    part: str | None = None
    shift: tuple[str, int] | None = None
    holiday: str | None = None

    @property
    def has_date(self) -> bool:
        return self.month is not None and self.day is not None

    @property
    def has_clock(self) -> bool:
        return self.hour is not None


@dataclass(frozen=True)
class Range:
    start: Stated
    end: Stated
    closed: bool


_SECONDS = {"second": 1, "minute": 60, "hour": 3600, "day": 86400, "week": 604800}
_MONTHS_OF = {"month": 1, "quarter": 3, "year": 12}


@dataclass(frozen=True)
class Length:
    count: float
    unit: str
    text: str
    at: int
    approx: bool = False

    @property
    def seconds(self) -> float | None:
        return self.count * _SECONDS[self.unit] if self.unit in _SECONDS else None

    def after(self, start: datetime) -> datetime:
        """Add this length with the calendar. A month add clips the day to the month's end."""
        if self.unit in _SECONDS:
            return start + timedelta(seconds=self.seconds)
        months = self.count * _MONTHS_OF[self.unit]
        whole = int(months)
        year, month = divmod(start.year * 12 + start.month - 1 + whole, 12)
        day = min(start.day, calendar.monthrange(year, month + 1)[1])
        return start.replace(year=year, month=month + 1, day=day) + timedelta(
            days=(months - whole) * 30.4375
        )


@dataclass(frozen=True)
class Rate:
    amount: float
    per: Length | None
    step: bool
    text: str
    at: int


# ---- patterns -------------------------------------------------------------------------

_MON = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
_WD = r"(?:monday|mon|tuesday|tues|tue|wednesday|wed|thursday|thurs|thur|thu|friday|fri|saturday|sat|sunday|sun)"
_WDF = r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
_WDP = rf"(?:\b(?P<wd>{_WD})\b\.?,?\s+)?"
_YEAR = r"(?:19|20)\d{2}"
_HOUR_END = r"(?!\d|:\d)"
_SUFFIX = r"(?:\s*\((?:noon|midnight)\)|\s+(?:hours|hrs|hr)\b|\s+local\s+time\b|\s+(?:UTC|GMT|LMT)\b|Z(?![A-Za-z]))*"
_HOLNAME = _alt(
    "\\s+".join(re.escape(w).replace("'", "['’]?") for w in n.split())
    for names in HOLIDAYS.values()
    for n in names
)
_UNIT = r"(?:seconds?|secs?|minutes?|mins?|hours?|hrs?|days?|weeks?|fortnights?|months?|quarters?|years?)"


def _rx(pattern):
    return re.compile(pattern, re.IGNORECASE)


_ISO = _rx(
    _WDP
    + r"(?<![\d-])(?P<y>\d{4})-(?P<m>\d{2})-(?P<d>\d{2})(?!\d|-\d)"
    + r"(?:[T\s](?P<H>[01]\d|2[0-3]):(?P<M>[0-5]\d)(?::(?P<S>[0-5]\d))?(?:\.\d+)?(?!\d)(?!\s*[ap]\.?m(?![A-Za-z]))(?:\s?(?:UTC|GMT)\b|Z(?![A-Za-z]))?)?"
)
_MD = _rx(
    _WDP
    + rf"\b(?P<mon>{_MON})\b\.?\s+(?P<d>\d{{1,2}})(?:st|nd|rd|th)?\b(?!:\d|\.\d)(?:\s*,?\s*(?P<y>{_YEAR}){_HOUR_END})?"
)
_DM = _rx(
    _WDP
    + rf"(?:\bthe\s+)?(?<![\w.:/-])(?P<d>\d{{1,2}})(?:st|nd|rd|th)?\b(?:\s+of)?\s+(?P<mon>{_MON})\b\.?(?:\s*,?\s*(?P<y>{_YEAR}){_HOUR_END})?"
)
_SLASH = _rx(_WDP + r"(?<![\w/.-])(?P<a>\d{1,2})/(?P<b>\d{1,2})/(?P<y>\d{4}|\d{2})(?![\d/])")
_MY = _rx(rf"\b(?P<mon>{_MON})\b\.?,?\s*(?:of\s+)?(?P<y>{_YEAR})(?!\d|[:/-]\d)")
_MOM = _rx(rf"\bthe\s+month\s+of\s+(?P<mon>{_MON})\b\.?(?:,?\s*(?P<y>{_YEAR})(?!\d))?")
_MB = _rx(
    rf"\b(?:in|during|throughout|since|from|until|till|through|by|before|after|for|early|mid|late|end\s+of|start\s+of|beginning\s+of|month\s+of)[\s-]+(?:early\s+|mid[\s-]|late\s+|the\s+end\s+of\s+)?(?P<mon>{_MON})\b(?!\.?\s*\d|\s*,?\s*{_YEAR})"
)
_DAYONLY = _rx(
    r"\b(?:on|by|until|from|since|through)\s+the\s+(?P<d>\d{1,2})(?:st|nd|rd|th)\b(?=\s*(?:$|[,.;:)]|(?:at|from|between|until|through|and|to|when|as|by|around|starting|beginning|ending)\b))"
)
_YR = _rx(
    rf"\b(?:in|during|throughout|for\s+the\s+year|fiscal\s+year|fy)\s*(?:of\s+)?(?P<y>{_YEAR})(?!\d|[:/.-]\d|\s+Q[1-4]\b)"
)
_Q1 = _rx(rf"(?<![\w-])Q(?P<q>[1-4])\s*,?\s+(?P<y>{_YEAR})(?!\d)")
_Q2 = _rx(rf"(?<![\w-])(?P<y>{_YEAR})\s+Q(?P<q>[1-4])\b(?![\w-])")
_QW = _rx(
    rf"(?:\bthe\s+)?\b(?P<w>first|second|third|fourth|1st|2nd|3rd|4th)\s+quarter\b(?:\s+of\s+(?P<y>{_YEAR})(?!\d))?"
)
_HOL = _rx(rf"(?:\bthe\s+)?\b(?P<n>{_HOLNAME})\b(?:\s*,?\s*(?P<y>{_YEAR}){_HOUR_END})?")
_TODAY = _rx(r"\b(?P<w>today|tonight|tomorrow|yesterday)\b")
_NEXTDAY = _rx(r"\b(?:the\s+)?(?P<w>following|next|previous|prior)\s+day\b|\bthe\s+day\s+(?P<v>before|after)\b")
_OFFSET = _rx(
    rf"(?:\b(?P<in>in)\s+)?(?<![\w.:/-])(?P<n>\d+|\b{WORDNUM}\b|an?)[\s-]+(?P<u>day|week|month|year)s?\b(?:\s+(?P<dir>from\s+now|later|ago|earlier))?"
)
_PERIOD = _rx(r"\b(?P<w>next|last|this|previous)\s+(?P<u>week|month|quarter|year)\b")
_WEEKDAY = _rx(rf"(?:(?<=\bon\s)|\b(?P<w>next|last|this|previous)\s+)(?P<d>{_WDF})\b")
_C24 = _rx(
    rf"(?<![\w.:+])(?P<H>[01]?\d|2[0-3]):(?P<M>[0-5]\d)(?::(?P<S>[0-5]\d))?(?:\.\d+)?(?!\d|:\d|\.\d){_SUFFIX}"
)
_C12 = _rx(
    rf"(?<![\w.:+])(?P<H>\d{{1,2}})(?::(?P<M>[0-5]\d)(?::(?P<S>[0-5]\d))?)?\s*(?P<ap>[ap])(?:\.m\.?|m)(?![A-Za-z]){_SUFFIX}"
)
_CWORD = _rx(r"\b(?P<w>noon|midday|midnight)\b")
_BEFORE_WEEK = _rx(r"(?:\bthe\s+)?\bweek\s+(?:of|beginning|commencing|starting)(?:\s+on)?\s+$")
_BEFORE_WEEKEND = _rx(r"(?:\bthe\s+)?\bweekend\s+of\s+$")
_BEFORE_PART = _rx(r"(?:\bthe\s+)?\b(?P<p>morning|afternoon|evening|night)\s+of\s+$")
_AFTER_PART = _rx(r"\s*,?\s*(?:(?:in|during)\s+the\s+)?(?P<p>morning|afternoon|evening|night)\b")
_GAP = _rx(r"(?:[\s,|\-–@()]|\b(?:at|on|of|the|from|by|around|exactly|precisely|approximately)\b)*")
_JOIN = _rx(
    r"[\s,]*(?:(?P<thru>through|thru|up\s+to\s+and\s+including)|to|until|till|til|up\s+to|up\s+until|[-–—]"
    r"|(?P<and>and)|and\s+(?:concluded|concluding|ending|ended|closing|closed|finishing|finished|lasting\s+until)(?:\s+(?:at|on|by))?"
    r"|and\s+(?:[a-z]+\s+){0,2}(?:until|till)(?:\s+(?:at|on|about))?)[\s,]*"
)
_SENTENCE_END = re.compile(r"\n|[.;!?](?=\s|$)")
_TO = r"(?:to|until|till|til|through|thru|[-–—]|(?P<and>and))"
_DAY_BEFORE = _rx(rf"(?<![\w.:/-])(?P<d>\d{{1,2}})(?P<o>st|nd|rd|th)?\s*{_TO}\s*$")
_DAY_DASH = _rx(
    rf"(?<![\w.:/-])(?P<a>\d{{1,2}}(?:st|nd|rd|th)?)\s*[-–—]\s*(?P<b>\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?"
    rf"(?P<mon>{_MON})\b\.?(?:\s*,?\s*(?P<y>{_YEAR}){_HOUR_END})?"
)
_DAY_AFTER = _rx(
    rf"\s*{_TO}\s*(?:the\s+)?(?P<d>\d{{1,2}})(?:st|nd|rd|th)?(?![\w:/%-])"
    rf"(?=\s*(?:$|[,.;:)]|inclusive\b))(?:\s*,\s*(?P<y>{_YEAR})(?!\d))?"
)


# ---- reading --------------------------------------------------------------------------


def _month(token):
    return None if token == "may" else MONTHS.index(token[:3].lower()) + 1


def _ymd(year, month, day):
    if month is None or not 1 <= month <= 12 or day is None:
        return None
    if not 1 <= day <= calendar.monthrange(year or 2000, month)[1]:
        return None
    return {"year": year, "month": month, "day": day}


def _with_weekday(m, fields):
    wd = m.groupdict().get("wd")
    if fields is not None and wd:
        fields["weekday"] = DAYS.index(wd[:3].lower())
    return fields


def _iso(m, dayfirst):
    f = _ymd(int(m["y"]), int(m["m"]), int(m["d"]))
    if f is None:
        return None
    if m["H"]:
        f.update(hour=int(m["H"]), minute=int(m["M"]), grain="minute")
        if m["S"]:
            f.update(second=int(m["S"]), grain="second")
    return _with_weekday(m, f)


def _named(m, dayfirst):
    month = _month(m["mon"])
    f = _ymd(int(m["y"]) if m["y"] else None, month, int(m["d"]))
    return _with_weekday(m, f)


def _slash(m, dayfirst):
    a, b, year = int(m["a"]), int(m["b"]), int(m["y"])
    if len(m["y"]) == 2:
        year += 1900 if year >= 69 else 2000
    if a > 12 >= b:
        day, month = a, b
    elif b > 12 >= a:
        month, day = a, b
    elif a <= 12 and b <= 12 and dayfirst is not None:
        day, month = (a, b) if dayfirst else (b, a)
    else:
        return None
    return _with_weekday(m, _ymd(year, month, day))


def _month_only(m, dayfirst):
    month = _month(m["mon"])
    if month is None:
        return None
    return {"year": int(m["y"]) if m["y"] else None, "month": month, "grain": "month"}


def _month_bare(m, dayfirst):
    token = m["mon"]
    if token.lower() == "may" and token != "May":
        return None
    return {"month": MONTHS.index(token[:3].lower()) + 1, "grain": "month", "_from": m.start("mon")}


def _day_only(m, dayfirst):
    day = int(m["d"])
    return {"day": day, "grain": "day", "_from": m.start("d") - 4} if 1 <= day <= 31 else None


def _year_only(m, dayfirst):
    return {"year": int(m["y"]), "grain": "year"}


_QUARTER = {"first": 1, "1st": 1, "second": 2, "2nd": 2, "third": 3, "3rd": 3, "fourth": 4, "4th": 4}


def _quarter(m, dayfirst):
    q = int(m["q"]) if "q" in m.groupdict() else _QUARTER[m["w"].lower()]
    return {"year": int(m["y"]) if m["y"] else None, "month": 3 * q - 2, "grain": "quarter"}


def _holiday(m, dayfirst):
    key = _HOLIDAY_KEY.get(_key(m["n"]))
    return {"holiday": key, "year": int(m["y"]) if m["y"] else None} if key else None


def _today(m, dayfirst):
    word = m["w"].lower()
    f = {"shift": ("day", {"yesterday": -1, "tomorrow": 1}.get(word, 0))}
    if word == "tonight":
        f["part"] = "night"
    return f


def _nextday(m, dayfirst):
    word = (m["w"] or m["v"]).lower()
    return {"shift": ("day", 1 if word in ("following", "next", "after") else -1)}


def _offset(m, dayfirst):
    word = (m["dir"] or "").lower()
    if not word and not m["in"]:
        return None
    count = 1 if m["n"].lower() in ("a", "an") else number_value(m["n"])
    if count is None or (not word and re.match(r"\s+of\b", m.string[m.end():], re.IGNORECASE)):
        return None
    unit = m["u"].lower()
    return {"shift": (unit, int(-count if word in ("ago", "earlier") else count)), "grain": unit}


def _period(m, dayfirst):
    unit = m["u"].lower()
    n = {"next": 1, "this": 0}.get(m["w"].lower(), -1)
    return {"shift": (unit, n), "grain": unit}


def _weekday(m, dayfirst):
    n = {"next": 1, "this": 0, None: 0}.get(m["w"] and m["w"].lower(), -1)
    return {"weekday": DAYS.index(m["d"][:3].lower()), "shift": ("weekday", n)}


def _clock24(m, dayfirst):
    f = {"hour": int(m["H"]), "minute": int(m["M"]), "grain": "minute"}
    if m["S"]:
        f.update(second=int(m["S"]), grain="second")
    return f


def _clock12(m, dayfirst):
    hour = int(m["H"])
    if hour > 12:
        return None
    hour = hour % 12 + (12 if m["ap"].lower() == "p" else 0)
    f = {"hour": hour, "minute": int(m["M"] or 0), "grain": "hour" if m["M"] is None else "minute"}
    if m["S"]:
        f.update(second=int(m["S"]), grain="second")
    return f


def _clockword(m, dayfirst):
    return {"hour": 0 if m["w"].lower() == "midnight" else 12, "minute": 0, "grain": "minute"}


_RULES = (
    (_ISO, _iso, "date"), (_MD, _named, "date"), (_DM, _named, "date"), (_SLASH, _slash, "date"),
    (_MY, _month_only, "date"), (_MOM, _month_only, "date"), (_YR, _year_only, "date"),
    (_MB, _month_bare, "date"), (_DAYONLY, _day_only, "date"),
    (_Q1, _quarter, "date"), (_Q2, _quarter, "date"), (_QW, _quarter, "date"),
    (_HOL, _holiday, "date"), (_TODAY, _today, "date"), (_NEXTDAY, _nextday, "date"),
    (_OFFSET, _offset, "date"), (_PERIOD, _period, "date"), (_WEEKDAY, _weekday, "date"),
    (_C24, _clock24, "clock"), (_C12, _clock12, "clock"), (_CWORD, _clockword, "clock"),
)


def _shared(words, kept):
    """A day that borrows its month from its partner: "19 to 28 August", "between 3 and 9 May", "May 3 to 9"."""
    extra = []
    for start, end, f, kind in kept:
        if kind != "date" or f.get("day") is None or f.get("month") is None or "hour" in f or f.get("grain", "day") != "day":
            continue
        before = words[max(0, start - 24):start]
        m = _DAY_BEFORE.search(before)
        if m and (not m["and"] or re.search(r"\bbetween\b", words[max(0, start - 60):start], re.IGNORECASE)):
            at, to = start - len(before) + m.start("d"), start - len(before) + (m.end("o") if m["o"] else m.end("d"))
            g = _ymd(f.get("year"), f["month"], int(m["d"]))
            over = [a for a in kept if a[0] < to and at < a[1]]
            if g and not over:
                extra.append([at, to, g, "date"])
            elif g and len(over) == 1 and over[0][3] == "date" and set(over[0][2]) == {"day", "grain"} and over[0][2]["day"] == g["day"]:
                over[0][2] = g  # "from the 3rd to the 9th of June": the 3rd is the 3rd of June
        m = _DAY_AFTER.match(words, end)
        if m and not m["and"]:
            year = int(m["y"]) if m["y"] else f.get("year")
            g = _ymd(year, f["month"], int(m["d"]))
            if g and not any(a[0] < m.end("d") and m.start("d") < a[1] for a in kept):
                extra.append([m.start("d"), m.end(), g, "date"])
                if m["y"] and f.get("year") is None:
                    f["year"] = year
    for m in _DAY_DASH.finditer(words):  # "14-20 August": the dash hides the second day from the date rules
        month, year = _month(m["mon"]), int(m["y"]) if m["y"] else None
        a, b = _ymd(year, month, int(m["a"].rstrip("stndrh"))), _ymd(year, month, int(m["b"]))
        over = [k for k in kept + extra if k[0] < m.end() and m.start() < k[1]]
        bare = all(k[2].get("grain") == "month" and m.start("mon") <= k[0] and k[1] <= m.end() for k in over)
        if a and b and bare:  # "14-20 August 2025": the month and year read alone are part of this range
            kept = [k for k in kept if not any(k is o for o in over)]
            extra += [[m.start("a"), m.end("a"), a, "date"], [m.start("b"), m.end(), b, "date"]]
    return sorted(kept + extra, key=lambda a: a[0]) if extra else kept


def _atoms(words, dayfirst, shared=True):
    found = []
    for rx, fn, kind in _RULES:
        for m in rx.finditer(words):
            f = fn(m, dayfirst)
            if f is not None:
                found.append([f.pop("_from", m.start()), m.end(), f, kind])
    found.sort(key=lambda a: (a[0], a[0] - a[1]))
    kept = []
    for a in found:
        if not kept or a[0] >= kept[-1][1]:
            kept.append(a)
        elif "day" in a[2] and "month" in a[2] and "day" not in kept[-1][2] and a[0] < kept[-1][1]:
            kept[-1] = a  # "from March 5": the full date, not the bare month
    return _shared(words, kept) if shared else kept


def _modify(words, atoms):
    """Fold in 'week of', 'weekend of', 'the morning of' before and 'in the afternoon' after."""
    for a in atoms:
        start, end, f, kind = a
        if kind != "date" or "hour" in f:
            continue
        before = words[max(0, start - 45):start]
        if "month" in f and "day" in f:
            for rx, grain in ((_BEFORE_WEEK, "week"), (_BEFORE_WEEKEND, "weekend")):
                m = rx.search(before)
                if m:
                    a[0], f["grain"] = start - (len(before) - m.start()), grain
                    break
        if f.get("grain", "day") == "day":
            m = _BEFORE_PART.search(before)
            if m:
                a[0], f["part"] = start - (len(before) - m.start()), m["p"].lower()
            elif "part" not in f:
                m = _AFTER_PART.match(words, end)
                if m:
                    a[1], f["part"] = m.end(), m["p"].lower()
    return atoms


def _combine(words, atoms):
    def joins(a, b):
        gap = words[a[1]:b[0]]
        return len(gap) <= 20 and _GAP.fullmatch(gap) is not None

    out, i = [], 0
    while i < len(atoms):
        a = atoms[i]
        b = atoms[i + 1] if i + 1 < len(atoms) else None
        if b and {a[3], b[3]} == {"date", "clock"} and joins(a, b) and not any("hour" in x[2] for x in (a, b) if x[3] == "date"):
            c = atoms[i + 2] if i + 2 < len(atoms) else None
            if not (a[3] == "clock" and c and c[3] == "clock" and joins(b, c)):
                f = {**a[2], **b[2]}
                f["grain"] = (a if a[3] == "clock" else b)[2]["grain"]
                out.append([a[0], b[1], f, "date"])
                i += 2
                continue
        out.append(a)
        i += 1
    return out


def read(words: str, *, dayfirst: bool | None = None, shared: bool = True) -> list[Stated]:
    """Every time expression in the words, left to right, without overlap.

    `shared` reads a bare day beside a full date as sharing its month. False is the reading of rounds 1 to 3.
    """
    atoms = _combine(words, _modify(words, _atoms(words, dayfirst, shared)))
    return [Stated(words[s:e], s, **f) for s, e, f, _ in atoms]


def ranges(words: str, *, dayfirst: bool | None = None, shared: bool = True) -> list[Range]:
    """Pairs of consecutive times joined by to, until, a dash, between ... and, and so on."""
    items = read(words, dayfirst=dayfirst, shared=shared)
    found = []
    for a, b in zip(items, items[1:]):
        m = _JOIN.fullmatch(words, a.at + len(a.text), b.at)
        if not m or (m["and"] and not re.search(r"between", words[max(0, a.at - 40):a.at], re.IGNORECASE)):
            continue
        tail = words[b.at + len(b.text):][:200]
        cut = _SENTENCE_END.search(tail)
        tail = tail[: cut.start()] if cut else tail
        found.append(Range(a, b, bool(m["thru"]) or "inclusive" in tail.lower()))
    return found


# ---- lengths and rates ----------------------------------------------------------------

_LEN = _rx(
    rf"(?<![\w.:/-])(?:(?P<half>half\s+an?)|(?P<couple>a\s+couple(?:\s+of)?)|(?P<a>an?)"
    rf"|(?P<n>{_COUNT})(?P<and>\s+and\s+a\s+half)?)(?:\s+|-)(?P<u>{_UNIT})\b"
)
_APPROX = _rx(
    r"\b(?:nearly|about|approximately|approx\.?|roughly|around|almost|over|under|at\s+least|up\s+to|less\s+than|more\s+than)\s+$"
)
_PER_BEFORE = _rx(r"\b(?:per|every|each)\s+$")
_A_BEFORE = _rx(r"(?:\b(?:once|twice|times|per)|\d[\d.,]*\s+\w+)\s+$")
_A_AFTER = _rx(rf"\s+(?:a|an|per)\s+{_UNIT}\b")


def _unit(word):
    word = word.lower()
    for head, name in (("sec", "second"), ("min", "minute"), ("h", "hour"), ("d", "day"), ("w", "week"),
                       ("fort", "week"), ("mon", "month"), ("q", "quarter"), ("y", "year")):
        if word.startswith(head):
            return name


def _scan(words):
    """Every duration with its count; the flag marks those that are a rate's period or a frequency."""
    for m in _LEN.finditer(words):
        unit = _unit(m["u"])
        before, after = words[:m.start()], words[m.end():]
        if m["half"]:
            count = 0.5
        elif m["couple"]:
            count = 2.0
        elif m["a"]:
            count = 1.0
        else:
            count = number_value(m["n"])
            if count is None:
                continue
            count += 0.5 if m["and"] else 0
        if unit == "fortnight" or m["u"].lower().startswith("fort"):
            count *= 2
        skip = bool(_PER_BEFORE.search(before) or _A_AFTER.match(after))
        if m["a"] and (unit == "second" or _A_BEFORE.search(before)):
            continue
        if unit == "quarter" and re.match(r"\s+(?:of|higher|lower|more|less|above|below)\b", after, re.IGNORECASE):
            continue  # a share of something, not three months
        yield m, Length(count, unit, m[0], m.start(), bool(_APPROX.search(before))), skip


def lengths(words: str) -> list[Length]:
    """Stated durations such as 'three-hour' or '45 minutes', leaving out a rate's period."""
    return [n for _, n, skip in _scan(words) if not skip]


def length_spans(words: str) -> list[tuple[int, int]]:
    """Where every counted duration sits, including a rate's period."""
    return [m.span() for m, _, _ in _scan(words)]


_STEP = _rx(
    r"\b(?:(?:for|at|with|in|on)\s+)?(?:per|each|every)\s+(?:time[\s-]?)?(?:step|reading|observation|sample|interval|data\s+point|tick)s?\b"
)
_PERIOD_OF = _rx(
    rf"\b(?:(?:for|at|with|in|on)\s+)?(?:per|each|every)\s+(?:(?P<n>{_COUNT})[\s-]+)?(?P<u>{_UNIT})\b"
    r"|\b(?P<ly>minutely|hourly|daily|weekly|monthly|yearly|quarterly)\b"
    rf"|\b(?:an?)\s+(?P<au>{_UNIT})\b"
)
_NUMBER = _rx(
    rf"(?<![\w.:/-])[-−]?(?:\d{{1,3}}(?:,\d{{3}})+(?:\.\d+)?|\d+(?:\.\d+)?|\b{WORDNUM}\b)"
)
_CLAUSE = re.compile(r"[;!?\n]|\.(?=\s|$)")


def rate(words: str) -> Rate | None:
    """The first amount that accrues per period, per step, or hourly/daily/weekly."""
    phrases = []
    for m in _STEP.finditer(words):
        phrases.append((m.start(), m.end(), None, True))
    for m in _PERIOD_OF.finditer(words):
        if m["ly"]:
            unit = {"minutely": "minute", "hourly": "hour", "daily": "day", "weekly": "week",
                    "monthly": "month", "yearly": "year", "quarterly": "quarter"}[m["ly"].lower()]
            per = Length(1, unit, m[0], m.start())
        elif m["au"]:
            per = Length(1, _unit(m["au"]), m[0], m.start())
        else:
            count = number_value(m["n"]) if m["n"] else 1.0
            if count is None:
                continue
            per = Length(count, _unit(m["u"]), m[0], m.start())
        phrases.append((m.start(), m.end(), per, False, bool(m["au"])))
    taken = [(s.at, s.at + len(s.text)) for s in read(words)]
    for start, end, per, step, *a_form in sorted(phrases, key=lambda p: p[0]):
        floor = max([c.end() for c in _CLAUSE.finditer(words, 0, start)] + [start - 60, 0])
        nums = [m for m in _NUMBER.finditer(words, floor, start)
                if not any(m.start() < e and s < m.end() for s, e in taken)]
        if a_form and a_form[0]:
            if not nums or not re.fullmatch(r"\s+\w+\s+", words[nums[-1].end():start]):
                continue
        if not nums:
            continue
        m = nums[-1]
        value = number_value(m[0].replace("−", "-"))
        if value is not None:
            return Rate(value, per, step, words[m.start():end], m.start())
    return None


# ---- holidays and bounds --------------------------------------------------------------


def _nth(year, month, weekday, n):
    """The n-th such weekday of the month; n = -1 is the last."""
    if n > 0:
        first = date(year, month, 1)
        return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))
    last = date(year, month, calendar.monthrange(year, month)[1])
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def _easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    g = (b - (b + 8) // 25 + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    l = (32 + 2 * e + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * l) // 451
    n = h + l - 7 * m + 114
    return date(y, n // 31, n % 31 + 1)


_RULE = {
    "new_year": lambda y: date(y, 1, 1), "new_year_eve": lambda y: date(y, 12, 31),
    "mlk": lambda y: _nth(y, 1, 0, 3), "presidents": lambda y: _nth(y, 2, 0, 3),
    "valentines": lambda y: date(y, 2, 14), "good_friday": lambda y: _easter(y) - timedelta(days=2),
    "easter": _easter, "memorial": lambda y: _nth(y, 5, 0, -1), "juneteenth": lambda y: date(y, 6, 19),
    "independence": lambda y: date(y, 7, 4), "labor": lambda y: _nth(y, 9, 0, 1),
    "columbus": lambda y: _nth(y, 10, 0, 2), "halloween": lambda y: date(y, 10, 31),
    "veterans": lambda y: date(y, 11, 11), "thanksgiving": lambda y: _nth(y, 11, 3, 4),
    "black_friday": lambda y: _nth(y, 11, 3, 4) + timedelta(days=1),
    "christmas_eve": lambda y: date(y, 12, 24), "christmas": lambda y: date(y, 12, 25),
}


def holiday(name: str, year: int) -> date | None:
    """The date of a holiday (a key or a written name) in that year, with no observed shift."""
    key = name if name in _RULE else _HOLIDAY_KEY.get(_key(name))
    return _RULE[key](year) if key else None


def _plus_months(day, n):
    year, month = divmod(day.year * 12 + day.month - 1 + n, 12)
    return date(year, month + 1, 1)


def _stretch(s, year, anchor):
    """The calendar days a stated time names, as (first day, first day after), or None."""
    if s.shift:
        if anchor is None:
            return None
        unit, n = s.shift
        monday = anchor - timedelta(days=anchor.weekday())
        if unit == "day":
            first, length = anchor + timedelta(days=n), 1
        elif unit == "week":
            first, length = monday + timedelta(days=7 * n), 7
        elif unit == "weekday":
            if s.weekday is None:
                return None
            if n > 0:
                first = anchor + timedelta(days=(s.weekday - anchor.weekday() - 1) % 7 + 1)
            elif n < 0:
                first = anchor - timedelta(days=(anchor.weekday() - s.weekday - 1) % 7 + 1)
            else:
                first = monday + timedelta(days=s.weekday)
            length = 1
        else:
            width = {"month": 1, "quarter": 3, "year": 12}[unit]
            base = date(anchor.year, 1 if unit == "year" else anchor.month if unit == "month" else 3 * ((anchor.month - 1) // 3) + 1, 1)
            first = _plus_months(base, n * width)
            return first, _plus_months(first, width)
        return first, first + timedelta(days=length)
    y = s.year if s.year is not None else year
    if y is None:
        return None
    if s.holiday:
        day = holiday(s.holiday, y)
        return (day, day + timedelta(days=1)) if day else None
    if s.grain == "year":
        return date(y, 1, 1), date(y + 1, 1, 1)
    if s.grain in ("month", "quarter"):
        if s.month is None:
            return None
        first = date(y, s.month, 1)
        return first, _plus_months(first, 3 if s.grain == "quarter" else 1)
    if not s.has_date:
        return None
    day = date(y, s.month, s.day)
    if s.grain == "week":
        return day, day + timedelta(days=7)
    if s.grain == "weekend":
        sat = day - timedelta(days=1) if day.weekday() == 6 else day + timedelta(days=5 - day.weekday())
        return sat, sat + timedelta(days=2)
    return day, day + timedelta(days=1)


def bounds(
    stated: Stated, *, year: int | None = None, anchor: date | datetime | None = None
) -> tuple[datetime, datetime] | None:
    """The stretch of time named, as [first instant, first instant after); None if a part is missing."""
    if isinstance(anchor, datetime):
        anchor = anchor.date()
    try:
        span = _stretch(stated, year, anchor)
        if span is None:
            return None
        first, after = span
        midnight = datetime(first.year, first.month, first.day)
        if stated.has_clock:
            if (after - first).days != 1:
                return None
            at = midnight + timedelta(hours=stated.hour, minutes=stated.minute or 0, seconds=stated.second or 0)
            return at, at
        if stated.part and (after - first).days == 1:
            begin, length = PARTS[stated.part]
            start = midnight + timedelta(hours=begin)
            return start, start + timedelta(hours=length)
        return midnight, datetime(after.year, after.month, after.day)
    except (ValueError, OverflowError):
        return None


def cover(
    start: datetime, end: datetime, ticks: Sequence[datetime], *, stamp: str = "start", width: timedelta | None = None
) -> list[float]:
    """For each tick, the share of its period that lies inside [start, end).

    A tick's period runs to the next tick. With `width`, the usual spacing, a period that would run more than half
    as long again is a gap in the clock (a weekend on a business-day clock, a missing reading), and the period is
    cut to the usual spacing: a Saturday closure is not part of Friday.
    """
    if start >= end:
        raise ValueError("start must be before end")
    if len(ticks) < 2:
        raise ValueError("need at least two ticks")
    if any(b <= a for a, b in zip(ticks, ticks[1:])):
        raise ValueError("ticks must be strictly increasing")
    if stamp not in ("start", "end"):
        raise ValueError("stamp must be 'start' or 'end'")
    if stamp == "start":
        periods = [(a, b) for a, b in zip(ticks, ticks[1:])] + [(ticks[-1], ticks[-1] + (ticks[-1] - ticks[-2]))]
    else:
        periods = [(ticks[0] - (ticks[1] - ticks[0]), ticks[0])] + [(a, b) for a, b in zip(ticks, ticks[1:])]
    shares = []
    for lo, hi in periods:
        if width is not None and hi - lo > 1.5 * width:
            lo, hi = (lo, lo + width) if stamp == "start" else (hi - width, hi)
        inside = min(end, hi) - max(start, lo)
        shares.append(min(1.0, max(timedelta(0), inside) / (hi - lo)))
    return shares
