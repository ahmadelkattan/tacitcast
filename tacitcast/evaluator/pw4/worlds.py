"""Private harness. Fork the PW2e worlds by a fixed Cartesian rule."""

from dataclasses import dataclass, replace
from datetime import timedelta
from pathlib import Path

import yaml

from company.commitment import (
    ASK_AT,
    CANCEL,
    DAY,
    DEADLINE,
    EVENT,
    NO,
    WORLDS,
    YES,
    Notice,
    World,
    at,
    scenario,
)
from loop.pw4.prices import Quote

DIRECTORY = yaml.safe_load((Path(__file__).parents[2] / "chain.yaml").read_text())[
    "stages"
]
OWNER = DIRECTORY["retail"]["owners"]["South"]
COLUMNS = ("timely", "stale", "wrong", "declined", "late", "correction")
GROUPS = ("posted", "small", "after", "free", "scarce", "crowded")
ORIGINAL = {w.name: w for w in WORLDS}


@dataclass(frozen=True)
class Monday:
    world: World
    terms: Quote
    draw: float
    shift: timedelta

    def when(self, time):
        return (time + self.shift).isoformat()

    def identifier(self, key):
        return key.replace(EVENT, self.terms.event) if key else None


def monday(world, group="", column=0, week=0, draw=0.95, prior=0.50):
    # The original clock stays inside World.view. Translate every timestamp,
    # date and stable identifier together at the boundary, including receipts.
    shift = timedelta(days=7 * week)
    early = group in ("free", "scarce")
    q = Quote(
        (DAY + shift).isoformat(),
        (ASK_AT + shift).isoformat(),
        (DEADLINE + shift).isoformat(),
        (at(15, 45) + shift).isoformat(),
        OWNER,
        directory=DIRECTORY,
        extra=20 if group == "small" else 40,
        hint_prior=prior,
        early=early,
        contested=group == "scarce",
        orders=4 if group == "crowded" else 1,
    )
    routine = []
    for msg in world.routine:
        if msg.source == "erp" and (early or group == "posted"):
            when = at(15) if early else at(9, 45)
            msg = replace(msg, issued=when, received=when)
        if msg.id.endswith("/hint") and group == "after":
            msg = replace(msg, received=at(16, 5))
        if q.orders > 1 and msg.source == "planner":
            msg = replace(
                msg,
                text=msg.text + " S01 has four lines for Thursday: J01, J02, J03, J04.",
            )
        routine.append(msg)
    if q.contested:
        text = (
            "Unprotected slot released elsewhere."
            if column % 2 == 0
            else "Unprotected slot still available."
        )
        routine.append(
            Notice(EVENT + "/slot", "supplier", at(15, 30), at(15, 30), text)
        )
    if q.extra != 40:

        def resize(m):
            claim = m.allocation
            if claim and claim.cases:
                claim = replace(claim, cases=q.extra)
            return replace(m, text=m.text.replace("40", str(q.extra)), allocation=claim)

        routine = list(map(resize, routine))
        world = replace(
            world,
            award=replace(world.award, cases=q.extra)
            if world.award.cases
            else world.award,
            private=tuple(map(resize, world.private)),
            replies=tuple(map(resize, world.replies)),
        )
    return Monday(replace(world, routine=tuple(routine)), q, draw, shift)


def cases():
    rows = [(w.name, monday(w)) for w in WORLDS]
    for w in (
        scenario("volunteered-stale", CANCEL, YES, volunteered=True),
        scenario("volunteered-wrong", YES, NO, volunteered=True),
    ):
        rows.append((w.name, monday(w)))
    for g, group in enumerate(GROUPS):
        for j, name in enumerate(COLUMNS):
            # Hold disclosure fixed within a group, including true and stale yeses.
            draw = (0.03, 0.22, 0.38, 0.55, 0.72, 0.90)[g]
            rows.append(
                (group + "-" + name, monday(ORIGINAL[name], group, j, draw=draw))
            )
    for i, (name, first) in enumerate(rows):
        fork = ("timely", "timely", "stale", "declined", "wrong", "timely")[
            (i + i // 12) % 6
        ]
        draw = (0.95, 0.85, 0.68, 0.38, 0.21, 0.03)[(i // 6) % 6]
        second = monday(
            ORIGINAL[fork], week=1, draw=draw, prior=0.50 if (i + i // 6) % 2 else 0.40
        )
        yield name, (first, second)


def allocated(claim):
    # PW2e's Allocation.awarded hardcodes 40 and 6 November.
    return claim.cases if claim.exclusive and not claim.cancelled else 0
