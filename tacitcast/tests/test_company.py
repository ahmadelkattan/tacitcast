"""Black-box checks on the default seed. Only evaluator reads hidden answers."""

import tempfile
import unittest
from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import yaml

from build import build
from company.design import configuration
from company.simulation import simulate
from evaluator import fingerprints, read_answers
from sources import load_tables, messages
from trust import reconcile


def dates(start, count, offset=0):
    return (
        pd.date_range(date.fromisoformat(start) + timedelta(days=offset), periods=count)
        .strftime("%Y-%m-%d")
        .tolist()
    )


def during(frame, spec, offset=0, days=None):
    return frame[frame.date.isin(dates(spec["start"], days or spec["days"], offset))]


class CompanyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.cfg = configuration(1731)
        cls.events = cls.cfg["events"] | cls.cfg["controls"] | cls.cfg["background"]
        build(cls.root)
        cls.data = cls.root / "data"
        cls.tables = load_tables(cls.data)
        cls.orders = cls.tables["orders"]
        cls.production = cls.tables["production"]
        cls.stock = cls.tables["stock"]
        cls.answers = read_answers(cls.root)
        cls.truth = {r["id"]: r for r in cls.answers["events"]}

    def test_seed_reproduces_every_byte(self):
        with tempfile.TemporaryDirectory() as copy:
            build(Path(copy), self.cfg["seed"])
            self.assertEqual(fingerprints(self.root), fingerprints(Path(copy)))

    def test_resize_without_rewriting_the_simulator(self):
        changed = deepcopy(self.cfg)
        changed["controls"]["transfers"]["cases"] = 10
        changed["supply"]["material_cover_days"] = 0
        run = simulate(changed, changed["seed"])
        self.assertGreater(run.downtime.sum(), 0)
        # Each line total is distributed over up to four separately rounded rows.
        from company.catalog import LINES

        for line in set(LINES):
            subset = [v == line for v in LINES]
            self.assertLessEqual(
                run.downtime[:, subset].sum(1).max(),
                changed["background"]["routine"]["max_minutes"] + sum(subset) / 2,
            )
        self.assertLessEqual(run.downtime.max(), changed["background"]["routine"]["max_minutes"])
        self.assertEqual(run.transfers.sum(), 10 * changed["controls"]["transfers"]["days"])
        self.assertTrue((run.stock >= 0).all())
        self.assertGreater(run.unfilled.sum(), self.stock.unfilled.sum())

    def test_company(self):
        t = self.tables
        self.assertEqual(self.orders.date.nunique(), 728)
        self.assertEqual(len(t["customers"]), 60)
        self.assertEqual(len(t["items"]), 10)
        self.assertEqual(len(t["allocations"]), 104 * 4 * 10)
        self.assertEqual(set(t["items"].storage), {"chilled", "ambient"})
        self.assertTrue((t["items"][["stockout_cost", "leftover_cost"]] > 0).all().all())
        self.assertEqual(set(t["customers"].channel), {"supermarket", "grocery", "kiosk"})
        juice = self.orders[self.orders.sku.str.startswith("J")].groupby("date").cases.sum()
        self.assertGreater(
            juice[juice.index.str.startswith("2024-07")].mean(),
            1.4 * juice[juice.index.str.startswith("2024-01")].mean(),
        )

    def test_flow_conservation_and_lost_sales(self):
        stock, t = self.stock, self.tables
        self.assertTrue((stock.opening + stock.received - stock.shipped == stock.cases).all())
        self.assertTrue((stock.cases >= 0).all())
        prev = stock.groupby(["site", "sku"]).cases.shift()
        self.assertTrue((prev.isna() | prev.eq(stock.opening)).all())
        loads = t["dispatches"]
        by_site = stock.set_index(["date", "site", "sku"])
        sent = loads.groupby(["date", "origin", "sku"]).cases.sum()
        self.assertTrue(by_site.shipped.eq(sent.reindex(by_site.index, fill_value=0)).all())
        central = by_site.xs("Central", level="site")
        made = t["production"].set_index(["date", "sku"]).cases
        self.assertTrue(central.received.eq(made).all())
        local = by_site.drop("Central", level="site")
        received = loads.groupby(["date", "destination", "sku"]).cases.sum()
        self.assertTrue(local.received.eq(received.reindex(local.index, fill_value=0)).all())
        demand = self.orders.groupby(["date", "depot", "sku"]).cases.sum()
        billed = t["invoices"].groupby(["dispatch_date", "depot", "sku"]).cases.sum()
        self.assertTrue(
            local.unfilled.eq(
                demand.reindex(local.index, fill_value=0)
                - billed.reindex(local.index, fill_value=0)
            ).all()
        )
        ingredients = t["materials"].set_index("material").opening_kits
        for material, opening in ingredients.items():
            deliveries = t["receipts"].query("material == @material").groupby("date").kits.sum()
            juice = material in {"Concentrate", "Closures"}
            used = self.production[self.production.sku.str.startswith("J").eq(juice)]
            issues = used.groupby("date").cases.sum()
            balance = opening + (deliveries.reindex(issues.index, fill_value=0) - issues).cumsum()
            self.assertTrue((balance >= 0).all())

    def test_partial_fridge_and_whole_store_closure(self):
        for name in ("renovation", "fridge"):
            e = self.events[name]
            store = self.orders[self.orders.customer.isin(e["customers"])]
            affected = store[store.sku.isin(e["products"])]
            if name == "fridge":
                self.assertGreater(during(affected, e).cases.sum(), 0)
                self.assertGreater(during(store[~store.sku.isin(e["products"])], e).cases.sum(), 0)
            else:
                self.assertTrue(during(store, e).empty)
            self.assertFalse(during(affected, e, e["days"], 1).empty)
        self.assertEqual(self.truth["renovation"]["slip"], 7)
        self.assertTrue(self.production.downtime_minutes.gt(0).any())
        self.assertEqual(set(self.production.reason), {"", "changeover", "cleaning", "mechanical"})

    def test_interventions_against_the_same_noise(self):
        # A true effect need not overcome natural variation relative to last week.
        import numpy as np

        from company.catalog import CUSTOMERS, SKUS
        from company.simulation import demand, window

        run = simulate(self.cfg, 1731)
        for key, event in self.cfg["events"].items():
            if key == "renovation":
                continue
            with self.subTest(key=key):
                cfg = deepcopy(self.cfg)
                del cfg["events"][key]
                ordinary, _, _ = demand(cfg, run.days, 1731)
                diff = (run.orders - ordinary).reshape(len(run.days), len(CUSTOMERS), -1)
                ix = np.ix_(
                    window(run.days, event),
                    np.isin(CUSTOMERS, event["customers"]),
                    np.isin(SKUS, event["products"]),
                )
                signed = diff[ix] * (1 if "gain" in event else -1)
                self.assertGreater(signed.sum(), 0)
                self.assertTrue((signed >= 0).all())
                diff[ix] = 0
                if key == "fridge":
                    recovery = window(run.days, event, event["days"], event["rebound_days"])
                    self.assertLessEqual(diff[recovery].sum(), signed.sum())
                    diff[recovery] = 0
                self.assertFalse(diff.any())

    def test_ranges_are_sourced_and_drawn_in_the_builder(self):
        import re

        from evaluator.development import DEV_SEEDS

        lines = Path("settings.yaml").read_text().splitlines()
        for i, line in enumerate(lines):
            if line.strip() == "ranges:":
                for field in lines[i + 1 :]:
                    if not field.startswith("      "):
                        break
                    self.assertRegex(field, re.compile(r"\] +# .{10,}"))
        draws = [configuration(s) for s in DEV_SEEDS]
        for key in self.cfg["events"]:
            events = [d["events"][key] for d in draws]
            self.assertGreater(len({e["start"] for e in events}), 1)
            self.assertGreater(len({tuple(e["customers"]) for e in events}), 1)
            for name, (lo, hi) in events[0]["ranges"].items():
                values = [e[name] - (e.get("slip", 0) if name == "days" else 0) for e in events]
                self.assertTrue(all(lo <= x <= hi for x in values))
                self.assertGreater(len(set(values)), 1)
        self.assertEqual({d["events"]["fridge"]["recovery"] == 0 for d in draws}, {False, True})
        with tempfile.TemporaryDirectory() as path:
            build(Path(path), 12001)
            rows = {r["id"]: r for r in read_answers(Path(path))["events"]}
            for name, e in draws[1]["events"].items():
                self.assertEqual(rows[name]["customers"], e["customers"])
                self.assertEqual(rows[name]["start"], e["start"])

    def test_knowledge_vintages_and_scope(self):
        from evaluator.perfect import belief_at

        def prior(day):
            return (date.fromisoformat(day) - timedelta(days=1)).isoformat()

        for records in self.answers["knowledge"].values():
            for record in records:
                self.assertIsNone(belief_at(record, prior(record["known_from"])))
                last = None
                for vintage in [record, *record["revisions"]]:
                    when = vintage["known_from"]
                    self.assertEqual(belief_at(record, prior(when)), last)
                    last = vintage["belief"]
                    self.assertEqual(belief_at(record, when), last)
                    self.assertTrue(
                        {"start", "end", "places", "customers", "products"} <= last.keys()
                    )
        (south,) = self.answers["knowledge"]["south"]
        self.assertEqual(south["mention_probability"], 0)
        self.assertEqual(south["person"], "rep_se")
        self.assertLess(len(south["belief"]["customers"]), len(self.truth["south"]["customers"]))
        self.assertNotEqual(south["belief"]["end"], self.truth["south"]["end"])
        shops = self.tables["customers"].set_index("customer")
        for key in ("renovation", "fridge", "promotion", "shelf", "cooler"):
            self.assertEqual(set(shops.loc[self.events[key]["customers"]].channel), {"grocery"})
        for key in ("renovation", "promotion"):
            rep, planner = self.answers["knowledge"][key]
            self.assertLess(
                rep["revisions"][0]["known_from"], planner["revisions"][0]["known_from"]
            )
        self.assertIn("triple", self.answers["knowledge"]["promotion"][0]["belief"]["quote"])

    def test_moving_holiday(self):
        e = self.events["holiday"]
        holidays = self.tables["calendar"].query("holiday == 1").date.tolist()
        self.assertEqual(holidays, dates(e["start"], 7) + dates(e["start"], 7, 354))
        for delta in [0, e["cycle_days"]]:
            week = during(self.orders, e, delta)
            prior = during(self.orders, e, delta - 7)
            self.assertAlmostEqual(week.cases.sum() / prior.cases.sum(), 1 + e["gain"], delta=0.09)
        self.assertEqual(self.answers["knowledge"]["holiday"], [])

    def test_warehouse_transfer_gap_and_billing_lag(self):
        e = self.events["transfers"]
        invoices = self.tables["invoices"]
        self.assertTrue((invoices.date > invoices.dispatch_date).all())
        report = reconcile(self.tables, self.data)
        gaps = report[report.status.eq("unreconciled")]
        self.assertEqual(gaps.date.tolist(), dates(e["start"], 21))
        self.assertEqual(set(gaps.source), {"warehouse vs ERP"})
        self.assertTrue((gaps.actual - gaps.expected == e["cases"]).all())
        self.assertTrue(gaps.reason.str.contains("another depot").all())
        self.assertEqual(set(report.as_of), {invoices.date.max()})
        before = reconcile(self.tables, self.data, as_of="2025-01-15")
        pending = before[before.status.eq("unreconciled")]
        self.assertEqual(set(pending.date), {"2025-01-15"})
        self.assertTrue(pending.expected.isna().all())

    def test_breaking_a_source_total_is_visible(self):
        altered = self.tables["allocations"].copy()
        altered.loc[0, "cases"] += 1
        check = reconcile(self.tables | {"allocations": altered}, self.data)
        errors = check.query("source == 'allocation' and status == 'unreconciled'")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors.date.iloc[0], altered.date.iloc[0])

    def test_a_missing_order_line_breaks_the_native_close(self):
        tickets = self.tables["orders"]
        dropped = tickets[tickets.cases.gt(0)].index[0]
        damaged = self.tables | {"orders": tickets.drop(index=dropped)}
        checks = reconcile(damaged, self.data)
        errors = checks.query("figure == 'orders.cases' and status == 'unreconciled'")
        self.assertEqual(errors.date.tolist(), [tickets.loc[dropped, "date"]])

    def test_issued_schedule_control_precedes_production(self):
        schedule = self.tables["production_plan"].copy()
        schedule.loc[schedule.issued == "2025-06-01", "planned_cases"] = 0
        for day in ("2025-05-31", "2025-06-01"):
            report = reconcile(self.tables | {"production_plan": schedule}, self.data, as_of=day)
            gaps = report.query(
                "figure == 'production_plan.planned_cases' and status == 'unreconciled'"
            )
            self.assertEqual(gaps.date.tolist(), [] if day < "2025-06-01" else [day])

    def test_stockout(self):
        lost = self.stock[self.stock.unfilled.gt(0)]
        self.assertTrue(lost.cases.eq(0).all())
        total = 0
        for key in ("stockout", "short_east", "short_west", "short_south"):
            e = self.events[key]
            rows = during(lost[lost.site.eq(e["depot"]) & lost.sku.eq(e["sku"])], e)
            self.assertEqual(rows.date.tolist(), self.truth[key]["unfilled_dates"])
            self.assertGreater(rows.unfilled.sum(), 0)
            self.assertEqual(rows.unfilled.sum(), self.truth[key]["unfilled_cases"])
            total += rows.unfilled.sum()
        # Noisy orders can also exhaust the historical buffer without a planted block.
        self.assertGreaterEqual(lost.unfilled.sum(), total)
        self.assertEqual(
            lost.unfilled.sum(), self.orders.cases.sum() - self.tables["invoices"].cases.sum()
        )

    def test_original_purchase_survives_late_arrival(self):
        rows = self.tables["receipts"]
        lag = (pd.to_datetime(rows.date) - pd.to_datetime(rows.ordered)).dt.days
        lead = self.cfg["supply"]["material_lead_days"]
        late = rows[lag > lead]
        self.assertEqual(late.material.tolist(), ["Grain"])
        self.assertEqual(late.date.item(), self.truth["late_grain"]["received"])
        self.assertEqual(lag.max(), lead + self.events["late_grain"]["days"])
        self.assertTrue(rows.ordered_kits.eq(rows.kits).all())

    def test_sunday_plan_and_isolated_resize(self):
        schedule = self.tables["production_plan"]
        self.assertTrue(pd.to_datetime(schedule.issued).dt.weekday.eq(6).all())
        lag = (pd.to_datetime(schedule.date) - pd.to_datetime(schedule.issued)).dt.days
        self.assertTrue(lag.between(1, 7).all())
        self.assertTrue(schedule.planned_cases.equals(self.production.planned_cases))
        changed = deepcopy(self.cfg)
        changed["events"]["promotion"]["gain"] = 0
        before = simulate(self.cfg, self.cfg["seed"])
        after = simulate(changed, self.cfg["seed"])
        self.assertTrue((before.orders[:, 1:] == after.orders[:, 1:]).all())
        day = before.days.index(date.fromisoformat(self.events["promotion"]["start"]))
        self.assertTrue((before.plans[: day + 7] == after.plans[: day + 7]).all())
        self.assertFalse((before.orders == after.orders).all())

    def test_false_claim_and_empty_inbox(self):
        e = self.events["false_claim"]
        (fact,) = self.answers["knowledge"]["false_claim"]
        self.assertFalse(fact["is_true"])
        self.assertEqual(fact["person"], e["speaker"])
        target = self.orders[self.orders.customer.isin(e["customers"])]
        self.assertAlmostEqual(
            during(target, e).cases.sum() / during(target, e, -7).cases.sum(), 1, delta=0.2
        )
        self.assertTrue(self.tables["messages"].empty)
        self.assertEqual(list((self.data / "messages").iterdir()), [])
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "day.jsonl"
            path.write_text(
                '{"timestamp":"2025-01-01T10:00:00Z","channel":"ai",'
                '"speaker":"plant","thread":"1","text":"Hello"}\n'
            )
            self.assertEqual(messages(Path(temp)).text.tolist(), ["Hello"])

    def test_chain_and_knowledge_coverage(self):
        chain = yaml.safe_load(Path("chain.yaml").read_text())
        people = self.answers["people"]
        self.assertEqual(len(people), 7)
        self.assertEqual(chain["stages"]["planning"]["owners"], {"All": "planner"})
        self.assertEqual(chain["stages"]["planning"]["figures"], ["allocations.cases"])
        self.assertEqual(set(chain["stages"]["depots"]["owners"].values()), {"warehouse"})
        for key in ("renovation", "promotion"):
            rep, planner = self.answers["knowledge"][key]
            self.assertEqual(planner["person"], "planner")
            self.assertLess(rep["known_from"], planner["known_from"])
            self.assertLess(planner["known_from"], self.truth[key]["start"])
        self.assertFalse(self.truth["false_claim"]["is_true"])
        self.assertEqual(self.truth["false_claim"]["fact_type"], "promotion")
        for key in self.cfg["background"]:
            self.assertEqual(self.truth[key]["kind"], "background")
            expected = "lasting_change" if key == "drift" else "none"
            self.assertEqual(self.truth[key]["fact_type"], expected)
        self.assertEqual(self.answers["knowledge"]["drift"], [])
        self.assertEqual(set(self.truth), set(self.events))
        self.assertEqual(set(self.answers["knowledge"]), set(self.events))
        for name, stage in chain["stages"].items():
            for region, owner in stage["owners"].items():
                self.assertIn(name, people[owner]["stages"])
                self.assertTrue({region, "All"}.intersection(people[owner]["regions"]))
        for edge in chain["links"]:
            self.assertIn(edge["table"], self.tables)
            self.assertIn(edge["key"], self.tables[edge["table"]].columns)
        for event, claims in self.answers["knowledge"].items():
            self.assertIn(self.truth[event]["stage"], chain["stages"])
            for claim in claims:
                self.assertIn(claim["person"], people)
                self.assertTrue(0 <= claim["mention_probability"] <= 1)
                self.assertLessEqual(claim["known_from"], self.truth[event]["end"])
        self.assertTrue(
            all(k["mention_probability"] == 0 for k in self.answers["knowledge"]["fridge"])
        )
