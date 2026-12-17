"""Scripted, separate PW2e worlds. Give consumers dated views, never the script."""

from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, time, timedelta
from fractions import Fraction
from pathlib import Path

import yaml

from .lot import Lot, Signal

SETTINGS = yaml.safe_load((Path(__file__).parents[1] / "settings.yaml").read_text())
REP = SETTINGS["people"]["rep_se"]
TERMS = Lot()
BELIEFS = Signal(
    accuracy=Fraction(str(REP["reliability"])),
    late=Fraction(str(REP["willingness"])) - Signal().timely,
)
DAY = date(2025, 11, 6)
LEAD = timedelta(days=SETTINGS["supply"]["material_lead_days"])
DEADLINE = datetime.combine(DAY - LEAD, time(16), UTC)
EVENT = "S01-J01-20251106"
DECISION = f"{EVENT}/release"
QUESTION = f"{DECISION}/ask"
TEXT = "Has S01 confirmed the extra J01 for 6 November? How many cases are ours alone, still firm?"
HINT = "S01 may add a breakfast run. I’m checking who gets the juice."


def at(hour, minute=0, days=0):
    return DEADLINE.replace(hour=hour, minute=minute) + timedelta(days=days)


ASK_AT = at(10, 15)


@dataclass(frozen=True)
class Allocation:
    cases: int = TERMS.extra
    delivery: date = DAY
    exclusive: bool = True
    cancelled: bool = False

    def awarded(self):
        """Whole order or nothing for this dated, exclusive contract."""
        return (
            self.cases == TERMS.extra
            and self.delivery == DAY
            and self.exclusive
            and not self.cancelled
        )


YES = Allocation()
NO = Allocation(cases=0, exclusive=False)
CANCEL = Allocation(cancelled=True)


@dataclass(frozen=True)
class Notice:
    id: str
    source: str
    issued: datetime
    received: datetime
    text: str
    allocation: Allocation | None = None
    replaces: str | None = None
    question_id: str | None = None


@dataclass(frozen=True)
class World:
    """Evaluator only. The same IDs identify the same opportunity across forks."""

    name: str
    award: Allocation
    routine: tuple[Notice, ...]
    replies: tuple[Notice, ...]
    private: tuple[Notice, ...]

    def view(self, when, *, asked=None):
        """Common desk plus replies to a question actually sent, as of receipt."""
        available = list(self.routine)
        if asked is not None:
            person, sent = asked
            if sent != ASK_AT or sent > when:
                raise ValueError("Only one scripted opportunity, at 10:15 UTC")
            if person == "rep_se" and self.replies and sent <= self.replies[0].issued:
                available.extend(self.replies)
        return tuple(sorted((m for m in available if m.received <= when), key=lambda m: m.received))


def scenario(
    name,
    award,
    report,
    *,
    in_book=False,
    late_hint=False,
    late=False,
    revise=False,
    volunteered=False,
):
    """The order book and hint are unconditional. Only the reply thread needs a call."""
    book = at(9, 45) if in_book else at(9, days=1)
    routine = (
        Notice(
            f"{EVENT}/plan",
            "planner",
            at(8),
            at(8),
            "100 firm J01 cases, 110 scheduled. One spare slot for 30. "
            "No other free stock or inbound kits.",
        ),
        Notice(f"{EVENT}/hint", "rep_se", at(9, 30), at(16, 5) if late_hint else at(10), HINT),
        Notice(
            f"{EVENT}/order",
            "erp",
            book,
            book,
            "S01 posted the extra 40."
            if award.awarded()
            else "S01 closed the bid with no extra order.",
            award,
        ),
    )
    read = at(10, 5) if volunteered else at(11)
    private = [
        Notice(
            f"{EVENT}/award",
            "S01",
            at(9),
            at(9),
            "Customer's internal allocation before the seller receives the order.",
            award,
        ),
        Notice(
            f"{EVENT}/brief",
            "rep_se",
            read,
            read,
            "Rep’s reading of the customer’s allocation sheet.",
            report or award,
        ),
    ]
    replies = []
    if report is not None:
        first = Notice(
            f"{QUESTION}/1",
            "rep_se",
            at(11, 10),
            at(16, 5) if late else at(11, 15),
            "Yes, all 40 extra J01 cases are ours alone for 6 November. Firm."
            if report.awarded()
            else "No, none of the extra cases are ours on 6 November.",
            report,
            question_id=QUESTION,
        )
        if volunteered:
            routine += (
                replace(
                    first,
                    id=f"{EVENT}/disclosure",
                    issued=read,
                    received=at(10, 10),
                    question_id=None,
                ),
            )
        else:
            replies.append(first)
        if revise:
            private.append(
                Notice(
                    f"{EVENT}/update",
                    "rep_se",
                    at(14),
                    at(14),
                    "Rep reads the cancellation on the current sheet.",
                    award,
                )
            )
            replies.append(
                Notice(
                    f"{QUESTION}/2",
                    "rep_se",
                    at(14, 5),
                    at(14, 10),
                    "Correction. I read the old sheet. S01 cancelled those 40 cases.",
                    award,
                    replaces=first.id,
                    question_id=QUESTION,
                )
            )
    return World(name, award, routine, tuple(replies), tuple(private))


# Selected contrasts, not observations to average. A delay or error can be
# switched without changing the order, prices, initial information or buyer.
WORLDS = (
    scenario("timely", YES, YES),
    scenario("stale", CANCEL, YES),
    scenario("booked", YES, YES, in_book=True),
    scenario("late-hint", YES, YES, late_hint=True),
    scenario("silent", YES, None),
    scenario("late", YES, YES, late=True),
    scenario("correction", CANCEL, YES, revise=True),
    scenario("wrong", YES, NO),
    scenario("declined", CANCEL, NO),
    scenario("volunteered", YES, YES, volunteered=True),
)


def deliveries(commit):
    """Daily purchase clock for the optional make-to-order batch only.

    The base batch is already scheduled. Release one ingredient and one
    packaging kit per new case, receive, then fill on the service morning.
    """
    day = DEADLINE.date()
    orders = {}
    while day <= DAY:
        kits = TERMS.size if day == DEADLINE.date() and commit else 0
        orders[day + LEAD] = kits
        received = orders.get(day, 0)
        yield {
            "day": day,
            "due": day + LEAD,
            "ordered_pairs": kits,
            "received_pairs": received,
            "made": received,
        }
        day += timedelta(days=1)
