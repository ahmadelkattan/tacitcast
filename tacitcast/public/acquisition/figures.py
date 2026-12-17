"""Small multiples of the released task means. Geometry has no fitted curves."""

import json
from html import escape

from .inputs import BUILD

NAMES = {
    "pool": "Pooled listener",
    "open": "Open search",
    "local": "Local documents",
    "chat": "Local chat",
    "ask": "Local + bandit",
    "fixed": "Local + fixed rule",
}
TEAL, ORANGE, INK, SOFT = "#006858", "#ad481a", "#142e37", "#516970"


def text(x, y, label, size=16, weight=400, colour=INK, anchor="start"):
    return f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{colour}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(label))}</text>'


def line(x, y, end, v, colour, style=""):
    return f'<line x1="{x:.2f}" x2="{end:.2f}" y1="{y:.2f}" y2="{v:.2f}" stroke="{colour}" {style}/>'


def frame(title, subtitle, width, height):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">',
        f"<title>{escape(title)}</title><desc>{escape(subtitle)}</desc>",
        f'<rect width="{width}" height="{height}" fill="#f7faf9"/>',
        '<g font-family="Helvetica,Arial,sans-serif">',
        text(28, 38, title, 26, 650),
        text(28, 66, subtitle, 17, 400, SOFT),
    ]


def series(parts, xs, ys, values, colour):
    points = " ".join(f"{x:.2f},{y:.2f}" for x, y in zip(xs, ys, strict=True))
    parts.append(
        f'<polyline points="{points}" stroke="{colour}" fill="none" stroke-width="3" stroke-linejoin="round"/>'
    )
    for x, y, v in zip(xs, ys, values, strict=True):
        parts.append(
            f'<circle cx="{x}" cy="{y:.2f}" r="5" fill="{colour}" stroke="white" stroke-width="1.5"><title>{v:.7f}</title></circle>'
        )


def rounds(d, label):
    n = d["n"]
    errors = {k: v["sCRPS"] for k, v in d["models"].items()}
    floor = errors["timesfm"]
    gold = errors["stack"]
    own = errors["loop/gold"]
    raw = {k: [floor] + [errors[f"loop/{k}/r{r}"] for r in (1, 2, 3)] for k in NAMES}
    numbers = [gold, own, *[e for seq in raw.values() for e in seq]]
    lo, hi = min(numbers), max(numbers)
    parts = frame(
        f"Does another round help?   /   {label} · {n} tasks",
        "Up means lower error. Each panel has the same scale. Numbers under the plot are mean scaled CRPS.",
        1180,
        736,
    )
    for x, c, t in [
        (30, "#607982", f"TimesFM   {floor:.5f}"),
        (345, TEAL, f"Stack with supplied evidence   {gold:.5f}"),
        (770, "#775696", f"New reader with supplied evidence   {own:.5f}"),
    ]:
        parts.extend(
            [
                line(x, 99, x + 24, 99, c, 'stroke-width="2"'),
                text(x + 32, 104, t, 16, 500, c),
            ]
        )
    for i, (k, title) in enumerate(NAMES.items()):
        x, y = 28 + (i % 3) * 384, 130 + (i // 3) * 285

        def pos(val, y=y):
            return y + 42 + 155 * (val - lo) / max(1e-8, hi - lo)

        parts.append(text(x, y + 15, title, 20, 600))
        if k in ("ask", "fixed"):
            parts.append(
                text(
                    x + 352,
                    y + 15,
                    f"{d['audit'][k].get('taps', 0) / n:.2f} taps/task",
                    15,
                    500,
                    SOFT,
                    "end",
                )
            )
        xs = [x + 40 + j * 90 for j in range(4)]
        for v, c in ((own, "#775696"), (gold, TEAL), (floor, "#607982")):
            parts.append(
                line(
                    x + 2,
                    pos(v),
                    x + 348,
                    pos(v),
                    c,
                    'stroke-dasharray="5 4" stroke-width="1.5"',
                )
            )
        series(
            parts, xs, [pos(v) for v in raw[k]], raw[k], ORANGE if k == "open" else INK
        )
        for j, (px, num) in enumerate(zip(xs, raw[k], strict=True)):
            parts.extend(
                [
                    text(px, y + 226, f"{num:.5f}", 16, 550, INK, "middle"),
                    text(px, y + 247, f"R{j}", 14, 450, SOFT, "middle"),
                ]
            )
    parts.append(
        text(
            28,
            714,
            "R0 uses history alone. A local search precedes the first tap. The two supplied-evidence references can coincide.",
            16,
            400,
            SOFT,
        )
    )
    return "\n".join([*parts, "</g></svg>", ""])


def learning(d):
    levels = (0, 11, 22, 43)
    raw = {}
    for stem, end in [("learn", "pool"), ("ask", "ask")]:
        names = [stem + str(n) for n in levels[:-1]] + [end]
        raw[end] = [d["models"][f"loop/{k}/r3"]["sCRPS"] for k in names]
    lo = min(map(min, raw.values()))
    hi = max(map(max, raw.values()))
    parts = frame(
        "Do the learned parts help?   /   Held-out · round three",
        "Mean scaled CRPS. Up means lower error. The vertical scale is enlarged to show small changes.",
        1000,
        418,
    )
    for i, (k, title) in enumerate(
        [("pool", "Pooled listener"), ("ask", "Local + bandit")]
    ):
        x = 26 + 490 * i
        parts.append(text(x + 4, 115, title, 20, 600))
        xs = [x + 53 + 112 * j for j in range(4)]
        ys = [148 + 114 * (v - lo) / max(hi - lo, 0.00001) for v in raw[k]]
        for y in (148, 205, 262):
            parts.append(line(x + 10, y, x + 445, y, "#c6d4d1"))
        series(parts, xs, ys, raw[k], TEAL if not i else INK)
        for j, (px, v) in enumerate(zip(xs, raw[k], strict=True)):
            parts.extend(
                [
                    text(px, 300, f"{v:.6f}", 17, 550, INK, "middle"),
                    text(px, 326, f"{levels[j]} blocks", 15, 400, SOFT, "middle"),
                ]
            )
    parts.extend(
        [
            text(
                28,
                371,
                "Training covers 0, 24, 52 and 100 design tasks. The zero-block arm shares the prompts and rules.",
                17,
                400,
                SOFT,
            ),
            text(
                28,
                397,
                "Dots are paired task means. See the table for uncertainty in the differences.",
                16,
                400,
                SOFT,
            ),
        ]
    )
    return "\n".join([*parts, "</g></svg>", ""])


def retail_gains(report):
    """Both equal-budget acquisition policies relative to sales-only masking."""
    data = report["scores"]
    parts = frame(
        "What did one question per eligible store buy?",
        "Gain over inference, in percentage points of in-stock demand. Whiskers show paired 95% store intervals.",
        1000,
        390,
    )
    for i, (column, title) in enumerate(
        [
            ("wape_change", "Lower forecast error"),
            ("order_change", "Lower ordering cost"),
        ]
    ):
        x = 145 + i * 426

        def pos(val, x=x):
            return x + ((val * 100 + 0.005) / 0.027) * 380

        parts.append(text(x, 111, title, 20, 600))
        parts.append(line(pos(0), 126, pos(0), 293, INK, 'stroke-dasharray="4 3"'))
        for tick in range(-5, 21, 5):
            z = pos(tick / 100000)
            parts.extend(
                [
                    line(z, 293, z, 298, INK),
                    text(z, 318, f"{tick / 1000:.3f}", 14, 400, SOFT, "middle"),
                ]
            )
        parts.append(line(x, 293, x + 380, 293, SOFT))
        for j, (k, c) in enumerate([("targeted", TEAL), ("random", SOFT)]):
            y = 166 + j * 80
            if i == 0:
                parts.append(text(28, y + 5, k.title(), 18, 500))
            s = data[k]["in_stock"][column]
            a, b = map(pos, s["interval"])
            z = pos(s["gain"])
            parts.extend(
                [
                    line(a, y, b, y, c, 'stroke-width="3"'),
                    line(a, y - 7, a, y + 7, c),
                    line(b, y - 7, b, y + 7, c),
                    f'<circle cx="{z:.2f}" cy="{y}" r="6" fill="{c}" stroke="white" stroke-width="1.5"/>',
                    text(z, y - 15, f"{s['gain'] * 100:+.4f}", 16, 600, c, "middle"),
                ]
            )
    parts.append(
        text(
            28,
            365,
            "Each policy used 896 taps. The cost model charges two units for a shortage and one for a leftover.",
            17,
            400,
            SOFT,
        )
    )
    return "\n".join([*parts, "</g></svg>", ""])


if __name__ == "__main__":
    for split in ("design", "heldout"):
        d = json.loads((BUILD / (split + "-analysis.json")).read_bytes())
        name = "Design" if split == "design" else "Held-out"
        (BUILD / (split + "-rounds.svg")).write_text(rounds(d, name))
        if split == "heldout":
            (BUILD / "learning.svg").write_text(learning(d))
    if (BUILD / "retail.json").is_file():
        (BUILD / "retail.svg").write_text(
            retail_gains(json.loads((BUILD / "retail.json").read_bytes()))
        )
