"""Offline products. All amounts in the machine-readable output are hundredths."""

import json
from hashlib import sha256
from pathlib import Path

from .run import BRANCHES, MODES
from .score import score, summarize

LABEL = "Fictional demonstration on 48 chosen pairs of Mondays only"
HERE = Path(__file__).parent / "results"


def dumps(data, pretty=False):
    return (
        json.dumps(
            data,
            ensure_ascii=False,
            sort_keys=True,
            allow_nan=False,
            indent=2 if pretty else None,
            separators=None if pretty else (",", ":"),
        )
        + "\n"
    )


def stream(rows, fresh):
    """Emit the actual desk's steps and dated joins. Do not feed this to a desk."""
    previous = None
    events = []
    for r in rows:
        t, initial, start = r["terms"], r["initial"], r["start"]
        event = initial["event"]
        decision = event + "/release"
        forecast = event + "/forecast"
        gap = initial["gap"]
        plan = r["feed"][0]["message"]

        def add(
            kind, when, identity, *, event=event, gap=gap, decision=decision, **detail
        ):
            events.append(
                {
                    "scope": LABEL,
                    "event": event,
                    "id": identity,
                    "at": when,
                    "step": kind,
                    "gap": gap,
                    "decision": decision,
                    **detail,
                }
            )

        add(
            "detect",
            plan["received"],
            gap,
            plan=plan["text"],
            possible_extra=t["extra"],
            uncovered=initial["at_risk"],
            previous_check=previous,
            old_retry=initial["old_retry"],
            retry=initial["new_retry"],
        )
        add(
            "owner",
            plan["received"],
            gap + "/owner",
            source=initial["routed"],
            field="orders.cases",
            region=t["region"],
        )
        for entry in r["feed"][1:]:
            msg = entry["message"]
            heard = msg["received"]
            key = msg["id"]
            add(
                "reply" if msg["question"] else "notice",
                heard,
                key,
                source=msg["source"],
                text=msg["text"],
                issued=msg["issued"],
                question=msg["question"],
                wording=entry["saying"]["receipt"] if entry["saying"] else None,
            )
            if entry["version"]:
                add(
                    "file",
                    heard,
                    key + "/filing",
                    message=key,
                    reading=entry["reading"],
                    receipt=entry["receipt"],
                )
                add(
                    "version",
                    heard,
                    key + "/version",
                    message=key,
                    record=entry["version"],
                )
        add(
            "price",
            t["opportunity"],
            forecast + "/initial",
            probability=start["p"],
            accuracy=start["accuracy"],
            proposal=140 if start["prior_buy"] else 110,
            native_question=start["native"],
            values=start["prices"],
            move=start["move"],
            source=start["source"],
        )
        if start["sent"]:
            add(
                "ask",
                t["opportunity"],
                start["question_id"],
                person=start["owner"],
                question=start["question"],
                fee=t["fee"],
                attention=t["interruption"],
            )
            if not r["burden"]["answered"]:
                add("no reply", start["cut"], start["question_id"] + "/missing")
        final = r["final"]
        add(
            "forecast",
            final["cut"],
            forecast,
            probability=final["p"],
            source=final["source"],
            expected_cases=100 + final["p"] * t["extra"],
        )
        comparison = {}
        if r["week"] == 2:
            comparison = {
                "without_history": {
                    "move": fresh["start"]["move"],
                    "cases": fresh["final"]["cases"],
                    "accuracy": fresh["start"]["accuracy"],
                }
            }
        add(
            "release",
            final["cut"],
            decision,
            cases=final["cases"],
            forecast=forecast,
            source=final["source"],
            **comparison,
        )
        previous = event + "/check"
        add("feedback", r["checked"], previous, **r["feedback"])
        add(
            "outcome",
            t["delivery"] + "T16:00:00+00:00",
            event + "/outcome",
            demand=100 + t["extra"] * r["awarded"],
            source=final["source"],
            cost=r["cost"],
            net_over_records=r["net"],
            regret=r["cost"]["total"] - r["ceiling"],
        )
    return sorted(events, key=lambda e: e["at"])


def products(predictions, ablated, resets, tape):
    rows = score(predictions)
    for r in rows:
        if r["mode"] == MODES[0] and r["week"] == 2:
            fresh = resets[r["case"], r["arm"]]
            r["reset"] = {key: fresh[key] for key in ("start", "final")}
    table = "".join(dumps({"scope": LABEL, **r}) for r in rows)
    first = [r for r in rows if r["mode"] == MODES[0] and r["arm"] == "pwd6"]
    files = {}
    for case, branch in BRANCHES.items():
        pair = [r for r in first if r["case"] == case]
        files["trace/" + branch + ".jsonl"] = "".join(
            dumps(e) for e in stream(pair, resets[case, "pwd6"])
        )
    files["summary.json"] = dumps(
        {
            "scope": LABEL,
            "unit": "hundredths of one case sale price",
            "results": summarize(rows),
            "rows_sha256": sha256(table.encode()).hexdigest(),
            "receipts": len(tape.rows),
            "api_usd": str(tape.spent),
            "without_filing": [
                {"start": r["start"], "final": r["final"]} for r in ablated
            ],
            "trace_sha256": {
                k: sha256(v.encode()).hexdigest() for k, v in files.items()
            },
        },
        True,
    )
    return files, table


def verify(files, folder=HERE):
    for name, value in files.items():
        if (folder / name).read_bytes() != value.encode():
            raise ValueError(f"Different PW4 output: {name}")


def write(files, folder):
    for name, value in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
