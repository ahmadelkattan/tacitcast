"""A second place for the one-off rule: real stockouts in FreshRetailNet-50K (CC BY 4.0, not republished).

A stockout day is a real event in the past with a recorded date: the kind of fact a person's assistant can
pass on ("we were out of it on the 10th"). Code writes each note from the dataset's own stock flags for the
reading window. So this tests what the record does with a correct note, not how notes get written.

Each store and product gets forecasts of the next seven days from TimesFM on 90 days of daily sales: raw; the
record with the one-off rule; and the record made to leave out every stated stockout day whatever the history
shows. They are scored on days in stock, the publisher's convention. `forecasts` never opens the next week.
Only `score` does.
"""

import argparse
import json
from datetime import timedelta
from hashlib import sha256
from pathlib import Path

import numpy as np

from loop import form
from loop.ledger import Ledger, Rules
from loop.types import Series
from public import retail

from .io import ROOT

RESULT = Path("public/pwd4/results/stockout.json")
TAPE = ROOT / "stockout.npz"
SEED, SIZE, HORIZON = 20261213, 250, 7
OUT_HOURS = 12  # a stockout day: out of stock for at least this many of the 16 opening hours
RECENT = (62, 87)  # the stated stockout lies in the last four weeks, at least three days before the end
ARMS = {
    "rule": Rules(one_off=True, apart=False),
    "rule, judged against unclaimed readings only": Rules(one_off=True, apart=True),
    "every stated day left out": Rules(one_off=True, apart=True, rare=1.0),
}
GROUPS = {
    "one stockout day in 90": lambda days: days.sum(axis=1) == 1,
    "ten or more stockout days in 90": lambda days: days.sum(axis=1) >= 10,
}


class Paths:
    """TimesFM paths for this test, kept in one file. Replay is read-only."""

    def __init__(self, record):
        self.record, self.model, self.new = record, None, False
        self.values = dict(np.load(TAPE)) if TAPE.exists() else {}

    def __call__(self, history, n):
        key = sha256(np.array(history, dtype="<f4").tobytes() + bytes([n])).hexdigest()
        if key not in self.values:
            if not self.record:
                raise FileNotFoundError("Missing stockout path recording")
            if self.model is None:
                from public.pretrained import predictor

                self.model = predictor("timesfm")
            self.values[key] = np.asarray(self.model(tuple(history), n), dtype="<f4")
            self.new = True
        return self.values[key].astype(float)

    def flush(self):
        if self.new:
            TAPE.parent.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(TAPE, **self.values)


def chosen(days):
    """Seeded samples of pairs per group. Uses the reading window's stock flags only."""
    recent = days[:, RECENT[0] : RECENT[1]].any(axis=1)
    out = {}
    for name, rule in GROUPS.items():
        rows = np.flatnonzero(rule(days) & recent)
        out[name] = np.sort(np.random.default_rng(SEED).choice(rows, size=min(SIZE, len(rows)), replace=False))
    return out


def notes(entity, dates, hours_out):
    """One note per run of stockout days, as a careful assistant would file it."""
    found, run = [], []
    for k in [*np.flatnonzero(hours_out >= OUT_HOURS).tolist(), None]:
        if run and (k is None or k != run[-1] + 1):
            a, b = dates[run[0]], dates[run[-1]]
            whole = bool((hours_out[run] == retail.WIDTH).all())
            found.append(
                form.Note(
                    series="S1",
                    subject_words=entity,
                    what="stops" if whole else "lower",
                    claim_words=f"{entity} was out of stock {'all day' if whole else 'for most of the day'} "
                    + (f"on {a}." if a == b else f"from {a} through {b}."),
                    topic_words="out of stock",
                    status="happened",
                    start_words=a,
                    end_words="" if a == b else f"through {b}",
                    origin=f"stock:{a}",
                )
            )
            run = []
        if k is not None:
            run.append(k)
    return found


def forecasts(record=False):
    """Forecast side: the reading window only."""
    train, _, out = retail._hourly_panel("train", retail.ROOT)
    hours_out = out.sum(axis=2)
    days = hours_out >= OUT_HOURS
    first = retail.CLOSE - timedelta(days=89)
    dates = [(first + timedelta(days=k)).isoformat() for k in range(90 + HORIZON)]
    model = Paths(record)
    result = {}
    for group, rows in chosen(days).items():
        result[group] = {"rows": rows.tolist(), "raw": [], "statuses": {a: {} for a in ARMS}, **{a: [] for a in ARMS}}
        for row in rows:
            store, product = train.pairs[row]
            entity = f"Product {product} at store {store}"
            t = Series(
                entity, "daily sales", "Normalised daily sales of one fresh product at one store.", "1 day",
                tuple(f"{d} 00:00:00" for d in dates[:90]), tuple(map(float, train.sales[row])),
                tuple(f"{d} 00:00:00" for d in dates[90:]),
            )  # fmt: skip
            filed = notes(entity, dates, hours_out[row])
            result[group]["raw"].append(model(t.history, HORIZON))
            for arm, rules in ARMS.items():
                ledger = Ledger(t, rules)
                for note in filed:
                    ledger.add(note)
                events = ledger.events()
                for e in events:
                    tally = result[group]["statuses"][arm]
                    tally[e.status] = tally.get(e.status, 0) + 1
                acts = any(e.status == "applied" for e in events)
                result[group][arm].append(ledger.forecast(model, events) if acts else result[group]["raw"][-1])
    model.flush()
    return result


def score(result, draws=2000):
    """Evaluator side: next week's sales, on days in stock (the publisher's convention) and on all days."""
    panel, _, out = retail._hourly_panel("eval", retail.ROOT)
    report = {}
    for group, r in result.items():
        rows = np.array(r["rows"])
        y = panel.sales[rows]
        report[group] = {"pairs": len(rows), "events": r["statuses"]}
        rng = np.random.default_rng(SEED)
        picks = rng.integers(0, len(rows), size=(draws, len(rows)))
        for target, keep in (("days in stock", out[rows].sum(axis=2) == 0), ("all days", np.ones(y.shape, bool))):
            table, errors = {"pair_days": int(keep.sum())}, {}
            for arm in ("raw", *ARMS):
                x = np.array(r[arm])  # pairs x paths x days
                absolute = np.abs(np.median(x, axis=1) - y) * keep
                spread = np.abs(x[:, :, None] - x[:, None]).mean(axis=(1, 2))
                crps = (np.abs(x - y[:, None]).mean(axis=1) - 0.5 * spread) * keep
                errors[arm] = (absolute.sum(axis=1), crps.sum(axis=1))
                table[arm] = {
                    "wape": absolute.sum() / (y * keep).sum(),
                    "scaled_crps": crps.sum() / (y * keep).sum(),
                    "bias": ((np.median(x, axis=1) - y) * keep).sum() / (y * keep).sum(),
                }
            for arm in ARMS:
                table[arm]["pairs_changed"] = int((np.abs(np.array(r[arm]) - np.array(r["raw"])).max(axis=(1, 2)) > 0).sum())
                for k, metric in enumerate(("wape", "scaled_crps")):
                    a, b = errors[arm][k], errors["raw"][k]
                    rel = a[picks].sum(axis=1) / b[picks].sum(axis=1) - 1
                    table[arm][f"{metric}_change"] = a.sum() / b.sum() - 1
                    table[arm][f"{metric}_change_interval"] = np.quantile(rel, [0.025, 0.975]).tolist()
            report[group][target] = table
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--record", action="store_true")
    report = score(forecasts(p.parse_args().record))
    RESULT.write_text(json.dumps({"seed": SEED, "out_hours": OUT_HOURS, "groups": report}, indent=1) + "\n")
    for group, tables in report.items():
        print(group, tables["pairs"], "pairs")
        for arm, tally in tables["events"].items():
            print(f"   {arm:28s} {tally}")
        for target in ("days in stock", "all days"):
            table = tables[target]
            print(f"  {target}: {table['pair_days']} pair-days")
            for arm in ("raw", *ARMS):
                row = table[arm]
                extra = (
                    f" | WAPE change {row['wape_change'] * 100:+.2f}% [{row['wape_change_interval'][0] * 100:+.2f}, "
                    f"{row['wape_change_interval'][1] * 100:+.2f}] | sCRPS change {row['scaled_crps_change'] * 100:+.2f}% "
                    f"[{row['scaled_crps_change_interval'][0] * 100:+.2f}, {row['scaled_crps_change_interval'][1] * 100:+.2f}] "
                    f"| pairs changed {row['pairs_changed']}"
                    if arm in ARMS
                    else ""
                )
                print(f"   {arm:28s} WAPE {row['wape']:.4f} sCRPS {row['scaled_crps']:.4f} bias {row['bias']:+.3f}{extra}")
