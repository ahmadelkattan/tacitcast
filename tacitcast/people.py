"""Simulated people. Give the loop callbacks, never the simulator's private state."""

import csv
import json
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from copy import deepcopy
from datetime import UTC, date, datetime, time, timedelta
from functools import cache, cached_property
from pathlib import Path
from random import Random

from beliefs import SCOPE, snapshots
from evaluator import read_answers, read_trace, trace_inputs
from facts import FACT_TYPES

WEEKLY_BUDGET = 2
BOOKKEEPERS = {"warehouse", "finance"}
STATED = (*SCOPE, "quote", "direction")
# Same operating changes as in the reps' briefs. No realized order figures.
DISPLAY_CHANGES = {
    "shelf": "They've cut the chilled shelf space.",
    "cooler": "They've added more chilled display space.",
}


def instant(at):
    """A date means close of business. A timestamp is an exact UTC cutoff."""
    if isinstance(at, str):
        at = date.fromisoformat(at) if len(at) == 10 else datetime.fromisoformat(at)
    if not isinstance(at, datetime):
        at = datetime.combine(at, time.max)
    return at.replace(tzinfo=UTC) if at.tzinfo is None else at.astimezone(UTC)


def issue_key(person, question):
    # Rephrasing a question or rolling the replay clock forward doesn't reset skips.
    return (
        person,
        *(question.get(k) or None for k in ("kind", "place", "customer", "sku")),
    )


def claim_key(person, question, at):
    """A revision is narrower than a cooldown. It names a particular observation."""
    return issue_key(person, question) + (
        question.get("on", instant(at).date().isoformat()),
    )


def matches(belief, question, today, lines):
    """Match only the scope reported by this person at this cutoff."""
    on = question.get("on", today)
    if (
        belief["stage"] == "plant"
        and question.get("sku")
        and question.get("place")
        and lines.get(question["sku"]) != question["place"]
    ):
        return False
    if on < belief["start"] or (belief["end"] and on > belief["end"]):
        return False
    if (question["kind"] == "data") != (belief["id"] == "transfers"):
        return False
    if question["kind"] == "data" and (
        on > today
        or not question.get("sku")
        or question.get("place") != belief["places"][0]
    ):
        return False
    for field, column in (
        ("place", "places"),
        ("customer", "customers"),
        ("sku", "products"),
    ):
        if question.get(field) and question[field] not in belief[column]:
            return False
    return True


def option_key(option):
    return option["fact_type"], option.get("classification")


class People:
    """One per chronological replay. Independent runs do not share budgets or edits."""

    def __init__(self, root=Path("."), *, seed=None):
        root = Path(root)
        answers, trace = read_answers(root), read_trace(root)
        if trace["inputs"] != trace_inputs(root, answers):
            raise ValueError(
                "Company or inbox changed. Rebuild both with build_messages.py."
            )
        self.lines = trace["lines"]
        self.seed = trace["seed"] if seed is None else seed
        self.roster = answers["people"]
        self.events = {row["id"]: row for row in answers["events"]}
        self.knowledge = answers["knowledge"]
        self.mentions = trace["mentions"]
        self.data = root / "data"
        self.order_path = self.data / "sales/orders.json"
        self.spent = Counter()
        self.skips = Counter()
        self.revisions = defaultdict(list)

    def remaining(self, person, at):
        week = instant(at).date().isocalendar()[:2]
        return WEEKLY_BUDGET - self.spent[person, week]

    def _delivered(self, key, version, at):
        """A previous WhatsApp does not unlock the next version of a plan."""
        for m in self.mentions:
            if (
                m["event"] != key
                or m["recipient"] != "planner"
                or m["channel"] != "whatsapp"
                or m["speaker"] not in {"rep_nw", "rep_se"}
                or instant(m["timestamp"]) > at
            ):
                continue
            for source in self.knowledge[key]:
                if source["person"] == m["speaker"]:
                    reports = snapshots(self.events[key], source)
                    if (
                        version < len(reports)
                        and m["belief"] == reports[version]
                        and reports[version]["known_from"] <= m["timestamp"][:10]
                    ):
                        return True
        return False

    def _known(self, person, at):
        """Use the latest visible report for each incident, including mistaken reports."""
        today = at.date().isoformat()
        for key, claims in self.knowledge.items():
            direct = next((c for c in claims if c["person"] == person), None)
            if not direct:
                continue
            versions = snapshots(self.events[key], direct)
            for i in reversed(range(len(versions))):
                if versions[i]["known_from"] > today:
                    continue
                if person == "planner" and not self._delivered(key, i, at):
                    continue
                yield versions[i]
                break

    def _proxy(self, person, question, choices, now):
        """Recall only earlier human words. Never expand them using private scope."""
        if (
            question["kind"] != "context"
            or question.get("sku")
            or question.get("place")
        ):
            return None
        on = question.get("on", now.date().isoformat())
        latest = {}
        for m in self.mentions:
            if (
                m["speaker"] == person
                and person != "assistant"
                and m["channel"] == "ai"
                and m["thread"].startswith(f"ai/{person}/")
                and instant(m["timestamp"]) < now
            ):
                # A later AI note can supersede an earlier one even if it is too
                # vague to quote. Messages are chronological in the trace.
                latest[m["event"]] = m
        eligible = []
        for m in latest.values():
            scope = m.get("quote_scope")
            if (
                scope
                and scope["customer"] == question.get("customer")
                and scope["start"] <= on <= scope["end"]
            ):
                eligible.append(m)
        if len(eligible) != 1:
            return None
        m = eligible[0]
        # Never quote a superseded statement. Only veto on a newer vintage,
        # without expanding the dates or scope in the source.
        if any(
            b["id"] == m["event"] and b["known_from"] > m["belief"]["known_from"]
            for b in self._known(person, now)
        ):
            return None
        if choice := choices.get((m["quote_scope"]["fact_type"], None)):
            source = {k: m[k] for k in ("timestamp", "thread", "speaker", "text")}
            return {"option": choice, "via": "ai", "source": source}
        return None

    def _observed_transfer(self, belief, question, now):
        """Check the precise booking day. An open-ended belief cannot certify later sales."""
        day = question.get("on", now.date().isoformat())
        # Loads have a date but no timestamp. Publish them only at day close.
        if day == now.date().isoformat() and now.time() != time.max:
            return False
        with (self.data / "erp/items.csv").open(encoding="utf-8") as file:
            bins = {row["sku"]: row["warehouse_code"] for row in csv.DictReader(file)}
        path = (self.data / "warehouse/warehouse.sqlite").resolve().as_uri()
        with closing(sqlite3.connect(path + "?mode=ro", uri=True)) as db:
            row = db.execute(
                """SELECT 1 FROM loads WHERE day=? AND origin=? AND destination=?
                   AND kind='sale' AND bin=? AND units>0 LIMIT 1""",
                (day, question["place"], belief["places"][1], bins[question["sku"]]),
            ).fetchone()
        return row is not None

    def answer(self, person, question, options, at):
        """Return {option, via, ...} or None. See docs/people.md for public coordinates."""
        now = instant(at)
        if question["kind"] not in {"context", "data"}:
            raise ValueError("Expected context or data")
        if not (question.get("place") or question.get("customer")):
            raise ValueError("Supply a place or customer")
        if question["kind"] == "data" and person not in BOOKKEEPERS:
            return None
        if (
            "on" in question
            and date.fromisoformat(question["on"]).isoformat() != question["on"]
        ):
            raise ValueError("Use an ISO calendar date")
        choices = {option_key(o): o for o in options}
        if len(choices) != len(options) or any(
            not o["label"] or o["fact_type"] not in FACT_TYPES for o in options
        ):
            raise ValueError(
                "Each option needs a label and a distinct fact type/classification"
            )
        issue = issue_key(person, question)
        revisions = self.revisions.get(claim_key(person, question, at), ())
        change = max(
            (r for r in reversed(revisions) if r["at"] <= now),
            key=lambda r: r["at"],
            default=None,
        )
        if change:
            if change["option"] is None or option_key(change["option"]) not in choices:
                return None
            return {
                "option": choices[option_key(change["option"])],
                "via": "correction",
                "why": change["why"],
            }

        if proxy := self._proxy(person, question, choices, now):
            return proxy
        if self.skips[issue] >= 2 or not self.remaining(person, now):
            return None

        week = now.date().isocalendar()[:2]
        self.spent[person, week] += 1
        profile = self.roster[person]
        rng = Random(
            f"{self.seed}:{issue}:{now.isoformat()}:{self.spent[person, week]}"
        )
        if rng.random() >= profile["willingness"]:
            self.skips[issue] += 1
            return None

        candidates = [
            b
            for b in self._known(person, now)
            if matches(b, question, now.date().isoformat(), self.lines)
        ]
        if len(candidates) == 1 and rng.random() < profile["reliability"]:
            belief = candidates[0]
            if question["kind"] == "data":
                target = choices.get(("none", "transfer"))
                if target and self._observed_transfer(belief, question, now):
                    return {
                        "option": target,
                        "via": "person",
                        "why": "It went to another depot.",
                    }
            elif belief["fact_type"] != "none" and (
                target := choices.get((belief["fact_type"], None))
            ):
                stated = {k: deepcopy(belief[k]) for k in STATED if k in belief}
                reply = {"option": target, "via": "person", "stated": stated}
                if reason := DISPLAY_CHANGES.get(belief["id"]):
                    reply["why"] = reason
                return reply

        # Uncertainty is not a license to invent a different incident.
        if unsure := choices.get(("none", None)):
            return {"option": unsure, "via": "person"}
        return None

    def revise(self, person, question, at, *, option=None, why=""):
        """Replace an earlier answer, or withdraw it with option=None."""
        if option is not None and (
            option["fact_type"] not in FACT_TYPES or not option["label"]
        ):
            raise ValueError("Invalid replacement")
        self.revisions[claim_key(person, question, at)].append(
            {"at": instant(at), "option": deepcopy(option), "why": why}
        )

    @cached_property
    def _orders(self):
        return json.loads(self.order_path.read_text(encoding="utf-8"))

    def _shares(self, report, now):
        """Shop share of each depot SKU over four weeks before the cutoff and start."""
        closed = now.date() + timedelta(days=int(now.time() == time.max))
        stop = min(closed, date.fromisoformat(report["start"]))
        start, stop = (stop - timedelta(days=28)).isoformat(), stop.isoformat()
        total, affected = Counter(), Counter()
        for ticket in self._orders:
            if start <= ticket["date"] < stop and ticket["depot"] in report["places"]:
                for sku, units in ticket["units"].items():
                    key = ticket["depot"], sku
                    total[key] += units
                    if ticket["customer"] in report["customers"]:
                        affected[key] += units
        # Units and cases have the same share within one SKU.
        return {key: affected[key] / volume for key, volume in total.items() if volume}

    def review(self, plan, at):
        """Return suggested case edits for the coming Monday through Sunday."""
        now = instant(at)
        monday = now.date() + timedelta(days=7 - now.weekday())
        rows = plan.to_dict("records") if hasattr(plan, "to_dict") else list(plan)
        for row in rows:
            if (
                "action" in row
                or "before" in row
                or row.get("date", monday.isoformat()) != monday.isoformat()
                or row.get("proposed", row["cases"]) != row["cases"]
            ):
                raise ValueError("Review a fresh proposal for the coming Monday only")
        planner = self.roster["planner"]
        edits = []
        for report in self._known("planner", now):
            kind = report["fact_type"]
            if kind not in {"promotion", "closure"} or not report["end"]:
                continue
            first = max(monday, date.fromisoformat(report["start"]))
            last = min(monday + timedelta(days=6), date.fromisoformat(report["end"]))
            if first > last:
                continue
            rng = Random(f"{self.seed}:review:{monday}:{report['id']}")
            if rng.random() >= planner["willingness"]:
                continue
            up = kind == "promotion"
            error = rng.random() >= planner["reliability"]
            # Illustrative shop-level assumptions. A rep's size claim is unverified.
            fraction = (1.0 if error else 0.5) if up else (-0.5 if error else -1.0)
            fraction *= ((last - first).days + 1) / 7
            shares = self._shares(report, now)
            shops = ", ".join(report["customers"])
            if up:
                why = f"Give {shops} a bit extra for the offer."
            elif error:
                why = f"Keep some back in case of early reopening at {shops}."
            else:
                why = f"Trim the run for the refit at {shops}."
            for row in rows:
                if (
                    row["depot"] not in report["places"]
                    or row["sku"] not in report["products"]
                    or kind in row.get("covered", ())
                ):
                    continue
                cases = row["cases"]
                base = row.get("baseline_cases", cases)
                if (up and cases > base) or (not up and cases < base) or not cases:
                    continue
                share = shares.get((row["depot"], row["sku"]), 0)
                proposed = max(0, round(cases * (1 + fraction * share)))
                if proposed != cases:
                    edits.append(
                        {
                            "depot": row["depot"],
                            "sku": row["sku"],
                            "before": cases,
                            "cases": proposed,
                            "why": why,
                        }
                    )
        return {"accepted": not edits, "edits": edits}


@cache
def _default():
    return People()


def answer(person, question, options, at):
    return _default().answer(person, question, options, at)


def review(plan, at):
    return _default().review(plan, at)
