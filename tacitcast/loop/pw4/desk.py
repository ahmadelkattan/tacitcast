"""One bid at a time. No scripts, model client, file system or settlement data."""

from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from ..form import Note
from ..ledger import Ledger
from ..pwd5.needs import Gap, Memory
from ..pwd6 import ALL, Stamp, StudyRecord
from ..types import Series
from .prices import Quote, choose, prices, update

ARMS = ("records", "ordinary", "pwd6", "pwd4")


@dataclass(frozen=True)
class Message:
    id: str
    source: str
    issued: str
    received: str
    text: str
    replaces: str | None = None
    question: str | None = None
    posted: int | None = None  # only from the order book


def calendar(q):
    monday = datetime.fromisoformat(q.opportunity).date()
    days = tuple(str(monday + timedelta(days=i)) for i in range(4))
    if days[-1] != q.delivery:
        raise ValueError("This release has a three-day lead")
    return Series(
        "S01",
        "J01 extra cases",
        "Dedicated Thursday bid",
        "1 day",
        days[:1],
        (0.0,),
        days[1:],
    )


def stamp_time(value):
    dt = datetime.fromisoformat(value)
    if dt.utcoffset() != timedelta():
        raise ValueError("Expected UTC")
    return dt.replace(tzinfo=None)


def submit(q, loose, msg, reading):
    """Apply one version through the actual record. Host metadata binds the
    customer, product and date of this thread. Never infer a size from the bid.
    """
    s = calendar(q)
    kind = reading.get("kind")
    quote = reading.get("quote", "")
    amount = reading.get("amount", "")
    if not isinstance(quote, str) or not quote or quote not in msg.text:
        return None, "no verified assertion", None
    if kind not in ("lead", "yes", "no"):
        return None, "unresolved", None
    if kind == "yes" and (amount != str(q.extra) or amount not in quote):
        return None, "missing or different quantity", None
    lead = kind == "lead"
    n = Note(
        origin=msg.id,
        series="S1",
        subject_words=s.entity,
        what={"yes": "level", "no": "stops", "lead": "higher"}[kind],
        start_words=q.delivery,
        claim_words=quote,
        status="possible" if lead else "scheduled",
        size_words=amount if kind == "yes" else "",
        size_means="level" if kind == "yes" else "",
    )
    if loose:
        book = Ledger(s)
        if not lead:
            # Same complete owner account adapter for a volunteered report.
            key = "W" + msg.id
            book.waiting.add(key)
            n = replace(n, answers=key, reply="partly")
        reason = book.add(n) or "filed"
    else:
        book = StudyRecord(s, grants={q.owner: ALL})
        text = f"{s.entity} J01 {q.delivery}\n{msg.text}"
        reason = book.file(
            n,
            Stamp(
                msg.source,
                msg.source,
                stamp_time(msg.issued),
                stamp_time(msg.received),
                True,
                True,
                text,
                s.variable,
                s.variable,
                q.event,
            ),
        )
    if lead:
        admitted = bool(book.pieces) if loose else reason == "lead"
        questions = book.questions() if loose else book.questions(person=q.owner)
        return (
            ("lead" if admitted else None),
            reason,
            (questions[0]["id"] if questions else None),
        )
    for event in book.events():
        if event.status == "applied" and event.weights.get(2) == 1:
            if event.what == "stops":
                return "no", reason, event.key
            if event.what == "level" and event.level == q.extra:
                return "yes", reason, event.key
    return None, reason, None


def gap(q):
    return Gap("allocation", (q.delivery,), "S01/J01", "breakfast", q.owner)


class Desk:
    def __init__(self, arm):
        if arm not in ARMS:
            raise ValueError("Unknown desk")
        self.arm = arm
        self.accuracy = {}
        self.memory = Memory()
        self.previous = None

    def begin(self, terms):
        self.q = q = Quote(**terms)
        self.uncovered = max(0, q.extra - 10)
        self.route = q.locate("orders.cases") if self.uncovered else None
        self.a = self.accuracy.get(q.owner, 0.78)
        self.items = {}
        self.versions = {}
        self.order = None
        self.available = not q.contested
        self.start = self.final = None
        return {
            "event": q.event,
            "gap": q.gap(),
            "at_risk": self.uncovered,
            "routed": self.route,
            "owner": q.owner,
            "delivery": q.delivery,
            "old_retry": self.memory.retry(self.previous) if self.previous else None,
            "new_retry": self.memory.retry(gap(q)),
            "accuracy": self.a,
        }

    def observe(self, at, message, reading=None):
        m, q = Message(**message), self.q
        if not (stamp_time(m.issued) <= stamp_time(m.received) <= stamp_time(at)):
            raise ValueError("Inconsistent receipt")
        if not m.id.startswith(q.event + "/") or m.id in self.items:
            raise ValueError("Wrong scope or duplicate")
        if not self.start and at > q.opportunity:
            raise ValueError("Future message during planning")
        if self.start and not self.final and at > self.start["cut"]:
            raise ValueError("Past decision time")
        if m.question and (not self.start or m.question != self.start["question_id"]):
            raise ValueError("Unsolicited thread")
        if m.posted is not None and m.source != "erp":
            raise ValueError("Reports are never bookings")
        self.items[m.id] = m
        if m.source == "erp":
            if m.posted not in (0, q.extra):
                raise ValueError("Invalid book quantity")
            self.order = m
        elif m.source == "supplier":
            self.available = m.text == "Unprotected slot still available."
        elif m.source == q.owner:
            status, reason, key = submit(q, self.arm == "pwd4", m, reading or {})
            self.versions[m.id] = {
                "id": m.id,
                "status": status,
                "reason": reason,
                "key": key,
                "replaces": m.replaces,
                "received": m.received,
            }
            return self.versions[m.id]

    def current(self):
        # A dated, named withdrawal invalidates the first report even when
        # its replacement was unreadable. Keep every version for the audit.
        reports = sorted(
            (self.items[k] for k in self.versions), key=lambda m: (m.issued, m.id)
        )
        live = {}
        for m in reports:
            if m.replaces:
                old = self.items.get(m.replaces)
                if (
                    old is None
                    or old.source != m.source
                    or old.issued >= m.issued
                    or old.question != m.question
                ):
                    continue
                live.pop(m.replaces, None)
            version = self.versions[m.id]
            if version["status"] in ("yes", "no"):
                live[m.id] = version
        return next(reversed(live.values()), None)

    def state(self):
        q = self.q
        lead = next((v for v in self.versions.values() if v["status"] == "lead"), None)
        prior = q.hint_prior if lead else 0.10
        if self.order:
            return float(bool(self.order.posted)), self.order.id, True, lead
        if v := self.current():
            return update(prior, self.a, v["status"] == "yes"), v["id"], True, lead
        return prior, lead["id"] if lead else None, False, lead

    def propose(self):
        q = self.q
        p, source, informed, lead = self.state()
        force = self.arm == "ordinary"
        values = prices(q, p, self.a, informed=informed, broad=force)
        perceived = bool(lead or force)
        proposed = force or (
            self.arm != "records"
            and bool(lead and lead["key"])
            and not informed
            and self.route == q.owner
        )
        move = choose(
            values, force=force, can_ask=proposed and self.memory.retry(gap(q))
        )
        sent = move in ("ask", "both", "ask+buy")
        reserve = move in ("reserve", "both")
        self.start = {
            "perceived": perceived,
            "proposed": proposed,
            "held": proposed and not sent,
            "prices": values,
            "move": move,
            "p": p,
            "source": source,
            "informed": informed,
            "accuracy": self.a,
            "prior_buy": q.gain(p) > 0,
            "sent": sent,
            "reserve": reserve,
            "cut": q.expiry if reserve else q.lock,
            "owner": (q.owner if force else self.route) if sent else None,
            "native": lead["key"] if lead else None,
            "question_id": q.event + "/release/ask" if sent else None,
            "question": q.question(force) if sent else None,
        }
        return self.start

    def close(self):
        start, q = self.start, self.q
        p, source, _, _ = self.state()
        auto = start["move"] in ("buy", "ask+buy")
        spot = self.available or start["reserve"]
        buy = auto or (start["move"] != "keep" and spot and q.gain(p) > 0)
        if auto or start["move"] == "keep":
            p, source = start["p"], start["source"]
        self.final = {
            "buy": buy,
            "p": p,
            "source": source,
            "available": self.available,
            "cases": 110 + 30 * buy,
            "cut": start["cut"],
        }
        return self.final

    def feedback(self, at):
        # Only the dated seller posting, including a refusal, can update trust.
        if (
            not self.final
            or at <= self.q.lock
            or not self.order
            or at < self.order.received
        ):
            raise ValueError("Need a locked release and an observed posting")
        q = self.q
        final = self.current()
        correct = None
        if final:
            correct = (final["status"] == "yes") == bool(self.order.posted)
            self.accuracy[q.owner] = 0.86 if correct else 0.68
        helped = bool(
            correct
            and final["received"] <= self.start["cut"]
            and self.items[final["id"]].question
        )
        self.previous = gap(q)
        if self.start["sent"]:
            self.memory.remember(self.previous, helped)
        return {
            "book": self.order.id,
            "posted": self.order.posted,
            "decision_source": self.final["source"],
            "report": final["id"] if final else None,
            "agrees": correct,
            "accuracy": self.accuracy.get(q.owner, 0.78),
            "retry": self.memory.retry(self.previous),
        }
