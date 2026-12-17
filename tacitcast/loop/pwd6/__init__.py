"""PWD6. The caller supplies source identity, a common local clock and field grants.

Use the PWD4 event and scale model, PWD5 clock, historical checks and path mixtures.
The record has no evaluator, document index, retrieval client or model credentials.
"""

import re
from collections import defaultdict
from dataclasses import replace

import numpy as np

from ..form import Note
from ..ledger import PAST, Event
from ..pwd5 import Ledger, named
from ..pwd5.periods import periods
from ..when import cover
from .evidence import (
    ALL,
    EFFECTS,
    Entry,
    Stamp,
    contains,
    digest,
    explicit,
    field_reply,
    identity,
    material,
    norm,
    quoted,
    stated,
    values,
    voices,
)


class StudyRecord:
    """Development reader used by the frozen comparison."""

    def __init__(
        self,
        series,
        *,
        grants=None,
        failed=None,
        weight=1 / 3,
        baseline=None,
        **calendar,
    ):
        if not 0 < weight < 1:
            raise ValueError("A scenario needs both changed and unchanged paths")
        self.base = Ledger(series, **calendar)
        self.clock, self.series, self.weight = self.base.clock, series, weight
        self.grants = {"owner": ALL} if grants is None else dict(grants)
        self.failed = set() if failed is None else failed
        self.entries, self.lost, self.decisions = [], {}, []
        self.pending, self._seen = {}, set()
        self.scope = (series.entity, series.variable)
        self._selected = {}
        self.baseline = np.asarray(baseline, float) if baseline is not None else None
        if self.baseline is not None and (
            self.baseline.shape != (len(series.future),) or not np.isfinite(self.baseline).all()
        ):
            raise ValueError("Invalid baseline")

    def _read(self, n, s):
        if n.answers or n.reply or not n.origin or not s.sender or not s.observer:
            return None, "invalid channel"
        if n.series not in ("", "S1") or (
            not (s.sender == "relay" and not n.subject_words)
            and not named(self.series.entity, n.subject_words or n.claim_words)
        ):
            return None, "wrong subject"
        if s.metric != self.series.variable or s.unit != self.series.variable:
            return None, "scope or unit mismatch"
        if not quoted(n, s.text):
            return None, "unverified span"
        if any(t is not None and t > self.clock.cut for t in (s.published, s.received)):
            return None, "late"
        if s.published and s.received and s.published > s.received:
            return None, "inconsistent receipt"
        if any(start >= self.clock.cut for start, _ in periods(n.text_date_words)):
            return None, "late text date"
        if not n.subject_words or n.subject_words not in n.claim_words:
            # Reject a different serial of this device family in the quoted assertion.
            prefix = re.split(r"\d", self.series.entity)[0]
            if (
                prefix
                and re.search(r"\d", self.series.entity)
                and re.search(re.escape(prefix) + r"\d", n.claim_words, re.IGNORECASE)
            ) and not named(self.series.entity, n.claim_words):
                return None, "contrary subject"
        # A nearby serial in the same clause outweighs a name somewhere else on the page.
        prefix = re.split(r"\d", self.series.entity)[0]
        if prefix and re.search(r"\d", self.series.entity):
            context = norm(s.text).partition(norm(n.claim_words))[0]
            clause = re.split(r"[.!?]", context)[-1]
            serials = re.findall(re.escape(prefix.casefold()) + r"\d+[\w-]*", clause)
            if serials and not named(self.series.entity, serials[-1]):
                return None, "contrary subject"
        spans = self.clock.spans(n)
        if len(spans) != 1:
            return None, "ambiguous or missing time"
        a, b = spans[0]
        if not self.clock.lo <= a < self.clock.hi or (b and b <= a):
            return None, "outside clock"
        # A nonverbatim topic cannot join two filings or be passed to a person.
        if not contains(s.text, n.topic_words):
            return None, "unverified cause"
        c = self.clock.claim(n, s.observer, a, b)
        if s.incident:
            c = replace(c, topic=s.incident)
        if (
            c.what == "stops"
            and re.search(
                r"\b(?:steady|unaffected|unchanged|no change)\b",
                n.claim_words,
                re.IGNORECASE,
            )
            or c.what != "unchanged"
            and (
                not explicit(n.claim_words)
                or re.match(
                    r"no\s+.+(?:drop|rise|change|increase|decrease)",
                    n.claim_words,
                    re.IGNORECASE,
                )
            )
        ):
            return None, "contradictory assertion"
        if c.what in PAST and (c.start >= self.clock.cut or c.end and c.end > self.clock.cut):
            return None, "outside history"
        if not s.published or not s.received:
            return c, "undated lead"
        if c.hedged or c.what not in EFFECTS:
            return c, "lead"
        if n.what in ("higher", "lower", "level") and c.what not in (
            n.what,
            "unchanged",
        ):
            return None, "inconsistent scale"
        if n.status == "happened" and c.start >= self.clock.cut:
            return c, "retrospective lead"
        return c, "evidence"

    def file(self, note, stamp):
        """One attributable filing remains traceable even when incomplete or inadmissible."""
        fingerprint = (note, stamp)
        if fingerprint in self._seen:
            return "duplicate"
        self._seen.add(fingerprint)
        try:
            c, reason = self._read(note, stamp)
        except (ValueError, TypeError, ArithmeticError, IndexError):
            c, reason = None, "invalid field"
        fields = stated(c) if reason == "evidence" else frozenset()
        self.entries.append(Entry(note, stamp, c, reason, fields))
        if c:
            self.pending.clear()
        return reason

    def _key(self, c):
        return digest(self.scope, c.start, c.version())

    def _groups(self):
        groups = defaultdict(list)
        for e in self.entries:
            if e.claim and e.fields:
                groups[identity(e.claim)].append(e)
        for group in groups.values():
            # A fragment can lend only fields it actually asserts, to a unique compatible version.
            candidates = {self._key(e.claim): e.claim for e in group}
            candidates = {k: c for k, c in candidates.items() if k not in self.lost}
            for k, c in candidates.items():
                if any(
                    stated(c) < stated(d) and all(values(c)[f] == values(d)[f] for f in stated(c))
                    for d in candidates.values()
                ):
                    continue
                votes = defaultdict(list)
                for entry in group:
                    if self._key(entry.claim) in self.lost:
                        continue
                    if any(values(entry.claim)[f] != values(c)[f] for f in entry.fields):
                        continue
                    if self._key(entry.claim) != k:
                        fits = [
                            d
                            for d in candidates.values()
                            if not d.needs()
                            and all(values(entry.claim)[f] == values(d)[f] for f in entry.fields)
                        ]
                        if len(fits) != 1:
                            continue
                    for field in entry.fields:
                        votes[field].append(entry)
                yield k, c, votes

    def _support(self, key, field, votes):
        witnesses = votes[field]
        owner = self._selected.get(key)
        authorized = [
            e.stamp.observer
            for e in witnesses
            if e.stamp.firsthand and e.stamp.verified and field in self.grants.get(e.stamp.observer, ())
        ]
        if owner and field in self.grants.get(owner, ()):
            authorized.append(owner)
        return {
            "origins": voices(witnesses),
            "authority": sorted(set(authorized)),
            "documents": sorted({e.note.origin for e in witnesses}),
        }

    def _proposal(self, key, c, votes):
        evidence = {f: self._support(key, f, votes) for f in sorted(material(c))}
        e = Event(
            "past" if c.what in PAST else "forward",
            key=key,
            start=c.start,
            end=c.end,
            what=c.what,
            factor=c.factor,
            level=c.level,
            per_tick=c.per_tick,
            missing=c.needs(),
            texts=tuple(sorted({doc for x in evidence.values() for doc in x["documents"]})),
            support=min(x["origins"] for x in evidence.values()),
            how=(self.base._describe(c),),
        )
        if c.what == "unchanged":
            e.status = "no change"
        elif not e.missing:
            e.status = "unconfirmed"
            if all(x["origins"] >= 2 or x["authority"] for x in evidence.values()):
                self._act(c, e)
        return e, evidence

    def _act(self, c, e):
        # Reuse the frozen placement, history and shape checks with admission already decided.
        if e.family == "past" and c.end > self.clock.cut:
            e.status = "outside history"
            return
        w = cover(c.start, c.end, self.clock.ticks + [self.clock.hi], width=self.clock.step)[:-1]
        cut = len(self.clock.past)
        if e.family == "forward" and c.start < self.clock.cut:
            prior = [i for i, x in enumerate(w[:cut]) if x]
            if c.end <= self.clock.cut or any(w[i] < 1 for i in prior) or not self.base._history(c, prior):
                e.status = "prior onset"
                return
            e.mask = tuple(prior)
        weights = w[:cut] if e.family == "past" else w[cut:]
        active = {i: x for i, x in enumerate(weights) if x}
        if not active:
            e.status = "outside clock"
            return
        if e.family == "past" and (min(active.values()) < 1 or not self.base._history(c, list(active))):
            e.status = "history disagrees"
            return
        if c.ramp and e.family == "forward":
            for i in active:
                left = max(self.clock.future[i], c.start)
                right = min(c.end, (self.clock.future + [self.clock.hi])[i + 1])
                active[i] *= (left + (right - left) / 2 - c.start) / (c.end - c.start)
        e.weights, e.status, e.belief = active, "applied", self.weight

    @staticmethod
    def _rivals(a, b):
        if a.start == b.start:
            return True
        # An open-ended report inside a known interval can dissent. Do not project it indefinitely.
        earlier, later = sorted([a, b], key=lambda c: c.start)
        return bool(earlier.end and later.start < earlier.end)

    def _state(self):
        rows = {}
        for k, c, votes in self._groups():
            event, evidence = self._proposal(k, c, votes)
            rows[k] = (c, event, evidence)
        for k, (c, e, evidence) in rows.items():
            rivals = [v for j, (v, _, _) in rows.items() if j != k and self._rivals(c, v)]
            if rivals:
                e.status, e.split, e.weights, e.belief, e.mask = (
                    "conflict",
                    1.0,
                    {},
                    0,
                    (),
                )
                e.how += tuple(self.base._describe(v) for v in rivals)
        repairs = [e for _, e, _ in rows.values() if e.family == "past" and e.weights]
        if sum(len(e.weights) for e in repairs) > len(self.series.past) / 2:
            for e in repairs:
                e.status, e.weights, e.belief = "too much history", {}, 0
        return rows

    def events(self):
        return [e for _, e, _ in self._state().values()]

    def forecast(self, model):
        paths = self.base.forecast(model, self.events())
        if len(paths) < 2:
            raise ValueError("A mixture requires at least two paths")
        return paths

    def audit(self):
        return {
            "entries": [e.audit() for e in self.entries],
            "lost": self.lost,
            "decisions": self.decisions,
            "events": [dict(e.summary(), fields=f) for _, e, f in self._state().values()],
        }

    def _field(self, c, field, value):
        if not isinstance(value, str) or not value.strip() or not explicit(value):
            return
        n = Note(what=c.what, start_words=str(c.start), status="scheduled")
        if field == "end":
            spans = self.clock.spans(replace(n, end_words=value))
            if len(spans) == 1 and spans[0][1] and spans[0][1] > c.start:
                return replace(c, end=spans[0][1])
        if field == "size":
            if c.what == "level" and not re.fullmatch(
                r"[+-]?\d+(?:\.\d+)?(?: units?)?", value.strip(), re.IGNORECASE
            ):
                return
            if len(re.findall(r"\d+(?:[.,]\d+)?", value)) > 1:
                return
            unit = "level" if c.what == "level" else ""
            n = replace(n, size_words=value, size_means=unit)
            d = self.clock.claim(n, c.source, c.start, c.end)
            if d.what == c.what and "size" not in d.needs():
                return replace(c, factor=d.factor, level=d.level, per_tick=d.per_tick)

    def _scenario(self, person, c, field, value):
        new = self._field(c, field, value)
        if new and field in self.grants.get(person, ()):
            n = Note(
                origin="answer-" + digest(person, self._key(c), field, value),
                claim_words=value,
            )
            s = self._signature(person, value)
            return Entry(n, s, new, "field assertion", frozenset({field}))

    def _signature(self, person, text):
        v = self.series.variable
        return Stamp("relay", person, self.clock.cut, self.clock.cut, True, True, text, v, v)

    def _clone(self):
        # No changes to the live record while testing a reply.
        b = type(self)(
            self.series,
            grants=self.grants,
            weight=self.weight,
            baseline=self.baseline,
            **self.clock.options,
        )
        b.entries = self.entries.copy()
        b.decisions = self.decisions.copy()
        b.lost = self.lost.copy()
        b.pending = self.pending.copy()
        b._seen = self._seen.copy()
        b.failed = self.failed.copy()
        b._selected = self._selected.copy()
        return b

    def _worth(self, c):
        left = max(self.clock.cut, c.start)
        right = min(self.clock.hi, c.end or left + self.clock.step)
        if right <= left or c.what in PAST:
            return 0
        usual = self.clock._usual()
        if self.baseline is not None:
            rows = [i for i, t in enumerate(self.clock.future) if t < right and t + self.clock.step > left]
            usual = float(np.median(self.baseline[rows])) if rows else usual
        shift = (
            abs(c.factor - 1)
            if c.factor is not None
            else (
                abs(c.level - usual) / max(abs(usual), 1e-8)
                if c.level is not None
                else 1.0
                if c.what == "stops"
                else 0.25
            )
        )
        return (right - left) / self.clock.step * min(shift, 3.0) * self.weight

    def _preview(self, person, q, c):
        """Exercise the actual transition on a disposable branch before requesting attention."""
        trial = self._clone()
        trial.pending = {q["id"]: q}
        kind = q["missing"]
        if kind == "account":
            # The smallest useful fresh account is one new complete signed assertion.
            start = str(c.start)
            end = str(c.end or min(self.clock.hi, c.start + self.clock.step))
            n = Note(
                origin="preview",
                subject_words=self.series.entity,
                what="stops",
                claim_words="stops",
                start_words=start,
                end_words=end,
                status="scheduled",
            )
            return trial.reply(person, q["id"], action="account", account=n)
        if kind in ("end", "size"):
            value = (
                str(c.start + self.clock.step)
                if kind == "end"
                else (
                    str(float(self.clock._usual()) * 1.1)
                    if c.what == "level"
                    else "two times"
                    if c.what == "higher"
                    else "50% of usual"
                )
            )
            ok = trial.reply(person, q["id"], action="field", value=value)
        else:
            ok = trial.reply(person, q["id"], action="select", version=self._key(c))
        return ok and any(e.weights and e.start == c.start for e in trial.events())

    def _public_description(self, c):
        return self.base._describe(c)

    def questions(self, limit=1, person="owner"):
        rights = self.grants.get(person, frozenset())
        rows = self._state()
        proposals = {}
        leads = [e.claim for e in self.entries if e.claim and not e.fields]
        for c in [r[0] for r in rows.values()] + leads:
            if not self._worth(c) or (c.start < self.clock.cut and not c.end):
                continue
            key = self._key(c)
            linked = {k: v for k, (v, _, _) in rows.items() if k == key or self._rivals(c, v)}
            if key not in rows and linked:
                continue
            if key in rows and rows[key][1].status in ("applied", "no change"):
                continue
            versions = sorted(linked)
            ambiguous = (
                len({identity(x) for x in linked.values()}) > 1
                or len(linked) > 3
                or any(x.needs() for x in linked.values())
                and len(linked) > 1
            )
            kind = "account"
            if key in rows and not ambiguous:
                if len(linked) > 1:
                    kind = "conflict"
                elif len(c.needs()) == 1:
                    kind = c.needs()[0]
                elif not c.needs():
                    kind = "confirmation"
            subject = f"{self.series.entity} ({self.series.variable})"
            for mode in dict.fromkeys((kind, "account")):
                if mode == "account":
                    if not rights.issuperset(material(c)):
                        continue
                    body = (
                        f"Please give a fresh full account for {subject} around {c.start}. "
                        "What changes, when does it start and end, and by how much? Identify the event."
                    )
                elif mode in ("size", "end"):
                    field = "ending time" if mode == "end" else "amount with units"
                    body = f"For {subject}, what is the {field} for {self._public_description(c)}?"
                else:
                    options = " or ".join(f"{k} {self._public_description(linked[k])}" for k in versions)
                    body = (
                        f"For {subject}, which account, if any, can you verify? Name the version ID. "
                        f"These reports can be wrong. {options}."
                    )
                group = sorted((str(v.start), str(v.end), v.topic) for v in linked.values())
                gap = digest(self.scope, person, group or [(str(c.start), str(c.end), c.topic)])
                if gap in self.failed:
                    continue
                id_ = digest(gap, mode, versions)
                q = {
                    "id": id_,
                    "gap": gap,
                    "person": person,
                    "question": body,
                    "missing": mode,
                    "versions": versions,
                    "worth": max([self._worth(c)] + [self._worth(v) for v in linked.values()]),
                }
                if self._preview(person, q, c):
                    proposals[id_] = q
                    break
        unique = {}
        for q in sorted(
            proposals.values(),
            key=lambda q: (q.get("preview") == "knowledge", -q["worth"], q["missing"] == "account", q["id"]),
        ):
            unique.setdefault(q["gap"], q)
        result = list(unique.values())[:limit]
        self.pending = {q["id"]: q for q in result}
        return result

    @staticmethod
    def _verdict(action, version, text):
        return len(re.findall(r"\b[0-9a-f]{20}\b", text)) == 1 and contains(text, version)

    def reply(self, person, question, *, action, value="", version="", account=None, text=None):
        q = self.pending.get(question)
        if not q or not person or q["person"] != person:
            return False
        self.pending.pop(question)
        others = self.pending.copy()
        rights = self.grants.get(person, frozenset())
        rows = self._state()
        ok = False
        if action == "field" and q["missing"] in ("size", "end") and len(q["versions"]) == 1:
            c = rows[q["versions"][0]][0]
            try:
                entry = self._scenario(person, c, q["missing"], value)
                if entry and field_reply(q["missing"], value, text):
                    self.entries.append(entry)
                    ok = True
            except (ValueError, TypeError, ArithmeticError):
                pass
        elif action == "account" and account:
            ok = self.account(person, account, text)
        elif (
            action in ("select", "confirm", "reject", "supersede")
            and version in q["versions"]
            and "adjudicate" in rights
            and q["missing"] in ("conflict", "confirmation")
        ):
            c = rows[version][0]
            if text is not None and not self._verdict(action, version, text):
                self.failed.add(q["gap"])
                self.decisions.append(
                    {
                        "person": person,
                        "question": question,
                        "action": action,
                        "version": version,
                        "value": value,
                        "accepted": False,
                    }
                )
                return False
            if action == "reject" and (
                text is None
                or (
                    contains(text, version)
                    and re.search(r"\b(reject|incorrect|wrong)\b", text, re.IGNORECASE)
                    and explicit(text)
                )
            ):
                self.lost[version] = f"rejected by {person}"
                ok = True
            elif (
                action == "supersede"
                and account
                and (
                    text is None
                    or (
                        contains(text, version)
                        and re.search(r"\b(supersede|replace|correct)\w*", text, re.IGNORECASE)
                        and explicit(text)
                    )
                )
            ):
                trial = self._clone()
                if trial.account(person, account, text):
                    d = trial.entries[-1].claim
                    if (
                        not d.needs()
                        and self._key(d) not in self.lost
                        and self._key(d) != version
                        and rights.issuperset(material(d))
                        and self._rivals(c, d)
                    ):
                        self.lost[version] = f"superseded by {person} with {self._key(d)}"
                        self.entries = trial.entries
                        self._seen = trial._seen
                        ok = True
            elif (
                action in ("select", "confirm")
                and rights.issuperset(material(c))
                and (
                    text is None
                    or (
                        contains(text, version)
                        and explicit(text)
                        and not re.search(
                            r"\b(no|reject|discard|wrong|incorrect|deny|false)\b",
                            text,
                            re.IGNORECASE,
                        )
                    )
                )
            ):
                self._selected[version] = person
                for k in q["versions"]:
                    if k != version:
                        self.lost[k] = f"{person} selected {version}"
                ok = True
        if not ok or action == "account":
            # A full reply may add a lead without settling a split. Do not retry that gap.
            self.failed.add(q["gap"])
        if ok:
            # Only unaffected questions with exactly the same named versions stay live.
            self.pending.clear()
            if others:
                self.questions(len(others) + len(self.entries), person)
            self.pending = {k: v for k, v in self.pending.items() if k in others}
        self.decisions.append(
            {
                "person": person,
                "question": question,
                "action": action,
                "version": version,
                "value": value,
                "accepted": ok,
            }
        )
        return ok

    def account(self, person, n, text=None):
        """Explicit authenticated account. An ordinary reply takes this same path."""
        if not person or person not in self.grants:
            return False
        if text is None:
            text = f"{n.subject_words} {n.claim_words} {n.topic_words} {n.start_words} {n.end_words} {n.size_words} {n.length_words} {n.text_date_words}"
        return (
            self.file(
                replace(n, origin="account-" + digest(person, text, n)),
                self._signature(person, text),
            )
            == "evidence"
        )


class Record(StudyRecord):
    """Post-study reader. Keep habits and loss of measurement available as leads."""

    def choose_question(self, *, targeted=False, person="owner"):
        """Prefer the ordinary question. A targeted interruption is an explicit experiment."""
        if targeted and (qs := self.questions(person=person)):
            return qs[0]
        self.pending.clear()
        subject = f"{self.series.entity}: {self.series.variable}"
        return {"id": "general", "question": f"What happens to {subject} during the forecast period?"}

    def _signature(self, person, text):
        s = super()._signature(person, text)
        return s if self.grants.get(person) else replace(s, firsthand=False)

    def _preview(self, person, q, c):
        """Rank a new disclosure below a reply that can actually resolve a decision."""
        if q["missing"] != "account":
            q["preview"] = "action"
            return super()._preview(person, q, c)
        q["preview"] = "knowledge"
        if not c.needs():
            # Check whether a signed restatement of this particular assertion would act.
            entry = next((e for e in self.entries if e.claim == c), None)
            if entry:
                trial = self._clone()
                trial.pending = {q["id"]: q}
                note = replace(entry.note, status="scheduled", text_date_words="")
                if trial.reply(person, q["id"], action="account", account=note):
                    if any(e.weights and e.start == c.start for e in trial.events()):
                        q["preview"] = "action"
                    return True
        # A complete independent account can still add information about an ambiguous lead.
        return super()._preview(person, q, c)

    def _public_description(self, c):
        # A host ID can associate records. Never include a private identifier in the question.
        words = {e.note.topic_words for e in self.entries if e.stamp.incident and e.claim == c}
        if words:
            c = replace(c, topic=next(iter(words)) if len(words) == 1 else "")
        if any(e.stamp.incident and e.stamp.incident in c.topic for e in self.entries):
            c = replace(c, topic="")
        return self.base._describe(c)

    def _associate(self, n, s, c):
        # A relay has no private ticket. Link only an exact public topic and material tuple
        # that identifies a single verified host incident. No field or grant is inherited.
        if s.sender != "relay" or s.incident or not n.topic_words or c.needs():
            return c
        incidents = {
            e.stamp.incident
            for e in self.entries
            if e.fields
            and e.stamp.verified
            and e.stamp.incident
            and norm(e.note.topic_words) == norm(n.topic_words)
            and values(e.claim) == values(c)
        }
        return replace(c, topic=next(iter(incidents))) if len(incidents) == 1 else c

    @staticmethod
    def _verdict(action, version, text):
        """For relayed decisions require an unambiguous assertion, not a quoted ID alone."""
        if not StudyRecord._verdict(action, version, text):
            return False
        key = r"(?:version )?" + re.escape(version)
        if action == "reject":
            grammar = rf"(?:(?:i )?reject {key}|{key} is (?:wrong|incorrect))"
        elif action == "supersede":
            grammar = rf"(?:i )?(?:supersede|replace|correct) {key}(?: with|[.:,]) .+"
        else:
            grammar = rf"(?:yes,? )?(?:(?:i )?(?:confirm|select|verify|choose) {key}|{key} is (?:correct|confirmed))"
        return bool(re.fullmatch(grammar + r"[.!]?", norm(text)))

    @staticmethod
    def _context(claim, text):
        """Check the surrounding sentence as well as a relay's possibly shortened quote."""
        full, fragment = norm(text), norm(claim)
        for hit in re.finditer(re.escape(fragment), full):
            before = re.split(r"[.!?]\s+", full[: hit.start()])[-1]
            after = re.split(r"[.!?](?:\s+|$)", full[hit.end() :], maxsplit=1)[0]
            yield before + fragment + after

    def _read(self, n, s):
        c, reason = super()._read(n, s)
        if reason == "evidence":
            sentences = list(self._context(n.claim_words, s.text))
            if not sentences or any(not explicit(sentence) for sentence in sentences):
                return c, "qualified context"
            words = " ".join(sentences)
            if c.what == "level" and c.level is not None:
                # The host's native unit is implicit. Never silently convert a unit-bearing amount.
                if not re.fullmatch(r"[+-]?\d+(?:\.\d+)?(?: units?)?", norm(n.size_words)):
                    return c, "unresolved level unit"
                # Inspect adjacent units in the source even if the relay dropped the suffix.
                amount = re.escape(norm(n.size_words).split()[0])
                following = re.findall(r"(?<![\w.])" + amount + r"\s*([^\W\d_]+|[%°/$€£])", norm(s.text))
                boundaries = {
                    "unit",
                    "units",
                    "at",
                    "from",
                    "to",
                    "until",
                    "for",
                    "on",
                    "during",
                    "between",
                    "starting",
                }
                if any(word not in boundaries for word in following):
                    return c, "unresolved level unit"
            if re.search(r"\b(?:typically|usually|generally|ordinarily)\b", words, re.IGNORECASE):
                return c, "typical relation"
            if c.what == "stops" and re.search(
                r"\b(?:logging|telemetry|data (?:collection|transmission|reporting)|"
                r"sensor (?:transmission|reporting|feed))\b",
                words,
                re.IGNORECASE,
            ):
                return c, "measurement interruption"
            c = self._associate(n, s, c)
        return c, reason
