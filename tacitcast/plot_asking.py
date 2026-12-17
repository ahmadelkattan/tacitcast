"""Draw the recorded purchase comparisons in all four settings, entirely offline.

    python plot_asking.py           write docs/asking.svg and its dark twin
    python plot_asking.py --check   compare without writing

Two panels, one scale each: net against records alone, and calls made. A
narrow drawing for phones states the calls beside each buyer.
"""

import argparse
import ast
import csv
import json
import re
from fractions import Fraction
from pathlib import Path

from company.lot import Lot, Signal, price
from figures.svg import Canvas, signed
from figures.text import wrap
from loop.pw4.prices import Quote, prices

ROOT = Path(__file__).resolve().parent
FIGURE = ROOT / "docs/asking.svg"
DARK = ROOT / "docs/asking-dark.svg"
NARROW = ROOT / "site/figures/asking-narrow.svg"
NARROW_DARK = ROOT / "site/figures/asking-narrow-dark.svg"
DRIVER = ROOT / "evaluator/pw4/run.py"
SUMMARY = ROOT / "evaluator/pw4/results/summary.json"
DECISIONS = ROOT / "evaluator/pw4/results/decisions.csv"

def thresholds():
    """How often the simulated rep withholds a correction, as the driver sets it."""
    for node in ast.walk(ast.parse(DRIVER.read_text())):
        if (
            isinstance(node, ast.IfExp)
            and isinstance(node.test, ast.Compare)
            and getattr(node.test.left, "id", None) == "mode"
        ):
            return {node.test.comparators[0].value: node.body.value, None: node.orelse.value}
    raise LookupError("No withholding rate in the driver")


def pct(value):
    return f"{value * 100:g}%"


def settings():
    """Plain names for the recorded settings, in the order of the findings table."""
    rate = thresholds()
    low, high = pct(rate["default-rate"]), pct(rate[None])
    return (
        ("oracle", "Every call answered on time", "with the correct allocation"),
        ("default-rate", "Rep may withhold a correction", f"{low} threshold"),
        ("human-rate", f"The same at {high}", "primary setting"),
        ("shared-topic", f"The same at {high}, and the rep", "understands a broad question"),
    )


BUYERS = (("ordinary", "Always asks"), ("pwd6", "The loop"))
LOW, HIGH = -100, 360
TITLE = "Two buyers that ask, in four settings"
DEMO = ROOT / "docs/loop-demo.md"

W = 1040


def values(percent):
    """Net value of sending one question on standard terms, in case prices."""
    signal = Signal(accuracy=Fraction(percent, 100))
    _, _, gross = price(Lot(), signal)
    quote = Quote("2025-11-06", "10:15", "16:00", "15:45", "rep_se")
    ask = prices(quote, float(signal.prior), float(signal.accuracy))["ask"]
    return float((gross - signal.fee) / 100), ask / 100


def decisions():
    with DECISIONS.open(newline="") as f:
        return sum(1 for row in csv.DictReader(f) if row["arm"] == "ordinary")


def results():
    summary = json.loads(SUMMARY.read_text())
    runs = summary["results"]
    rows = []
    for mode, line, detail in settings():
        rows.append(
            {
                "mode": mode,
                "line": line,
                "detail": detail,
                "buyers": [
                    (name, runs[mode][arm]["net"] / 100, runs[mode][arm]["burden"]["sent"])
                    for arm, name in BUYERS
                ],
            }
        )
    return summary["scope"], rows


def describe(scope, rows, total):
    parts = []
    for r in rows:
        said = "; ".join(f"{name} {signed(net)} with {calls} calls" for name, net, calls in r["buyers"])
        parts.append(f"{r['line']} {r['detail']}: {said}.")
    return (
        f"{scope}. Net against the buyer who uses records alone and never calls, in one "
        f"case's sale price, and calls made of {total} decisions. " + " ".join(parts)
    )


def withheld():
    """How many eligible corrections the rep withheld in the primary setting, as recorded."""
    text = " ".join(DEMO.read_text(encoding="utf-8").split())
    b, of_b, l, of_l = re.search(r"B omitted (\d+) of (\d+) and C omitted (\d+) of (\d+)", text).groups()
    return b, of_b, l, of_l


def note():
    rate = thresholds()
    b, of_b, l, of_l = withheld()
    return (
        "Both buyers saw the same routine messages and bookings, paid the same for each call and "
        f"priced calls as if the threshold were {pct(Quote.omission)}. When the simulated rep thinks the "
        "plan is wrong, he withholds his correction if the case\'s fixed draw falls below the threshold, "
        "so the threshold is not his accuracy. The thresholds come from a published study, Ask2Decide "
        f"(Table 4): after a wrong plan, people withheld a correction {pct(rate[None])} of the time and a "
        f"default simulator {pct(rate['default-rate'])}. At {pct(rate[None])} the rep withheld {b} of {of_b} "
        f"eligible corrections from the buyer who always asks and {l} of {of_l} from the loop. In the first "
        "setting the allocation is guaranteed correct, not the wording of the reply."
    )


def draw(theme="light", layout="wide"):
    narrow = layout == "narrow"
    scope, rows = results()
    total = decisions()
    width = 400 if narrow else W
    m = 20 if narrow else 40
    c = Canvas(width, 100, theme, title=TITLE, desc=describe(scope, rows, total))
    c.text(m, 40 if narrow else 46, TITLE, "title")
    sub = wrap(f"{scope}. One unit is a case\'s sale price.", "sans", 14, width - 2 * m)
    y = c.lines(m, 66 if narrow else 70, sub, "small", fill="ink2", leading=18)

    if narrow:
        a0, a1 = m + 8, width - m - 8
    else:
        a0, a1 = 408, 790
        b0, b1 = 870, 1000

    def x(v):
        return a0 + (v - LOW) / (HIGH - LOW) * (a1 - a0)

    top = y + (62 if narrow else 80)
    c.text(a0 if not narrow else m, top - 40 if not narrow else top - 30, "Net against records alone", "head")
    if not narrow:
        c.text(b0, top - 40, f"Calls made, of {total}", "head")
    step = 164 if narrow else 86
    first = 70 if narrow else 0
    last = top + step * (len(rows) - 1) + (first + 64 if narrow else 52)
    for tick in range(-100, 301, 100):
        tx = x(tick)
        if narrow:
            for k in range(len(rows)):
                for j in range(len(BUYERS)):
                    yy = top + k * step + first + j * 44
                    c.line(tx, yy - 9, tx, yy + 9, stroke="ink" if tick == 0 else "rule", width=1)
            c.line(tx, last - 6, tx, last, stroke="ink3", width=1)
        else:
            c.line(tx, top - 18, tx, last, stroke="ink" if tick == 0 else "rule", width=1)
        c.text(tx, last + 20, signed(tick, 0) if tick else "0", "small", fill="ink2", anchor="middle")
    if not narrow:
        for tick in (0, total // 2, total):
            tx = b0 + tick / total * (b1 - b0)
            c.line(tx, top - 22, tx, last, stroke="ink3" if tick == 0 else "rule", width=1)
            c.text(tx, last + 20, str(tick), "small", fill="ink2", anchor="middle")

    for k, r in enumerate(rows):
        y = top + k * step
        if narrow:
            c.text(m, y + 8, r["line"], "label")
            c.text(m, y + 26, r["detail"], "small", fill="ink2")
        else:
            c.text(40, y + 10, r["line"], "label")
            c.text(40, y + 28, r["detail"], "small", fill="ink2")
        for j, (name, net, sent) in enumerate(r["buyers"]):
            loop = j == 1
            colour = "ink" if loop else "ink2"
            if narrow:
                yy = y + first + j * 44
                c.text(m, yy - 15, name, "small", fill=colour)
                c.text(m + c.measure(name, "small") + 6, yy - 15, signed(net), ("sans-bold" if loop else "sans", 14), fill=colour)
                c.text(width - m, yy - 15, f"{sent} calls", "small", fill="ink2", anchor="end")
            else:
                yy = y + j * 24
                c.text(356, yy + 5, name, "small", fill=colour, anchor="end")
            c.line(x(0), yy, x(net), yy, stroke=colour, width=2.5, cap="butt")
            if loop:
                c.circle(x(net), yy, 6, fill="ink")
            else:
                c.rect(x(net) - 5.5, yy - 5.5, 11, 11, fill="paper", stroke="ink2", width=1.6)
            if not narrow:
                right = net > 0
                c.text(
                    x(net) + (12 if right else -12),
                    yy + 5,
                    signed(net),
                    ("sans-bold" if loop else "sans", 14),
                    fill=colour,
                    anchor="start" if right else "end",
                )
                c.rect(b0, yy - 5, sent / total * (b1 - b0), 10, fill="ink" if loop else "ink3")
                c.text(b0 + sent / total * (b1 - b0) + 6, yy + 5, str(sent), ("sans", 14), fill=colour)

    y = c.lines(m, last + 64, wrap(note(), "sans", 14, width - 2 * m), "small", fill="ink2", leading=18)
    c.height = round(y + 26)
    return c.render()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare without writing")
    args = parser.parse_args()
    for theme, layout, path in (
        ("light", "wide", FIGURE),
        ("dark", "wide", DARK),
        ("light", "narrow", NARROW),
        ("dark", "narrow", NARROW_DARK),
    ):
        rendered = draw(theme, layout).encode("utf-8")
        name = path.relative_to(ROOT)
        if args.check:
            if not path.exists() or path.read_bytes() != rendered:
                raise SystemExit(f"{name} differs from the offline rendering")
            print(f"{name} matches")
        else:
            path.write_bytes(rendered)
