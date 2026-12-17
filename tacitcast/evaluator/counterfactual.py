"""Generate paired, isolated extraction tests from dated rep reports. Never a training set."""

import argparse
import json
import re
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

from conversations import Exchange, short_date
from evaluator import read_trace
from evaluator.development import DEV_SEEDS
from evaluator.message_sets import COUNTERFACTUAL
from message_gate import Gate

KINDS = (
    "end",
    "store",
    "tentative",
    "withdraw",
    "correction",
    "paraphrase",
    "shorthand",
    "typo",
    "order",
    "other_paperwork",
    "tentative_aside",
)
INVARIANT = KINDS[5:]
PUBLIC = ("timestamp", "channel", "speaker", "thread", "text")
MIN_REPORTS = 20


def sources(roots):
    """Round robin by seed. Do not select by wording or downstream performance."""
    pools = []
    for seed in DEV_SEEDS:
        trace = read_trace(roots / str(seed))
        pool = [
            m
            for m in trace["mentions"]
            if m["recipient"] == "planner"
            and m["speaker"].startswith("rep_")
            and m["event"] in ("renovation", "promotion")
        ]
        pools.append([(seed, m) for m in pool])
    reports = []
    while any(pools):
        for pool in pools:
            if pool:
                reports.append(pool.pop(0))
    if len(reports) < MIN_REPORTS:
        raise ValueError("Too few development reports")
    return reports


def fact(view):
    return {
        "fact_type": view["fact_type"],
        "stage": "retail",
        "customers": view["customers"],
        "start": view["start"],
        "end": view["end"],
        "products": view["products"] if view["id"] == "promotion" else [],
        "quote": view.get("quote"),
    }


def change(text, old, new):
    result, count = re.subn(
        r"\b" + re.escape(old) + r"\b", new, text, flags=re.IGNORECASE
    )
    if not count:
        raise ValueError("Missing intervention span")
    return result


def typo(text, protected, offset=0):
    # Transpose two interior letters outside the extracted values.
    spans = [
        m.span()
        for literal in protected
        for m in re.finditer(re.escape(literal), text, re.IGNORECASE)
    ]
    words = list(re.finditer(r"\b[a-zA-Z]{4,}\b", text))
    choices = []
    for m in sorted(words, key=lambda match: -len(match.group())):
        if re.match(
            r"promo|offer|shut|clos|refit|extend|chang|update|correct|revis|longer|moved|later|slip",
            m.group(),
            re.IGNORECASE,
        ):
            continue
        i = m.start() + 1
        if text[i] != text[i + 1] and not any(a <= i < b for a, b in spans):
            choices.append(text[:i] + text[i + 1] + text[i] + text[i + 2 :])
    if choices:
        return choices[offset % len(choices)]
    raise ValueError("No safe location for a typo")


def brief(m, view, task, *, kind="", follow=False):
    (shop,) = view["customers"]
    dates = (short_date(view["start"]), short_date(view["end"]))
    required = (shop, *dates) + ((view["quote"],) if view.get("quote") else ())
    if view["id"] == "promotion":
        required += tuple(view["products"])
    subject = (
        "shop's own promotion, request extra on the run"
        if m["event"] == "promotion"
        else "shop shut for refit, remove from runs"
    )
    if kind == "tentative":
        subject = (
            "possible promotion"
            if m["event"] == "promotion"
            else "possible closure for refit"
        )
    status = "tentative" if kind == "tentative" else "confirmed"
    if m["revision"] and kind != "tentative":
        status += " revised dates, end has moved"
    if kind == "paraphrase" and m["revision"]:
        task += (
            " One rep updates the planner. Include the new end day with the word now."
        )
    if follow and kind in ("other_paperwork", "tentative_aside"):
        task += " Same rep sends both messages. The second bubble is separate admin, no change to the confirmed plan."
    elif follow:
        task += " The same rep sends BOTH messages to the planner. First report, then self-correction."
    return Exchange(
        datetime.fromisoformat(m["timestamp"].removesuffix("Z")),
        (m["speaker"],) * (2 if follow else 1),
        f"{shop} {status} {subject}, {dates[0]} through {dates[1]}. "
        f"Preserve any estimate as an estimate. {task}",
        recipient="planner",
        required=required,
        event=m["event"],
        trap=kind,
        belief=view,
        revision=m["revision"] and kind != "tentative",
    )


def paired(seed, m, index, gate):
    old = m["belief"]
    (shop,) = old["customers"]
    other = shop[0] + f"{(int(shop[1:]) + index % 14) % 15 + 1:02d}"
    step = 1 + index % 6
    # Shorten some original windows. Keep revisions as genuine extensions.
    if not m["revision"] and index % 2:
        step = -min(
            step,
            (date.fromisoformat(old["end"]) - date.fromisoformat(old["start"])).days
            - 1,
        )
    end = (date.fromisoformat(old["end"]) + timedelta(days=step)).isoformat()
    window = dict(old, end=end)
    moved = dict(old, customers=[other])
    text = m["text"]
    original = {key: m[key] for key in PUBLIC}
    expected = fact(old)
    # Free rewrites have the same fixed scope. Follow-ups preserve the original
    # verbatim. Each is a separate world, including the paired correction.
    tasks = {
        "tentative": "Recast as a mere possibility. No commitment or instruction to act.",
        "paraphrase": "Rephrase conversationally with different wording. Keep meaning.",
        "shorthand": "Use compressed text shorthand, abbreviate words, keep meaning.",
    }
    scenes = [
        brief(m, old, f"{task} Original: {text}", kind=kind)
        for kind, task in tasks.items()
    ]
    derived = dict(zip(tasks, gate.write(scenes), strict=True))
    tasks["withdraw"] = "Second bubble withdraws the whole report. No replacement."
    tasks["correction"] = (
        f"Second bubble corrects the store to {other}, same dates and terms."
    )
    withdrawal = (
        "scratch that, wrong info",
        "ignore what i just said, it's wrong",
        "taking that back. disregard the whole thing please",
        "my mistake, forget that",
        "hang on, none of that's right. ignore it",
        "sorry, disregard that message",
    )[index % 6]
    correction = (
        f"sorry, meant {other}",
        f"wrong shop, that's {other}",
        f"{other} i mean. rest stands",
        f"that should read {other}, my mistake",
        f"mixed up the codes. it's {other}",
        f"oops shop code should be {other}",
    )[index % 6]
    if index % 2:
        withdrawal = (
            f"ignore that about {shop}, I had it wrong",
            f"scratch that whole message re {shop} please",
            f"forget what i just said about {shop}. my mistake",
        )[index % 3]
    derived["withdraw"] = [text, withdrawal]
    earlier = short_date(
        (
            date.fromisoformat(m["timestamp"][:10]) - timedelta(days=8 + index % 9)
        ).isoformat()
    )
    admin = (
        f"separately, still got the {other} run sheet from {earlier}?",
        f"unrelated, can you dig out the {earlier} slip for {other}?",
        f"also looking for a copy of the receipt for {other} from {earlier}",
        f"oh and where's the {other} paperwork for {earlier}?",
    )[index % 4]
    idea = (
        "maybe keep a copy of the sheet here too?",
        "might be worth filing a copy in the office",
        "maybe print a spare copy of the note",
        "might just stick a copy in my folder",
    )[index % 4]
    for name, line in [("other_paperwork", admin), ("tentative_aside", idea)]:
        derived[name] = [text, line]
        tasks[name] = f"Separate admin follow-up about a document: {line}"
    derived["correction"] = [text, correction]
    shifted = change(text, short_date(old["end"]), short_date(end))
    # A writer may have repeated the same end day as an ordinal.
    old_day = date.fromisoformat(old["end"]).day
    shifted = re.sub(
        rf"\b{old_day}(st|nd|rd|th)\b", short_date(end), shifted, flags=re.IGNORECASE
    )
    derived.update(
        end=[shifted],
        store=[change(text, shop, other)],
        typo=[typo(text, scenes[0].required)],
    )
    # A second independent admin question makes sentence order well defined even
    # for a one-clause original. Both arms include it and are judged in full.
    aside = (
        "still got the paper copy?",
        "where's the old run sheet?",
        "can i get the blank form?",
        "can you check the header on the sheet?",
        "have you got the folder?",
        "did you keep the carbon copy?",
    )[index % 6]
    sentence = text if text[-1] in ".!?" else text + "."
    ordered = sentence + " " + aside
    derived["order"] = [aside + " " + sentence]
    aside_task = "Also asks about paperwork: " + aside
    tests = [brief(m, old, aside_task), brief(m, old, "")]
    drafts = [[ordered], [text]]
    fixed = [
        kind for kind in KINDS if kind not in ("tentative", "paraphrase", "shorthand")
    ]
    for kind in fixed:
        view = window if kind == "end" else moved if kind == "store" else old
        task = (
            aside_task
            if kind == "order"
            else tasks.get(kind, "Allow an incidental typo.")
        )
        tests.append(brief(m, view, task, kind=kind, follow=len(derived[kind]) > 1))
        drafts.append(derived[kind])
    # Do not let a judge see two contradictory worlds side by side. A failed
    # minimal pair must never become an arbitrary rewrite just to pass the gate.
    for ex, lines in zip(tests, drafts, strict=True):
        if ex.trap in ("tentative_aside", "other_paperwork"):
            # As for corrections, score a non-event admin turn on its own
            # after checking the event message. It carries no report.
            extra = lines[1]
            follow = Exchange(
                ex.start + timedelta(seconds=23 + index * 3),
                (m["speaker"],),
                (
                    f"Rep separately asks planner for paperwork for {other} from {earlier}. No change to a sale or delivery."
                    if ex.trap == "other_paperwork"
                    else "Rep suggests printing or filing a copy of the paperwork. Tentative admin idea, not a decision."
                ),
                recipient="planner",
                required=(other, earlier) if ex.trap == "other_paperwork" else (),
                trap="idea" if ex.trap == "tentative_aside" else "",
            )
            if not gate.evaluate({"0": follow}, {"0": [[m["speaker"], extra]]})["0"]:
                continue
            # Keep only rewrites checked in the complete conversation below.
            lines = [
                text,
                (
                    f"by the way, did you keep the {other} receipt from {earlier}?"
                    if ex.trap == "other_paperwork"
                    else "maybe keep a paper copy too"
                ),
            ]
            ex = brief(
                m,
                old,
                "Additional separate admin message: " + lines[1],
                kind=ex.trap,
                follow=True,
            )
            derived[ex.trap] = lines
        if ex.trap == "correction":
            # The preceding assertion has already passed this gate. At the second
            # instant the corrected shop (not the superseded one) must be present.
            ex = Exchange(
                ex.start + timedelta(seconds=23 + index * 3),
                (m["speaker"],),
                f"Same rep corrects a mistyped store code to {other}. "
                f"Earlier text to planner for context only: {text}",
                recipient="planner",
                required=(other,),
                trap="correction",
                belief=moved,
            )
            lines = lines[1:]
        anchor_pass = True
        for retry in range(4):
            candidate = {"0": [[m["speaker"], line] for line in lines]}
            errors = gate.evaluate({"0": ex}, candidate)["0"]
            if not errors and anchor_pass:
                break
            # Rebuild only the failed intervention within its allowed degrees
            # of freedom. A model may never repair a controlled substitution.
            if ex.trap == "end":
                end = (
                    date.fromisoformat(old["end"]) + timedelta(days=7 + retry)
                ).isoformat()
                window = dict(old, end=end)
                lines = [
                    change(lines[0], short_date(ex.belief["end"]), short_date(end))
                ]
                ex = brief(
                    m, window, "Revised end day in the rep's report.", kind="end"
                )
            elif ex.trap == "typo":
                lines = [typo(text, ex.required, retry + 1)]
            elif ex.trap in {"withdraw", "other_paperwork", "tentative_aside"}:
                followup = {
                    "withdraw": (
                        f"ignore that, i was wrong about {shop}",
                        "sorry i got this wrong. please disregard my last message",
                        f"take back what i said about {shop}. wrong information",
                    ),
                    "other_paperwork": (
                        f"separate thing, where's the {other} receipt from {earlier}?",
                        f"also looking for the {other} slip dated {earlier}",
                        f"could you pass me the receipt from {earlier} for {other}?",
                    ),
                    "tentative_aside": (
                        "might file the paperwork here too",
                        "maybe keep a spare printout?",
                        "maybe i should print a copy",
                    ),
                }[ex.trap][min(retry, 2)]
                lines = [text, followup]
                task = "Rep sends a second message: " + followup
                if ex.trap == "withdraw":
                    task += " Retracts the preceding plan completely."
                ex = brief(m, old, task, kind=ex.trap, follow=True)
            elif ex.trap == "order":
                extra = (
                    "got the run sheet handy?",
                    "can you keep a copy for me?",
                    "do you have the dispatch folder?",
                )[min(retry, 2)]
                # Keep any greeting at the head of both messages.
                hello = re.match(r"(?i)(?:hey|hi|hello)[,.! ]+", sentence)
                cut = hello.end() if hello else 0
                lines = [sentence[:cut] + extra + " " + sentence[cut:]]
                ordered = sentence + " " + extra
                task = (
                    "The rep also asks the planner about dispatch paperwork: " + extra
                )
                ex = brief(m, old, task, kind="order")
                anchor = {"0": [[m["speaker"], ordered]]}
                anchor_pass = not gate.evaluate({"0": brief(m, old, task)}, anchor)["0"]
                if not anchor_pass:
                    # Never accept the reversed arm with a rejected original.
                    if retry >= 2:
                        raise ValueError("Rejected paired order anchor")
                    continue
            else:
                raise ValueError(f"{ex.trap} failed intervention checks: {errors}")
            derived[ex.trap] = lines
        else:
            raise ValueError(f"Failed protected transformation {ex.trap}: {errors}")
    for kind in KINDS:
        lines = derived[kind]
        base = dict(original, text=ordered) if kind == "order" else original
        if len(lines) > 1 and lines[0] != text:
            raise ValueError("Follow-up altered the preceding assertion")
        if kind == "correction" and other.lower() not in lines[1].lower():
            raise ValueError("Correction missing its new target")
        if lines == [base["text"]]:
            raise ValueError("Intervention had no effect")
        rows = [dict(original, text=lines[0])]
        if len(lines) > 1:
            at = datetime.fromisoformat(original["timestamp"]) + timedelta(
                seconds=23 + index * 3
            )
            rows.append(
                dict(
                    original,
                    text=lines[1],
                    timestamp=at.isoformat().replace("+00:00", "Z"),
                )
            )
        target = {
            "end": fact(window),
            "store": fact(moved),
            "tentative": None,
            "withdraw": None,
            "correction": fact(moved),
        }.get(kind, expected)
        yield {
            "seed": seed,
            "kind": kind,
            "base": [base],
            "variant": rows,
            "expected_base": expected,
            "expected_variant": target,
            "status": {"withdraw": "withdrawn", "tentative": "tentative"}.get(
                kind, "active"
            ),
        }


def suite(roots, mode="replay"):
    gate = Gate(COUNTERFACTUAL / "recordings", mode)
    pairs = [
        p
        for i, (seed, m) in enumerate(sources(roots))
        for p in paired(seed, m, i, gate)
    ]
    return {
        "pairs": pairs,
        "gate": dict(gate.counts, failures=dict(sorted(gate.failures.items()))),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "roots", type=Path, help="directory containing a build per development seed"
    )
    parser.add_argument("--mode", choices=["record", "replay"], default="replay")
    args = parser.parse_args()
    data = suite(args.roots, args.mode)
    (COUNTERFACTUAL / "pairs.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(Counter(p["kind"] for p in data["pairs"]), data["gate"])
