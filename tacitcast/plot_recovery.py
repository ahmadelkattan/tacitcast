"""Draw what listening recovered, from the recorded study results, entirely offline.

    python plot_recovery.py           write docs/recovery.svg, its dark twin and the narrow pair
    python plot_recovery.py --check   compare without writing

Error with history alone, with listening and with the context handed over,
on one scale. Development and locked results keep their labels.
"""

import argparse
import json
from pathlib import Path

from figures.svg import Canvas
from figures.text import wrap

ROOT = Path(__file__).resolve().parent
FIGURES = {
    ("wide", "light"): ROOT / "docs/recovery.svg",
    ("wide", "dark"): ROOT / "docs/recovery-dark.svg",
    ("narrow", "light"): ROOT / "site/figures/recovery-narrow.svg",
    ("narrow", "dark"): ROOT / "site/figures/recovery-narrow-dark.svg",
}
DEVELOPMENT = ROOT / "public/pwd3/results/summary.json"
LOCKED = ROOT / "public/pwd4/results/final/locked.json"
REVIEW = ROOT / "public/pwd4/results/final/review.json"

W, H = 1040, 486
LEFT, RIGHT = 312, 1000
LOW, HIGH = 0.20, 0.32


def rows():
    """Both rows, every value read from the result files."""
    dev = json.loads(DEVELOPMENT.read_text())
    stopped = dev["arms"]["documents"]["stopped"]
    better, worse, tied = stopped["vs_history"]["wlt"]
    locked = json.loads(LOCKED.read_text())
    zero = locked["headline"]["zero_questions"]
    return [
        {
            "label": "Development",
            "tasks": better + worse + tied,
            "setting": "one shared search, five-fold",
            "history": dev["diagnosis"]["timesfm"],
            "listening": stopped["mean"][-1],
            "supplied": dev["diagnosis"]["stack"],
            "recovery": stopped["recovery"][-1] / 100,
            "gain": stopped["vs_history"]["gain"],
            "interval": stopped["vs_history"]["interval"],
            "share_interval": None,
            "counts": (better, worse, tied),
            "confirmed": stopped["vs_history"]["interval"][0] > 0,
        },
        {
            "label": "Locked",
            "tasks": locked["tasks"],
            "setting": "each task's own documents",
            "history": locked["arms"]["timesfm"]["score"],
            "listening": zero["score"],
            "supplied": locked["arms"]["supplied_stack"]["score"],
            "recovery": zero["share_of_stack_gain"],
            "gain": zero["gain"],
            "interval": zero["interval"],
            "share_interval": zero["share_of_stack_gain_interval"],
            "counts": (zero["better"], zero["worse"], locked["tasks"] - zero["better"] - zero["worse"]),
            "confirmed": zero["interval"][0] > 0,
            # A check made after scoring: the share with one template's two tasks left out.
            "without_template": json.loads(REVIEW.read_text())["drift_template"]["locked"][
                "primary_with_no_question_without_them"
            ],
        },
    ]


def pct(value):
    return f"{value * 100:.1f}%"


def whole(value):
    return f"{value * 100:+.0f}%".replace("-", "−")


def describe(data):
    parts = []
    for r in data:
        b, w, t = r["counts"]
        claim = (
            f"recovering {pct(r['recovery'])} of the gain"
            if r["confirmed"]
            else f"an estimated {pct(r['recovery'])} of the gain, not confirmed "
            f"(95% interval {whole(r['share_interval'][0])} to {whole(r['share_interval'][1])})"
            + (
                f", and {pct(r['without_template'] / 100)} with two tasks from one template left out, "
                "in a check after scoring"
                if "without_template" in r
                else ""
            )
        )
        parts.append(
            f"{r['label']}, {r['tasks']} tasks, {r['setting']}: history alone "
            f"{r['history']:.3f}, listening {r['listening']:.3f}, context handed over "
            f"{r['supplied']:.3f}, {claim}; {b} better, {w} worse, {t} unchanged."
        )
    return (
        "Mean scaled CRPS on Dr-CiK tasks, lower is better, with zero questions. "
        + " ".join(parts)
    )


def draw(theme="light", layout="wide"):
    narrow = layout == "narrow"
    data = rows()
    width = 400 if narrow else W
    m = 20 if narrow else 40
    left, right = (m, width - m) if narrow else (LEFT, RIGHT)
    c = Canvas(width, 100, theme, title="What listening recovered", desc=describe(data))
    c.text(m, 40 if narrow else 46, "What listening recovered", "title")
    sub = wrap(
        "Average forecast error on Dr-CiK tasks with no questions asked. Lower is better; "
        "the axis runs from worse to better.",
        "sans",
        14,
        width - 2 * m,
    )
    y = c.lines(m, 66 if narrow else 70, sub, "small", fill="ink2", leading=18)

    def x(value):
        return left + (HIGH - value) / (HIGH - LOW) * (right - left)

    y += 30 if narrow else 34
    for r in data:
        b, w, t = r["counts"]
        if r["confirmed"]:
            head = f"{pct(r['recovery'])} of the gain recovered"
            notes = [f"error fell {r['gain']:.4f} (95% interval {r['interval'][0]:.4f} to {r['interval'][1]:.4f})"]
        else:
            head = f"{pct(r['recovery'])} estimated, not confirmed"
            notes = [
                f"95% interval for recovery {whole(r['share_interval'][0])} to {whole(r['share_interval'][1])}",
                f"{pct(r['without_template'] / 100)} with two tasks from one template left out",
            ]
        counts = f"{b} better, {w} worse, {t} unchanged"
        if narrow:
            c.text(m, y + 16, r["label"], "head")
            c.text(m + c.measure(r["label"], "head") + 8, y + 16, f"{r['tasks']} tasks, {r['setting']}", "small", fill="ink2")
            c.text(m, y + 48, head, "head")
            yy = c.lines(m, y + 67, [n for note in notes for n in wrap(note, "sans", 14, width - 2 * m)], "small", fill="ink2", leading=18)
            bar = yy + 34
        else:
            c.text(m, y + 16, r["label"], "head")
            c.text(m + c.measure(r["label"], "head") + 8, y + 16, f"{r['tasks']} tasks", "small", fill="ink2")
            c.text(m, y + 34, r["setting"], "small", fill="ink2")
            c.lines(m, y + 62, wrap(counts, "sans", 14, 200), "small", fill="ink2", leading=18)
            xh = x(r["history"])
            lo = x(r["history"] - r["interval"][0])
            anchor = min(lo, xh) - 6
            c.text(anchor, y + 16, head, "head")
            c.lines(anchor, y + 35, notes, "small", fill="ink2", leading=18)
            bar = y + 35 + 18 * len(notes) + 26
        xh, xl, xs = x(r["history"]), x(r["listening"]), x(r["supplied"])
        # The whole gain from context handed over, and the part listening recovered.
        c.line(xh, bar, xs, bar, stroke="rule", width=10, cap="butt")
        if r["confirmed"]:
            c.rect(xh, bar - 5, xl - xh, 10, fill="mark")
        else:
            c.rect(xh, bar - 5, xl - xh, 10, fill="mark2", stroke="mark", width=1.2, dash="3 3")
        # 95% interval for the drop in error, drawn through the listening point.
        lo, hi = x(r["history"] - r["interval"][0]), x(r["history"] - r["interval"][1])
        c.line(lo, bar, hi, bar, stroke="ink", width=1.3)
        for edge in (lo, hi):
            c.line(edge, bar - 8, edge, bar + 8, stroke="ink", width=1.3)
        c.circle(xh, bar, 6.5, fill="paper", stroke="ink", width=1.6)
        c.circle(xl, bar, 6.5, fill="ink")
        c.rect(xs - 6, bar - 6, 12, 12, fill="ink")
        for value, where, words in (
            (r["history"], xh, "history alone"),
            (r["listening"], xl, "listening"),
            (r["supplied"], xs, "context handed over"),
        ):
            c.text(where, bar + 30, f"{value:.3f}", ("sans", 15), anchor="middle")
            if not narrow:
                c.text(where, bar + 47, words, "small", fill="ink2", anchor="middle")
        if narrow:
            y = c.text(m, bar + 54, counts, "small", fill="ink2") and bar + 54
        else:
            y = bar + 47
        y += 44 if narrow else 40

    # Shared axis.
    ay = y - (14 if narrow else 6)
    c.line(left, ay, right, ay, stroke="ink3", width=1)
    tick, step = HIGH, (0.04 if narrow else 0.02)
    while tick >= LOW - 1e-9:
        tx = x(tick)
        c.line(tx, ay, tx, ay + 5, stroke="ink3", width=1)
        c.text(tx, ay + 21, f"{tick:.2f}", "small", fill="ink2", anchor="middle")
        tick = round(tick - step, 2)
    c.text(left, ay + 40, "← worse", "small", fill="ink2")
    if not narrow:
        c.text((left + right) / 2, ay + 40, "mean scaled CRPS", "small", fill="ink2", anchor="middle")
    c.text(right, ay + 40, "better →", "small", fill="ink2", anchor="end")
    y = ay + 40

    # Key.
    ky = y + (40 if narrow else 46)
    items = []
    if narrow:
        items = [
            ("open", "history alone"),
            ("dot", "listening"),
            ("square", "context handed over"),
        ]
    items += [
        ("mark", "share of the gain listening recovered"),
        ("mark2", "not confirmed"),
        ("interval", "95% interval for the drop in error, listening against history alone"),
    ]
    kx = m
    for kind, words in items:
        size = 28 if kind in ("mark", "mark2", "interval") else 14
        need = size + 8 + c.measure(words, "small")
        if kx > m and kx + need > width - m:
            kx, ky = m, ky + 26
        if kind == "mark":
            c.rect(kx, ky - 10, 28, 10, fill="mark")
        elif kind == "mark2":
            c.rect(kx, ky - 10, 28, 10, fill="mark2", stroke="mark", width=1.2, dash="3 3")
        elif kind == "interval":
            c.line(kx, ky - 5, kx + 28, ky - 5, stroke="ink", width=1.3)
            c.line(kx, ky - 11, kx, ky + 1, stroke="ink", width=1.3)
            c.line(kx + 28, ky - 11, kx + 28, ky + 1, stroke="ink", width=1.3)
        elif kind == "open":
            c.circle(kx + 7, ky - 5, 6, fill="paper", stroke="ink", width=1.6)
        elif kind == "dot":
            c.circle(kx + 7, ky - 5, 6, fill="ink")
        else:
            c.rect(kx + 1, ky - 11, 12, 12, fill="ink")
        if kind == "interval" and not narrow:
            words_lines = [words]
        else:
            words_lines = wrap(words, "sans", 14, width - 2 * m - size - 8)
        last = c.lines(kx + size + 8, ky, words_lines, "small", fill="ink2", leading=18)
        if len(words_lines) > 1:
            kx, ky = m, last + 26
        else:
            kx += need + 24
    c.height = round(ky + 24)
    return c.render()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare without writing")
    args = parser.parse_args()
    for (layout, theme), path in FIGURES.items():
        data = draw(theme, layout).encode()
        name = path.relative_to(ROOT)
        if args.check:
            if not path.exists() or path.read_bytes() != data:
                raise SystemExit(f"{name} differs from the offline rendering")
            print(f"{name} matches")
        else:
            path.write_bytes(data)
