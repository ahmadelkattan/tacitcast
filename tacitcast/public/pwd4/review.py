"""Counts the cold review asked for, made after the one locked scoring. None of them was a frozen comparison.

    python -m public.pwd4.review     # rewrites results/final/review.json

Four readers who had not seen the session's reasoning read the work as a forecasting researcher, an agents
researcher, an engineer and a sceptic. This file holds each count they asked for that no other result file
held. It reads the two scored tables, the frozen list of comparisons, the run traces, the detached inputs of
both task sets and the recorded replies. No model runs. Everything here was chosen after the scores were
known, so it describes the result and tests nothing.

Evaluator side: it reads which texts are a task's true ones. The loop never imports it.
"""

import json
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path

import numpy as np

from . import stream
from .io import parse, receipts

HERE = Path(__file__).parent
RESULTS = HERE / "results"
DEVELOPMENT, LOCKED, DEST = (RESULTS / "development.json", RESULTS / "final" / "locked.json", RESULTS / "final" / "review.json")
BUILD = Path("build/pwd4")
ROOTS = {"development": BUILD, "locked": BUILD / "final"}
POOL = Path("build/loop/pool.json")
DOCUMENT = HERE.parents[1] / "docs" / "loop-core.md"
EARLIER = "## PWD3. The listener before the write tool"  # the document's text from here on was written before PWD4
PRIMARY = "strict-r7"
PEOPLE = {"careful": "", "silent on 30% of questions": "-silent", "careless (the cheap model)": "-careless", "confused (20% from look-alike papers)": "-confused"}
ASSISTANTS = {"terse": "-terse", "eager": "-eager", "other model family": "-other"}
PARTS = ("no-votes", "one-text", "no-subject", "no-history", "no-one-off", "no-arbiter", "no-hint", "two-for-faults", "season", "rare20")
SEEDS = range(1, 51)  # fifty other seeds for the bootstrap; the published one is 1731


def read(path):
    return json.loads(Path(path).read_text())


def r2(x):
    return round(float(x), 2)


def plain(x):
    """Numbers as JSON takes them: counts of numpy comparisons are numpy integers."""
    if isinstance(x, np.integer | np.bool_):
        return int(x)
    if isinstance(x, np.floating):
        return float(x)
    raise TypeError(type(x).__name__)


class Table:
    """One scored table. Points are shares of the supplied stack's whole gain over TimesFM, times 100."""

    def __init__(self, path):
        self.data = read(path)
        self.rows = self.data["per_task"]
        self.ids = [r["id"] for r in self.rows]
        self.blocks = [tuple(r["block"]) for r in self.rows]
        self.base = self.col("timesfm")
        self.stack = self.col("supplied_stack")
        self.whole = float((self.base - self.stack).sum())

    def col(self, arm):
        return np.array([r.get(arm, np.nan) for r in self.rows], dtype=float)

    def points(self, x):
        return 100 * np.asarray(x, dtype=float) / self.whole

    def by_task(self, values, least=0.0):
        """(points, task) for every task a difference touches by at least `least` points, largest loss first."""
        p = self.points(values)
        return [[self.ids[i], r2(p[i])] for i in np.argsort(p) if abs(p[i]) > 1e-9 and abs(p[i]) >= least]

    def boot(self, base, arm, level=0.95, seed=1731):
        """The paired block bootstrap of `public.metrics.paired`, at any level and seed."""
        groups = {}
        for h, b, a in zip(self.blocks, base, arm, strict=True):
            groups.setdefault(h, []).append(b - a)
        sizes = np.array([len(g) for g in groups.values()])
        totals = np.array([sum(g) for g in groups.values()])
        draws = np.random.default_rng(seed).integers(len(groups), size=(10000, len(groups)))
        means = totals[draws].sum(1) / sizes[draws].sum(1)
        tail = (1 - level) / 2
        return [float(x) for x in np.quantile(means, [tail, 1 - tail])]

    def without(self, arm, leave):
        """The arm's share of the stack's gain, in points, with some tasks left out."""
        keep = np.array([i not in leave for i in self.ids])
        return r2(100 * (self.base - self.col(arm))[keep].sum() / (self.base - self.stack)[keep].sum())


def where_the_gain_is(t):
    """How few tasks and blocks hold the gain that every share is a share of."""
    gain = t.base - t.stack
    blocks = {}
    for b, g in zip(t.blocks, gain, strict=True):
        blocks[b] = blocks.get(b, 0.0) + g
    order = sorted(blocks, key=lambda b: -blocks[b])
    zero, asked = t.base - t.col(f"{PRIMARY}:zero"), t.base - t.col(f"{PRIMARY}:asked2")
    same = np.abs(gain) < 1e-12
    top = [i for i, b in zip(t.ids, t.blocks, strict=True) if b in order[:2]]
    return {
        "tasks": len(t.ids),
        "tasks_where_the_stack_changes_nothing": int(same.sum()),
        "tasks_where_the_stack_is_better": int((gain > 1e-12).sum()),
        "tasks_where_the_stack_is_worse": int((gain < -1e-12).sum()),
        "blocks": len(blocks),
        "blocks_where_the_stack_gains": sum(v > 1e-12 for v in blocks.values()),
        "blocks_where_the_stack_loses": sum(v < -1e-12 for v in blocks.values()),
        "distinct_timesfm_scores": len({round(x, 12) for x in t.base}),
        "largest_blocks_by_share_of_the_stack_gain": [
            {"block": list(b), "tasks": [i for i, x in zip(t.ids, t.blocks, strict=True) if x == b], "points": r2(100 * blocks[b] / t.whole)} for b in order[:4]
        ],
        "points_in_the_two_largest_blocks": r2(100 * sum(blocks[b] for b in order[:2]) / t.whole),
        "points_in_the_four_largest_blocks": r2(100 * sum(blocks[b] for b in order[:4]) / t.whole),
        "primary_without_the_two_largest_blocks": {"no_question": t.without(f"{PRIMARY}:zero", top), "after_asking": t.without(f"{PRIMARY}:asked2", top)},
        "primary_points_from_tasks_where_the_stack_changes_nothing": {"no_question": r2(t.points(zero[same].sum())), "after_asking": r2(t.points(asked[same].sum()))},
        "primary_points_in_its_own_largest_blocks": {"no_question": largest_blocks(t, zero), "after_asking": largest_blocks(t, asked)},
        "primary_with_any_one_block_left_out": {"no_question": one_block_out(t, f"{PRIMARY}:zero"), "after_asking": one_block_out(t, f"{PRIMARY}:asked2")},
    }


def largest_blocks(t, gain):
    """The points an arm's own gain puts in its two and three largest blocks."""
    blocks = {}
    for b, g in zip(t.blocks, t.points(gain), strict=True):
        blocks[b] = blocks.get(b, 0.0) + g
    top = sorted(blocks.values(), reverse=True)
    return {"two": r2(sum(top[:2])), "three": r2(sum(top[:3])), "blocks_with_a_gain": sum(v > 1e-9 for v in top), "blocks_with_a_loss": sum(v < -1e-9 for v in top)}


def one_block_out(t, arm):
    """The lowest and highest share an arm has when one block is left out."""
    shares = [t.without(arm, {i for i, x in zip(t.ids, t.blocks, strict=True) if x == b}) for b in sorted(set(t.blocks))]
    return [min(shares), max(shares)]


def named_before(t):
    """Locked tasks that the earlier text of the same document describes, with what each gives the headline."""
    text = DOCUMENT.read_text()
    old = text[text.index(EARLIER) :]
    named = sorted({f"task_{n}" for n in re.findall(r"[Tt]ask[ _](\d{1,3})\b", old)} & set(t.ids), key=lambda i: int(i[5:]))
    zero, asked = t.base - t.col(f"{PRIMARY}:zero"), t.base - t.col(f"{PRIMARY}:asked2")
    rows = []
    for name in named:
        i = t.ids.index(name)
        rows.append({
            "task": name, "block": list(t.blocks[i]), "timesfm": round(t.base[i], 4), "supplied_stack": round(t.stack[i], 4),
            "pwd3_listener_refitted": round(t.col("pwd3_listener_refit:stopped")[i], 4), "primary_no_question": round(t.col(f"{PRIMARY}:zero")[i], 4),
            "primary_after_asking": round(t.col(f"{PRIMARY}:asked2")[i], 4), "points_no_question": r2(t.points(zero[i])), "points_after_asking": r2(t.points(asked[i])),
            "primary_without_it": {"no_question": t.without(f"{PRIMARY}:zero", [name]), "after_asking": t.without(f"{PRIMARY}:asked2", [name])},
        })  # fmt: skip
    return {
        "note": "The session read the earlier reports before the check set was drawn. These locked tasks are described, with scores or stated values, in the PWD3 and PWD2 text of docs/loop-core.md.",
        "tasks": rows,
        "primary_without_all_of_them": {"no_question": t.without(f"{PRIMARY}:zero", named), "after_asking": t.without(f"{PRIMARY}:asked2", named)},
        "pwd3_listener_without_all_of_them": t.without("pwd3_listener_refit:stopped", named),
    }


def many_comparisons(t):
    """Each frozen comparison again, at the level that allows for twenty of them, and with fifty other seeds."""
    frozen = read(HERE / "frozen.json")["comparisons"]
    wide = 1 - 0.05 / len(frozen)
    rows = []
    for name, against, arm in frozen:
        base, values = t.col(against), t.col(arm)
        keep = ~(np.isnan(base) | np.isnan(values))
        sub = Table.__new__(Table)
        sub.blocks = [b for b, k in zip(t.blocks, keep, strict=True) if k]
        usual, wider = (sub.boot(base[keep], values[keep]), sub.boot(base[keep], values[keep], wide))
        published = t.data["comparisons"][name]["interval"]
        if not np.allclose(usual, published):
            raise SystemExit(f"{name}: the interval here is not the published one")
        others = [sub.boot(base[keep], values[keep], seed=s) for s in SEEDS]
        clear = usual[0] > 0 or usual[1] < 0
        rows.append({
            "comparison": name, "gain": round(t.data["comparisons"][name]["gain"], 4), "interval_95": [round(x, 4) for x in usual],
            f"interval_{100 * wide:g}": [round(x, 4) for x in wider], "excludes_zero_at_95": bool(clear), "excludes_zero_at_the_wider_level": bool(wider[0] > 0 or wider[1] < 0),
            "of_fifty_other_seeds_the_95_interval_agrees_on": sum((lo > 0 or hi < 0) == clear for lo, hi in others),
        })  # fmt: skip
    return {
        "comparisons": len(frozen),
        "wider_level": f"{100 * wide:g}%: a 95% family-wise level shared over {len(frozen)} comparisons",
        "excluding_zero_at_95": sum(r["excludes_zero_at_95"] for r in rows),
        "excluding_zero_at_the_wider_level": sum(r["excludes_zero_at_the_wider_level"] for r in rows),
        "rows": rows,
    }


def asking(t):
    """What the questions added, by the person who answered, and how it splits over tasks."""
    out = {"by_person": {}}
    for who, suffix in PEOPLE.items():
        zero, asked = (t.col(f"{PRIMARY}{suffix}:zero"), t.col(f"{PRIMARY}{suffix}:asked2"))
        counts = t.data["counts"][f"{PRIMARY}{suffix}"]
        out["by_person"][who] = {
            "after_asking_points": r2(t.points((t.base - asked).sum())), "gain_from_asking": round(float((zero - asked).mean()), 4),
            "interval_95": [round(x, 4) for x in t.boot(zero, asked)], "answers_by_how": counts["answers_by_how"], "answers_not_filed": counts["answers_not_filed"],
        }  # fmt: skip
    zero, asked = t.col(f"{PRIMARY}:zero"), t.col(f"{PRIMARY}:asked2")
    step = t.points(zero - asked)
    still = np.abs(zero - t.base) < 1e-12
    out["careful_person"] = {
        "points": r2(step.sum()),
        "tasks_helped": int((step > 1e-9).sum()), "points_gained": r2(step[step > 1e-9].sum()),
        "tasks_hurt": int((step < -1e-9).sum()), "points_lost": r2(step[step < -1e-9].sum()),
        "helped_by_a_point_or_more": {"tasks": int((step >= 1).sum()), "points": r2(step[step >= 1].sum())},
        "hurt_by_a_point_or_more": {"tasks": int((step <= -1).sum()), "points": r2(step[step <= -1].sum())},
        "points_from_tasks_the_record_had_not_changed": r2(step[still].sum()), "such_tasks": int((still & (np.abs(step) > 1e-9)).sum()),
        "by_task": t.by_task(zero - asked, 1.0),
    }  # fmt: skip
    return out


def parts(t, dev):
    """Each switch of the record, in the primary world with no question, by the tasks it moves."""
    out = {}
    zero, dzero = t.col(f"{PRIMARY}:zero"), dev.col(f"{PRIMARY}:zero")
    for part in PARTS:
        arm = f"{PRIMARY}-{part}:zero"
        out[part] = {
            "locked_points_when_switched": r2(t.points((zero - t.col(arm)).sum())),
            "locked_tasks": t.by_task(zero - t.col(arm), 0.5),
            "development_points_when_switched": r2(dev.points((dzero - dev.col(arm)).sum())) if arm in dev.rows[0] else None,
        }
    out["note"] = "Negative: the forecast is worse with the part switched off (or with the variant switched on). The last three are variants that are not the default."
    return out


def changed(t):
    """How many tasks the record made worse, by how small a loss is counted."""
    out = {}
    for stage in ("zero", "asked2"):
        p = t.points(t.base - t.col(f"{PRIMARY}:{stage}"))
        out["no_question" if stage == "zero" else "after_asking"] = {
            "better": int((p > 1e-9).sum()), "worse": int((p < -1e-9).sum()), "worse_by_more_than_a_tenth_of_a_point": int((p < -0.1).sum()),
            "worse_by_a_point_or_more": int((p <= -1).sum()), "losses_under_a_tenth_of_a_point": [[i, round(float(x), 5)] for i, x in zip(t.ids, p, strict=True) if -0.1 <= x < -1e-9],
        }  # fmt: skip
    return out


def assistants(t):
    out = {}
    zero, asked = t.col(f"{PRIMARY}:zero"), t.col(f"{PRIMARY}:asked2")
    for who, suffix in ASSISTANTS.items():
        z, a = t.col(f"{PRIMARY}{suffix}:zero"), t.col(f"{PRIMARY}{suffix}:asked2")
        apart = np.abs(z - zero) > 1e-12
        diff = t.points(asked - a)
        out[who] = {
            "tasks_that_differ_from_plain_with_no_question": int(apart.sum()), "of_those_the_same_after_asking": int((apart & (np.abs(a - asked) < 1e-12)).sum()),
            "tasks_that_differ_after_asking": int((np.abs(a - asked) > 1e-12).sum()), "after_asking_net_points_against_plain": r2(diff.sum()),
            "points_lost": r2(diff[diff < 0].sum()), "points_gained": r2(diff[diff > 0].sum()), "largest": t.by_task(asked - a, 5.0),
        }  # fmt: skip
    third = [i for i, r in enumerate(t.rows) if f"{PRIMARY}-strong:zero" in r]
    pick = lambda arm: np.array([t.rows[i][arm] for i in third])
    out["strong model, on a seeded third"] = {
        "tasks": len(third),
        "tasks_that_differ_from_plain_with_no_question": int((np.abs(pick(f"{PRIMARY}-strong:zero") - pick(f"{PRIMARY}-plain-third:zero")) > 1e-12).sum()),
        "tasks_that_differ_after_asking": int((np.abs(pick(f"{PRIMARY}-strong:asked2") - pick(f"{PRIMARY}-plain-third:asked2")) > 1e-12).sum()),
    }
    return out


def ratio_draws(t):
    """Bootstrap draws that a share's interval leaves out because its reference gained nothing on that draw."""
    from .final import share

    out = {}
    for reference in ("supplied_stack", "true-r7:zero"):
        for arm in (f"{PRIMARY}:zero", f"{PRIMARY}:asked2"):
            got = share(t.blocks, t.base, t.col(arm), t.col(reference))
            out[f"{arm} as a share of the gain of {reference}"] = {"draws_left_out_of_10000": got["draws_left_out"], "interval": [round(x, 3) for x in got["interval"]]}
    return out


def dates(which, pool):
    """What the strict stream keeps and drops, and how much of it carries no date of its own."""
    from datetime import datetime

    folder = ROOTS[which] / "inputs"
    own, strict, true, known, tasks = (read(folder / f"{name}.json") for name in ("own", "strict", "true", "known", "tasks"))
    flat = lambda lists: [k for keys in lists for k in keys]
    bare = lambda keys: sum(stream.dated(pool[k]) is None for k in keys)
    when = Counter()
    for row, keys in zip(tasks, known, strict=True):
        start = datetime.fromisoformat(row["series"]["future"][0])
        for k in keys:
            d = stream.dated(pool[k])
            when["none"] += d is None
            when["before"] += d is not None and d[1] <= start
            when["spans"] += d is not None and d[0] < start < d[1]
            when["after"] += d is not None and d[0] >= start
    others = len(flat(own)) - len(flat(true))
    others_kept = len(flat(strict)) - len(flat(known))
    return {
        "tasks": len(own),
        "own_texts": len(flat(own)),
        "own_texts_with_a_header_date": len(flat(own)) - bare(flat(own)),
        "reach_the_assistant": len(flat(strict)),
        "reach_it_with_no_header_date": bare(flat(strict)),
        "share_with_no_header_date": round(bare(flat(strict)) / len(flat(strict)), 3),
        "person_documents": len(flat(true)),
        "kept_for_the_person": len(flat(known)),
        "kept_with_no_header_date": when["none"],
        "kept_dated_before_the_forecast_starts": when["before"],
        "kept_dated_to_the_day_the_forecast_starts_in": when["spans"],
        "kept_dated_after_it_starts_and_far_from_the_series": when["after"],
        "tasks_where_no_document_of_the_person_has_a_date": sum(bool(keys) and bare(keys) == len(keys) for keys in known),
        "share_of_true_texts_dropped": round(1 - len(flat(known)) / len(flat(true)), 3),
        "share_of_look_alike_texts_dropped": round(1 - others_kept / others, 3),
    }


def pooled():
    """Texts of the other task set that the pooled search brought into each set's runs."""
    from public import data

    from . import lock

    lists = {which: {name: read(root / "inputs" / f"{name}.json") for name in ("own", "pooled", "true")} for which, root in ROOTS.items()}
    texts = {which: {k for keys in v["own"] for k in keys} for which, v in lists.items()}
    hidden = lock.locked_ids()
    unscored = {x.id for r in data.load() if not r.target and r.task.id not in hidden for x in r.messages} - texts["development"] - texts["locked"]
    out = {}
    for which, other in (("development", "locked"), ("locked", "development")):
        foreign = texts[other] - texts[which]
        arrived = [k for keys in lists[which]["pooled"] for k in keys]
        built = Counter()
        for path in (ROOTS[which] / "runs" / "pooled-r7").glob("*.json"):
            for e in read(path)["events"]:
                if set(e["texts"]) & foreign:
                    built[e["status"]] += 1
        out[which] = {
            "tasks": len(lists[which]["pooled"]),
            "arrivals": len(arrived),
            f"arrivals_that_are_texts_of_{other}_tasks_only": sum(k in foreign for k in arrived),
            "distinct_such_texts": len({k for k in arrived if k in foreign}),
            "tasks_reached_by_one": sum(any(k in foreign for k in keys) for keys in lists[which]["pooled"]),
            "arrivals_that_are_texts_of_the_80_unscored_tasks_only": sum(k in unscored for k in arrived),
            "arrivals_that_are_the_task's_own_texts": sum(k in set(mine) for keys, mine in zip(lists[which]["pooled"], lists[which]["own"], strict=True) for k in keys),
            "true_texts_of_the_tasks": sum(map(len, lists[which]["true"])),
            "of_which_the_search_returned": sum(len(set(keys) & set(mine)) for keys, mine in zip(lists[which]["pooled"], lists[which]["true"], strict=True)),
            "events_the_record_built_on_such_texts_in_the_pooled_run": dict(sorted(built.items())),
        }
    out["note"] = (
        "The pooled search draws on one corpus for every task. In development runs of the pooled world the assistant read, and the record held, "
        "texts that belong only to locked tasks. No locked series, label or score was read, and no rule cites such a text."
    )
    return out


def traces(which):
    """From the primary arm's run traces: whose reading of a date the record used, and what the calls cost."""
    files = sorted((ROOTS[which] / "runs" / PRIMARY).glob("*.json"), key=lambda p: int(p.stem))
    events, tasks, cost, calls = 0, 0, Counter(), Counter()
    for path in files:
        log = read(path)
        hit = [e for e in log["events"] if e["status"] == "applied" and any("date by the assistant" in h for h in e.get("how", []))]
        events += len(hit)
        tasks += bool(hit)
        for stage, _, dollars in log["calls"]:
            cost[stage] += dollars or 0.0
            calls[stage] += 1
    n = len(files)
    return {
        "tasks": n,
        "applied_events_placed_by_the_assistant's_own_reading_of_a_date": events, "on_tasks": tasks,
        "model_calls_a_task": {"notes by the assistant": round(calls["fill"] / n, 1), "answers by the person": round(calls["reply"] / n, 2)},
        "dollars_a_task": {"notes by the assistant": round(cost["fill"] / n, 4), "answers by the person": round(cost["reply"] / n, 4)},
    }  # fmt: skip


def replies():
    """Recorded replies that are not the JSON asked for. Each is read as an assistant that filed nothing."""
    out = {}
    for stage, _, raw in receipts():
        row = out.setdefault(stage, Counter())
        row["replies"] += 1
        row["not_readable"] += not parse(raw["text"])
    return {stage: dict(row) for stage, row in sorted(out.items())}


CALENDAR = {
    "january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december",
    "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec",
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
}  # fmt: skip


def part(t, keep):
    """The same table with only some of its tasks."""
    sub = Table.__new__(Table)
    sub.data = t.data
    sub.rows = [r for r, k in zip(t.rows, keep, strict=True) if k]
    sub.ids = [r["id"] for r in sub.rows]
    sub.blocks = [tuple(r["block"]) for r in sub.rows]
    sub.base, sub.stack = sub.col("timesfm"), sub.col("supplied_stack")
    sub.whole = float((sub.base - sub.stack).sum())
    return sub


def masked(text, entity):
    """A text's words with the subject's name, every number and every month or weekday name blanked."""
    out = []
    for word in re.findall(r"[a-z0-9][a-z0-9.,:/%'-]*", text.lower().replace(entity.lower(), " subject ")):
        word = word.strip(".,:;'")
        out.append("0" if any(c.isdigit() for c in word) else "date" if word in CALENDAR else word)
    return out


def siblings(t):
    """How much of a locked task's scenario also exists among the development tasks.

    The check set was drawn by history: no locked task shares its readings with a development task. The
    benchmark writes its tasks from templates, though, so the same place and the same kind of event can sit
    on both sides. Labels are read here: the supplied distilled evidence of every labelled task, without its
    first line (the series description), so what is compared is the wording of the events.
    """
    from public import data

    from . import lock

    hidden = lock.locked_ids()
    rows = [r for r in data.load() if r.target]
    names = {r.task.id: r.task.entity for r in rows}
    words = {r.task.id: masked(" ".join(x.text for x in r.evidence[1:]), r.task.entity) for r in rows}
    grams = {i: {tuple(w[n : n + 3]) for n in range(len(w) - 2)} for i, w in words.items()}
    dev = [i for i in grams if i not in hidden]
    dev_names = {names[i] for i in dev}
    gain = dict(zip(t.ids, t.points(t.base - t.stack), strict=True))
    closest = {}
    for i in t.ids:
        mine = grams[i]
        closest[i] = max(((len(mine & grams[j]) / len(mine), j) for j in dev), default=(0.0, "")) if mine else (0.0, "")
    near = [i for i in t.ids if closest[i][0] >= 0.6]
    same = [i for i in t.ids if names[i] in dev_names]
    largest = sorted(t.ids, key=lambda i: -gain[i])[:6]
    return {
        "measure": "the share of a locked task's word trigrams, in its supplied evidence with names, numbers and dates blanked, that one development task's evidence also holds; the closest development task counts",
        "locked_tasks": len(t.ids),
        "with_a_development_task_at_0.6_or_more": len(near),
        "points_of_the_stack_gain_they_hold": r2(sum(gain[i] for i in near)),
        "with_a_development_task_at_0.9_or_more": sum(closest[i][0] >= 0.9 for i in t.ids),
        "with_no_event_wording_in_the_evidence": sum(not grams[i] for i in t.ids),
        "whose_subject_also_names_a_development_task": len(same),
        "points_of_the_stack_gain_those_hold": r2(sum(gain[i] for i in same)),
        "the_six_locked_tasks_with_the_largest_stack_gain": [
            {"task": i, "subject": names[i], "points": r2(gain[i]), "closest_development_task": closest[i][1], "its_subject": names.get(closest[i][1], ""), "overlap": round(closest[i][0], 2)}
            for i in largest
        ],
    }


def drift_template(t, dev):
    """The tasks whose reference change is a growing error with a stated rate, and every figure without them."""

    def named(path):
        return sorted({c["task"] for c in read(path)["changes"] if c["shape"] == "drift"}, key=lambda i: int(i[5:]))

    out = {}
    for which, table, tasks in (("development", dev, named(RESULTS / "gap.json")), ("locked", t, named(RESULTS / "final" / "gap.json"))):
        keep = [i not in tasks for i in table.ids]
        rest = part(table, keep)
        zero, asked = rest.col(f"{PRIMARY}:zero"), rest.col(f"{PRIMARY}:asked2")
        gains = table.points(table.base - table.col(f"{PRIMARY}:zero"))
        out[which] = {
            "tasks_with_a_drift": tasks,
            "their_points_with_no_question": r2(sum(g for g, k in zip(gains, keep, strict=True) if not k)),
            "primary_with_no_question": r2(table.points((table.base - table.col(f"{PRIMARY}:zero")).sum())),
            "primary_with_no_question_without_them": r2(rest.points((rest.base - zero).sum())),
            "gain_without_them": round(float((rest.base - zero).mean()), 4),
            "interval_95": [round(x, 4) for x in rest.boot(rest.base, zero)],
            "primary_after_asking_without_them": r2(rest.points((rest.base - asked).sum())),
        }
        if which == "locked":
            out[which]["pwd3_listener_refitted_without_them"] = r2(rest.points((rest.base - rest.col("pwd3_listener_refit:stopped")).sum()))
    out["note"] = (
        "The form has a kind for a growing error and the record lets a stated rate stand against plainer texts. Both were written on the development tasks named here. "
        "The locked tasks named here come from the same template of the benchmark."
    )
    return out


def reader(t):
    """The primary world against the supplied reader, which no frozen comparison names."""
    out = {}
    top = t.col("supplied_reader")
    for stage, name in (("zero", "no_question"), ("asked2", "after_asking")):
        arm = t.col(f"{PRIMARY}:{stage}")
        out[name] = {
            "gain_over_the_supplied_reader": round(float((top - arm).mean()), 4),
            "interval_95": [round(x, 4) for x in t.boot(top, arm)],
            "share_of_the_reader_gain_points": r2(100 * (t.base - arm).sum() / (t.base - top).sum()),
        }
    return out


def asking_rounds(t):
    """The primary world after each asking round, and the gain that only repairs a loss the record had made."""
    zero, one, two = (t.col(f"{PRIMARY}:{stage}") for stage in ("zero", "asked1", "asked2"))
    harm = np.clip(zero - t.base, 0, None)  # how far below TimesFM the record stood with no question
    undone = np.minimum(harm, np.clip(zero - two, 0, None))
    counts = t.data["counts"][PRIMARY]
    return {
        "points_after_each_round": {"no_question": r2(t.points((t.base - zero).sum())), "one_round": r2(t.points((t.base - one).sum())), "two_rounds": r2(t.points((t.base - two).sum()))},
        "questions_a_task_after_each_round": {k: round(v, 2) for k, v in counts["questions_per_task_after_round"].items()},
        "points_that_only_undo_a_loss_the_record_made_with_no_question": r2(t.points(undone.sum())),
        "on_tasks": [[i, r2(x)] for i, x in zip(t.ids, t.points(undone), strict=True) if x > 0.05],
        "events_in_the_record_at_the_end": counts["events"],
    }


def people_by_task(t):
    """Each unreliable person against the careful one after asking, by the tasks that moved a point or more."""
    careful = t.col(f"{PRIMARY}:asked2")
    return {
        who: {"net_points": r2(t.points((careful - t.col(f"{PRIMARY}{suffix}:asked2")).sum())), "tasks": t.by_task(careful - t.col(f"{PRIMARY}{suffix}:asked2"), 1.0)}
        for who, suffix in PEOPLE.items()
        if suffix
    }


def at_the_cap(t):
    """Arms with a task scored at the scorer's cap of 5: a larger miss than that is not counted in full."""
    out = {}
    for arm in t.data["arms"]:
        n = int((t.col(arm) >= 5 - 1e-9).sum())
        if n:
            out[arm] = n
    return out


def answers(which):
    """What was asked in the primary arm, what came back, and how many of the answers another arm had asked for first."""
    folder = ROOTS[which] / "runs"
    logs = [read(p) for p in sorted((folder / PRIMARY).glob("*.json"), key=lambda p: int(p.stem))]
    asked = [a for log in logs for a in log["asked"]]
    notes = [a.get("note") or {} for a in asked]
    mine = {key for log in logs for stage, key, _ in log["calls"] if stage == "reply"}
    others = set()
    for suffix in ASSISTANTS.values():  # the arms that ran beside the primary one, each in a process of its own
        others |= {key for p in (folder / f"{PRIMARY}{suffix}").glob("*.json") for stage, key, _ in read(p)["calls"] if stage == "reply"}

    def parts(n):
        return bool(n.get("what")) + bool(n.get("end_words") or n.get("length_words")) + bool(n.get("size_words"))

    return {
        "questions": len(asked),
        "by_what_is_missing": dict(sorted(Counter(a["missing"] for a in asked).items())),
        "that_ask_what_does_happen": sum("what does happen" in a["question"].lower() or a["missing"] == "choice" for a in asked),
        "answers_that_begin_with_no": sum((a.get("answer") or "").strip().lower().startswith("no") for a in asked),
        "answers_that_begin_with_yes": sum((a.get("answer") or "").strip().lower().startswith("yes") for a in asked),
        "answers_passed_on": sum(bool(n) for n in notes),
        "passed_on_with_two_or_more_of_kind_end_and_size": sum(parts(n) >= 2 for n in notes),
        "passed_on_as": dict(sorted(Counter(n.get("reply") or "none" for n in notes if n).items())),
        "requests_to_the_person": len(mine),
        "of_which_an_arm_with_another_assistant_also_made": len(mine & others) if others else None,  # no such arm on the development tasks
    }


def outside_the_freeze():
    """Files the locked scores depend on that the freeze does not watch, with their digests today.

    None changed between the freeze commit and the scoring (`git diff b9c4e6a5 HEAD -- <file>` is empty). The
    digests are here so that a later change to one of them shows as a changed file in `second replay`.
    """
    root = HERE.parents[1]
    files = [root / "llm.py", *(root / "public" / n for n in ("metrics.py", "data.py", "model.py", "pretrained.py", "baselines/tape.py", "pwd3/results/tasks.jsonl"))]
    files += sorted((root / "public" / "pwd3").glob("*.py"))
    return {f.relative_to(root).as_posix(): sha256(f.read_bytes()).hexdigest()[:16] for f in files}


def build():
    if not LOCKED.exists():
        raise PermissionError("These readings open the locked set's inputs. They run only after its one scoring.")
    dev, locked = Table(DEVELOPMENT), Table(LOCKED)
    pool = read(POOL)
    return {
        "note": "Asked for by the cold review and read after the one locked scoring. Not frozen comparisons: they describe the result and test nothing.",
        "unit": "points: 100 is the supplied stack's whole gain over TimesFM on that set",
        "where_the_stack_gain_is": {"locked": where_the_gain_is(locked), "development": where_the_gain_is(dev)},
        "locked_tasks_described_in_earlier_text": named_before(locked),
        "scenarios_shared_with_development": siblings(locked),
        "drift_template": drift_template(locked, dev),
        "twenty_comparisons": many_comparisons(locked),
        "against_the_supplied_reader_locked": reader(locked),
        "asking_locked": asking(locked),
        "asking_rounds_locked": asking_rounds(locked),
        "answers_primary_arm": {which: answers(which) for which in ROOTS},
        "people_against_the_careful_one_locked": people_by_task(locked),
        "parts_by_task": parts(locked, dev),
        "tasks_made_worse_locked": changed(locked),
        "assistants_locked": assistants(locked),
        "share_intervals": ratio_draws(locked),
        "scores_at_the_cap": {"development": at_the_cap(dev), "locked": at_the_cap(locked)},
        "strict_stream": {which: dates(which, pool) for which in ROOTS},
        "pooled_search": pooled(),
        "primary_arm_traces": {which: traces(which) for which in ROOTS},
        "recorded_replies": replies(),
        "files_outside_the_freeze_that_the_scores_depend_on": outside_the_freeze(),
    }


if __name__ == "__main__":
    DEST.write_text(json.dumps(build(), indent=1, default=plain) + "\n")
    print(DEST)
