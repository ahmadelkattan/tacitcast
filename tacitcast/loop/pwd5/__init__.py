"""PWD5. Check complete claims before applying any forecast change.

The caller supplies stable source identities and authenticates respondents.
Neither authority is read from model-generated tool arguments.
"""

import re
from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from hashlib import sha256

import numpy as np

from .. import ledger as frozen
from ..when import cover, lengths
from . import claims as amount
from . import claims as form
from . import periods as when

NORMAL = re.compile(
    r"\b(?:nothing changes|no (?:change|impact|effect)|unaffected|"
    r"(?:back|returns?|returned|reverts?) to (?:the |its )?(?:normal|usual|baseline))\b",
    re.IGNORECASE,
)
RAMP = re.compile(
    r"\b(?:gradual\w*|steadily|taper\w*|ramp(?:s|ing|ed)? (?:up|down|to)|decelerat\w*|linear\w*|slows? to|eases? to)\b",
    re.IGNORECASE,
)
ZERO = re.compile(r"\b(?:to (?:a )?(?:standstill|stop|rest|zero|0(?![.,]\d))|reaches zero)\b", re.IGNORECASE)
POINT = re.compile(
    r"\b(?:at \d{1,2}(?::\d\d|\s*[ap]m)|one reading|instantaneous|snapshot|single reading|at noon|at midnight)\b",
    re.IGNORECASE,
)
GENERIC = {"event", "other", "limit"}


def _topic(words):
    return " ".join(sorted(x for x in re.findall(r"\w+", words.casefold()) if x not in {"the", "of", "at"}))


def named(entity, words):
    """Match contiguous name tokens with numeric padding normalized, including aliases."""

    def tokens(text):
        return [s.lstrip("0") or "0" if s.isdecimal() else s for s in re.findall(r"[^\W\d_]+|\d+", text.casefold())]

    # Do not let a match stop in the middle of an alphanumeric unit code.
    parts = list(re.finditer(r"[^\W\d_]+|\d+", words.casefold()))
    said = tokens(words)
    starts = {i for i, p in enumerate(parts) if i == 0 or parts[i - 1].end() < p.start()}
    ends = {i for i in starts if i and "-" not in words[parts[i - 1].end() : parts[i].start()]} | {len(parts)}
    for name in [entity, re.sub(r"\([^)]*\)", "", entity)]:
        key = tokens(name)
        if key and any(i + len(key) in ends and said[i : i + len(key)] == key for i in starts):
            return True
    return False


@dataclass(frozen=True)
class Claim:
    source: str
    origin: str
    what: str
    start: datetime
    end: datetime | None
    factor: float | None = None
    level: float | None = None
    per_tick: float | None = None
    topic: str = ""
    hedged: bool = False
    point: bool = False
    ramp: bool = False
    instant: datetime | None = None
    personal: bool = False
    quotation: str = ""

    def version(self):
        return (
            self.what,
            self.end,
            self.factor,
            self.level,
            self.per_tick,
            self.point,
            self.ramp,
            self.instant,
            self.topic or None,
        )

    def needs(self):
        if self.what in GENERIC:
            return ("kind",)
        missing = []
        if not self.end:
            missing.append("end")
        if (
            (self.what in ("higher", "lower") and self.factor is None)
            or (self.what == "level" and self.level is None)
            or ("drift" in self.what and self.per_tick is None)
        ):
            missing.append("size")
        return tuple(missing)


class Reader(frozen.Ledger):
    """Reuse the frozen fine-clock placement and scale checks, never its voting or answer path."""

    def configure(self, options):
        self.options = options
        if options.get("week_end"):
            if self.step != timedelta(days=7):
                raise ValueError("week_end needs weekly readings")
            self.ticks = [t - timedelta(days=6) for t in self.ticks]
            self.past, self.future = self.ticks[: len(self.past)], self.ticks[len(self.past) :]
            self.lo, self.cut, self.hi = self.past[0], self.future[0], self.future[-1] + self.step
        if self.ends or self.step.days >= 28 and all(t.day == 1 for t in self.ticks):
            self.hi = when._after(self.future[-1], round(self.step.days / 30.4375))

    def _read(self, words):
        return when.read(words, dayfirst={"DMY": True, "MDY": False}.get(self.options.get("date_order")))

    size_text = staticmethod(amount.size_text)

    def spans(self, n):
        if n.length_words and (
            re.search(r"\b(?:or|between)\b|\d\s*(?:to|[-–—])\s*\d", n.length_words, re.IGNORECASE)
            or len(lengths(n.length_words)) > 1
        ):
            return []
        return self._spans(n)

    def _spans(self, n):
        if any(when.ZONE.search(x) for x in (n.start_words, n.end_words, n.text_date_words)):
            return []
        anchor = when.periods(n.text_date_words, **self.options)
        day = anchor[0][0].date() if len(anchor) == 1 else None
        if day:
            n = replace(n, text_date_words=str(day))
        elif "/" in n.text_date_words:
            n = replace(n, text_date_words="")
        slow = when._special(n.start_words, day, self.options)
        if slow is not None:
            if (
                not slow
                and day is None
                and not re.search(r"\b(?:this|next|last|after|today)\b", n.start_words, re.IGNORECASE)
            ):
                # A year may be inferred only from a unique placement on the series clock.
                fits = [
                    when._special(n.start_words, datetime(y, 1, 1), self.options)
                    for y in range(self.lo.year, self.hi.year + 1)
                ]
                fits = [x for x in fits if x and all(a < self.hi and b > self.lo for a, b in x)]
                slow = fits[0] if len(fits) == 1 else []
            if not slow or len(slow) > 1 and (n.end_words or n.length_words):
                return []
            if not n.end_words and not n.length_words:
                return slow
            n = replace(n, start_words=str(slow[0][0]))
        if n.end_words and (end := when._special(n.end_words, day, self.options)) is not None:
            if len(end) != 1:
                return []
            n = replace(n, end_words=str(end[0][1]))
        info = self._times(replace(n, start="", end=""))
        if not info or not info.get("start"):
            return []
        a, b = info["start"], info.get("end")
        if b and n.length_words and n.end_words:
            duration = lengths(n.length_words)
            if duration and duration[0].after(a) != b:
                return []
        if n.end_words and not b:
            return []
        return [(a, b)]

    def claim(self, n, source, a, b):
        text = re.split(r"\b(?:then|before|until|after which)\b", n.claim_words, flags=re.IGNORECASE)[0]
        text = re.sub(r"\b(?:no gradual|not return to normal)\b", "", text, flags=re.IGNORECASE)
        kind = n.what
        if n.status == "cancelled" or NORMAL.search(text):
            kind = "unchanged"
        ramp = kind == "gradual" or kind in ("lower", "higher", "stops", "level") and bool(RAMP.search(text))
        point = kind == "point" or (
            kind == "level"
            and not b
            and bool(POINT.search(text))
            and not re.search(r"\b(?:start|remain|last|begin|since|from)", text, re.IGNORECASE)
        )
        instant = a if point else None
        if point:
            kind = "level"
            i = self._tick(a)
            a = self.ticks[i]
            b = self.ticks[i + 1] if i + 1 < len(self.ticks) else self.hi
        size = self._size(replace(n, size_words=self.size_text(n.size_words)))
        f, level, rate = size.get("factor"), size.get("level"), size.get("step_rate")
        if size.get("rate"):
            rate = size["rate"] * self.step.total_seconds()
        if kind in ("gradual", "level", "stops", "higher", "lower"):
            if ramp and ZERO.search(text):
                kind, f, level = "stops", None, None
            elif f is not None:
                kind, level = ("higher" if f > 1 else "lower"), None
            elif level is not None:
                kind = "level"
            elif kind == "gradual":
                kind = "event"
        if kind not in ("higher", "lower", "level"):
            f = level = None
        return Claim(
            source,
            n.origin,
            kind,
            a,
            b,
            f,
            level,
            rate,
            _topic(n.topic_words),
            n.status not in ("happened", "scheduled", "cancelled"),
            point,
            ramp,
            instant,
        )


class Ledger:
    reader = Reader

    def __init__(self, series, *, person="person", key="S1", **calendar):
        self.series, self.person, self.key = series, person, key
        self.clock = self.reader(series, frozen.Rules(hint=False))
        self.clock.configure(calendar)
        self.cut = self.clock.cut
        self.pieces, self.aside, self.replies, self.waiting = [], [], {}, {}
        self.trust = defaultdict(lambda: [2, 1])
        self.fragments = []
        self.denied = set()

    def feedback(self, person, correct):
        """One independently adjudicated earlier answer, supplied by the caller."""
        self.trust[person][int(not correct)] += 1

    def reliability(self, person):
        a, b = self.trust[person]
        return a / (a + b)

    def _aside(self, note, reason):
        self.aside.append((note, reason))
        return reason

    def _provenance(self, origin, words):
        return origin, words

    def add(self, note, *, source=None):
        """Only for ordinary evidence. Even the string 'person' cannot authenticate an answer."""
        if note.answers or note.reply:
            return self._aside(note, "answer on document channel")
        if (
            note.series
            and note.series != self.key
            or not named(self.series.entity, note.subject_words or note.claim_words)
        ):
            return self._aside(note, "different or missing subject")
        if note.what not in form.WHAT:
            return self._aside(note, "unknown kind")
        words = ""
        if not source:
            words = " ".join(re.findall(r"\w+", note.claim_words.casefold()))
            source, words = self._provenance(note.origin, words)
        if not source:
            return self._aside(note, "missing source")
        try:
            spans = self.clock.spans(note)
            pieces = [
                self.clock.claim(note, source, a, b)
                for a, b in spans
                if self.clock.lo <= a < self.clock.hi and (b is None or b > a)
            ]
        except (ValueError, TypeError, OverflowError, ArithmeticError):
            return self._aside(note, "invalid field")
        if not pieces and not note.start_words and note.topic_words and not note.end_words:
            self.fragments.append(note)
            return self._aside(note, "undated lead for a question")
        if not pieces:
            return self._aside(note, "time unresolved or outside clock")
        self.pieces.extend(replace(c, quotation=words) for c in pieces)
        self.waiting.clear()

    def supply(self, person, note):
        """A direct account of an event on the authenticated channel. Never counts as two texts."""
        if person != self.person or not person or note.answers or note.reply:
            return self._aside(note, "unauthenticated account")
        start = len(self.pieces)
        reason = self.add(note, source=person)
        self.pieces[start:] = [replace(c, personal=True) for c in self.pieces[start:]]
        return reason

    def respond(self, person, note):
        """Trusted channel. The server identifies the caller independently of the payload."""
        if person != self.person or not person or note.answers not in self.waiting:
            return self._aside(note, "wrong respondent or stale question")
        if note.series and note.series != self.key or note.reply not in ("yes", "no", "partly", "unsure"):
            return self._aside(note, "invalid answer")
        if note.subject_words and not named(self.series.entity, note.subject_words):
            return self._aside(note, "answer about another subject")
        self._remember_answer(person, note)
        self.replies[note.answers] = (person, note)
        del self.waiting[note.answers]

    def _remember_answer(self, person, note):
        for c, e in self._groups():
            if e.key != note.answers:
                continue
            if note.reply == "no":
                self.denied.add((c.start, c.version()))
            elif (
                note.reply == "yes" and self.reliability(person) > 0.5 and note.status in ("", "scheduled", "happened")
            ):
                self.denied.discard((c.start, c.version()))

    def _ambiguous_reply(self, n):
        return (
            n.reply == "no"
            or n.status not in ("", "scheduled", "happened")
            or n.reply == "partly"
            and not (n.start_words and (n.end_words or n.length_words))
        )

    def _same_event(self, c, alt):
        return (
            alt.topic == c.topic
            and alt.ramp == c.ramp
            and not (alt.point or c.point)
            and (alt.start > c.start or alt.end != c.end)
        )

    def _revise(self, c, e, sources):
        if (c.start, c.version()) in self.denied and self.reliability(self.person) > 0.5:
            e.said, e.split = "check again", 1
            return c
        if e.key not in self.replies:
            return c
        who, n = self.replies[e.key]
        e.said = n.reply
        if n.reply == "unsure" or who in sources:
            return c
        reliable = self.reliability(who) > 0.5
        detail = n.start_words or n.end_words or n.length_words or n.size_words or n.what
        if not reliable:
            e.said = "check again"
            return c
        if self._ambiguous_reply(n):
            e.said, e.split = "check again", 1
            return c
        if not detail:
            if n.reply == "yes" and not e.split:
                e.support += 1
            elif n.reply == "no" or e.split:
                e.said = "check again"
                e.split = 1
            return c
        proposal = replace(
            n,
            what=n.what or c.what,
            status="happened",
            start_words=n.start_words or str(c.start),
            end_words=n.end_words or (str(c.end) if c.end and not n.length_words else ""),
        )
        try:
            spans = self.clock.spans(proposal)
            if len(spans) != 1:
                raise ValueError
            a, b = spans[0]
            alt = self.clock.claim(proposal, who, a, b)
        except (ValueError, OverflowError, TypeError):
            e.said, e.split = "check again", 1
            return c
        if alt.what == c.what and c.ramp:
            alt = replace(alt, ramp=True)
        if not n.topic_words:
            alt = replace(alt, topic=c.topic)
        if not n.size_words and alt.what == c.what:
            alt = replace(alt, factor=c.factor, level=c.level, per_tick=c.per_tick, ramp=c.ramp, point=c.point)
        if alt.what == c.what and alt.start == c.start and alt.version() == c.version():
            e.support += 1
            e.said = "confirmed"
            return c
        if (
            alt.what == c.what
            and self._same_event(c, alt)
            and not alt.needs()
            and not c.needs()
            and n.reply != "no"
            and a >= c.start
            and (c.end is None or b <= c.end)
            and not e.split
            and all(
                x is None or x == y
                for x, y in ((c.factor, alt.factor), (c.level, alt.level), (c.per_tick, alt.per_tick))
            )
        ):
            e.said = "narrowed"
            # Only the shared portion of an already complete assertion.
            e.support = min(2, e.support + 1)
            return alt
        e.said, e.split = "check again", 1
        return c

    def _firm(self, c):
        return not c.hedged and (not c.personal or self.reliability(c.source) > 0.5)

    def voices(self, entries):
        """For this version only, link repeated origins and repeated quotes transitively."""
        parent = {}

        def root(k):
            while parent.setdefault(k, k) != k:
                k = parent[k]
            return k

        sources = set()
        for c in entries:
            if self._firm(c):
                sources.add(c.source)
                if c.quotation:
                    parent[root(("quote", c.quotation))] = root(c.source)
        return {root(source) for source in sources}

    def _groups(self):
        groups = defaultdict(list)
        for c in self.pieces:
            groups[c.start].append(c)
        for start, claims in sorted(groups.items()):
            versions = defaultdict(list)
            for c in claims:
                versions[c.version()].append(c)

            def voices(v, versions=versions):
                return self.voices(versions[v])

            def rank(v, versions=versions):
                c = versions[v][0]
                return (not voices(v), c.what in GENERIC, bool(c.needs()), -len(voices(v)), str(v))

            best = min(versions, key=rank)
            firm = [x for x in versions[best] if self._firm(x)]
            c = (firm or versions[best])[0]
            family = "past" if c.what in frozen.PAST or c.end and c.end <= self.cut else "forward"
            variants = [
                versions[v][0]
                for v in sorted(versions, key=rank)
                if v == best or versions[v][0].what not in GENERIC and voices(v)
            ]
            conflict = any(
                x.what != c.what
                or any(a is not None and b is not None and a != b for a, b in zip(x.version()[1:], c.version()[1:]))
                for x in variants
            )
            key = sha256(
                str(
                    (
                        self.key,
                        self.series.entity,
                        self.series.variable,
                        self.cut,
                        start,
                        [x.version() for x in variants],
                    )
                ).encode()
            ).hexdigest()[:20]
            e = frozen.Event(
                family,
                key=key,
                support=len(voices(best)),
                split=float(conflict),
                texts=tuple(sorted({x.origin for x in firm})),
                hedged=not voices(best),
                how=tuple(self._describe(x) for x in variants),
            )
            if any(x.personal for x in firm):
                e.said = "firsthand"
            linked = [n for n in self.fragments if c.topic and n.what == c.what and _topic(n.topic_words) == c.topic]
            if linked and c.needs():
                e.how += tuple(f"related undated lead: {n.size_words} {n.length_words}" for n in linked)
            yield self._revise(c, e, {x.source for x in firm}), e

    @staticmethod
    def _describe(c):
        size = f" ×{c.factor:g}" if c.factor is not None else f" {c.level:g}" if c.level is not None else ""
        if c.per_tick:
            size = f" {c.per_tick:g} per reading"
        label = ("gradually " if c.ramp else "") + c.what.replace("_", " ") + size
        if c.topic:
            label += " (" + c.topic + ")"
        return f"{label} at {c.instant}" if c.instant else f"{label} from {c.start} to {c.end or '?'}"

    def _relative(self, usual, factor):
        return usual + abs(usual) * (factor - 1)

    def _supported(self, c, errors):
        return errors.mean() < 0 and (np.all(errors <= 0) if c.end <= self.cut else errors[-1] < 0)

    def _history(self, c, ids):
        """Require observed support, and a defensible repair, on every historical interval."""
        h = np.array(self.series.history, float)
        good = np.isfinite(h)
        good[ids] = False
        rest = h[good]
        if len(rest) < max(3, len(h) / 2) or not ids:
            return False
        center = np.median(rest)
        spread = max(np.median(np.abs(rest - center)) * 3, abs(center) * 0.05, 1e-8)
        seen = h[ids]
        usual = np.full(len(ids), center)
        period = self.clock._cycle(h, good)
        if period:
            usual = np.array([np.median(h[good & (np.arange(len(h)) % period == i % period)]) for i in ids])
        if c.what == "readings_wrong":
            if len(ids) >= len(h) / 5 and not period and np.ptp(rest) > spread:
                return False
            return np.all(~np.isfinite(seen) | (np.abs(seen - usual) > spread))
        if "drift" in c.what:
            sign = 1 if c.what.endswith("_up") else -1
            corrected = seen - sign * c.per_tick * np.arange(1, len(ids) + 1)
            return np.mean(abs(corrected - usual)) + spread / 10 < np.mean(abs(seen - usual))
        expected = 0 if c.what == "stops" else c.level if c.what == "level" else self._relative(usual, c.factor)
        if c.ramp:
            phase = np.array([(self.clock.ticks[i] + self.clock.step / 2 - c.start) / (c.end - c.start) for i in ids])
            expected = usual + (expected - usual) * phase
        errors = abs(seen - expected) - abs(seen - usual)
        return self._supported(c, errors)

    def events(self):
        events = []
        for c, e in self._groups():
            e.what, e.start, e.end = c.what, c.start, c.end
            e.factor, e.level, e.per_tick = c.factor, c.level, c.per_tick
            e.missing = c.needs()
            events.append(e)
            if e.split:
                e.status = "conflict"
            elif c.what == "unchanged":
                e.status = "no change"
            elif e.missing:
                e.status = "open"
            elif e.support < 2 and not (
                e.said == "firsthand"
                and e.family == "forward"
                and c.start >= self.cut
                and self.reliability(self.person) > 0.5
            ):
                e.status = "unconfirmed"
            elif c.what in frozen.PAST and c.start >= self.cut:
                e.status = "outside history"
            else:
                w = cover(c.start, c.end, self.clock.ticks + [self.clock.hi], width=self.clock.step)[:-1]
                split = len(self.clock.past)
                ids = [i for i, v in enumerate(w[:split]) if v]
                if c.start < self.cut and (any(w[i] < 1 for i in ids) or not self._history(c, ids)):
                    e.status = "history disagrees"
                    continue
                e.weights = {i: v for i, v in enumerate(w[:split] if e.family == "past" else w[split:]) if v}
                if not e.weights:
                    e.status = "outside clock"
                    continue
                if e.family == "forward":
                    e.mask = tuple(ids)
                    if c.ramp:
                        for i in e.weights:
                            left = max(self.clock.future[i], c.start)
                            right = min(c.end, (self.clock.future + [self.clock.hi])[i + 1])
                            e.weights[i] *= (left + (right - left) / 2 - c.start) / (c.end - c.start)
                e.status = "applied"
                e.belief = e.support / (e.support + 1)
                if e.said in ("firsthand", "confirmed", "yes", "narrowed"):
                    e.belief = (
                        self.reliability(self.person)
                        if e.support == 1
                        else (e.support - 1 + self.reliability(self.person)) / (e.support + 1)
                    )
        # Compare all candidates before mutating any of them. A provisional claim cannot truncate another.
        active = [e for e in events if e.status == "applied"]
        overlaps = set()
        for e in active:
            for rival in events:
                if rival is e or rival.hedged or not rival.end or rival.what in GENERIC:
                    continue
                if max(e.start, rival.start) >= min(e.end, rival.end):
                    continue
                if rival.status != "applied" and (rival.what, rival.level, rival.factor) == (e.what, e.level, e.factor):
                    continue
                overlaps.add(e.key)
                e.how = tuple(dict.fromkeys(e.how + rival.how))
        masked = {i for e in active for i in (e.weights if e.family == "past" else e.mask)}
        for e in active:
            if e.key in overlaps or len(masked) > len(self.series.past) / 2 and (e.family == "past" or e.mask):
                e.status, e.weights, e.mask, e.belief = "conflict", {}, (), 0.0
        return events

    def questions(self, limit=2):
        out = []
        for e in self.events():
            if e.status in ("no change", "outside clock", "outside history"):
                continue
            if e.key in self.replies and e.said != "check again" and e.status == "applied":
                continue
            missing = (
                "conflict"
                if e.split or e.status == "conflict"
                else e.missing[0]
                if e.missing
                else ("check" if e.status == "applied" else "confirmation")
            )
            versions = " or ".join(e.how)
            focus = {
                "check": "the whole claim",
                "end": "the ending time",
                "kind": "the effect",
                "size": "the amount",
                "conflict": "which account is accurate",
                "confirmation": "whether this happens",
            }.get(missing, missing)
            q = f"For {self.series.entity} ({self.series.variable}), could you verify {focus}? Reports may be wrong: {versions}."
            duration = (e.end - e.start) / self.clock.step if e.end else 1
            worth = duration * (1 - e.belief) / (2 if "size" in e.missing else 1)
            out.append({"id": e.key, "missing": missing, "question": q, "worth": worth})
        out.sort(key=lambda q: (-q["worth"], q["id"]))
        self.waiting = {q["id"]: q for q in out[:limit]}
        return out[:limit]

    def mend(self, events):
        h = np.array(self.series.history, float)
        bad = np.zeros(len(h), bool)
        for e in events:
            if e.status != "applied":
                continue
            if e.family == "past" and "drift" in e.what:
                ids = sorted(e.weights)
                h[ids] -= (1 if e.what.endswith("_up") else -1) * e.per_tick * np.arange(1, len(ids) + 1)
            else:
                bad[list(e.weights if e.family == "past" else e.mask)] = True
        if bad.any():
            good = ~bad & np.isfinite(h)
            p = self.clock._cycle(h, good)
            x = np.arange(len(h))
            fill = np.interp(x, x[good], h[good])
            if p:
                for i in x[bad]:
                    donors = h[good & (x % p == i % p)]
                    if len(donors):
                        fill[i] = np.median(donors)
            h[bad] = fill[bad]
        return h

    def forecast(self, model, events=None):
        events = self.events() if events is None else events
        n = len(self.series.future)
        paths = np.array(model(self.series.history, n), float)
        active = [e for e in events if e.status == "applied"]
        past = [e for e in active if e.family == "past" or e.mask]
        if past:
            # One forecast per distinct subset of accepted repairs, bounded by the number of paths.
            by_row = [[] for _ in paths]
            for i, e in enumerate(past):
                for row in self._rows(e, len(paths)):
                    by_row[row].append(i)
            groups = defaultdict(list)
            for i, subset in enumerate(by_row):
                if subset:
                    groups[tuple(subset)].append(i)
            for subset, rows in groups.items():
                fixed = model(tuple(self.mend([past[i] for i in subset])), n)
                paths[rows] = fixed[rows]
        baseline = paths.copy()
        for e in active:
            if e.family != "forward":
                continue
            rows = self._rows(e, len(paths))
            w = np.zeros(n)
            for i, share in e.weights.items():
                w[i] = share
            x = baseline[rows]
            if e.what == "stops":
                paths[rows] -= x * w
            elif e.what == "level":
                paths[rows] += w * (e.level - x)
            else:
                paths[rows] += np.abs(x) * w * (e.factor - 1)
        return paths

    @staticmethod
    def _rows(e, count):
        rng = np.random.default_rng(int(e.key, 16))
        return rng.permutation(count)[: max(1, min(count - 1, round(count * e.belief)))]
