"""Readings of the two scored tables, made after the one locked scoring. None of them was a frozen comparison.

    python -m public.pwd4.after      # rewrites results/final/after.json

Everything here is arithmetic on `results/development.json` and `results/final/locked.json`: no model runs and no
task is opened. The frozen comparisons are in `locked.json` itself. These readings were chosen after the scores were
known, so they describe the result and do not test anything.

Shares are in points: 100 points is the supplied stack's whole gain over TimesFM on that set.
"""

import json
from pathlib import Path

RESULTS = Path(__file__).with_name("results")
DEVELOPMENT, LOCKED, DEST = RESULTS / "development.json", RESULTS / "final" / "locked.json", RESULTS / "final" / "after.json"
MAIN = ("strict-r7:zero", "strict-r7:asked2", "own-r7:zero", "own-r7:asked2", "true-r7:zero", "pooled-r7:zero", "pooled-r7:asked2")
PRIMARY = "strict-r7"
# What the primary arm loses when one part is switched off, and what it gains from a variant that is not the default.
PARTS = {
    "the vote among texts": "no-votes",
    "a second text before a single text's claim is applied": "one-text",
    "the check that a text is about this series": "no-subject",
    "the check of a past claim against the readings": "no-history",
    "the rule for events that happen once": "no-one-off",
    "the readings as tie-breaker between past claims": "no-arbiter",
    "the assistant's own resolved date as a hint": "no-hint",
}
VARIANTS = {
    "two texts needed before readings are called faulty": "two-for-faults",
    "a seasonal fill for mended readings": "season",
    "a wider band for what counts as unusual": "rare20",
}
PEOPLE = {"careful": "", "silent on 30% of questions": "-silent", "careless (the cheap model)": "-careless", "confused (20% from look-alike papers)": "-confused"}
ASSISTANTS = {"plain": "", "terse": "-terse", "eager": "-eager", "other model family": "-other"}
# Written in the session log before the freeze commit, which is outside this repository: a reader has our word for the order.
PREDICTIONS = [
    ("own texts, no question", "own-r7:zero", 55, 40, 70),
    ("own texts, after asking", "own-r7:asked2", 85, 65, 100),
    ("strict stream, no question", "strict-r7:zero", 53, 38, 68),
    ("strict stream, after asking", "strict-r7:asked2", 78, 60, 95),
    ("true texts, no question", "true-r7:zero", 65, 50, 80),
    ("PWD3's listener, refitted", "pwd3_listener_refit:stopped", 22, 10, 32),
]
# The session's reading of each trace, in its own words. These are judgements, not counts.
READINGS = {
    "task_57": "Two of the person's own texts describe a steady slowing that ends at rest. It was filed as a stop from the first forecast reading. A third text, which says the speed stays well above zero for the next 100 seconds, named no kind and no start, and the record took its length to complete the stop. A drop to zero was applied to every reading. The person denied it when asked.",
    "task_108": "The texts say flow falls to forty percent, and one calls the road sealed off. The vote went to a stop. The person corrected it to forty percent, which is the reference change and is itself worse than TimesFM on this task.",
    "task_46": "The person's own texts state a stretch of inflated readings, and the record mended 33 of 156 daily readings. The mended history forecasts worse than the raw one. The supplied reader changed nothing on this task.",
    "task_131": "One text's claim that three days of readings were faulty was applied on that text's word alone. The person denied it when asked.",
    "task_51": "Two stated stretches of faulty readings were mended, as the supplied stack does. For both, the mended history forecasts worse than the raw one.",
    "task_79": "Three texts describe consumption easing back to normal over a day. It was filed as half the usual level for that day. The person denied it when asked.",
    "task_55": "Two texts gave different stretches of faulty readings and the person chose one: 120 of 264 hourly readings. The mended history forecasts worse than the raw one. The supplied stack is also worse than TimesFM on this task.",
    "task_138": "The record had applied five times the usual level for three hours. Asked to check, the person answered no and then restated the same claim in other words. The relayed answer changed the kind, and the record reopened the event as lacking a size.",
    "task_65": "From round 4 on, a claim with a start and no end runs to the end of the forecast, so it was complete enough to ask about. The person said sales return to the normal 45 to 55 units. The lower end, 45, was applied as a level for 100 days.",
    "task_59": "A change the record had applied was denied by the person.",
    "task_206": "One look-alike text's claim was applied in the pile and in the pooled search; the strict stream does not hold that text.",
}


def read(path):
    return json.loads(path.read_text())


def points(x):
    return round(100 * x, 2)


class Table:
    def __init__(self, path):
        self.data = read(path)
        self.rows = self.data["per_task"]
        self.base = [r["timesfm"] for r in self.rows]
        self.top = sum(b - r["supplied_stack"] for b, r in zip(self.base, self.rows, strict=True))

    def gains(self, arm):
        return [b - r[arm] for b, r in zip(self.base, self.rows, strict=True)]

    def share(self, arm):
        return self.data["arms"][arm]["share_of_stack_gain"] if arm in self.data["arms"] else None

    def spread(self, arm):
        """How far one task or one block can move the share, and how the net gain splits into gains and losses."""
        g = self.gains(arm)
        s = [b - r["supplied_stack"] for b, r in zip(self.base, self.rows, strict=True)]
        total, whole = sum(g), sum(s)
        tasks = [(total - x) / (whole - y) for x, y in zip(g, s, strict=True)]
        blocks = {}
        for r, x, y in zip(self.rows, g, s, strict=True):
            a, b = blocks.get(json.dumps(r["block"]), (0.0, 0.0))
            blocks[json.dumps(r["block"])] = (a + x, b + y)
        apart = [(total - x) / (whole - y) for x, y in blocks.values()]
        ranked = sorted(g, reverse=True)
        return {
            "share": points(total / whole),
            "without_any_one_task": [points(min(tasks)), points(max(tasks))],
            "without_any_one_block": [points(min(apart)), points(max(apart))],
            "gains": points(sum(x for x in g if x > 0) / whole),
            "losses": points(sum(x for x in g if x < 0) / whole),
            "tasks_changed": sum(abs(x) > 1e-9 for x in g),
            "tasks_better": sum(x > 1e-9 for x in g),
            "tasks_worse": sum(x < -1e-9 for x in g),
            "tasks_worse_by_a_point_or_more": sum(100 * x / whole <= -1 for x in g),
            "largest_task_as_share_of_net_gain": round(ranked[0] / total, 3),
            "largest_three_tasks_as_share_of_net_gain": round(sum(ranked[:3]) / total, 3),
        }

    def moved(self, before, after, least=0.0):
        """The tasks whose score differs between two arms, in points of the stack's gain; positive is better."""
        a, b = self.gains(before), self.gains(after)
        rows = [(r["id"], points((y - x) / self.top)) for r, x, y in zip(self.rows, a, b, strict=True) if abs(y - x) > 1e-9]
        rows = [(i, p) for i, p in rows if abs(p) >= least]
        return {"points": points((sum(b) - sum(a)) / self.top), "tasks": [list(x) for x in sorted(rows, key=lambda x: x[1])]}


def rounds(table):
    out = {}
    for r in range(1, 7):
        step = {}
        for stage in ("zero", "asked2"):
            a, b = f"own-r{r}:{stage}", f"own-r{r + 1}:{stage}"
            if a in table.rows[0] and b in table.rows[0]:
                step[stage] = table.moved(a, b)
        out[f"round {r} to round {r + 1}"] = step
    return out


def parts(table):
    full = table.share(f"{PRIMARY}:zero")
    off = {name: points(full - table.share(f"{PRIMARY}-{arm}:zero")) for name, arm in PARTS.items()}
    on = {name: points(table.share(f"{PRIMARY}-{arm}:zero") - full) for name, arm in VARIANTS.items()}
    return {"worth_of_each_part": off, "gain_from_each_variant": on}


def cast(table, names):
    out = {}
    for name, suffix in names.items():
        zero, asked = table.share(f"{PRIMARY}{suffix}:zero"), table.share(f"{PRIMARY}{suffix}:asked2")
        if asked is not None:
            out[name] = {"no_question": points(zero), "after_asking": points(asked)}
    return out


def harms(table):
    def below(arm):
        rows = [(r["id"], points(x / table.top)) for r, x in zip(table.rows, table.gains(arm), strict=True) if 100 * x / table.top <= -1]
        return [{"task": i, "points": p, "reading": READINGS[i]} for i, p in sorted(rows, key=lambda x: x[1])]

    asked = table.moved(f"{PRIMARY}:zero", f"{PRIMARY}:asked2")["tasks"]
    return {
        "worse_than_timesfm_with_no_question": below(f"{PRIMARY}:zero"),
        "worse_than_timesfm_after_asking": below(f"{PRIMARY}:asked2"),
        "asking_made_worse": [{"task": i, "points": p, "reading": READINGS[i]} for i, p in asked if p <= -1],
        "asking_made_better": {"tasks": sum(p >= 1 for _, p in asked), "points": round(sum(p for _, p in asked if p >= 1), 2)},
    }


def build():
    dev, locked = Table(DEVELOPMENT), Table(LOCKED)
    told = []
    for what, arm, mid, low, high in PREDICTIONS:
        got = points(locked.share(arm))
        told.append({"what": what, "arm": arm, "predicted": mid, "range": [low, high], "locked": got, "inside": low <= got <= high})
    asked = locked.data["counts"][PRIMARY]["questions_per_task"]
    told.append({"what": "questions a task", "arm": PRIMARY, "predicted": None, "range": [1.0, 1.3], "locked": round(asked, 2), "inside": 1.0 <= asked <= 1.3})
    return {
        "note": "Read after the one locked scoring. Not frozen comparisons: they describe the result and test nothing.",
        "unit": "points: 100 is the supplied stack's whole gain over TimesFM on that set",
        "predictions": {"written": "in the session log, before the freeze commit; the log is not in this repository", "rows": told},
        "spread": {
            "development": {arm: dev.spread(arm) for arm in MAIN},
            "locked": {arm: locked.spread(arm) for arm in MAIN},
        },
        "rounds_own_texts": {"development": rounds(dev), "locked": rounds(locked)},
        "parts_primary_world_no_question": {"development": parts(dev), "locked": parts(locked)},
        "people_primary_world": {"development": cast(dev, PEOPLE), "locked": cast(locked, PEOPLE)},
        "assistants_primary_world_locked": cast(locked, ASSISTANTS),
        "largest_single_task_effects_locked": harms(locked),
    }


if __name__ == "__main__":
    DEST.write_text(json.dumps(build(), indent=1) + "\n")
    print(DEST)
