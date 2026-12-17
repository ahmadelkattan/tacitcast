"""What one unconfirmed claim about next week is worth, at stated reliabilities: a constructed test.

A claim says a product will be out of stock all day on one day of next week. A true claim names a day that
really was a whole-day stockout; a false claim names a day with no stockout hour. Code writes the claims from
the dataset's stock flags, so this tests the arithmetic of acting on one witness on real series, not how often
real notes are right.

Three steps. `prepare` reads next week's stock flags to draw the pairs and the claims (evaluator side).
`forecast` reads the reading window and the claims only, and never opens next week. `score` reads next week's
sales (evaluator side). Each claim rests on one text, so the record changes a share of the sample paths:
none (ignore), half, or all (obey).
"""

import argparse
import json
from datetime import timedelta
from pathlib import Path

import numpy as np

from loop import form
from loop.ledger import Ledger, Rules
from loop.types import Series
from public import retail

from .stockout import HORIZON, SEED, Paths

RESULT = Path("public/pwd4/results/ahead.json")
INPUT = Path("build/pwd4/inputs/ahead.json")
SIZE = 300
RELIABILITY = (0.25, 0.5, 0.75)
ARMS = {"ignore": Rules(belief=0.0), "half": Rules(belief=0.5), "obey": Rules(belief=1.0)}


def prepare():
    """Evaluator side: reads next week's stock flags to choose pairs and write the true and false claims."""
    _, _, out = retail._hourly_panel("eval", retail.ROOT)
    hours_out = out.sum(axis=2)  # pairs x 7
    whole, none = hours_out == retail.WIDTH, hours_out == 0
    rows = np.flatnonzero(whole.any(axis=1) & none.any(axis=1))
    rows = np.sort(np.random.default_rng(SEED).choice(rows, size=SIZE, replace=False))
    rng = np.random.default_rng(SEED + 1)
    true_day = [int(rng.choice(np.flatnonzero(whole[r]))) for r in rows]
    false_day = [int(rng.choice(np.flatnonzero(none[r]))) for r in rows]
    u = [float(rng.random()) for _ in rows]
    INPUT.parent.mkdir(parents=True, exist_ok=True)
    INPUT.write_text(json.dumps({"rows": rows.tolist(), "true_day": true_day, "false_day": false_day, "u": u}) + "\n")


def forecast(record=False):
    """Forecast side: the reading window and the written claims only."""
    claims = json.loads(INPUT.read_text())
    rows = claims["rows"]
    train, _, _ = retail._hourly_panel("train", retail.ROOT)
    first = retail.CLOSE - timedelta(days=89)
    dates = [(first + timedelta(days=k)).isoformat() for k in range(90 + HORIZON)]
    model = Paths(record)
    result = {"rows": rows}
    for q in RELIABILITY:
        result[str(q)] = {arm: [] for arm in ARMS}
    for k, row in enumerate(rows):
        store, product = train.pairs[row]
        entity = f"Product {product} at store {store}"
        t = Series(
            entity, "daily sales", "Normalised daily sales of one fresh product at one store.", "1 day",
            tuple(f"{d} 00:00:00" for d in dates[:90]), tuple(map(float, train.sales[row])),
            tuple(f"{d} 00:00:00" for d in dates[90:]),
        )  # fmt: skip
        raw = model(t.history, HORIZON)
        for q in RELIABILITY:
            day = claims["true_day"][k] if claims["u"][k] < q else claims["false_day"][k]
            d = dates[90 + day]
            note = form.Note(
                series="S1",
                subject_words=entity,
                what="stops",
                claim_words=f"{entity} will be out of stock all day on {d}.",
                topic_words="out of stock",
                status="scheduled",
                start_words=d,
                origin=f"plan:{d}",
            )
            for arm, rules in ARMS.items():
                ledger = Ledger(t, rules)
                ledger.add(note)
                events = ledger.events()
                acts = any(e.status == "applied" or e.belief for e in events)
                x = ledger.forecast(model, events) if acts else raw
                if arm == "ignore" and not np.array_equal(x, raw):
                    raise ValueError("ignoring the claim changed the paths")
                if arm == "obey" and not (x[:, day] == 0).all():
                    raise ValueError("obeying the claim left paths above zero on the claimed day")
                result[str(q)][arm].append(x)
    model.flush()
    return {key: value if key == "rows" else {a: np.array(v) for a, v in value.items()} for key, value in result.items()}


def score(result, draws=2000):
    """Evaluator side: next week's sales for the sampled pairs."""
    claims = json.loads(INPUT.read_text())
    panel, _, _ = retail._hourly_panel("eval", retail.ROOT)
    rows = np.array(result["rows"])
    y = panel.sales[rows]
    n = len(rows)
    picks = np.random.default_rng(SEED).integers(0, n, size=(draws, n))
    u = np.array(claims["u"])
    report = {}
    for q in RELIABILITY:
        day = np.where(u < q, claims["true_day"], claims["false_day"])
        table = {"claims_true": int((u < q).sum())}
        scores = {}
        for scope in ("week", "claimed day"):
            errors = {}
            for arm in ARMS:
                x = result[str(q)][arm]  # pairs x paths x days
                if scope == "claimed day":
                    x, target = x[np.arange(n), :, day][:, :, None], y[np.arange(n), day][:, None]
                else:
                    target = y
                crps = (
                    np.abs(x - target[:, None]).mean(axis=1) - 0.5 * np.abs(x[:, :, None] - x[:, None]).mean(axis=(1, 2))
                ).sum(axis=1)
                errors[arm] = crps
                # The week is scaled by its sales. A claimed day often has none, so it is the mean per claim.
                table.setdefault(scope, {})[arm] = crps.sum() / target.sum() if scope == "week" else crps.mean()
            for other in ("ignore", "obey"):
                rel = errors["half"][picks].sum(axis=1) / errors[other][picks].sum(axis=1) - 1
                table[scope][f"half_vs_{other}"] = errors["half"].sum() / errors[other].sum() - 1
                table[scope][f"half_vs_{other}_interval"] = np.quantile(rel, [0.025, 0.975]).tolist()
            scores[scope] = errors
        report[str(q)] = table
    return report


def main(step, record=False):
    if step in ("prepare", "all"):
        prepare()
    if step in ("forecast", "score", "all"):
        result = forecast(record)
    if step in ("score", "all"):
        report = score(result)
        RESULT.write_text(json.dumps({"seed": SEED, "pairs": SIZE, "reliability": report}, indent=1) + "\n")
        for q, table in report.items():
            for scope in ("week", "claimed day"):
                row = table[scope]
                print(
                    f"q={q} true={table['claims_true']} {scope:11s} "
                    + " ".join(f"{a} {row[a]:.4f}" for a in ARMS)
                    + " | half vs ignore "
                    + f"{row['half_vs_ignore'] * 100:+.2f}% [{row['half_vs_ignore_interval'][0] * 100:+.2f}, {row['half_vs_ignore_interval'][1] * 100:+.2f}]"
                    + " | half vs obey "
                    + f"{row['half_vs_obey'] * 100:+.2f}% [{row['half_vs_obey_interval'][0] * 100:+.2f}, {row['half_vs_obey_interval'][1] * 100:+.2f}]"
                )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=("prepare", "forecast", "score", "all"))
    p.add_argument("--record", action="store_true", help="make missing TimesFM paths (needs the model environment)")
    main(**vars(p.parse_args()))
