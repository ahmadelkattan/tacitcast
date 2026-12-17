"""Simulated replies must respect the sender, the clock and the caller's options."""

import tempfile
import unittest
from copy import deepcopy
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from beliefs import snapshots
from build import build
from evaluator import read_trace
from people import FACT_TYPES, WEEKLY_BUDGET, People, instant

OPTIONS = [{"label": f.replace("_", " "), "fact_type": f} for f in sorted(FACT_TYPES)]
DATA = [
    {"label": "Internal", "fact_type": "none", "classification": "transfer"},
    {"label": "Retail", "fact_type": "none", "classification": "sale"},
    {"label": "Unsure", "fact_type": "none"},
]
UNSURE = next(o for o in OPTIONS if o["fact_type"] == "none")
OFFER = {"kind": "context", "customer": "N08", "on": "2025-08-18"}
CLOSED = {"kind": "context", "customer": "E08", "on": "2025-06-02"}


class PeopleTest(unittest.TestCase):
    """Hand-sized clocks and scopes deliberately different from the realized events."""

    def setUp(self):
        names = ["rep_nw", "rep_se", "planner", "warehouse", "finance"]
        answers = {
            "people": {k: {"willingness": 1, "reliability": 1} for k in names},
            "events": [],
            "knowledge": {},
        }
        trace = {"inputs": "test", "lines": {}, "mentions": [], "seed": 1731}
        with (
            patch("people.read_answers", return_value=answers),
            patch("people.read_trace", return_value=trace),
            patch("people.trace_inputs", return_value="test"),
        ):
            self.p = People()

        def add(key, kind, shop, depot, first, last, sources, revision=None, **extra):
            b = dict(
                start=first,
                end=last,
                customers=[shop],
                places=[depot],
                products=["J01"],
                **extra,
            )
            self.p.events[key] = dict(
                b,
                id=key,
                stage="retail",
                fact_type=kind,
                end="2025-12-28",
                customers=[shop, depot[0] + "09"],
                products=["J01", "J02"],
                gain=999,
            )
            claims = []
            for person, learned, updated in sources:
                revisions = []
                if updated:
                    revisions.append(
                        {"known_from": updated, "belief": dict(b, end=revision)}
                    )
                claims.append(
                    {
                        "person": person,
                        "known_from": learned,
                        "belief": b,
                        "revisions": revisions,
                    }
                )
            self.p.knowledge[key] = claims
            return snapshots(self.p.events[key], claims[0])

        self.closure = add(
            "renovation",
            "closure",
            "E08",
            "East",
            "2025-06-02",
            "2025-06-22",
            [
                ("rep_se", "2025-05-23", "2025-06-20"),
                ("planner", "2025-05-29", "2025-06-24"),
            ],
            revision="2025-07-02",
        )
        self.offer = add(
            "promotion",
            "promotion",
            "N08",
            "North",
            "2025-08-18",
            "2025-08-31",
            [
                ("rep_nw", "2025-08-13", "2025-08-21"),
                ("planner", "2025-08-16", "2025-08-23"),
            ],
            revision="2025-08-24",
            quote="three times our usual orders",
        )
        add(
            "transfers",
            "none",
            "",
            "East",
            "2025-09-08",
            "2025-09-28",
            [("warehouse", "2025-09-11", None), ("finance", "2025-09-15", None)],
        )
        add(
            "cooler",
            "lasting_change",
            "E03",
            "East",
            "2025-03-01",
            None,
            [("rep_se", "2025-03-02", None)],
        )
        add(
            "false_claim",
            "promotion",
            "S05",
            "South",
            "2025-11-10",
            "2025-11-16",
            [("rep_se", "2025-11-14", None)],
        )
        self.p.events["false_claim"]["is_true"] = False
        self.p._orders = [
            {"date": day, "customer": shop, "depot": depot, "units": {"J01": units}}
            for day, depot in [("2025-05-20", "East"), ("2025-08-10", "North")]
            for shop, units in [(depot[0] + "08", 10), (depot[0] + "02", 90)]
        ]
        self.ai = {
            "speaker": "rep_nw",
            "event": "promotion",
            "recipient": None,
            "channel": "ai",
            "timestamp": "2025-08-13T10:00:00Z",
            "thread": "ai/rep_nw/abc",
            "text": "N08 are doing an offer 18 to 31 Aug. Can you tidy up the visit note?",
            "belief": self.offer[0],
            "quote_scope": {
                "customer": "N08",
                "start": "2025-08-18",
                "end": "2025-08-31",
                "fact_type": "promotion",
            },
        }
        self.p.mentions = [
            {
                "speaker": "rep_se",
                "recipient": "planner",
                "channel": "whatsapp",
                "event": "renovation",
                "timestamp": stamp,
                "belief": b,
            }
            for b, stamp in zip(
                self.closure, ["2025-05-29T11:00:00Z", "2025-06-25T13:00:00Z"]
            )
        ] + [
            self.ai,
            {
                "speaker": "rep_nw",
                "recipient": "planner",
                "channel": "whatsapp",
                "event": "promotion",
                "timestamp": "2025-08-16T12:00:00Z",
                "belief": self.offer[0],
            },
        ]

    def test_partial_scope_and_exact_time_of_slipped_reopening(self):
        ask = self.p.answer
        self.assertEqual(ask("rep_se", CLOSED, OPTIONS, "2025-05-22")["option"], UNSURE)
        reply = ask("rep_se", CLOSED, OPTIONS, "2025-05-23")
        self.assertEqual(reply["stated"], self.p.knowledge["renovation"][0]["belief"])
        reply["stated"]["customers"].clear()
        for q in (dict(CLOSED, customer="E09"), dict(CLOSED, sku="J02")):
            self.assertEqual(ask("rep_se", q, OPTIONS, "2025-06-01")["option"], UNSURE)
        q = dict(CLOSED, on="2025-06-29")
        self.assertEqual(ask("rep_se", q, OPTIONS, "2025-06-19")["option"], UNSURE)
        result = ask("rep_se", q, OPTIONS, "2025-06-20T00:00:00Z")
        self.assertEqual(result["stated"]["end"], "2025-07-02")

    def test_open_ended_report_and_wrong_sender(self):
        q = {"kind": "context", "customer": "E03", "on": "2025-06-15"}
        self.assertEqual(
            self.p.answer("rep_nw", q, OPTIONS, "2025-06-15")["option"], UNSURE
        )
        reply = self.p.answer("rep_se", q, OPTIONS, "2025-06-15")
        self.assertIsNone(reply["stated"]["end"])
        self.assertEqual(reply["option"]["fact_type"], "lasting_change")
        self.assertIn("more chilled", reply["why"])

    def test_person_can_overstate_size_or_hold_a_false_belief(self):
        reply = self.p.answer("rep_nw", dict(OFFER, sku="J01"), OPTIONS, "2025-08-16")
        self.assertEqual(reply["via"], "person")
        self.assertEqual(reply["stated"]["quote"], "three times our usual orders")
        self.assertNotIn("gain", reply["stated"])
        q = {"kind": "context", "customer": "S05", "on": "2025-11-14"}
        reply = self.p.answer("rep_se", q, OPTIONS, "2025-11-15")
        self.assertEqual(reply["option"]["fact_type"], "promotion")
        self.assertNotIn("is_true", reply["stated"])

    @patch.object(People, "_observed_transfer", return_value=True)
    def test_reconciliation_does_not_interrupt_a_rep_or_reveal_a_late_answer(
        self, observed
    ):
        q = {"kind": "data", "place": "East", "sku": "J01", "on": "2025-09-10"}
        ask = self.p.answer
        for person in ("rep_se", "planner"):
            self.assertIsNone(ask(person, q, DATA, "2025-09-17"))
            self.assertEqual(self.p.remaining(person, "2025-09-17"), WEEKLY_BUDGET)
        self.assertEqual(ask("warehouse", q, DATA, "2025-09-12")["option"], DATA[0])
        self.assertEqual(ask("finance", q, DATA, "2025-09-12")["option"], DATA[-1])
        self.assertEqual(ask("finance", q, DATA, "2025-09-15")["option"], DATA[0])
        self.assertEqual(observed.call_count, 2)

    def test_only_closed_days_with_outbound_bookings_qualify(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            seed = build(root)
            trace = {"inputs": "test", "lines": {}, "mentions": [], "seed": seed}
            with (
                patch("people.read_trace", return_value=trace),
                patch("people.trace_inputs", return_value="test"),
            ):
                p = People(root)
            for person in ("warehouse", "finance"):
                p.roster[person].update(reliability=1, willingness=1)
            q = {"kind": "data", "place": "East", "sku": "S02", "on": "2025-09-15"}
            for person, query, cutoff, option in [
                ("warehouse", q, "2025-09-15T16:00:00Z", DATA[-1]),
                ("warehouse", q, "2025-09-15", DATA[0]),
                ("finance", dict(q, place="West"), "2025-09-16", DATA[-1]),
                ("finance", dict(q, sku=None), "2025-09-16", DATA[-1]),
                ("warehouse", dict(q, on="2025-11-18"), "2025-11-18", DATA[-1]),
                ("finance", q, "2025-11-18", DATA[0]),
            ]:
                with self.subTest(person=person, query=query, at=cutoff):
                    self.assertEqual(
                        p.answer(person, query, DATA, cutoff)["option"], option
                    )

    def test_proxy_needs_earlier_exact_human_words_and_defers_on_details(self):
        at = instant(self.ai["timestamp"])
        ask = self.p.answer
        self.assertEqual(ask("rep_nw", OFFER, OPTIONS, at)["via"], "person")
        self.p.roster["rep_nw"]["willingness"] = 0
        self.assertIsNone(
            ask("rep_nw", dict(OFFER, sku="J01"), OPTIONS, at + timedelta(seconds=1))
        )
        self.assertEqual(self.p.remaining("rep_nw", at), 0)
        reply = ask("rep_nw", OFFER, OPTIONS, at + timedelta(seconds=2))
        self.assertEqual(reply["via"], "ai")
        self.assertNotIn("stated", reply)
        for field in ("speaker", "thread", "text", "timestamp"):
            self.assertEqual(reply["source"][field], self.ai[field])
        self.ai["speaker"] = "assistant"
        self.assertIsNone(ask("rep_nw", OFFER, OPTIONS, at + timedelta(seconds=3)))

    def test_unspoken_dates_and_superseded_quotes_are_not_free_evidence(self):
        self.ai["quote_scope"]["end"] = "2025-08-20"
        q = dict(OFFER, on="2025-08-30")
        self.assertEqual(
            self.p.answer("rep_nw", q, OPTIONS, "2025-08-17")["via"], "person"
        )
        self.assertEqual(
            self.p.answer("rep_nw", OFFER, OPTIONS, "2025-08-20")["via"], "ai"
        )
        reply = self.p.answer("rep_nw", OFFER, OPTIONS, "2025-08-21")
        self.assertEqual(reply["via"], "person")
        self.assertEqual(reply["stated"]["end"], "2025-08-24")
        self.assertEqual(
            self.p.answer("rep_nw", q, OPTIONS, "2025-08-21")["option"], UNSURE
        )

    def test_correction_then_withdrawal_supersedes_proxy_for_one_observation(self):
        p = self.p
        p.revise("rep_nw", OFFER, "2025-08-19", option=UNSURE, why="Wrong shop")
        p.revise("rep_nw", OFFER, "2025-08-20", option=OPTIONS[0])
        p.revise("rep_nw", OFFER, "2025-08-20")
        self.assertEqual(p.answer("rep_nw", OFFER, OPTIONS, "2025-08-18")["via"], "ai")
        self.assertEqual(
            p.answer("rep_nw", OFFER, OPTIONS, "2025-08-19")["why"], "Wrong shop"
        )
        self.assertIsNone(p.answer("rep_nw", OFFER, OPTIONS, "2025-08-20"))
        other = dict(OFFER, on="2025-08-19")
        self.assertEqual(p.answer("rep_nw", other, OPTIONS, "2025-08-20")["via"], "ai")
        self.assertEqual(p.remaining("rep_nw", "2025-08-20"), WEEKLY_BUDGET)

    def test_budget_and_two_skips_across_weeks_despite_rotating_issue_names(self):
        p = self.p
        q = {"kind": "context", "customer": "W12"}
        for _ in range(WEEKLY_BUDGET):
            self.assertIsNotNone(p.answer("rep_nw", q, OPTIONS, "2025-07-18"))
        self.assertIsNone(p.answer("rep_nw", q, OPTIONS, "2025-07-18"))
        self.assertEqual(p.remaining("rep_se", "2025-07-18"), WEEKLY_BUDGET)
        p.roster["rep_nw"]["willingness"] = 0
        for i, when in enumerate(("2025-07-21", "2025-07-28")):
            self.assertIsNone(
                p.answer("rep_nw", dict(q, issue=i, on=when), OPTIONS, when)
            )
            self.assertEqual(p.remaining("rep_nw", when), WEEKLY_BUDGET - 1)
        p.roster["rep_nw"]["willingness"] = 1
        self.assertIsNone(p.answer("rep_nw", dict(q, sku=""), OPTIONS, "2025-08-04"))
        self.assertEqual(p.remaining("rep_nw", "2025-08-04"), WEEKLY_BUDGET)

    def test_ambiguity_and_unreliable_recall_do_not_invent_new_facts(self):
        q = {"kind": "context", "place": "East", "on": "2025-06-02"}
        self.assertEqual(
            self.p.answer("rep_se", q, OPTIONS, "2025-06-02")["option"], UNSURE
        )
        self.p.roster["rep_se"]["reliability"] = 0
        self.assertEqual(
            self.p.answer("rep_se", CLOSED, OPTIONS, "2025-06-02"),
            {"option": UNSURE, "via": "person"},
        )

    def test_planner_needs_each_delivery_and_own_knowledge_date(self):
        p = self.p
        first, update = [instant(m["timestamp"]) for m in p.mentions[:2]]
        second = timedelta(seconds=1)
        ask = p.answer
        self.assertEqual(
            ask("planner", CLOSED, OPTIONS, first - second)["option"], UNSURE
        )
        self.assertEqual(
            ask("planner", CLOSED, OPTIONS, first)["stated"]["end"], "2025-06-22"
        )
        self.assertEqual(
            ask("planner", CLOSED, OPTIONS, update - second)["stated"]["end"],
            "2025-06-22",
        )
        self.assertEqual(
            ask("planner", CLOSED, OPTIONS, update)["stated"]["end"], "2025-07-02"
        )
        p.mentions[1]["timestamp"] = "2025-06-21T11:00:00Z"
        self.assertEqual(
            ask("planner", CLOSED, OPTIONS, "2025-06-22")["stated"]["end"], "2025-06-22"
        )

    def test_planner_sizes_edits_by_affected_shop_share_and_days(self):
        p = self.p
        proposal = [
            {"depot": "East", "sku": "J01", "cases": 700},
            {"depot": "East", "sku": "J02", "cases": 700},
            {"depot": "North", "sku": "J01", "cases": 700},
        ]
        prior = deepcopy(proposal)
        # Later sales, even before the event, cannot enter the current estimate.
        p._orders.append(
            {
                "date": "2025-06-01",
                "depot": "East",
                "customer": "E08",
                "units": {"J01": 999},
            }
        )
        first = instant(p.mentions[0]["timestamp"])
        self.assertTrue(p.review(proposal, first - timedelta(seconds=1))["accepted"])
        (edit,) = p.review(proposal, first)["edits"]
        self.assertEqual(edit["cases"], 630)
        for invalid in [
            edit,
            dict(proposal[0], date="2025-06-09"),
            dict(proposal[0], proposed=900),
        ]:
            with self.assertRaises(ValueError):
                p.review([invalid], first)
        p._orders.pop()
        update = instant(p.mentions[1]["timestamp"])
        self.assertTrue(p.review(proposal, update - timedelta(seconds=1))["accepted"])
        (edit,) = p.review(proposal, update)["edits"]
        self.assertEqual(edit["cases"], 670)  # 10% share, 3 of 7 days.
        self.assertEqual(proposal, prior)
        p.mentions.pop(1)
        self.assertTrue(p.review(proposal, update)["accepted"])

    def test_planner_respects_coverage_and_never_uses_realized_uplift(self):
        p = self.p
        row = {"depot": "North", "sku": "J01", "cases": 100}
        at = "2025-08-17"
        expected = p.review([row], at)
        self.assertEqual(expected["edits"][0]["cases"], 105)
        p.events["promotion"].update(gain=0, end="2025-07-01", customers=["N09"])
        self.assertEqual(p.review([row], at), expected)
        self.assertTrue(p.review([dict(row, covered=["promotion"])], at)["accepted"])
        self.assertTrue(p.review([dict(row, baseline_cases=75)], at)["accepted"])
        p.roster["planner"]["reliability"] = 0
        self.assertEqual(p.review([row], at)["edits"][0]["cases"], 110)
        p.roster["planner"]["willingness"] = 0
        self.assertTrue(p.review([row], at)["accepted"])


class RecordedPeopleTest(unittest.TestCase):
    def test_delivered_reports_and_direct_answers_in_tour(self):
        from build_messages import generate

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            seed = build(root)
            generate(root, seed, mode="replay")
            p = People(root)
            for profile in p.roster.values():
                profile.update(reliability=1, willingness=1)
            for key, person in [("renovation", "rep_se"), ("promotion", "rep_nw")]:
                claims = {r["person"]: r for r in p.knowledge[key]}
                for i, version in enumerate(
                    [claims[person], *claims[person]["revisions"]]
                ):
                    stated = version["belief"]
                    q = {
                        "kind": "context",
                        "customer": stated["customers"][0],
                        "sku": stated["products"][0],
                        "on": stated["start"],
                    }
                    reply = p.answer(person, q, OPTIONS, version["known_from"])
                    self.assertEqual(reply["via"], "person")
                    self.assertEqual(reply["stated"], stated)
                    deliveries = [
                        m
                        for m in read_trace(root)["mentions"]
                        if m["event"] == key
                        and m["recipient"] == "planner"
                        and m["belief"]["known_from"] == version["known_from"]
                    ]
                    self.assertTrue(deliveries)
                    at = instant(deliveries[0]["timestamp"])
                    expected = snapshots(p.events[key], claims["planner"])[i]
                    self.assertIn(expected, list(p._known("planner", at)))
