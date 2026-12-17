"""One-day procurement demonstration. No generated panel or model required."""

import json
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from datetime import timedelta
from fractions import Fraction
from pathlib import Path

from company.commitment import (
    ASK_AT,
    BELIEFS,
    DAY,
    DEADLINE,
    LEAD,
    QUESTION,
    TERMS,
    WORLDS,
    YES,
    at,
)
from company.lot import Lot, Signal, price
from evaluator.commitment import assess, export, pencil, plan, replay

SCRIPTS = {w.name: w for w in WORLDS}
CALL = ("rep_se", ASK_AT)


class Economics(unittest.TestCase):
    def test_incremental_sales_after_the_existing_buffer(self):
        for size, gain in [(0, -2220), (5, -2220), (20, -1220), (40, 780), (90, 780)]:
            self.assertEqual(Lot(extra=size).gain(True), gain)
        self.assertEqual(Lot(cover=130).gain(True), -1220)
        self.assertEqual(Lot(size=40).gain(True), 40)
        self.assertEqual(Lot().settle(False, False), (0, 10, 740))
        self.assertEqual(Lot().settle(True, False), (0, 40, 2960))

    def test_perfect_information_subtracts_the_best_existing_action(self):
        for p, now, value in [
            (50, 0, 390),
            (74, 0, Fraction(5772, 10)),
            (80, 180, 444),
            (100, 780, 0),
        ]:
            signal = Signal(prior=Fraction(p, 100), accuracy=1, timely=1, late=0)
            self.assertEqual(price(TERMS, signal), (now, value, value))
        self.assertEqual(TERMS.expected(Fraction(74, 100)), 0)

    def test_price_integrates_wrong_answers_in_the_same_observed_bucket(self):
        self.assertEqual(price(TERMS, BELIEFS), (0, 390, 48))
        self.assertEqual(BELIEFS.posterior(True), Fraction(78, 100))
        self.assertEqual(BELIEFS.posterior(False), Fraction(22, 100))
        self.assertEqual(BELIEFS.posterior(None), Fraction(1, 2))
        # P(yes and won) = .312, P(yes and lost) = .088. No buys on no or silence.
        self.assertEqual(312 * 780 - 88 * 2220, 48 * 1000)
        self.assertEqual(price(TERMS, replace(BELIEFS, late=0)), price(TERMS, BELIEFS))

    def test_gross_question_value_is_bounded_even_when_it_is_best_to_ignore_a_reply(self):
        for p in (0, 10, 50, 74, 80, 100):
            for accuracy in (0, 50, 78, 100):
                s = Signal(prior=Fraction(p, 100), accuracy=Fraction(accuracy, 100))
                self.assertEqual(sum(m for _, m, _ in s.observations()), 1)
                self.assertEqual(sum(m * q for _, m, q in s.observations()), s.prior)
                _, bound, value = price(TERMS, s)
                self.assertTrue(0 <= value <= bound)
                if accuracy == 50:
                    self.assertEqual(value, 0)

    def test_expiry_timing_and_both_error_prices(self):
        self.assertEqual(Lot(salvage=55).gain(False), -2220)
        self.assertEqual(Lot(salvage=55, life=8).gain(False), -570)
        self.assertEqual(Lot(shortage=78).gain(True), 2340)
        self.assertEqual(Lot(writeoff=90).gain(False), -2700)
        self.assertEqual(price(TERMS, BELIEFS, open_now=False), (0, 0, 0))
        self.assertEqual(price(TERMS, Signal(timely=0)), (0, 390, 0))
        dear = next(r for r in pencil() if r["contrast"] == "Write-off .90")
        self.assertAlmostEqual(dear["question"], 0.0576)
        self.assertFalse(dear["ask"])

    def test_invalid_terms_fail(self):
        with self.assertRaises(ValueError):
            Signal(late=Fraction(1, 2))
        with self.assertRaises(ValueError):
            Lot(salvage=75)


class ClockAndDisclosure(unittest.TestCase):
    def test_only_the_response_can_distinguish_the_early_hints(self):
        ordinary = SCRIPTS["timely"].view(ASK_AT)
        for name in ("timely", "stale", "silent", "late", "correction", "wrong", "declined"):
            world = SCRIPTS[name]
            self.assertEqual(world.view(ASK_AT), ordinary)
            self.assertEqual(world.view(DEADLINE), ordinary)
            self.assertEqual(world.view(DEADLINE, asked=("buyer", ASK_AT)), ordinary)
            self.assertEqual(world.view(at(11, 12), asked=CALL), ordinary)
            self.assertTrue(assess(ordinary)["ask"])
            self.assertFalse(plan(ordinary)["commit"])
        self.assertEqual(
            SCRIPTS["stale"].view(DEADLINE, asked=CALL),
            SCRIPTS["timely"].view(DEADLINE, asked=CALL),
        )

    def test_a_matched_planner_can_ask_or_receive_the_disclosure_for_free(self):
        for w in WORLDS:
            trace = replay(w)
            records = w.view(DEADLINE, asked=CALL if trace["sent"] else None)
            self.assertEqual(set(w.view(DEADLINE)), {r for r in records if not r.question_id})
            for field, value in plan(records).items():
                self.assertEqual(trace["with_inquiry"][field], value)
        booked = replay(SCRIPTS["booked"])
        self.assertTrue(booked["without"]["commit"])
        self.assertEqual(booked["with_inquiry"], booked["without"])
        self.assertIsNone(booked["sent"])
        self.assertEqual(booked["estimate"]["question"], 0)

    def test_free_disclosure_counts_exactly_as_much_as_the_same_requested_answer(self):
        for name in ("timely", "stale", "wrong", "correction"):
            w = SCRIPTS[name]
            routine = [*w.routine, *(replace(r, question_id=None) for r in w.replies)]
            self.assertEqual(plan(routine), plan(w.view(DEADLINE, asked=CALL)))
            self.assertEqual(assess(routine), assess(w.view(ASK_AT)))
        result = replay(SCRIPTS["volunteered"])
        self.assertIsNone(result["sent"])
        self.assertEqual(result["estimate"]["question"], 0)
        self.assertEqual(result["estimate"]["prior"], 0.78)
        self.assertEqual(result["without"]["available"], 140)
        self.assertEqual(result["without"], result["with_inquiry"])

    def test_free_follow_up_after_sending_makes_the_call_redundant(self):
        w = SCRIPTS["timely"]
        report = replace(w.replies[0], id="volunteered", question_id=None)
        result = replay(replace(w, routine=(*w.routine, report)))
        self.assertEqual(result["without"]["available"], 140)
        self.assertEqual(result["gross"], 0)
        self.assertEqual(result["net"], -0.20)

    def test_delayed_original_cannot_reinstate_a_corrected_award(self):
        w = SCRIPTS["correction"]
        first, second = w.replies
        delayed = replace(first, received=at(15))
        result = replay(replace(w, replies=(delayed, second)))
        self.assertEqual(result["with_inquiry"]["reply_id"], second.id)
        self.assertEqual(result["net"], -0.20)

    def test_copy_of_the_same_statement_cannot_hide_its_correction(self):
        w = SCRIPTS["correction"]
        first, second = w.replies
        copy = replace(first, id="second-copy", question_id=None)
        result = replay(replace(w, routine=(*w.routine, copy)))
        self.assertEqual(result["without"]["probability"], 0.78)
        self.assertEqual(result["with_inquiry"]["probability"], 0.22)
        self.assertEqual(result["with_inquiry"]["reply_id"], second.id)
        self.assertEqual(result["net"], 22.00)
        for earlier in (copy, first):
            later = first if earlier == copy else copy
            for parent in (first.id, copy.id):
                records = [*w.routine, earlier, later, replace(second, replaces=parent)]
                self.assertFalse(plan(records)["commit"])

    def test_only_the_scripted_question_time_is_available(self):
        for sent in (at(9), at(11, 10)):
            with self.assertRaises(ValueError):
                SCRIPTS["timely"].view(DEADLINE, asked=("rep_se", sent))

    def test_receipt_not_issue_controls_the_lock(self):
        w = SCRIPTS["late"]
        (late,) = w.replies
        self.assertLess(late.issued, DEADLINE)
        for delay, expected in [(0, True), (1, False)]:
            r = replace(late, received=DEADLINE + timedelta(seconds=delay))
            self.assertEqual(plan([*w.routine, r])["commit"], expected)
        self.assertFalse(plan(w.view(at(12, days=1), asked=CALL))["commit"])
        self.assertIsNone(replay(SCRIPTS["late-hint"])["sent"])
        self.assertEqual(replay(w)["estimate"], replay(SCRIPTS["timely"])["estimate"])
        self.assertEqual(replay(w)["versions"], [])

    def test_specific_quantity_date_exclusivity_and_cancellation(self):
        w = SCRIPTS["timely"]
        for change in (
            {"cases": 20},
            {"delivery": DAY + timedelta(days=1)},
            {"exclusive": False},
            {"cancelled": True},
        ):
            other = replace(w.replies[0], allocation=replace(YES, **change))
            self.assertFalse(plan([*w.view(DEADLINE), other])["commit"])

    def test_correction_replaces_only_the_named_reply_before_lock(self):
        world = SCRIPTS["correction"]
        first, second = world.replies
        self.assertEqual(second.replaces, first.id)
        self.assertEqual([x["commit"] for x in replay(world)["versions"]], [True, False])
        for bad in (
            {"replaces": "another"},
            {"received": at(16, 1)},
            {"source": "buyer"},
            {"question_id": "another"},
        ):
            altered = replace(world, replies=(first, replace(second, **bad)))
            self.assertEqual(replay(altered)["net"], -22.40)
        self.assertEqual(replay(world)["with_inquiry"]["reply_id"], second.id)

    def test_clock_matches_purchase_receipt_and_selling_day(self):
        self.assertEqual(LEAD, timedelta(days=3))
        self.assertEqual(DEADLINE.date() + LEAD, DAY)
        for w in WORLDS:
            c = replay(w)
            for name in ("without", "with_inquiry"):
                order = c[name]
                days = order["calendar"]
                self.assertEqual(len(days), 4)
                self.assertEqual(days[0]["due"], DAY)
                self.assertGreater(days[1]["due"], DAY)
                q = TERMS.size * order["commit"]
                self.assertEqual([d["ordered_pairs"] for d in days], [q, 0, 0, 0])
                self.assertEqual([d["received_pairs"] for d in days], [0, 0, 0, q])
                self.assertEqual(
                    order["available"] - order["leftover"], c["demand"] - order["missed"]
                )

    def test_published_cases_and_fee_even_when_no_one_answers(self):
        expected = {
            "timely": (7.60, 0),
            "stale": (-22.40, 22.20),
            "booked": (0, None),
            "volunteered": (0, None),
            "late-hint": (0, None),
            "silent": (-0.20, 7.80),
            "late": (-0.20, 7.80),
            "correction": (-0.20, 0),
            "wrong": (-0.20, 7.80),
            "declined": (-0.20, 0),
        }
        rows = export()["cases"]
        self.assertEqual(len(rows), len(expected))
        self.assertEqual(
            {r["case"]: (r["net"], r["loss_vs_timely_correct"]) for r in rows}, expected
        )
        for r in rows:
            self.assertEqual(r["question_id"], QUESTION)
            self.assertEqual(r["fee"], 0.20 if r["sent"] else 0)
            self.assertAlmostEqual(
                r["net"], r["without"]["cost"] - r["with_inquiry"]["cost"] - r["fee"]
            )

    def test_page_and_cli_use_the_same_deterministic_export(self):
        cmd = [sys.executable, "-m", "evaluator.commitment"]
        raw = subprocess.check_output([*cmd, "--json"])
        self.assertEqual(raw, subprocess.check_output([*cmd, "--json"]))
        data = json.loads(raw)
        self.assertIn("Fictional", data["selection"])
        for key in ("event_id", "person", "decision_id", "deadline_id", "deadline"):
            self.assertEqual(len({c[key] for c in data["cases"]}), 1)
        with tempfile.TemporaryDirectory() as folder:
            page = Path(folder) / "decision.html"
            subprocess.run([*cmd, "--page", page], check=True)
            encoded = page.read_text().split("const data = ", 1)[1].split(";\n", 1)[0]
            self.assertEqual(json.loads(encoded), data)

    def test_published_tables_match_every_exported_case_and_contrast(self):
        page = (Path(__file__).parents[1] / "docs" / "headroom-pw2e.md").read_text()

        def table(heading):
            text = page.split(heading)[1].split("\n## ")[0]
            rows = [
                line.strip("| ").split(" | ") for line in text.splitlines() if line.startswith("|")
            ]
            return rows[2:]

        def numbers(cells):
            return [None if x == "—" else float(x.replace("−", "-").strip("*")) for x in cells]

        data = export()
        for row, c in zip(table("## All ten variants"), data["cases"], strict=True):
            self.assertEqual(row[0].split()[0], c["case"])
            self.assertEqual(
                numbers(row[1:]),
                [
                    c["demand"],
                    c["without"]["available"],
                    c["with_inquiry"]["available"],
                    c["estimate"]["question"],
                    c["gross"],
                    c["net"],
                    c["loss_vs_timely_correct"],
                ],
            )
        for row, c in zip(table("## Small decision map"), data["contrasts"], strict=True):
            self.assertEqual(row[0], c["contrast"])
            self.assertEqual(
                numbers(row[1:-1]),
                [c["if_awarded"], c["otherwise"], c["best_now"], c["perfect"], c["question"]],
            )
            self.assertEqual(row[-1], "Yes" if c["ask"] else "No")
