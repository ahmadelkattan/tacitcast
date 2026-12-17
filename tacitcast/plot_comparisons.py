"""Draw the supplied-context and source-check comparisons offline.

    python plot_comparisons.py           write the wide and narrow pairs in both themes
    python plot_comparisons.py --check   compare without writing
"""

import argparse
import json
from math import ceil
from pathlib import Path

from figures.svg import Canvas
from figures.text import balance

ROOT = Path(__file__).resolve().parent
GIFT = ROOT / "docs/public-data.md"
HELDOUT = ROOT / "public/acquisition/release/heldout-analysis.json"
COVERAGE = ROOT / "public/pwd6/results/summary.json"


def gift():
    """Window count and scores for the full released Chronos-2 comparison."""
    (row,) = (line for line in GIFT.read_text().splitlines() if line.startswith("| Full |"))
    _, population, model, base, ours, rules, agent = (cell.strip() for cell in row.strip("|").split("|"))
    if model != "Released Chronos-2":
        raise ValueError(f"Unexpected base in the full GIFT-Eval-CTX row: {model}")
    return population.split(" / ")[0], float(base), float(ours), float(rules), float(agent)


def heldout():
    """The full analysis for the tasks held out in PWD2, now development data."""
    return json.loads(HELDOUT.read_text())


def changes():
    """Count forecasts helped, harmed and left unchanged in the same strict stream."""
    data = json.loads(COVERAGE.read_text())
    rows = []
    for key, label in (
        ("pwd4", "Earlier write-tool record"),
        ("corroborated", "Strict with two independent sources"),
        ("issuer", "Strict with one authorised source allowed"),
    ):
        row = data["coverage"]["strict"][key]
        helped, harmed = row["helpful"], row["harmful"]
        if row["tasks"] != data["tasks"] or row["changes"] != helped + harmed:
            raise ValueError(f"Inconsistent source-check counts for {key}")
        rows.append((label, helped, harmed, row["tasks"] - row["changes"]))
    return rows


def supplied_panels():
    windows, base, ours, rules, agent = gift()
    analysis = heldout()
    models = analysis["models"]
    drop = analysis["changes"]["stack"]
    lo, hi = drop["interval"]
    return [
        {
            "name": "GIFT-Eval-CTX",
            "scope": f"Development · {windows} windows",
            "metric": "Relative MASE",
            "step": 0.2,
            "rows": [
                ("Released Chronos-2", base),
                ("Chronos-2 + the paper's rules, run here", ours),
                ("Published Moirai-2 + rules", rules),
                ("Published MoiraiAgent", agent),
            ],
            "note": (
                "The context came from realised outcomes. The published scores "
                "use Moirai-2 as the base. No uncertainty intervals are available."
            ),
        },
        {
            "name": "Dr-CiK",
            "scope": f"Development · {analysis['n']} previously scored tasks",
            "metric": "Local scaled CRPS",
            "step": 0.1,
            "rows": [
                ("TimesFM, history alone", models["timesfm"]["sCRPS"]),
                ("TacitCast supplied stack (TimesFM + evidence)", models["stack"]["sCRPS"]),
                ("Best no-context prompt tested here", models["direct_none"]["sCRPS"]),
                ("Same prompt with supplied context", models["direct_gold"]["sCRPS"]),
            ],
            "note": (
                f"The stack cut error by {drop['gain']:.3f} versus history alone "
                f"(95% interval {lo:.3f} to {hi:.3f}). The comparison with the prompt "
                "given the same context was inconclusive."
            ),
        },
    ]


def draw_supplied(theme="light", layout="wide"):
    narrow = layout == "narrow"
    width, margin = (400, 20) if narrow else (1040, 40)
    span = width - 2 * margin if narrow else 448
    panels = supplied_panels()
    desc = ["Lower is better on each benchmark. The scores use different scales."]
    for p in panels:
        desc.append(f"{p['name']}. {p['scope']}. {p['metric']}.")
        desc.extend(f"{label} scored {score:.3f}." for label, score in p["rows"])
        desc.append(p["note"])
    c = Canvas(width, 100, theme, title="Forecast error with supplied context", desc=" ".join(desc))

    def panel(p, left, top):
        c.text(left, top, p["name"], "title")
        c.text(left, top + 23, p["scope"], "small", fill="ink2")
        # Give each benchmark its own scale and leave room for the score at each tip.
        ticks = ceil(max(score for _, score in p["rows"]) / p["step"])
        axis = span - 50
        y = top + 59
        for index, (label, score) in enumerate(p["rows"]):
            supplied = index == 1
            c.text(left, y, label, "head" if supplied else "label")
            length = axis * score / (ticks * p["step"])
            if supplied:
                c.rect(left, y + 8, length, 12, fill="mark", stroke="ink", width=1.3)
            else:
                c.rect(left, y + 8, length, 12, fill="ink")
            c.text(left + length + 9, y + 19, f"{score:.3f}", "head")
            y += 50
        y -= 14
        c.line(left, y, left + axis, y, stroke="ink3", width=1)
        for i in range(ticks + 1):
            x = left + axis * i / ticks
            c.line(x, y, x, y + 5, stroke="ink3", width=1)
            c.text(x, y + 21, f"{i * p['step']:.1f}" if i else "0", "small", fill="ink2", anchor="middle")
        c.text(left, y + 46, f"{p['metric']} · lower is better", "label")
        return c.lines(left, y + 75, balance(p["note"], "sans", 14, span), "small", fill="ink2", leading=19)

    top = 36 if narrow else 42
    first = panel(panels[0], margin, top)
    if narrow:
        c.line(margin, first + 25, width - margin, first + 25, stroke="rule", width=1)
        end = panel(panels[1], margin, first + 65)
    else:
        end = max(first, panel(panels[1], width - margin - span, top))
        c.line(width / 2, top - 16, width / 2, end, stroke="rule", width=1)
    c.height = end + 26
    return c.render()


def draw_changes(theme="light", layout="wide"):
    narrow = layout == "narrow"
    width, margin = (400, 20) if narrow else (1040, 40)
    rows = changes()
    tasks = sum(rows[0][1:])
    title = "How often did forecasts change?"
    scope = (
        f"Each row shows the same {tasks} Dr-CiK development tasks. "
        "One square per forecast, sorted by change from history alone."
    )
    desc = [scope, "Helped means lower scaled CRPS and harmed means higher. Authority in the last row was simulated."]
    for label, helped, harmed, same in rows:
        desc.append(f"{label}. {helped} helped, {harmed} harmed, {same} unchanged.")
    c = Canvas(width, 100, theme, title=title, desc=" ".join(desc))
    c.text(margin, 36 if narrow else 42, title, "title")
    lines = balance(scope, "sans", 14, width - 2 * margin)
    y = c.lines(margin, 61 if narrow else 67, lines, "small", fill="ink2", leading=19)

    columns = (66, 190, 322) if narrow else (680, 808, 942)
    colours = ("ink", "loss", "ink2")

    def headings(y):
        for x, word, colour in zip(columns, ("Helped", "Harmed", "Unchanged"), colours):
            c.text(x, y, word, "head", fill=colour, anchor="middle")

    if not narrow:
        headings(y + 39)
    y += 42 if narrow else 70
    for label, helped, harmed, same in rows:
        c.text(margin, y, label, ("serif-semibold", 18))
        if narrow:
            headings(y + 28)
            y += 51
        for x, count, colour in zip(columns, (helped, harmed, same), colours):
            c.text(x, y, str(count), ("sans-bold", 18), fill=colour, anchor="middle")

        # Keep whole squares on the pixel grid, including the single harm.
        y += 15
        across, pitch, size = (45, 8, 6) if narrow else (tasks, 7, 5)
        for i in range(tasks):
            line, column = divmod(i, across)
            x = margin + pitch * column + (0 if narrow else 2 * (column // 10))
            yy = y + pitch * line
            if i < helped + harmed:
                c.rect(x, yy, size, size, fill="ink" if i < helped else "loss")
            else:
                c.rect(x + 0.5, yy + 0.5, size - 1, size - 1, stroke="ink3")
        y += (ceil(tasks / across) - 1) * pitch + size + 41
    c.height = y - 10
    return c.render()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare without writing")
    args = parser.parse_args()
    for name, draw in (("supplied", draw_supplied), ("changes", draw_changes)):
        for layout, directory, size in (("wide", "docs", ""), ("narrow", "site/figures", "-narrow")):
            for theme, suffix in (("light", ""), ("dark", "-dark")):
                path = ROOT / directory / f"{name}{size}{suffix}.svg"
                data = draw(theme, layout).encode()
                if args.check:
                    if not path.exists() or path.read_bytes() != data:
                        raise SystemExit(f"{path.relative_to(ROOT)} differs from the offline rendering")
                    print(f"{path.relative_to(ROOT)} matches")
                else:
                    path.write_bytes(data)
