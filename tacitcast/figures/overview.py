"""The cover: the TacitCast loop at a glance.

A person's request enters as a short stem through reading the company's
systems, and the decision leaves to that person. Eight steps run one way round
the claim record, and every claim passes through the record. Review misses
names a need when context is missing. Some results act straight back on the
forecast and the plan without the review. The evaluator stays outside. Each
step names the detailed components it covers, so the detailed figure reads as
its close-up. Previews use a compact drawing: titles only, at a larger size.
"""

import math
from collections import Counter
from typing import NamedTuple

from .architecture import PARTS
from .diagram import actors, arrow, key, label, span, store
from .svg import Canvas
from .text import balance, wrap


class Step(NamedTuple):
    n: int
    title: str
    detail: str
    actors: tuple
    members: tuple


STEPS = {
    "request": Step(1, "Work request", "What to forecast or buy", ("person",), ("task", "bid")),
    "check": Step(2, "Read and check", "Company systems", (), ("systems", "checks")),
    "forecast": Step(3, "Forecast", "From history and claims", ("forecast",),
                     ("model", "paths", "belief", "weekly")),
    "decide": Step(4, "Decide", "Keep, buy or plan", (), ("decide", "release", "plan", "dispatch")),
    "score": Step(5, "Score past forecasts", "Against what came in", (), ("backtest", "verify", "book")),
    "review": Step(6, "Review misses", "Which need context?", ("model",), ("miss",)),
    "need": Step(7, "Name the need", "Look up who knows it", (), ("need", "directory", "gap")),
    "listen": Step(8, "Listen or ask", "Ask only if worth it", ("person", "model"),
                   ("search", "read", "price", "ask", "owner", "assistant")),
    "keep": Step(9, "Read and keep", "Dates, units, sizes", (), ("fields",)),
    "apply": Step(10, "Apply to the forecast", "Repair inputs, adjust dates", (), ("executor",)),
}
RECORD = Step(0, "Claim record", "Who said what, and when", (), ("record",))
# Results the loop scores act directly, without the review: none of them retrains a model.
EXPLAINED = "Straight back from the results"
EFFECTS = (
    "Actuals withdraw a contradicted report",
    "Past errors set the plan's buffers",
    "Order book sets trust for the next bid",
)
RETURN = ("memory",)
# Outside the ring: the evaluator. Evidence handed over is a comparison, not a step.
EVALUATOR = ("score", "paired", "cost")
SUPPLIED = ("supplied", "extract", "gift")
NOTE = ("Outside the loop", "The studies score held-out outcomes and rerun decisions with and without "
        "a fact or reply. Within a run, these scores never feed back.")
GROUPS = {**{k: s.members for k, s in STEPS.items()}, "record": RECORD.members, "evaluator": EVALUATOR}
INTERACTION = "Listen or ask"
MISSING = "Missing context"
UNRESOLVED = "Unresolved"
DECISION = ("Decision to the", "person who asked")
TITLE = "The TacitCast loop"
DESCRIPTION = (
    "1 A person requests work. 2 The loop reads and checks the company's systems, 3 forecasts and "
    "4 decides, and the decision goes back to the person. Round the claim record it then 5 scores past "
    "forecasts against what came in and 6 reviews the misses. A miss that needs context leads to "
    "7 naming the need and who knows it, 8 listening to that person's assistant or asking when it is "
    "worth it, 9 reading dates, units and sizes and keeping the claim with its source and dates, and "
    "10 applying it to the forecast. What the record leaves unresolved names the next need. Straight back "
    "from the results, without the review, actuals withdraw a contradicted report, past errors set the "
    "plan's buffers, and the order book sets trust for the next bid. The studies' held-out scores and "
    "replays stay outside the loop and never feed back within a run. Separate studies tested different "
    "parts; no study ran the whole loop."
)


# Where each detailed component sits on the cover.
MAP = (
    *((f"{s.n}", s.title + (" and who knows it" if k == "need" else ""), s.members)
      for k, s in STEPS.items()),
    ("Centre", RECORD.title, RECORD.members),
    ("Dashed, from 5", EXPLAINED, RETURN),
    ("Outside", "Evaluator", EVALUATOR),
    ("Not drawn", "Evidence handed over, a comparison", SUPPLIED),
)


def mapping():
    """The cover's steps against the detailed components, each component once."""
    if Counter(m for *_, group in MAP for m in group) != Counter(PARTS.keys()):
        raise ValueError("Each component must appear in exactly one row of the cover's map")
    lines = ["| On the cover | Step | Detailed components |", "| --- | --- | --- |"]
    for where, step, group in MAP:
        lines.append(f"| {where} | {step} | {', '.join(PARTS[m].title for m in group)} |")
    return "\n".join(lines)


def badge(c, x, y, n, size):
    """The step number on the box's top-left corner."""
    c.circle(x, y, size * 0.8, fill="paper", stroke="ink", width=1.3)
    c.text(x, y + size * 0.36, str(n), ("sans-bold", size), anchor="middle")


def node(c, k, cx, cy, half, h, *, title=17, detail=14, icon=19, compact=False):
    """One step: its number, who acts, a title and, unless compact, one line on what it does."""
    s = STEPS[k]
    x, y, w = cx - half, cy - h / 2, half * 2
    c.add(f'<g data-stage="{k}">')
    c.rect(x, y, w, h, r=8, fill="mark2" if k == "listen" else "paper", stroke="ink", width=1.6)
    if k == "forecast":
        c.rect(x+4, y+4, w-8, h-8, r=5, stroke="ink3")
    font, small = ("sans-bold", title), ("sans", detail)
    width = c.measure(s.title, font) + span(c, s.actors, icon)
    used = [(s.title, width)] + ([] if compact else [(s.detail, c.measure(s.detail, small))])
    for text, size in used:
        if size > w - 14:
            raise ValueError(f"{text!r} is too wide for its box")
    baseline = cy + title * 0.36 if compact else cy - 1
    start = actors(c, s.actors, cx - width / 2, baseline - title * 0.36, icon)
    c.text(start, baseline, s.title, font)
    if not compact:
        # Grey on the dark theme's yellow falls below 4.5:1, so text on yellow stays in ink.
        c.text(cx, baseline + detail + 5, s.detail, small, fill="ink" if k == "listen" else "ink2",
               anchor="middle")
    badge(c, x + 2, y + 1, s.n, 12 if title > 15 else 11)
    c.add("</g>")


def record(c, cx, cy, w, h, size):
    c.add('<g data-stage="record">')
    store(c, cx - w / 2, cy - h / 2, w, h, record=True)
    c.text(cx, cy + 5, RECORD.title, ("serif-semibold", size), fill="paper", anchor="middle")
    c.text(cx, cy + 5 + size * 0.85, RECORD.detail, ("sans", round(size * 0.6)), fill="paper",
           anchor="middle")
    c.add("</g>")


def note(c, x, y, w, *, size=14, leading=18, bottom=None):
    """The evaluator, dashed as in the detailed figure, outside the ring. Give `bottom` to align it."""
    head, body = NOTE
    rows = wrap(body, "sans", size, w - 24)
    if bottom is not None:
        y = bottom - 34 - leading * len(rows)
    c.add('<g data-stage="evaluator">')
    c.rect(x, y, w, 34 + leading * len(rows), r=8, fill="paper", stroke="ink2", width=1.4, dash="5 4")
    c.text(x + 12, y + 23, head, ("sans-bold", size))
    c.lines(x + 12, y + 23 + leading, rows, ("sans", size), fill="ink2", leading=leading)
    c.add("</g>")
    return y + 34 + leading * len(rows)


def explained(c, x, y, *, size=14, leading=17, anchor="middle", width=None, above=False, compact=False):
    """The label on the direct return, with the effects it stands for.

    With `above`, the heading sits on the dashed line at y and the effects stack
    over it. Wrapped effects are set apart by a small gap. Compact drawings keep the heading only.
    """
    rows = [] if compact else [
        (row, 0 if i or not width else (j and 4)) for j, effect in enumerate(EFFECTS)
        for i, row in enumerate(balance(effect, "sans", size, width) if width else [effect])]
    c.add('<g data-label="explained">')
    if above:
        label(c, x, y, EXPLAINED, ("sans-bold", size))
        y -= 20 + leading * len(rows) + sum(gap for _, gap in rows)
    else:
        text = EXPLAINED if compact else EXPLAINED + ":"
        heading = balance(text, "sans-bold", size, width) if width else [text]
        c.lines(x, y, heading, ("sans-bold", size), fill="ink2", leading=leading, anchor=anchor)
        y += leading * (len(heading) - 1)
    for row, gap in rows:
        y += leading + gap
        c.text(x, y, row, ("sans", size), fill="ink2", anchor=anchor)
    c.add("</g>")
    return y


def rim(cx, cy, w, h, x, *, top):
    """Where a vertical at x meets the record's top or bottom ellipse."""
    r = w / 2
    lift = 9 * math.sqrt(max(0.0, 1 - ((x - cx) / r) ** 2))
    return cy - h / 2 + 9 - lift if top else cy + h / 2 - 9 + lift


def junction(c, x, y):
    """Where the direct return splits for the forecast and the plan."""
    c.circle(x, y, 3.2, fill="ink2")


RING = 2.8


def ring(c, *points):
    """The main path, drawn heavier than the stem, the exit and the returns."""
    arrow(c, *points, weight=RING)


def exit_to_person(c, x, y, size=22):
    """The decision leaves to the person who asked: a person mark, not a step."""
    actors(c, ("person",), x - size / 2, y, size)


# Wide: five columns. The ring takes the right four, an octagon round the record.
HALF = 88
COLUMNS = (116, 318, 520, 722, 924)
ROWS = (159, 269, 379, 489)
# Compact drawings have no detail line, so their rows sit closer.
COMPACT_STEP = 96


def wide(c, top=0, *, compact=False):
    """The steps and their returns, without the title or the key."""
    step = COMPACT_STEP if compact else ROWS[1] - ROWS[0]
    X, (r0, r1, r2, r3) = COLUMNS, (ROWS[0] + top + i * step for i in range(4))
    h = 48 if compact else 60
    t, b = h / 2, HALF
    place = {
        "request": (X[0], r2), "check": (X[0], r1), "forecast": (X[1], r1), "decide": (X[2], r0),
        "score": (X[3], r0), "review": (X[4], r1), "need": (X[4], r2), "listen": (X[3], r3),
        "keep": (X[2], r3), "apply": (X[1], r2),
    }
    for k, (x, y) in place.items():
        node(c, k, x, y, HALF, h, icon=22 if compact else 19, compact=compact)
    rx, ry = 621, r2 - 25
    record(c, rx, ry, 220, 96, 23)
    # The request enters as a stem running the same way round, and the decision leaves.
    arrow(c, (X[0], r2-t), (X[0], r1+t))
    arrow(c, (X[0]+b, r1), (X[1]-b, r1))
    arrow(c, (X[2], r0-t), (X[2], r0-t-19))
    exit_to_person(c, X[2], r0-t-32)
    c.text(X[2] + 18, r0-t-26, " ".join(DECISION), "small", fill="ink2")
    # One way round.
    ring(c, (X[1], r1-t), (X[1], r0), (X[2]-b, r0))
    ring(c, (X[2]+b, r0), (X[3]-b, r0))
    ring(c, (X[3]+b, r0), (X[4], r0), (X[4], r1-t))
    ring(c, (X[4], r1+t), (X[4], r2-t))
    c.text(X[4] - 12, (r1 + r2) / 2 + 5, MISSING, "small", fill="ink2", anchor="end")
    ring(c, (X[4], r2+t), (X[4], r3), (X[3]+b, r3))
    ring(c, (X[3]-b, r3), (X[2]+b, r3))
    # Every claim passes through the record on its way to the forecast.
    ring(c, (560, r3-t), (560, rim(rx, ry, 220, 96, 560, top=False)))
    ring(c, (rx-110, r2), (X[1]+b, r2))
    ring(c, (X[1], r2-t), (X[1], r1+t))
    # What the record leaves unresolved names the next need.
    arrow(c, (rx+110, r2), (X[4]-b, r2))
    c.text((rx+110+X[4]-b)/2, r2-8, UNRESOLVED, "small", fill="ink2", anchor="middle")
    # Straight back from the results to the forecast and the plan, without the review.
    y, drop, branch = r1, X[3] + 48, X[2] - 40
    arrow(c, (drop, r0+t), (drop, y), (X[1]+b, y), feedback=True)
    arrow(c, (branch, y), (branch, r0+t), feedback=True)
    junction(c, branch, y)
    explained(c, (drop+branch)/2, y+5, leading=16, above=True, compact=compact)
    if compact:
        return r3 + t
    # Under the closing arc, where the ring leaves room.
    end = note(c, 28, 0, X[2]-b-28-24, size=13, leading=17, bottom=r3+t)
    return max(r3 + t, end)


def portrait(c, width=400, top=120, *, post=False):
    """The same steps and returns in two columns, for phones and the portrait post.

    The stem comes down the left column into the forecast. The ring runs down
    the right edge and up the left, round a record across the middle, and the
    direct return climbs the gap between the columns. The post is compact.
    """
    m, g, h = (20, 56, 56) if post else (12, 32, 54)
    title, detail, icon = (23, 15, 25) if post else (15, 13, 17)
    half = (width - 2 * m - g) / 4
    L, R, mid, t = m + half, width - m - half, width / 2, h / 2
    gaps = (90, 90, 100, 92, 98, 98, 92) if post else (86, 86, 110, 122, 103, 103, 95)
    rows = [top + 8 + t]
    for step in gaps:
        rows.append(rows[-1] + step)
    ra, rb, r1, r2, r3, band, r5, r6 = rows
    place = {
        "request": (L, ra), "check": (L, rb), "forecast": (L, r1), "decide": (R, r1),
        "score": (R, r2), "review": (R, r3), "apply": (L, r3), "keep": (L, r5),
        "listen": (L, r6), "need": (R, r6),
    }
    for k, (x, y) in place.items():
        node(c, k, x, y, half, h, title=title, detail=detail, icon=icon, compact=post)
    tall = 86 if post else 78
    wide_ = min(2 * half - 6, 2.4 * tall)
    record(c, mid, band, wide_, tall, 24 if post else 20)
    left, right, font = m + 26, width - m - 26, ("sans", detail)
    # The request comes down the left column, and the decision leaves up the right.
    arrow(c, (L, ra+t), (L, rb-t))
    arrow(c, (L, rb+t), (L, r1-t))
    person = rb + 4
    arrow(c, (R, r1-t), (R, person+15))
    exit_to_person(c, R, person, 24 if post else 22)
    c.lines(R, person - 20 - (detail + 3), DECISION, font, fill="ink2", leading=detail + 3, anchor="middle")
    # One way round: down the right edge, up the left.
    ring(c, (L+half, r1), (R-half, r1))
    ring(c, (right, r1+t), (right, r2-t))
    ring(c, (right, r2+t), (right, r3-t))
    ring(c, (right, r3+t), (right, r6-t))
    c.text(right - 12, r3 + t + 24, MISSING, font, fill="ink2", anchor="end")
    ring(c, (R-half, r6), (L+half, r6))
    ring(c, (left, r6-t), (left, r5+t))
    ring(c, (left, r3-t), (left, r1+t))
    # Every claim passes through the record on its way to the forecast.
    inner = max(L + half * 0.45, mid - wide_ / 2 + 30)
    ring(c, (inner, r5-t), (inner, rim(mid, band, wide_, tall, inner, top=False)))
    ring(c, (inner, rim(mid, band, wide_, tall, inner, top=True)), (inner, r3+t))
    # What the record leaves unresolved names the next need.
    out = min(R - half * 0.45, mid + wide_ / 2 - 30)
    arrow(c, (out, rim(mid, band, wide_, tall, out, top=False)), (out, r6-t))
    c.text(out + 12, (band + tall / 2 + r6 - t) / 2 + 5, UNRESOLVED, font, fill="ink2")
    # Straight back from the results: up between the columns to the forecast and the plan.
    bar = r1 + t + 16
    arrow(c, (R-half, r2), (mid, r2), (mid, bar), (L+half*0.55, bar), (L+half*0.55, r1+t),
          feedback=True)
    arrow(c, (mid, bar), (R-half*0.55, bar), (R-half*0.55, r1+t), feedback=True)
    junction(c, mid, bar)
    # Set against the dashed climb, so it names that line and not the lane beside it.
    explained(c, mid - 12, bar + 24, size=detail, leading=detail + 3, anchor="end",
              width=mid - left - 36, compact=post)
    if post:
        return r6 + t
    return note(c, m, r6 + t + 22, width - 2 * m, size=detail, leading=detail + 5)


def even(height):
    """Whole, even heights keep 1.5x renders free of a half-pixel row."""
    return 2 * math.ceil(height / 2)


def draw(theme="light", layout="wide"):
    if layout == "narrow":
        c = Canvas(400, 0, theme, title=TITLE, desc=DESCRIPTION)
        c.text(14, 33, TITLE, ("serif-semibold", 25))
        key(c, 62, narrow=True)
        c.line(14, 122, 386, 122, stroke="rule")
        c.height = even(portrait(c, 400, top=122) + 14)
    else:
        c = Canvas(1040, 0, theme, title=TITLE, desc=DESCRIPTION)
        c.text(30, 42, TITLE, ("serif-semibold", 27))
        key(c, 37, right=1010)
        c.line(30, 62, 1010, 62, stroke="rule")
        c.height = even(wide(c) + 22)
    c.body.insert(0, f'<rect width="100%" height="100%" fill="{c.color("paper")}"/>')
    return c.render()
