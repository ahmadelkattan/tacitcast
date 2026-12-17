"""Check, keep and join notes, then turn the record into forecast changes. No model calls.

A note is one call of the write tool (`loop.form`). The loop does not hold the
source text, so a note is checked against itself and against the series:

* code reads every date, clock time, length, rate and size from the copied words;
* a missing year or date is filled from the text's own date or from the one
  place the words fit on the series clock, never guessed;
* a note about another place or another period is set aside;
* notes about one event are joined, and every field is settled by a vote across
  texts, because a single text cannot be told from a look-alike.

Nothing here reads a target, a label or a document role.
"""

import math
import re
import zlib
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta

import numpy as np

from . import amount, when

FORWARD = ("stops", "higher", "lower", "level", "limit", "event")
PAST = ("readings_wrong", "readings_drift_up", "readings_drift_down")
COUNTED = ("happened", "scheduled")
GENERIC = {"the", "of", "and", "a", "an", "at", "in", "for", "on", "to"}
DERIVED = "start: end minus the stated length"
DIRECTION = {"higher": "up", "lower": "down", "stops": "down"}
SPREAD = re.compile(r"±|\+\s*/\s*-|\bplus\s+or\s+minus\b|\bfluctuat|\bvarianc|\bvariation|\btoleranc|\bmargin\b", re.IGNORECASE)
DAY = timedelta(days=1)
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


@dataclass(frozen=True)
class Rules:
    """Switches for ablations. Defaults are the loop as described."""

    subject: bool = True  # set aside notes whose subject words do not name the series' entity
    votes: bool = True  # settle fields across texts; False applies every complete note alone
    confirm: float = 2.0  # texts that must agree on when a forecast change starts
    clear: float = 3.0  # how many times the other direction a direction must outweigh
    mask_cap: float = 0.5  # largest share of the history that may be masked
    hint: bool = True  # let the assistant's own reading break a tie between places code found
    asks: int = 2  # questions the record may put to the person in one round
    check: bool = True  # before acting on a claim, ask the person to confirm it when enough is at stake
    worth: float = 0.02  # the least a question must be worth: share of the window at stake, times the doubt
    closed_ends: bool = False  # treat every stated end instant as included (the old reading)
    history: bool = True  # test claims that overlap the history against it
    answers: bool = True  # count a person's confirmation as a second text
    season: bool = False  # fill a masked stretch with the series' own daily or weekly shape (tested in round 2: no gain)
    past_alone: bool = True  # a stated fault in past readings may stand on one text
    one_off: bool = True  # leave a real event that lies wholly in the past out of what the forecaster learns from
    rare: float = 0.1  # ... when the series otherwise shows readings that extreme at most this often
    apart: bool = False  # ... judged against readings no text has claimed (default: against all other readings)
    shapes: bool = True  # read a tool call in any shape assistants send it (False: the one shape rounds 1 to 3 read)
    spans: bool = True  # read "permanently", "19 to 28 August" and "from the 4th" as written (False: rounds 1 to 3)
    shares: bool = True  # "one-tenth" is 0.1, and a bare number up to 1.5 filed as "percent of usual" is a share
    real: bool = True  # "the readings are right, it was closed that week": keep the event the person describes
    restated: bool = True  # a "no" confirms only the kind it restates (False: a restated window was enough)
    belief: float = 0.0  # share of the sample paths a complete claim changes while it rests on one text (tested at 0.5)
    parts: bool = True  # an answer may confirm part: "partly" carries the person's version, and any bare no denies
    arbiter: bool = True  # texts that tie about a real event in the past: the one the readings show stands
    wary: bool = True  # after the person denies a fault claim, another one resting on a single text waits for them
    when: bool = False  # a size with no time, and nothing else on record: ask when. Off: it missed its keep rule in round 6
    maybe: bool = True  # a dated claim the assistant marked "possible" is put to the person; the texts alone never apply it
    settled: bool = False  # never put a claim enough texts agree on to the person (tested in round 8: it missed its keep rule)
    weigh: bool = False  # a bare no is weighed against the texts: it does not remove a claim enough of them agree on (round 8: missed its keep rule)


@dataclass(frozen=True)
class Piece:
    """What one note contributes after code has read it."""

    text: str  # the source's id
    what: str
    start: datetime | None = None  # first instant, when the words place it
    end: datetime | None = None  # first instant after
    day: tuple[datetime, datetime] | None = None  # a named day or longer with no clock time
    clock: tuple[timedelta, timedelta | None] | None = None  # clock times the words give with no date
    length: float | None = None  # seconds
    factor: float | None = None
    level: float | None = None
    rate: float | None = None  # per second
    step_rate: float | None = None  # per tick
    topic: str = ""
    how: tuple[str, ...] = ()
    lasting: bool = False  # stated as open-ended: "permanently", "until further notice"
    hedged: bool = False  # the text itself was unsure: "may", "is expected to", "could"

    @property
    def loose(self):
        return self.start is None and self.end is None and self.day is None and self.clock is None


@dataclass
class Event:
    family: str
    what: str = ""
    start: datetime | None = None
    end: datetime | None = None
    since: datetime | None = None  # the stated start, when it lies before the forecast
    factor: float | None = None
    level: float | None = None
    per_tick: float | None = None
    support: float = 0.0
    texts: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()
    how: tuple[str, ...] = ()
    status: str = "open"
    weights: dict = field(default_factory=dict)  # tick index -> share covered
    mask: tuple[int, ...] = ()  # history ticks an ongoing event already shows
    coarse: bool = False  # only a day or a longer period was named, on a finer clock
    key: str = ""  # which question an answer belongs to: family and the tick it starts in
    said: str = ""  # what the person answered about it, if asked
    split: float = 0.0  # how close the vote on its direction was: the weaker side over the stronger
    belief: float = 0.0  # share of the sample paths it changes while it waits for a second witness
    hedged: bool = False  # it rests only on texts that were themselves unsure; the person's word alone can apply it

    def summary(self):
        return {
            **({"hedged": True} if self.hedged else {}),
            "family": self.family,
            "what": self.what,
            "start": self.start.isoformat(sep=" ") if self.start else None,
            "end": self.end.isoformat(sep=" ") if self.end else None,
            "factor": self.factor,
            "level": self.level,
            "per_tick": self.per_tick,
            "support": self.support,
            "texts": list(self.texts),
            "missing": list(self.missing),
            "status": self.status,
            "how": list(self.how),
            "ticks": len(self.weights),
            "key": self.key,
            "said": self.said,
            "belief": self.belief,
        }


LASTING = re.compile(
    r"\b(?:permanent(?:ly)?|indefinite(?:ly)?|for good|until further notice|from now on|going forward|henceforth"
    r"|onwards?|for the foreseeable future)\b",
    re.IGNORECASE,
)
ONSET = re.compile(
    r"\b(?:from|since|effective|starting|beginning|commencing|as of|as from|with effect from)(?:\s+on)?(?:\s+the)?\s+$", re.IGNORECASE
)

NUMBER_WORDS = {
    "one": "1", "first": "1", "two": "2", "second": "2", "three": "3", "third": "3", "four": "4", "fourth": "4",
    "five": "5", "fifth": "5", "six": "6", "sixth": "6", "seven": "7", "seventh": "7", "eight": "8", "eighth": "8",
    "nine": "9", "ninth": "9", "ten": "10", "tenth": "10",
}


LATER = re.compile(r"\blater\b|\bafter(?:wards)?\b|\b(?:following|next)\s+day\b", re.IGNORECASE)


def _tokens(text):
    """Name tokens. A capital letter standing alone is kept: in "Ward A" it says which ward."""
    out = []
    for word in re.findall(r"[^\W_]+", text):
        lone = len(word) == 1 and word.isupper()
        word = word.casefold()
        for part in re.findall(r"[a-z]+|\d+", word) if any(c.isdigit() for c in word) else [word]:
            part = NUMBER_WORDS.get(part, part)
            if lone or part not in GENERIC:
                out.append(part)
    return out


def _same(a, b):
    """Two name tokens match when equal, or when one abbreviates the other. A number matches only itself."""
    if a == b:
        return True
    return not (a.isdigit() or b.isdigit()) and min(len(a), len(b)) >= 3 and (a.startswith(b) or b.startswith(a))


def names(entity):
    """The ways a text may name the entity: the whole name, or an alias it gives in brackets."""
    aliases = re.findall(r"\(([^)]*)\)", entity)
    main = re.sub(r"\([^)]*\)", " ", entity)
    return [t for t in (_tokens(x) for x in [entity, main, *aliases]) if t]


def named(entity, words):
    said = _tokens(words)
    return any(all(any(_same(t, w) for w in said) for t in alias) for alias in names(entity))


def _iso(text):
    """The assistant's own reading. A hint only."""
    try:
        return datetime.fromisoformat(text.strip().replace("Z", ""))
    except (ValueError, AttributeError):
        return None


class Ledger:
    def __init__(self, series, rules=Rules(), key="S1"):
        self.series = series
        self.rules = rules
        self.key = key  # the id the card shows for this series; a note that names another id is not for this record
        # Texts speak in wall-clock time, so a stamp's offset is dropped. Where that makes the clock repeat an hour
        # (the night daylight saving ends), the record cannot tell the two apart and says so.
        ticks = [datetime.fromisoformat(t).replace(tzinfo=None) for t in series.past + series.future]
        if any(b <= a for a, b in zip(ticks, ticks[1:])):
            raise ValueError("The clock repeats a wall-clock time (a daylight-saving change): give stamps in one fixed offset")
        step = lambda ts: sorted(b - a for a, b in zip(ts, ts[1:]))[(len(ts) - 1) // 2]
        self.ends = step(ticks) >= timedelta(days=28) and all((t + DAY).day == 1 for t in ticks)
        if self.ends:
            # Stamps on the last day of every month, quarter or year mark the end of their period. The record works
            # with period starts, so that "in March" lands on the reading stamped 31 March.
            back = max(1, round(step(ticks).days / 30.4375)) - 1
            first = lambda t: divmod(t.year * 12 + t.month - 1 - back, 12)
            ticks = [datetime(first(t)[0], first(t)[1] + 1, 1) for t in ticks]
        self.past, self.future, self.ticks = ticks[: len(series.past)], ticks[len(series.past) :], ticks
        self.step = step(ticks)
        last = ticks[-1] - ticks[-2]
        self.lo, self.cut = self.past[0], self.future[0]
        self.hi = self.future[-1] + (last if last <= 1.5 * self.step else self.step)  # a gap in the clock is not a period
        self.pieces, self.aside = [], []
        self.answers = {}  # question id -> what the person said
        self.asked = {}  # question id -> what was asked, and the rival versions it offered
        self.waiting = set()  # ids of the questions the record last put: an answer to anything else is not taken

    # ---- reading one note ------------------------------------------------

    def _fits(self, stated, weekday=None):
        """Every way the words fit inside the series window, as (first, after) pairs."""
        found = []
        years = range(self.lo.year - 1, self.hi.year + 2)
        for year in years if stated.year is None else [stated.year]:
            months = range(1, 13) if stated.month is None and stated.day is not None and not stated.shift else [None]
            for month in months:
                s = stated if month is None else replace(stated, month=month)
                try:
                    b = when.bounds(s, year=year)
                except ValueError:
                    b = None
                if not b or (s.weekday is not None and not s.shift and b[0].weekday() != s.weekday):
                    continue
                if b[0] <= self.hi and b[1] >= self.lo and b not in found:
                    found.append(b)
        return found

    def _choose(self, fits, text_day, hint, base, planned, until=None, year=None):
        """One of several places the words fit on the clock, or None. Never the first one for want of a reason.

        In order: an end is the first such time after its start; a start is the last such time before an end
        that is written in full; else the text's own date settles it, then the year the text gives for itself,
        then the assistant's own reading.
        """
        if base is not None:
            later = [b for b in fits if b[0] >= base]
            if later:
                return (*later[0], "the first such time after the start")
        if until is not None:
            earlier = [b for b in fits if b[0] < until]
            if earlier:
                return (*earlier[-1], "the last such time before the stated end")
        if text_day is None and year is not None:
            same = [b for b in fits if b[0].year == year]
            if len(same) == 1:
                return (*same[0], "year from the text's own date")
        if text_day is not None:
            day = datetime.combine(text_day, datetime.min.time())
            ahead = [b for b in fits if b[1] > day]
            if planned and ahead:
                return (*ahead[0], "the next such time after the text's own date")
            return (*min(fits, key=lambda b: abs(b[0] - day)), "the such time nearest the text's own date")
        if self.rules.hint and hint is not None:
            for b in fits:
                if b[0] <= hint < b[1] or b[0] == hint:
                    return (*b, "by the assistant, among places the clock allows")
        return None

    def _pin(self, stated, text_day, hint, base=None, planned=False, until=None, year=None):
        """Place one stated time. Returns (first, after, how) or None when the words do not settle it.

        `base` is the start, when an end is being placed, and `until` the end, when it is written in full and a
        start is being placed. `planned` says the note called the event scheduled. `year` is the year the text
        gives for itself when it gives no full date.
        """
        if stated.shift or (stated.holiday and stated.year is None and text_day):
            if base is not None and stated.shift and LATER.search(stated.text):
                b = when.bounds(stated, anchor=base.date(), year=base.year)  # "three days later" counts from the start
                return (*b, "counted from the start") if b else None
            b = when.bounds(stated, anchor=text_day, year=text_day.year) if text_day else None
            if b and planned and stated.shift == ("weekday", 0) and b[1] <= datetime.combine(text_day, datetime.min.time()):
                # "On Monday" names no week. Something planned is not a Monday already behind the text.
                return b[0] + 7 * DAY, b[1] + 7 * DAY, "the next such day after the text's own date"
            return (*b, "counted from the text's own date") if b else None
        if stated.month is None and stated.day is None and not stated.holiday and stated.grain not in ("year", "quarter"):
            if not stated.has_clock:
                return None
            clock = timedelta(hours=stated.hour, minutes=stated.minute or 0, seconds=stated.second or 0)
            if base is not None:
                day = datetime.combine(base.date(), datetime.min.time())
                t = day + clock
                return (t, t, "same day as the start") if t >= base else (t + timedelta(days=1),) * 2 + ("the day after the start",)
            days = [datetime.combine(self.lo.date(), datetime.min.time()) + timedelta(days=i) for i in range((self.hi - self.lo).days + 2)]
            fits = [d + clock for d in days if self.lo <= d + clock <= self.hi]
            if text_day:
                t = datetime.combine(text_day, datetime.min.time()) + clock
                if t in fits or not fits:
                    return t, t, "date from the text's own date"
            if len(fits) == 1:
                return fits[0], fits[0], "placed by the series clock"
            if self.rules.hint and hint and hint in fits:
                return hint, hint, "date by the assistant, among places the clock allows"
            return None
        if stated.year is not None and (stated.month is not None or stated.grain == "year"):
            try:
                b = when.bounds(stated)
            except ValueError:
                return None
            return (*b, "as written") if b else None
        fits = self._fits(stated)
        if len(fits) == 1:
            return (*fits[0], "year from the series clock")
        if len(fits) > 1:
            return self._choose(sorted(fits), text_day, hint, base, planned, until, year)
        year = (text_day or hint or self.lo).year
        try:
            b = when.bounds(stated, year=year)
        except ValueError:
            b = None
        return (*b, "outside the series window") if b else None

    @staticmethod
    def _merge(found):
        """A date and a clock time written apart inside one field belong together."""
        if len(found) >= 2:
            a, b = found[0], found[1]
            if a.has_clock != b.has_clock and not (a.has_clock and (a.has_date or a.shift)) and not (b.has_clock and (b.has_date or b.shift)):
                date, clock = (b, a) if a.has_clock else (a, b)
                grain = clock.grain
                return [replace(date, hour=clock.hour, minute=clock.minute, second=clock.second, grain=grain, part=None)]
        return found

    def _read(self, words):
        return when.read(words, shared=self.rules.spans)

    def _ranges(self, words):
        return when.ranges(words, shared=self.rules.spans)

    @staticmethod
    def _onset(note, stated):
        """Do the words give the time as the start of something that goes on ("from the 4th"), not as its day?"""
        for words in (note.start_words, note.claim_words):
            at = words.casefold().find(stated.text.casefold())
            if at >= 0 and ONSET.search(words[:at]):
                return True
        return False

    @staticmethod
    def _goes_on(note, stated):
        """Do the words right after the time say it lasts ("6 Oct onwards")?"""
        at = note.claim_words.casefold().find(stated.text.casefold())
        return at >= 0 and bool(LASTING.match(note.claim_words[at + len(stated.text):].lstrip(" ,")))

    def _times(self, note):
        """Read the note's time words. Returns the fields of a Piece, or None when they point elsewhere."""
        how = []
        dated = [s for s in when.read(note.text_date_words) if s.has_date and s.year is not None]
        text_day = None
        if dated:
            b = when.bounds(dated[0])
            text_day = b[0].date() if b else None
        if text_day is None:
            partial = [s for s in when.read(note.text_date_words) if s.has_date]
            fits = self._fits(replace(partial[0], hour=None, minute=None, second=None, grain="day")) if partial else []
            text_day = fits[0][0].date() if len(fits) == 1 else None
        hint_start, hint_end = _iso(note.start), _iso(note.end)
        ranges = self._ranges(note.start_words)
        starts = self._merge(self._read(note.start_words))
        ends = self._merge(self._read(note.end_words))
        tail = self._ranges(note.end_words)
        if tail and self.rules.parts:
            ends = [tail[0].end]  # "between 12:00 and 13:00" copied into the end field: it ends at 13:00
        closed = any(r.closed for r in ranges) or any(r.closed for r in tail)
        said = " ".join((note.start_words, note.end_words, note.length_words, note.claim_words)).casefold()
        closed = closed or "inclusive" in said
        if ends and not closed:
            # The end words are often copied bare. "Through the 15th" in the sentence itself still includes the 15th.
            stamp = lambda x: (x.year, x.month, x.day, x.hour, x.minute, x.second)
            closed = any(r.closed and stamp(r.end) == stamp(ends[0]) for r in self._ranges(note.claim_words))
        # A length longer than a century is not a length the record can use, and would not fit on a calendar.
        century = 36525 * 86400
        lengths = [n for n in when.lengths(note.length_words) if (n.seconds or n.count * 2629800 * when._MONTHS_OF.get(n.unit, 1)) <= century]
        planned = note.status == "scheduled"
        years = [s.year for s in when.read(note.text_date_words) if s.year is not None]
        bare = re.fullmatch(r"\D*((?:19|20)\d{2})\D*", note.text_date_words)  # the text's date given as a year alone
        year = None if text_day is not None else years[0] if years else int(bare[1]) if bare else None
        if ranges and not ends:
            starts, ends = [ranges[0].start], [ranges[0].end]
        timed = " ".join((note.start_words, note.end_words, note.length_words))
        lasting = self.rules.spans and not ends and not lengths and bool(
            LASTING.search(timed) or (starts and self._goes_on(note, starts[0]))
        )
        onset = self.rules.spans and not ends and not lengths and bool(starts) and self._onset(note, starts[0])
        stated_time = bool(note.start_words or note.end_words)
        out = {}
        if starts:
            full = ends and ends[0].year is not None and ends[0].month is not None and when.bounds(ends[0])
            pin = self._pin(starts[0], text_day, hint_start, planned=planned, until=full[1] if full else None, year=year)
            if pin is None:
                s0 = starts[0]
                if not s0.has_clock or s0.has_date or s0.shift or s0.day is not None:
                    return None  # a day of the month that no rule places is not a clock time waiting for any date
                clock = [timedelta(hours=s0.hour, minutes=s0.minute or 0, seconds=s0.second or 0), None]
                if ends and ends[0].has_clock and not ends[0].has_date:
                    clock[1] = timedelta(hours=ends[0].hour, minutes=ends[0].minute or 0, seconds=ends[0].second or 0)
                return {
                    "clock": tuple(clock),
                    "length": lengths[0].seconds if lengths and lengths[0].seconds else None,
                    "how": ("start: clock time only, waiting for a date",),
                }
            first, after, tag = pin
            how.append("start: " + tag)
            if after > first and not starts[0].has_clock:
                out["day"] = (first, after)
            else:
                out["start"] = first
        if ends:
            base = out.get("start") or (out["day"][0] if "day" in out else None)
            pin = self._pin(ends[0], text_day, hint_end, base, planned, year=year)
            if pin is not None:
                first, after, tag = pin
                how.append("end: " + tag)
                if after > first and not ends[0].has_clock:
                    exact = lengths[0].after(base) if lengths and base is not None else None
                    if "day" in out:
                        out["start"] = out.pop("day")[0]
                    if exact is not None and first <= exact <= after:
                        # "from November 22 until early December, eleven days": the length is the sharper end.
                        out["end"] = exact
                        how[-1] = "end: start plus the stated length, inside the stated period"
                    else:
                        out["end"] = after  # a named day or longer is included whole
                else:
                    # Is the stated end instant itself covered? A stated length settles it; else the wording does.
                    exact = lengths[0].after(base) if lengths and base is not None and lengths[0].seconds else None
                    if exact is not None and exact in (first, first + self.step):
                        closed = exact != first
                        how.append("end: the stated length says whether it is included")
                    if closed or self.rules.closed_ends:
                        # "Through 23:59:59" and "through the 15th" both run to the end of the reading they fall in.
                        k = self._tick(first) if self.lo <= first < self.hi else None
                        out["end"] = first + self.step if k is None else self.ticks[k + 1] if k + 1 < len(self.ticks) else self.hi
                    else:
                        out["end"] = first
        if "start" in out and "end" not in out and lengths:
            out["end"] = lengths[0].after(out["start"])
            how.append("end: start plus the stated length")
        if "day" in out and "end" not in out and lengths and lengths[0].unit in ("day", "week", "month", "quarter", "year"):
            out["start"] = out.pop("day")[0]
            out["end"] = lengths[0].after(out["start"])
            how.append("end: start plus the stated length")
        if "end" in out and "start" not in out and "day" not in out and lengths and lengths[0].seconds:
            out["start"] = out["end"] - timedelta(seconds=lengths[0].seconds)
            how.append(DERIVED)
        if "start" in out and "end" in out and out["end"] <= out["start"]:
            out.pop("end")
        if lasting and ("start" in out or "day" in out):
            if "day" in out:
                out["start"] = out.pop("day")[0]
            out["end"] = self.hi
            how.append("end: stated as lasting, so it runs past the forecast")
        elif onset and "day" in out and self.step >= DAY:
            out["start"] = out.pop("day")[0]  # "from the 4th": where it starts; how long is not said
            how.append("start: given as where it begins")
        if "day" in out and "end" not in out and self.step >= DAY:
            out["start"], out["end"] = out.pop("day")  # on a daily or slower clock a named period is exact
            how.append("end: the named period itself")
        if stated_time and not out:
            return None
        spot = out.get("start") or (out["day"][0] if "day" in out else out.get("end"))
        edge = out.get("end") or (out["day"][1] if "day" in out else out.get("start"))
        if spot is not None and (spot > self.hi or edge < self.lo):
            return None
        out["length"] = lengths[0].seconds if lengths and lengths[0].seconds else None
        out["how"] = tuple(how)
        if lasting and out.get("end") == self.hi:
            out["lasting"] = True
        return out

    def _size(self, note):
        """Read the size words. The note's own number is only a cross-check."""
        words = note.size_words
        out = {}
        if note.what in ("readings_drift_up", "readings_drift_down"):
            r = when.rate(words) if words else None
            if r and 0 < r.amount < math.inf:
                # An error that grows by more than the series' whole usual range at every reading is not a drift.
                if r.step and r.amount <= self._spread():
                    out["step_rate"] = r.amount
                elif not r.step and r.per and r.per.seconds and r.amount / r.per.seconds * self.step.total_seconds() <= self._spread():
                    out["rate"] = r.amount / r.per.seconds
            return out
        if not words or SPREAD.search(words):
            return out  # "±5% fluctuations" says how much it wobbles, not how big it is
        found = amount.read(words, fractions=self.rules.shares)
        sized = [a for a in found if a.means != "plain"] or found
        if not sized:
            return out
        a = sized[0]
        if a.means == "points":
            return out  # "5 percentage points higher" is a step in the series' own units: no kind of change here takes one
        means = {"times": "times_usual", "percent_of": "percent_of_usual", "percent_up": "percent_more", "percent_down": "percent_less"}.get(a.means, note.size_means)
        v = a.value
        if a.means == "percent" and means == "times_usual":
            means = "percent_of_usual"  # "300% of the usual level" filed as a multiple: the words carry a percent sign
        if self.rules.shares and means == "percent_of_usual" and a.means == "plain" and v <= 1.5:
            means = "times_usual"  # "a multiplier of 0.40": no percent sign in the words, so not 0.40 percent
        if means == "times_usual":
            out["factor"] = v
        elif means == "percent_of_usual":
            out["factor"] = v / 100
        elif means == "percent_more":
            out["factor"] = 1 + v / 100
        elif means == "percent_less" and v <= 100:
            out["factor"] = 1 - v / 100
        elif means == "level":
            out["level"] = v
        f = out.get("factor")
        wrong_way = (note.what == "higher" and f is not None and f < 1) or (note.what == "lower" and f is not None and f > 1)
        usual = self._usual()
        raised = usual * f if f is not None and usual >= 0 else usual + ((f or 1) - 1) * abs(usual)  # below zero, up is toward zero
        if f is not None and (not math.isfinite(f) or f < 0 or f == 1 or wrong_way or (f > 1 and not self._in_scale(raised))):
            out.pop("factor")  # a multiple must leave the series on its own scale, like a stated level
        if "level" in out and not self._in_scale(out["level"]):
            out.pop("level")
        return out

    def _finite(self):
        h = np.asarray(self.series.history, float)
        return h[np.isfinite(h)]

    def _usual(self):
        """The series' usual level: its median, or its mean size when the median is zero."""
        h = self._finite()
        return float(np.median(h)) or float(np.abs(h).mean())

    def _spread(self):
        """How far the series usually ranges, and at least its usual level."""
        lo, hi = np.quantile(self._finite(), [0.01, 0.99])
        return max(float(hi - lo), abs(self._usual()))

    def _in_scale(self, level):
        """A stated level must sit on the series' own scale."""
        h = self._finite()
        lo, hi = np.quantile(h, [0.01, 0.99])
        if not math.isfinite(level):
            return False
        if lo == hi <= 0:
            return True  # a flat history at or below zero shows no scale to check against
        if lo > 0:
            return lo / 5 <= level <= hi * 5
        width = max(hi - lo, 1e-12)
        return lo - 2 * width <= level <= hi + 2 * width

    def answer(self, key, *, reply="", what="", end=None, length=None, factor=None, level=None, per_tick=None):
        """Record the person's answer to one question. Their word settles the field it answers."""
        self.answers[key] = {
            "reply": reply, "what": what, "end": end, "length": length, "factor": factor, "level": level, "per_tick": per_tick
        }

    def _answer(self, note):
        """An answer arrives as a note like any other. It is about the event that was asked, and no other.

        Where the question offered rival versions, the start the person names picks one. Anywhere else, an
        answer that names another start says the claim as asked is wrong, and nothing more is taken from it.
        """
        key = note.answers
        if key[:1] == "W":
            self._told(note)
            return
        try:
            base = self.ticks[int(key[1:])]
        except (ValueError, IndexError):
            return
        asked = self.asked.get(key, {})
        start = None
        times = (self._times(note) or {}) if note.start_words else {}
        if times.get("start") is not None:
            start = times["start"]  # the person restates the start, or corrects it
        elif times.get("clock"):
            day = datetime.combine(base.date(), datetime.min.time())
            start = day + times["clock"][0]
            if times["clock"][1] is not None:
                end = day + times["clock"][1]
                times = {**times, "end": end + (DAY if end <= start else timedelta(0))}
        reply = note.reply if note.reply in ("yes", "no", "unsure") + (("partly",) if self.rules.parts else ()) else ""
        if note.reply and not reply and self.rules.parts:
            reply = "unsure"  # a word that is none of the choices ("maybe", "probably not") settles nothing
        if note.status == "cancelled" and reply != "unsure":
            self.answer(key, reply="no")  # "that did not happen"
            return
        versions = asked.get("versions", ())
        if versions:
            named = f"{key[0]}{self._tick(start)}" if start is not None and self.lo <= start < self.hi else None
            if named not in versions or reply == "unsure":
                for k in versions:
                    self.answer(k, reply="unsure")
                return
            for k in versions:
                self.answer(k, reply="no")
            key, base, reply = named, self.ticks[int(named[1:])], "yes"
        elif start is not None and self._tick(start) != self._tick(base):
            self.answer(key, reply="unsure" if reply == "unsure" else "no")
            return
        day = times.get("day") if self.rules.spans and start is None else None
        if self.rules.parts and day is None and "end: the named period itself" in times.get("how", ()):
            day = (times["start"], times["end"])  # on a daily or slower clock a named day comes back as a start and an end
        if day and not versions and not day[0] <= base < day[1]:
            self.answer(key, reply="unsure" if reply == "unsure" else "no")  # the person names another day
            return
        if not (note.end_words or note.length_words):
            # A start restated alone says nothing about the end. "No. On Monday it is lower" does: that day is all of it.
            times = {"end": day[1]} if day and reply in ("no", "partly") else {}
        elif "end" not in times:
            # "Until 22:00" is read against the start of the event the question was about.
            times = self._times(replace(note, start_words=base.isoformat(sep=" "), start="")) or {}
            again = f"{note.end_words} {note.length_words}".casefold()
            same_day = day and day[1] - day[0] <= DAY and WEEKDAYS[day[0].weekday()] in again
            if "end" not in times and same_day and reply in ("no", "partly"):
                times = {**times, "end": day[1]}  # "on Monday the 27th ... for that Monday": that day is all of it
        size = self._size(note)
        rate = size.get("step_rate") or (size["rate"] * self.step.total_seconds() if size.get("rate") else None)
        if self.rules.real and key[0] == "P" and note.what in DIRECTION and reply != "unsure":
            # "The readings are right: it was closed for maintenance that week." The fault is denied below, and
            # the event the person describes is kept like any other text's. The history decides what to do with it.
            span = asked.get("span", (base, None))
            first, last = start if start is not None else span[0], times.get("end") or span[1]
            if last is not None and last > first:
                self.pieces.append(Piece(text=f"answer to {key}", what=note.what, start=first, end=last, how=("told by the person",)))
        self.answer(
            key,
            reply=reply,
            what=note.what if note.what in FORWARD + PAST and note.what != "event" else "",
            end=times.get("end"),
            length=times.get("length"),
            factor=size.get("factor"),
            level=size.get("level"),
            per_tick=rate,
        )

    def _told(self, note):
        """The answer to "when does that happen?". It is the person's own claim, and it stands like a confirmed one.

        The time comes from the person. The kind and the size come from them too, or else from the claim
        the question was about.
        """
        asked = self.asked.get(note.answers, {})
        self.answers[note.answers] = {"reply": note.reply or "told"}
        times = (self._times(note) or {}) if note.start_words or note.end_words else {}
        first = times.get("start") or (times["day"][0] if "day" in times else None)
        last = times.get("end") or (times["day"][1] if "day" in times else None)
        what = note.what if note.what in DIRECTION or note.what == "level" else asked.get("what", "")
        if note.reply in ("no", "unsure") and note.what not in FORWARD or first is None or last is None or not what:
            return
        size = self._size(replace(note, what=what)) if note.size_words else {}
        size = size or {k: asked[k] for k in ("factor", "level") if asked.get(k) is not None}
        self.pieces.append(Piece(text=f"answer to {note.answers}", what=what, start=first, end=last, how=("told by the person",), **size))
        if last > self.cut and first < self.hi:
            key = f"F{self._tick(max(first, self.cut))}"
            self.answer(key, reply="yes", what=what, end=last, factor=size.get("factor"), level=size.get("level"))

    def add(self, note):
        """Check one note. Returns why it was set aside, or None when it was kept. Nothing a note holds can stop the record."""
        try:
            return self._add(note)
        except (ValueError, OverflowError, ArithmeticError):
            self.aside.append((note, "could not be read"))
            return "could not be read"

    def _add(self, note):
        if note.series and note.series != self.key:
            self.aside.append((note, "for another tracked series"))
            return "for another tracked series"
        if note.answers:
            # An answer is taken only for a question the record has just put. A note that claims to answer anything
            # else, such as one an assistant filed from a text, has nobody's word behind it.
            if note.answers not in self.waiting:
                self.aside.append((note, "answers a question that is not open"))
                return "answers a question that is not open"
            self._answer(note)
            return None
        reason = None
        hedged = self.rules.maybe and note.status == "possible" and note.what in ("stops", "higher", "lower", "level")
        if note.what not in FORWARD + PAST:
            reason = "unknown kind"
        elif note.status not in COUNTED and not hedged:
            reason = "not stated as happening"
        elif self.rules.subject and not named(self.series.entity, note.subject_words):
            reason = "about another subject"
        times = None
        if reason is None:
            times = self._times(note)
            if times is None:
                reason = "about another period, or its time cannot be read"
        if reason is None and hedged:
            # "Sales may fall from the 24th to the 8th." Kept only with a start and an end of its own, reaching into the
            # forecast window. A hedge with no end is not yet a claim a person can confirm.
            day = times.pop("day", None)
            if day and times.get("start") is None:
                times = {**times, "start": day[0], "end": times.get("end") or day[1]}
            first, last = times.get("start"), times.get("end")
            if first is None or last is None or first >= self.hi or last <= self.cut:
                reason = "not stated as happening"
        if reason:
            self.aside.append((note, reason))
            return reason
        piece = Piece(text=note.origin, what=note.what, topic=note.topic_words, hedged=hedged, **times, **self._size(note))
        self.pieces.append(piece)
        return None

    # ---- joining ---------------------------------------------------------

    def _tick(self, moment):
        """Index of the tick whose period holds this instant."""
        lo, hi = 0, len(self.ticks) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self.ticks[mid] <= moment:
                lo = mid
            else:
                hi = mid - 1
        return lo

    def _cover(self, start, end, lo, hi):
        """Share of each tick covered, on the whole clock. Short events on a coarse clock keep their share."""
        a, b = max(start, lo), min(end, hi)
        if a >= b:
            return {}
        shares = when.cover(a, b, self.ticks, width=self.step)
        full = {i: 1.0 for i, s in enumerate(shares) if s >= 0.5}
        if full:
            return full
        return {i: s for i, s in enumerate(shares) if s > 0}

    @staticmethod
    def _votes(items):
        """Each text gives each value at most one vote, at its strongest weight."""
        best = {}
        for text, value, weight in items:
            best[text, value] = max(best.get((text, value), 0.0), weight)
        out = Counter()
        for (_, value), weight in best.items():
            out[value] += weight
        return out

    @staticmethod
    def _lead(votes, first=min):
        """The value with the most votes; `first` settles a tie, None leaves it unsettled."""
        if not votes:
            return None
        top = max(votes.values())
        leaders = [k for k, v in votes.items() if v == top]
        return leaders[0] if len(leaders) == 1 else first(leaders) if first else None

    def _family(self, names, lo, hi, unsure=False):
        """Group one family's pieces by the tick they start in, and settle each group's fields by votes.

        With `unsure`, a claim its text hedged makes an event of its own where no text states one.
        """
        forward = names is FORWARD
        pieces = [p for p in self.pieces if p.what in names and not p.hedged]
        days = [p for p in pieces if p.day is not None and p.start is None]
        dates = {p.day[0] for p in days if p.day[1] - p.day[0] <= DAY}
        placed = []
        for p in pieces:
            if p.clock and p.start is None and len(dates) == 1:
                # The date sits in one text and the clock time in another.
                start = next(iter(dates)) + p.clock[0]
                end = None
                if p.clock[1] is not None:
                    end = next(iter(dates)) + p.clock[1]
                    end += DAY if end <= start else timedelta(0)
                elif p.length:
                    end = start + timedelta(seconds=p.length)
                p = replace(p, start=start, end=end, clock=None, how=p.how + ("start: date joined from another text",))
            placed.append(p)
        pieces = placed
        timed = [p for p in pieces if p.start is not None]
        ends_only = [p for p in pieces if p.start is None and p.end is not None]
        loose = [p for p in pieces if p.loose]
        groups = defaultdict(list)
        for p in timed:
            if p.start >= hi or (p.end is not None and p.end <= lo) or (p.start < lo and p.end is None):
                continue
            groups[self._tick(max(p.start, lo))].append(p)
        coarse = not groups and forward
        if coarse:
            # Only a day or a longer period is named: all of it, unless a text gives hours.
            for p in days:
                if p.day[1] > lo and p.day[0] < hi:
                    groups[self._tick(max(p.day[0], lo))].append(replace(p, start=p.day[0], end=p.end or p.day[1]))
        maybe = defaultdict(list)
        for p in self.pieces if unsure else ():
            if p.hedged and p.what in names and p.start < hi and self._tick(max(p.start, lo)) not in groups:
                maybe[self._tick(max(p.start, lo))].append(p)
        out = []
        firsts = sorted(self.ticks[k] for k in [*groups, *maybe])
        for members in [*groups.values(), *maybe.values()]:
            e = Event(family="forward" if forward else "past", hedged=members[0].hedged)
            weight = lambda p: 0.5 if DERIVED in p.how else 1.0
            stated = self._lead(self._votes((p.text, p.start, weight(p)) for p in members))
            e.start = max(stated, lo)
            e.since = stated if stated < lo else None
            e.coarse = coarse
            texts = {p.text for p in members}
            e.texts = tuple(sorted(texts))
            near = [p for p in days if p.day[0] <= e.start < p.day[1] and p.text not in texts]
            e.support = sum(self._votes((p.text, 0, weight(p)) for p in members).values()) + 0.5 * len({p.text for p in near})
            if e.hedged:
                e.support = 0.0  # texts that were unsure are no witnesses, however many agree
            kinds = self._votes([(p.text, p.what, 1.0) for p in members] + [(p.text, p.what, 0.5) for p in near])
            kinds.pop("event", None)
            if not kinds:
                # A text that names no time may still say what such an event does, if all such texts agree.
                spoken = self._votes((p.text, p.what, 0.5) for p in loose if p.what != "event")
                kinds = spoken if len(spoken) == 1 else kinds
            if forward:
                up = sum(v for k, v in kinds.items() if DIRECTION.get(k) == "up")
                down = sum(v for k, v in kinds.items() if DIRECTION.get(k) == "down")
                e.split = min(up, down) / max(up, down) if up and down else 0.0
                if self.rules.votes and up and down and max(up, down) < self.rules.clear * min(up, down):
                    e.status = "contested"
                else:
                    side = "up" if up > down else "down" if down else None
                    pool = Counter({k: v for k, v in kinds.items() if DIRECTION.get(k) == side})
                    e.what = self._lead(pool, first=lambda ks: "lower" if "lower" in ks else sorted(ks)[0]) or ""
            else:
                # "The readings are wrong" and "they drift up by r each hour" are one claim, the second sharper.
                # So a drift with a stated rate stands whatever the count of plainer texts.
                up, down = kinds.get("readings_drift_up", 0.0), kinds.get("readings_drift_down", 0.0)
                way = "readings_drift_up" if up > down else "readings_drift_down" if down else ""
                rated = any(p.what == way and (p.rate or p.step_rate) for p in members + loose + near)
                if self.rules.votes and up and down and max(up, down) < self.rules.clear * min(up, down):
                    e.status = "contested"
                elif way and (rated or not kinds.get("readings_wrong")):
                    e.what = way
                else:
                    e.what = "readings_wrong" if kinds else ""
            fits = lambda p, e=e: not e.what or p.what in (e.what, "event")
            ends = self._votes(
                [(p.text, min(p.end, hi), 1.0) for p in members if fits(p) and p.end is not None and p.end > e.start]
                + [(p.text, min(p.end, hi), 0.5) for p in ends_only if fits(p) and p.end > e.start]
                + [(p.text, min(e.start + timedelta(seconds=p.length), hi), 0.5) for p in loose + near if fits(p) and p.length]
            )
            e.end = self._lead(ends)
            sizes = self._votes(
                (p.text, (key, round(value, 12)), 1.0 if p in members else 0.5)
                for p in members + loose + near
                if p.what == e.what
                for key, value in (("factor", p.factor), ("level", p.level), ("rate", p.rate), ("step_rate", p.step_rate))
                if value is not None
            )
            size = self._lead(sizes, first=None)
            if size:
                key, value = size
                if key == "factor":
                    e.factor = value
                elif key == "level":
                    e.level = value
                else:
                    e.per_tick = value * self.step.total_seconds() if key == "rate" else value
            e.how = tuple(sorted({h for p in members for h in p.how}))
            e.key = f"{'F' if forward else 'P'}{self._tick(e.start)}"
            self._hear(e, hi, [t for t in firsts if t > e.start])
            out.append(e)
        return out

    def _hear(self, e, hi, later=()):
        """Apply the person's answer about this event, if they gave one.

        A yes confirms it. Anything the person adds (another kind, an end, a size) replaces what the texts
        said: "no, it only falls by a fifth, until three" is a correction. A bare no removes a claim the
        person was asked to confirm; to any other question it only means they could not say.
        """
        a = self.answers.get(e.key) if self.rules.answers else None
        if not a:
            return
        before = self.asked.get(e.key, {}).get("what")
        if a["reply"] in ("yes", "partly") and not a["what"] and before and e.what and e.what != before:
            e.said = "unsure"  # the yes was given to another claim: texts since then changed what is claimed here
            return
        family = FORWARD if e.family == "forward" else PAST
        other = a["what"] and a["what"] not in family  # "it really was lower then" denies "the readings were wrong"
        # What the note states is the person's version, whatever word it opens with: people say "No, it is
        # X from A to B" to confirm X and correct a detail. A denial is a bare no, or a note marked cancelled.
        told = a["what"] in family or any(a[k] is not None for k in ("end", "length", "factor", "level", "per_tick"))
        if self.rules.restated and a["reply"] == "no" and a["what"] not in family:
            told = False  # "No. From A to B it is back to normal": the window is restated, the claim is not
        # Every question asks "is that right?" first, so a bare no denies the claim whatever else was asked.
        closed = self.rules.parts or self.asked.get(e.key, {}).get("missing", "check") in ("confirmation", "check", "choice")
        # "Yes" or "partly" with a fault kind, about a stretch ahead: the word keeps the claim and the fields
        # replace it with something that does not say what the series will read. Nothing is settled.
        clash = self.rules.parts and other and e.family == "forward" and a["reply"] in ("yes", "partly")
        if a["reply"] == "unsure" or not (told or other or a["reply"]) or (a["reply"] == "partly" and not (told or other)) or clash:
            e.said = "unsure"  # "partly" with nothing said about which part settles nothing
        elif self.rules.weigh and a["reply"] == "no" and not (told or other) and closed and e.support >= self.rules.confirm:
            # A bare no against texts that agree. It names nothing that happens instead, so it is one unsupported
            # word against several witnesses: heard and kept on record, and the claim stands.
            e.said = "no"
            e.how += ("a bare no from the person did not outweigh the texts",)
        elif other or (a["reply"] == "no" and not told):
            e.said = "no" if closed else "unsure"
            e.status = "denied by the person" if closed else e.status
        else:
            # The word and the fields of an answer must agree before it counts as a confirmation. "No" with the
            # same kind restated is a contradiction: its details are taken, and the claim stays as strong as it was.
            mixed = self.rules.parts and a["reply"] == "no" and bool(e.what) and a["what"] == e.what
            if a["what"] in family and a["what"] != e.what:
                e.what, e.factor, e.level, e.per_tick = a["what"], None, None, None  # the texts' size was for another kind
            if e.status == "contested" and (a["what"] in family or a["reply"] == "yes"):
                e.status = "open"
            if self.rules.parts and later and e.end is not None and e.end <= later[0] < (a["end"] or e.end):
                # The answer's end runs past the next claim on record: the person spoke of two stretches and
                # the relay joined them. An answer is about the stretch that was asked, so its own end stands.
                e.how += ("end: kept, the answer ran on into another claim",)
            elif a["end"] is not None and a["end"] > e.start:
                e.end = min(a["end"], hi)
            elif a["length"]:
                e.end = min(e.start + timedelta(seconds=a["length"]), hi)
            if a["factor"] is not None:
                e.factor = a["factor"]
            if a["level"] is not None:
                e.level = a["level"]
            if a["per_tick"] is not None:
                e.per_tick = a["per_tick"]
            e.said = "corrected" if a["reply"] in ("no", "partly") else a["reply"] or "told"
            if not mixed:
                e.support += self.rules.confirm  # the person's word counts as the confirmation a second text would give
            e.split = 0.0

    def _settle(self, events):
        """Groups that overlap describe one stretch: the better supported one stands, equals cancel out."""
        if not self.rules.votes:
            return events
        kept = []
        for e in sorted(events, key=lambda e: (-e.support, e.start)):
            if e.status == "denied by the person":
                kept.append(e)
                continue
            reach = lambda x: max(x.end or x.start, x.start + self.step)
            rivals = [k for k in kept if k.status != "denied by the person" and k.start < reach(e) and e.start < reach(k)]
            if self.rules.parts:
                # Two overlapping claims the person confirmed, going the same way, are one stretch told twice.
                agreed = lambda k: {e.said, k.said} <= {"yes", "corrected", "told"} and DIRECTION.get(e.what, e.what) == DIRECTION.get(k.what, k.what)
                rivals = [k for k in rivals if not agreed(k)]
            if rivals:
                if rivals[0].support == e.support:
                    e.status = rivals[0].status = "tied"
                else:
                    e.status = "outvoted"
            kept.append(e)
        return kept

    def _odd(self, i, side, skip):
        """How far reading i sits from the run of readings just outside a claimed fault, in units of that run's own scatter."""
        h = np.asarray(self.series.history, float)
        run = range(i - 6, i) if side < 0 else range(i + 1, i + 7)
        ids = [j for j in run if 0 <= j < len(h) and j not in skip and np.isfinite(h[j])]
        if len(ids) < 4 or not 0 <= i < len(h):
            return None
        x, y = np.array(ids, float), h[ids]
        slope, base = np.polyfit(x, y, 1)
        scatter = max(np.abs(y - (slope * x + base)).max(), 1e-9 * max(1.0, np.abs(y).max()))
        return float(abs(h[i] - (slope * i + base)) / scatter)

    def _snap(self, weights, skip):
        """Let the history say which edge reading of a stated fault is bad.

        A stretch "from A to B" covers the readings stamped A up to B. Whether the one stamped A or the one
        stamped B belongs depends on whether a stamp marks the start or the end of its reading, which no text
        says. Where the readings just outside are smooth enough to show it, the data settles it.
        """
        ids = sorted(weights)
        if ids != list(range(ids[0], ids[-1] + 1)) or min(weights.values()) < 1.0:
            return weights
        first, after = ids[0], ids[-1] + 1
        inside = set(ids) | skip | {after}
        head, tail = self._odd(first, -1, inside), self._odd(after, +1, inside)
        if head is None or tail is None:
            return weights
        out = dict(weights)
        if tail > 4 and head < 2:
            out.pop(first)
            out[after] = 1.0
        elif tail > 4 and head > 4:
            out[after] = 1.0
        return out if out else weights

    def _ongoing(self, e):
        """A change said to have begun before the forecast must already show in the history."""
        ids = [i for i, t in enumerate(self.past) if t >= e.since]
        h = np.abs(np.asarray(self.series.history, float))
        if not ids:
            return "applied", ()
        if e.what == "stops":
            before, since = (h[: ids[0]] if ids[0] >= 3 else h), h[ids]
            before, since = before[np.isfinite(before)], since[np.isfinite(since)]
            # With no reading on one side the history can neither show the stop nor refute it.
            if len(before) and len(since) and np.median(before) > 0 and np.median(since) > 0.1 * np.median(before):
                return "refuted by the history", ()
        elif ids[0] == 0:
            return "already in the history", ()
        spare = ids[0] >= 3 and len(ids) <= self.rules.mask_cap * len(h)
        return "applied", tuple(ids) if spare else ()

    def events(self):
        """Every event the record holds, with its status. Applied ones carry tick weights."""
        out = []
        masked = set()
        faults = self._settle(self._family(PAST, self.lo, self.cut))
        wary = self.rules.wary and any(e.status == "denied by the person" for e in faults)
        for e in faults:
            missing = []
            if not e.what:
                missing.append("kind")
            elif e.what == "readings_wrong":
                if e.end is None:
                    missing.append("end")
            elif e.per_tick is None:
                missing.append("size")
            e.missing = tuple(missing)
            if e.status == "open" and not missing and (wary or not self.rules.past_alone):
                # With `past_alone`, one text may state a fault. Not after the person has said that another such claim was wrong.
                if self.rules.votes and e.support < self.rules.confirm:
                    e.status = "unconfirmed"
            if e.status == "open" and not missing:
                end = e.end if e.what == "readings_wrong" else self.cut if e.end is None else min(e.end, self.cut)
                weights = {i: w for i, w in self._cover(e.start, end, self.lo, self.cut).items() if i < len(self.past)}
                if not weights:
                    e.status = "outside"
                elif e.what == "readings_wrong" and len(masked | set(weights)) > self.rules.mask_cap * len(self.past):
                    e.status = "capped"
                else:
                    if e.what == "readings_wrong" and self.rules.history:
                        weights = {i: w for i, w in self._snap(weights, masked).items() if i < len(self.past)}
                    e.status, e.weights = "applied", weights
                    masked |= set(weights) if e.what == "readings_wrong" else set()
            out.append(e)
        taken = set()
        stands = []
        for e in self._settle(self._family(FORWARD, self.cut, self.hi, unsure=True)):
            if e.status == "open" and any(k.what == e.what and abs(e.start - k.end) < self.step for k in stands):
                # "Back on the 13th" filed as a start: it is where the other event stops. The cost, stated in the docs:
                # a second stretch of the same kind that really does follow the first at once is not applied either.
                e.status = "restates an end"
            elif e.status == "open" and e.end is not None:
                stands.append(e)
            missing = []
            if e.status != "contested" and (not e.what or e.what == "limit"):
                missing.append("kind")
            if e.end is None:
                missing.append("end")
            if (e.what in ("higher", "lower") and e.factor is None) or (e.what == "level" and e.level is None):
                missing.append("size")
            if e.what == "level" and e.coarse and self.step < DAY:
                missing.append("hours")  # a value named for a whole day is a peak or an average, not every hour
            e.missing = tuple(missing)
            if e.status == "open" and not missing:
                verdict, mask = self._ongoing(e) if self.rules.history and e.since is not None else ("applied", ())
                cover = self._cover(e.start, e.end, self.cut, self.hi)
                n = len(self.past)
                weights = {i - n: w for i, w in cover.items() if i >= n and i - n not in taken}
                if (self.rules.votes or e.hedged) and e.support < self.rules.confirm:
                    # One witness. It waits for a second, and meanwhile changes part of the sample paths.
                    e.status = "unconfirmed"
                    if self.rules.belief and not e.hedged and verdict == "applied" and weights:
                        e.weights, e.belief = weights, self.rules.belief
                else:
                    e.status = verdict if verdict != "applied" else "applied" if weights else "outside"
                    if e.status == "applied":
                        mask = tuple(i for i in mask if i not in masked)
                        if len(masked) + len(mask) > self.rules.mask_cap * len(self.past):
                            mask = ()  # with what is already set aside, too much of the history would go
                        e.weights, e.mask, e.belief = weights, mask, 1.0
                        masked |= set(mask)
                        taken |= set(weights)
            out.append(e)
        if self.rules.one_off:
            out += self._one_offs(masked, {max(e.since, self.lo) for e in out if e.since is not None})
        return out

    def _shown(self, what, ids, skip):
        """Does the history show the real event a text describes, and nothing like it elsewhere?

        The stretch's middle reading is set against the other readings at the same points of the series'
        cycle, or against all the others when it has none. The event is shown when the series is otherwise
        that extreme at most one time in ten. Something a series does often is part of its normal behaviour,
        and the forecaster should go on expecting it. None when the history cannot tell: the event is not over
        (no reading after it), or there is too little to compare with.
        """
        h = np.asarray(self.series.history, float)
        inside = set(ids)
        if not ids or ids[-1] + 1 >= len(h):
            return None
        p = self._cycle(h, np.isfinite(h))
        phases = {i % p for i in ids} if p else None
        others = [
            h[i] for i in range(len(h))
            if i not in inside and i not in skip and np.isfinite(h[i]) and (phases is None or i % p in phases)
        ]  # fmt: skip
        if len(others) < 10 or not np.isfinite(h[ids]).all():
            return None
        here = float(np.median(h[ids]))
        like = np.mean([x >= here if what == "higher" else x <= here for x in others])
        return bool(like <= self.rules.rare)

    def _one_offs(self, masked, running):
        """Real events that began and ended inside the history, where the history itself shows them.

        A closure last month is not a fault in the readings, but it is not the series' normal behaviour
        either. Left in, the forecaster learns from it. So it is left out, like a fault, when the data confirm
        it. The data is the second witness, so one text is enough.
        """
        found = []
        for e in self._settle(self._family(FORWARD, self.lo, self.cut)):
            tied = self.rules.arbiter and e.status == "tied"
            if not (e.status == "open" or tied) or e.what not in DIRECTION or e.end is None or e.start in running:
                continue
            ids = {i for i in self._cover(e.start, e.end, self.lo, self.cut) if i < len(self.past)}
            if ids:
                found.append((e, ids))
        claimed = set().union(*(ids for _, ids in found)) if found else set()
        skip = lambda ids: masked | (claimed - ids if self.rules.apart else set())
        # Texts that tie, one against one, cannot settle which stretch was the real event. The readings can:
        # a tied claim stands when the history shows it and shows none of the claims it is tied with.
        seen = {id(e): self._shown(e.what, sorted(ids), skip(ids)) for e, ids in found if e.status == "tied"}
        out = []
        for e, ids in found:
            e.family = "past"
            if e.status == "tied":
                rivals = [k for k, other in found if k is not e and id(k) in seen and other & ids]
                if not seen[id(e)] or any(seen[id(k)] for k in rivals):
                    out.append(e)  # still tied: kept in view, never applied and never asked about
                    continue
                e.how += ("tie between texts settled by the history",)
            shown = self._shown(e.what, sorted(ids), skip(ids))
            if shown is None:
                e.status = "cannot be checked against the history"
            elif not shown:
                e.status = "not unusual in the history"
            elif len(masked | ids) > self.rules.mask_cap * len(self.past):
                e.status = "capped"
            else:
                e.status, e.weights = "applied", {i: 1.0 for i in ids}
                masked |= ids
            out.append(e)
        return out

    def _stake(self, e):
        """Roughly how far the forecast would move if this event were applied or taken away.

        The share of the window it covers times how big it is. It only ranks questions.
        """
        if e.family == "past":
            end = self.cut if e.end is None else min(e.end, self.cut)
            ticks = len(e.weights) or len(self._cover(e.start, end, self.lo, self.cut))
            return min(ticks / len(self.past), 1.0)
        end = e.end if e.end is not None else min(e.start + (self.hi - self.cut) / 4, self.hi)
        cover = e.weights or self._cover(e.start, end, self.cut, self.hi)
        size = 1.0
        if e.what in ("higher", "lower") and e.factor is not None:
            size = min(abs(e.factor - 1), 3.0)
        elif e.what == "level" and e.level is not None:
            usual = float(np.nanmedian(np.abs(np.asarray(self.series.history, float)))) or 1.0
            size = min(abs(e.level - usual) / usual, 3.0)
        return sum(cover.values()) * size / len(self.future)

    def _span(self, e):
        """When an event runs, as a person would say it: days are named whole, an end clock time is 'until'."""
        if self.step >= DAY:
            day = lambda t: t.strftime("%Y-%m-%d")
            last = e.end - DAY if e.end is not None else None
            if last is None:
                return f"from {day(e.start)}"
            return f"on {day(e.start)}" if last <= e.start else f"from {day(e.start)} through {day(last)}"
        fmt = "%Y-%m-%d %H:%M:%S" if self.step < timedelta(minutes=1) else "%Y-%m-%d %H:%M"
        if e.end is None:
            return f"from {e.start.strftime(fmt)}"
        same = e.end.date() == e.start.date()
        return f"from {e.start.strftime(fmt)} until {e.end.strftime(fmt[9:] if same else fmt)}"

    def _claim(self, e, sized=True):
        name = f"{self.series.entity} ({self.series.variable})"
        if e.family == "past":
            verb = {"readings_drift_up": "drift upward", "readings_drift_down": "drift downward"}.get(e.what, "are faulty or unreliable")
            size = f" by {e.per_tick:g} more each reading" if e.per_tick is not None else ""
            return f"the recorded readings of {name} {verb}{size}"
        verb = {"stops": "drops to zero", "higher": "is higher than usual", "lower": "is lower than usual", "level": "sits at a stated level"}
        size = ""
        if not sized:
            pass
        elif e.what in ("higher", "lower") and e.factor is not None:
            size = f", at {e.factor:g} times the usual level"
        elif e.what == "level" and e.level is not None:
            size = f" of {e.level:g}"
        return f"{name} {verb.get(e.what, 'is affected')}{size}"

    def questions(self, limit=None):
        """What the record would ask the person, the most useful first.

        A question is worth the share of the window at stake times the doubt. Doubt is whole for a claim the
        record could not settle (one text only, texts that disagree, a missing end or size). For a claim it is
        about to act on, doubt is how thin its support is or how close the vote on its direction was. Rival
        versions of one stretch make one question. A question already answered is not asked again.
        """
        name = f"{self.series.entity} ({self.series.variable})"
        ranked, rivals = [], []
        everything = self.events()
        events = [e for e in everything if e.key not in self.answers]
        real = lambda e: e.family == "past" and e.what in FORWARD  # a real past event: the history is its witness
        for e in sorted((e for e in events if e.status == "tied" and not real(e)), key=lambda e: e.start):
            reach = max(e.end or e.start, e.start + self.step)
            if rivals and rivals[-1][0].family == e.family and e.start < rivals[-1][-1]:
                rivals[-1][-1] = max(rivals[-1][-1], reach)
                rivals[-1].insert(-1, e)
            else:
                rivals.append([e, reach])
        for *group, _ in rivals:
            lead = max(group, key=lambda e: (e.support, -e.start.timestamp()))
            options = ", or ".join(self._span(e) for e in group)
            text = f"Texts disagree about when {self._claim(lead)}: {options}. Which is right, if any?"
            worth = max(self._stake(e) for e in group) * (0.5 if all(e.hedged for e in group) else 1.0)
            item = {"id": lead.key, "missing": "choice", "versions": [e.key for e in group], "question": text}
            ranked.append((-worth, lead.start, {**item, "worth": round(worth, 4), "event": lead.summary()}))
        for e in events:
            doubt = 1.0
            if e.status == "unconfirmed" and e.hedged:
                missing = "confirmation"
                text = f"A text says it may be that {self._claim(e)} {self._span(e)}. Does that happen? If not, what does happen then?"
            elif e.status == "unconfirmed":
                missing = "confirmation"
                text = f"One text says {self._claim(e)} {self._span(e)}. Is that right? If not, what does happen then?"
            elif e.status == "contested":
                missing = "choice"
                text = (
                    f"Texts disagree about whether {name} goes higher or lower {self._span(replace(e, end=None))}. "
                    "What does happen then: does it stop, go higher or go lower, until when, and by how much?"
                )
            elif e.status == "open" and e.missing:
                missing = e.missing[0]
                text = {
                    "end": f"A text says {self._claim(e, sized=False)} {self._span(e)}. Is that right, and until when?",
                    "size": f"A text says {self._claim(e)} {self._span(e)}. Is that right, and by how much, compared with usual?",
                    "kind": f"A text says something affects {name} {self._span(e)}. "
                    "What happens to it then: does it stop, go higher or go lower, and by how much?",
                    "hours": f"A text says {self._claim(e)} {self._span(e)}. Between which hours, and at what level?",
                }[missing]
            elif e.status == "applied" and self.rules.check and not (e.family == "past" and e.what in FORWARD):
                if self.rules.settled and e.support >= self.rules.confirm:
                    continue  # the texts settled it: a reply could only unsettle it, and people err more often than agreeing texts
                missing = "check"  # a real past event the history shows needs no second opinion
                doubt = max(min(1.0, self.rules.confirm / e.support), min(1.0, e.split * self.rules.clear))
                text = f"Texts say {self._claim(e)} {self._span(e)}. Is that right? If not, what does happen then?"
            else:
                continue
            if e.hedged:
                doubt *= 0.5  # the text itself was unsure, so the question ranks below a plain claim's
                text = text.replace("A text says ", "A text says it may be that ", 1) if "it may be that" not in text else text
            worth = self._stake(e) * doubt
            item = {"id": e.key, "missing": missing, "question": text, "worth": round(worth, 4), "event": e.summary()}
            ranked.append((-worth, e.start, item))
        loose = self._unplaced() if self.rules.when and "W0" not in self.answers else None
        if loose and not any(e.family == "forward" for e in everything):
            # The record holds how big something is and nothing about when. That is a slot like any other.
            size = min(abs(loose.factor - 1), 3.0) if loose.factor is not None else 1.0
            text = f"A text says {self._claim(loose)}, but not when. When does that happen: from when until when? If it does not, say so."
            item = {"id": "W0", "missing": "when", "question": text, "worth": round(0.25 * size, 4), "event": loose.summary()}
            ranked.append((-0.25 * size, self.cut, item))
        out = [q for w, _, q in sorted(ranked, key=lambda r: r[:2]) if -w >= self.rules.worth]
        out = out if limit is None else out[:limit]
        spans = {e.key: (e.start, e.end) for e in events}
        self.waiting = {q["id"] for q in out}
        for q in out:
            self.asked[q["id"]] = {
                "missing": q["missing"], "versions": tuple(q.get("versions", ())), "span": spans.get(q["id"]), "what": q["event"]["what"]
            }  # fmt: skip
            if q["id"] == "W0":
                self.asked["W0"].update(what=loose.what, factor=loose.factor, level=loose.level)
        return out

    def _unplaced(self):
        """A claim with a stated size that no text places in time, when the texts agree on it. Else None."""
        sized = [p for p in self.pieces if p.loose and p.what in ("higher", "lower", "level") and (p.factor is not None or p.level is not None)]
        lead = self._lead(self._votes((p.text, (p.what, p.factor, p.level), 1.0) for p in sized), first=None)
        if lead is None:
            return None
        return Event(family="forward", what=lead[0], factor=lead[1], level=lead[2], start=self.cut, key="W0")

    def unused(self):
        """Claims about the forecast window that are on record and feed no event, by reason. Counted, not hidden."""
        claims = [p for p in self.pieces if p.what in FORWARD and not p.hedged]
        timed = [p for p in claims if p.start is not None and self.cut <= p.start < self.hi]
        out = Counter()
        for p in claims:
            if p.start is not None and p.start < self.cut and p.end is None:
                out["began before the forecast and states no end"] += 1
            elif p.start is None and p.day is not None and p.day[1] > self.cut and p.day[0] < self.hi and timed:
                if not any(p.day[0] <= q.start < p.day[1] for q in timed):
                    out["names only a day, away from every claim with a time"] += 1
        return dict(out)

    # ---- forecasting -----------------------------------------------------

    def mend(self, events):
        """History with stated faults removed: growing errors subtracted, bad stretches bridged."""
        h = np.array(self.series.history, float)
        masked = np.zeros(len(h), bool)
        for e in events:
            if e.status != "applied":
                continue
            if e.family == "forward":
                masked[list(e.mask)] = True  # the part of an ongoing event the history already shows
            elif e.what == "readings_wrong" or e.what in FORWARD:
                masked[sorted(e.weights)] = True  # a fault, or a real one-off the history shows
            else:
                # Readings after a stated repair are taken as right, so only the faulty stretch is corrected.
                sign = 1 if e.what == "readings_drift_up" else -1
                ids = sorted(e.weights)
                for i in ids:
                    h[i] -= sign * e.per_tick * (i - ids[0] + 1)
        donors = np.flatnonzero(~masked & np.isfinite(h))
        if not len(donors):
            return np.array(self.series.history, float)
        if masked.any():
            h = self._bridge(h, masked)
        return h[donors[0] :]

    def _cycle(self, h, good):
        """How many ticks the readings repeat on, if they do: a day, a week or a year, whichever repeats best."""
        step = self.step.total_seconds()
        best, top = None, 0.3
        for span in (86400, 7 * 86400, 365.25 * 86400):
            p = round(span / step)
            if not 2 <= p <= len(h) // 3:
                continue
            ok = good[:-p] & good[p:]
            if ok.sum() < 2 * p:
                continue
            with np.errstate(invalid="ignore", divide="ignore"):
                r = np.corrcoef(h[:-p][ok], h[p:][ok])[0, 1]
            if np.isfinite(r) and r > top:
                best, top = p, r
        return best

    def _bridge(self, h, masked):
        """Fill masked readings from the good ones around them: a straight line between the nearest good readings.

        With `season` on, a series with a daily or weekly rhythm keeps it instead: the level is carried
        across the gap and the shape comes from the same point of the nearest good cycles.
        """
        good = ~masked & np.isfinite(h)
        at = np.arange(len(h))
        out = np.where(good, h, np.interp(at, at[good], h[good]))
        p = self._cycle(h, good) if self.rules.season else None
        if p is None:
            return out
        level = np.full(len(h), np.nan)
        for i in range(len(h)):
            lo = i - p // 2
            if lo >= 0 and lo + p <= len(h) and good[lo : lo + p].sum() >= 0.8 * p:
                level[i] = h[lo : lo + p][good[lo : lo + p]].mean()
        known = np.isfinite(level)
        if known.sum() < 2:
            return out
        level = np.interp(at, at[known], level[known])
        for i in np.flatnonzero(~good):
            same = []
            for k in range(1, len(h) // p + 1):
                same += [j for j in (i - k * p, i + k * p) if 0 <= j < len(h) and good[j]]
                if len(same) >= 4:
                    break
            if same:
                out[i] = level[i] + np.mean([h[j] - level[j] for j in same[:4]])
        return out

    def forecast(self, model, events=None):
        """Paths after every applied event. `model(history, n)` returns paths x horizon."""
        events = self.events() if events is None else events
        n = len(self.future)
        applied = [e for e in events if e.status == "applied"]
        partly = [e for e in events if e.status == "unconfirmed" and e.family == "forward" and e.belief and e.weights]
        mended = any(e.family == "past" or e.mask for e in applied)
        x = np.array(model(tuple(self.mend(applied)) if mended else self.series.history, n), float)
        for e in applied + partly:
            if e.family != "forward":
                continue
            w = np.zeros(n)
            for i, share in e.weights.items():
                w[i] = share
            if e.what == "stops":
                # "Closed, with one lane left at a fifth of normal flow": a stated remaining share is kept.
                left = e.factor if e.factor is not None and 0 <= e.factor < 1 else 0.0
                y = x * (1 - w * (1 - left))
            elif e.what in ("higher", "lower"):
                y = x * (1 + w * (e.factor - 1) * np.sign(x))  # below zero, "higher" still moves up
            elif e.what == "level":
                y = x + w * (e.level - x.mean(axis=0))
            else:
                continue
            if e.status == "applied":
                x = y
            else:
                rows = self._believers(e, len(x))
                x[rows] = y[rows]
        return x

    def _believers(self, e, paths):
        """Which sample paths take a claim that rests on one witness: a fixed draw, different for each claim.

        With the claim's reliability q unknown, changing a share p of the paths costs q(1-p)^2 + (1-q)p^2 of
        the full error under CRPS. Half makes that a quarter whatever q is; ignoring the claim costs q and
        obeying it 1-q.
        """
        seed = zlib.crc32(f"{self.series.entity}|{self.series.variable}|{e.key}".encode())
        return np.random.default_rng(seed).permutation(paths)[: round(e.belief * paths)]
