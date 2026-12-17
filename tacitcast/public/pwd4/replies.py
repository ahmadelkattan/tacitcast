"""When should one word from a person remove a claim that texts agree on? A constructed test on retail series.

Two texts state that a product will be out of stock all day on one day of next week. The claim is true at a
stated rate q: a true claim names a day that really was a whole-day stockout, a false claim a day with no
stockout hour. The record asks its check question, and a person simulated by code answers yes or a bare no,
wrongly at a stated rate e. Three arms:

* never asked: the two texts apply the claim;
* veto (rounds 2 to 7): a bare no removes the claim;
* weigh (round 8): a bare no against texts that agree is recorded, and the claim stands.

Code writes the claims and the answers from the dataset's stock flags, so this tests the arithmetic of the
rule on real series, not how often real texts or real people are right. Steps as in `ahead`: the claims come
from its `prepare` (evaluator side), `forecast` reads the reading window, the claims and the answers only,
and `score` reads next week's sales (evaluator side).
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

from .ahead import INPUT
from .stockout import HORIZON, SEED, Paths

RESULT = Path("public/pwd4/results/replies.json")
RELIABILITY = (0.5, 0.75, 0.9)  # how often two agreeing texts are right
ERRORS = (0.0, 0.05, 0.1, 0.2, 0.3)  # how often the person's yes or no is wrong
ARMS = {"veto": Rules(weigh=False), "weigh": Rules(weigh=True)}


def forecast(record=False):
    """Forecast side: the reading window, the written claims and the person's word only."""
    claims = json.loads(INPUT.read_text())
    rows = claims["rows"]
    wrong = np.random.default_rng(SEED + 2).random(len(rows))  # one draw a pair: who errs at 0.1 also errs at 0.2
    train, _, _ = retail._hourly_panel("train", retail.ROOT)
    first = retail.CLOSE - timedelta(days=89)
    dates = [(first + timedelta(days=k)).isoformat() for k in range(90 + HORIZON)]
    model = Paths(record)
    out = {(q, e, arm): [] for q in RELIABILITY for e in ERRORS for arm in ("never", *ARMS)}
    asked = 0
    for k, row in enumerate(rows):
        store, product = train.pairs[row]
        entity = f"Product {product} at store {store}"
        t = Series(
            entity, "daily sales", "Normalised daily sales of one fresh product at one store.", "1 day",
            tuple(f"{d} 00:00:00" for d in dates[:90]), tuple(map(float, train.sales[row])),
            tuple(f"{d} 00:00:00" for d in dates[90:]),
        )  # fmt: skip
        for q in RELIABILITY:
            true = claims["u"][k] < q
            day = claims["true_day"][k] if true else claims["false_day"][k]
            d = dates[90 + day]
            texts = [
                form.Note(
                    series="S1", subject_words=entity, what="stops", claim_words=f"{entity} will be out of stock all day on {d}.",
                    topic_words="out of stock", status="scheduled", start_words=d, origin=f"{source}:{d}",
                )
                for source in ("plan", "notice")
            ]  # fmt: skip
            never = Ledger(t)
            for note in texts:
                never.add(note)
            base = never.forecast(model)
            if not (base[:, day] == 0).all():
                raise ValueError("two texts did not apply the claim")
            for e in ERRORS:
                out[q, e, "never"].append(base)
                says = "yes" if true != (wrong[k] < e) else "no"
                for arm, rules in ARMS.items():
                    ledger = Ledger(t, rules)
                    for note in texts:
                        ledger.add(note)
                    (question,) = ledger.questions(limit=rules.asks)
                    if question["missing"] != "check":
                        raise ValueError("expected a check question")
                    asked += 1
                    ledger.add(form.Note(series="S1", answers=question["id"], reply=says, origin="person"))
                    out[q, e, arm].append(ledger.forecast(model))
    model.flush()
    return rows, {key: np.array(value) for key, value in out.items()}, asked


def crps(x, target):
    """Per pair, summed over the days given. x: pairs x paths x days."""
    return (np.abs(x - target[:, None]).mean(axis=1) - 0.5 * np.abs(x[:, :, None] - x[:, None]).mean(axis=(1, 2))).sum(axis=1)


def score(rows, paths, draws=2000):
    """Evaluator side: next week's sales for the sampled pairs."""
    panel, _, _ = retail._hourly_panel("eval", retail.ROOT)
    y = panel.sales[np.array(rows)]
    n = len(rows)
    picks = np.random.default_rng(SEED).integers(0, n, size=(draws, n))
    report = {}
    for q in RELIABILITY:
        report[str(q)] = {}
        for e in ERRORS:
            errors = {arm: crps(paths[q, e, arm], y) for arm in ("never", *ARMS)}
            rel = errors["weigh"][picks].sum(axis=1) / errors["veto"][picks].sum(axis=1) - 1
            report[str(q)][str(e)] = {
                **{arm: float(v.sum() / y.sum()) for arm, v in errors.items()},
                "weigh_vs_veto": float(errors["weigh"].sum() / errors["veto"].sum() - 1),
                "weigh_vs_veto_interval": np.quantile(rel, [0.025, 0.975]).tolist(),
                "weigh_equals_never_asked": bool(np.array_equal(paths[q, e, "weigh"], paths[q, e, "never"])),
            }
        gaps = [report[str(q)][str(e)]["weigh_vs_veto"] for e in ERRORS]
        cross = next((i for i in range(1, len(gaps)) if gaps[i - 1] > 0 >= gaps[i]), None)
        if cross is not None:  # where the two rules do equally well, by a straight line between the two rates around it
            a, b = ERRORS[cross - 1], ERRORS[cross]
            report[str(q)]["break_even_error_rate"] = float(a + (b - a) * gaps[cross - 1] / (gaps[cross - 1] - gaps[cross]))
    return report


def main(record=False):
    rows, paths, asked = forecast(record)
    report = score(rows, paths)
    RESULT.write_text(json.dumps({"seed": SEED, "pairs": len(rows), "questions": asked, "reliability": report}, indent=1) + "\n")
    for q, table in report.items():
        for e in map(str, ERRORS):
            r = table[e]
            lo, hi = r["weigh_vs_veto_interval"]
            print(
                f"q={q} e={e:4s} never {r['never']:.4f} veto {r['veto']:.4f} weigh {r['weigh']:.4f} | weigh vs veto "
                f"{r['weigh_vs_veto'] * 100:+.2f}% [{lo * 100:+.2f}, {hi * 100:+.2f}] same as never asked: {r['weigh_equals_never_asked']}"
            )
        print(f"q={q} break-even error rate: {table.get('break_even_error_rate')}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--record", action="store_true", help="make missing TimesFM paths (needs the model environment)")
    main(**vars(p.parse_args()))
