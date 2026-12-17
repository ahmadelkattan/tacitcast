"""Calendar intervals in a time field. A withheld convention is an unresolved date."""

import calendar
import re
from datetime import datetime, timedelta

from .. import when as fast

DAY = timedelta(days=1)
MONTHS = {name.lower(): i for names in (calendar.month_name, calendar.month_abbr) for i, name in enumerate(names) if i}
MONTHS["sept"] = 9
MONTH = "(?:" + "|".join(sorted(MONTHS, key=len, reverse=True)) + r")\.?"
ORDINALS = ("first", "second", "third", "fourth", "fifth")
ORD = r"(?:first|second|third|fourth|fifth|[1-5](?:st|nd|rd|th))"
SEASONS = {"spring": 3, "summer": 6, "autumn": 9, "fall": 9, "winter": 12}
ZONE = re.compile(
    r"(?<![a-z])(?:UTC|GMT|[ECMP][SD]?T|[AJIKH][SD]T|[CEW]ES?T|BST|HKT|SGT|A[ECW][SD]T|NZ[SD]T|AK[SD]T|MSK)\b"
    r"|\b(?:Africa|America|Antarctica|Arctic|Asia|Atlantic|Australia|Europe|Indian|Pacific|Etc|US|Canada)/[a-z]"
    r"|(?:\d:\d\d(?:\.\d+)?|\d\s*[ap]\.?m\.?|\bnoon|\bmidnight)\s*(?:Z|[+−-]\d{1,2}(?::?\d\d)?)\b",
    re.IGNORECASE,
)
ALTERNATIVE = re.compile(
    r"\b(?:or|except|excluding|excepting|but not|other than|instead of|apart from)\b", re.IGNORECASE
)
UNREAD = re.compile(rf"\d|\b(?:and|{MONTH}|spring|summer|autumn|winter|fall|quarters?|weeks?|{ORD})\b", re.IGNORECASE)
MIDNIGHT = re.compile(r"(?:(\d{4}-\d\d-\d\d)[T ])?24:00(?::00)?")
DAY_FIRST = {"DMY": True, "MDY": False}
bounds = fast.bounds


def _ordinal(s):
    return int(s[0]) if s[0].isdigit() else ORDINALS.index(s) + 1


def _after(first, n):
    d = fast._plus_months(first, n)
    return datetime(d.year, d.month, 1)


def _months(y, m, n):
    first = datetime(y, m, 1)
    return first, _after(first, n)


def _fine(words, dayfirst, **kwargs):
    # Identical day and month need no convention. Other slash dates are checked in _special.
    if dayfirst is None and re.search(r"\b(\d{1,2})/\1/\d{4}\b", words):
        dayfirst = True
    return fast.read(normalize(words), dayfirst=dayfirst, **kwargs)


def _partial(words, order):
    """A time field can contain one fine-clock expression or one joined range."""
    if MIDNIGHT.fullmatch(words):
        return False
    dayfirst = DAY_FIRST.get(order)
    found = _fine(words, dayfirst)
    if len(found) > 1:
        if len(found) != 2 or any(s.grain in ("month", "quarter") for s in found):
            return True
        if not fast.ranges(normalize(words), dayfirst=dayfirst):
            return True
    # Check the words the fine-clock reader skipped, including invalid dates beside a valid clock.
    if found:
        words = words[: found[0].at] + " " + words[found[-1].at + len(found[-1].text) :]
    return bool(UNREAD.search(words)) and not re.fullmatch(r"(?:Boxing|Labour) Day \d{4}", words, re.IGNORECASE)


def _special(words, anchor, opt):
    """None delegates to the finer clock. [] prevents guessing from a subphrase."""
    text = " ".join(words.lower().split())
    text = re.sub(r"^(?:during |in )?(?:the )?", "", text)
    year = anchor.year if anchor else None
    if ZONE.search(words) or ALTERNATIVE.search(words):
        return []
    if "ramadan" in text:
        m = re.fullmatch(r"(?:first )?(?:(\d+) )?(day|week)s? after ramadan", text)
        if not m or not opt.get("ramadan_end"):
            return []
        a = datetime.fromisoformat(opt["ramadan_end"]) + DAY
        return [(a, a + DAY * int(m[1] or 1) * (7 if m[2] == "week" else 1))]
    if re.search(r"\bfy\s*\d", text):
        m = re.fullmatch(r"(?:q([1-4]) )?fy\s*(\d{4})(?: q([1-4]))?", text)
        m0, naming = opt.get("fiscal_year_start_month"), opt.get("fiscal_year_label")
        if not m or (m[1] and m[3]) or not m0 or naming not in ("start", "end"):
            return []
        span = _months(int(m[2]) - int(m0 != 1 and naming == "end"), m0, 12)
        q = m[1] or m[3]
        if q:
            a = _after(span[0], (int(q) - 1) * 3)
            span = (a, _after(a, 3))
        return [span]
    if m := re.fullmatch(r"(?:this )?(spring|summer|fall|autumn|winter)(?: (\d{4}))?", text):
        where = opt.get("hemisphere")
        if where not in ("north", "south") or not (m[2] or year):
            return []
        start = (SEASONS[m[1]] - 1 + (6 if where == "south" else 0)) % 12 + 1
        # A labelled season uses its start year. "This" can name a season already in progress.
        if text.startswith("this ") and not m[2] and start == 12 and anchor.month <= 2:
            year -= 1
        return [_months(int(m[2] or year), start, 3)]
    if m := re.fullmatch(r"(?:week end(?:ed|ing)|w/e) (.+)", text):
        spans = periods(m[1], anchor, **opt)
        if len(spans) != 1 or spans[0][1] - spans[0][0] != DAY:
            return []
        return [(spans[0][0] - 6 * DAY, spans[0][1])]
    for m in re.finditer(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)", text):
        d, mo, y = map(int, m.groups())
        order = opt.get("date_order")
        if order not in DAY_FIRST and (order or max(d, mo) <= 12 and d != mo):
            return []
        if order == "MDY" or not order and mo > 12:
            d, mo = mo, d
        try:
            a = datetime(y, mo, d)
        except ValueError:
            return []
        if m[0] == text:
            return [(a, a + DAY)]
    if m := re.fullmatch(rf"({ORD}(?: and {ORD})?) weeks? of ({MONTH})(?: (\d{{4}}))?", text):
        if opt.get("month_week_rule") != "day_blocks" or not (year or m[3]):
            return []
        a, b = _months(int(m[3] or year), MONTHS[m[2].rstrip(".")], 1)
        starts = [a + DAY * 7 * (_ordinal(i) - 1) for i in m[1].split(" and ")]
        if any(t >= b for t in starts):
            return []
        return [(t, min(t + 7 * DAY, b)) for t in starts]
    if m := re.fullmatch(rf"(?:(\d{{4}}) )?(?:q(\d)|({ORD}) quarter)(?: (?:of )?(\d{{4}}))?", text):
        if m[1] and m[4] and m[1] != m[4]:
            return []
        q = int(m[2]) if m[2] else _ordinal(m[3])
        y = m[1] or m[4] or year
        return [_months(int(y), q * 3 - 2, 3)] if y and 1 <= q <= 4 else []
    text = text.removeprefix("month of ")
    parts = re.split(r"\s*(?:,\s*(?:and\s+)?|\band\b)\s*", text)
    fields = [re.fullmatch(rf"({MONTH})(?: (\d{{4}}))?", p) for p in parts]
    if all(fields):
        years = {int(f[2]) for f in fields if f[2]}
        if len(years) > 1 and any(not f[2] for f in fields):
            return []
        implicit = next(iter(years), year)
        if implicit is None:
            return []
        months = [MONTHS[f[1].rstrip(".")] for f in fields]
        for i, month in enumerate(months[1:], 1):
            if months[i - 1] == 12 and month == 1 and not (fields[i - 1][2] and fields[i][2]):
                return []
        return sorted(_months(int(f[2] or implicit), month, 1) for f, month in zip(fields, months))
    return [] if _partial(words, opt.get("date_order")) else None


def normalize(words):
    return re.sub(rf"\b{MONTH}(?=\s+\d)", lambda m: m[0].capitalize(), words, flags=re.IGNORECASE)


def read(words, *, dayfirst=None, **kwargs):
    """Recognize even unresolved periods. Only periods() may supply calendar policy."""
    if ZONE.search(words) or ALTERNATIVE.search(words):
        return []
    m = MIDNIGHT.fullmatch(words)
    if m:
        dt = datetime.fromisoformat(m[1]) + DAY if m[1] else None
        return [fast.Stated(words, 0, dt.year, dt.month, dt.day, hour=0) if dt else fast.Stated(words, 0, hour=24)]
    if m := re.fullmatch(r"Boxing Day (\d{4})", words, re.IGNORECASE):
        return [fast.Stated(words, 0, int(m[1]), 12, 26)]
    if re.fullmatch(r"Labour Day(?: \d{4})?", words, re.IGNORECASE):
        return [fast.Stated(words, 0, grain="local_holiday")]
    options = {} if dayfirst is None else {"date_order": "DMY" if dayfirst else "MDY"}
    if _special(words, None, options) is not None:
        return [fast.Stated(words, 0, grain="period")]
    return _fine(words, dayfirst, **kwargs)


def periods(words, anchor=None, **options):
    try:
        out = _special(words, anchor, options)
        if out is not None:
            return out
        found = read(words, dayfirst=DAY_FIRST.get(options.get("date_order")))
        spans = [bounds(s, anchor=anchor, year=anchor.year if anchor else None) for s in found]
        return spans if all(spans) else []
    except (ValueError, OverflowError):
        return []
