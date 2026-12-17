"""Static plots for the offline development summary, with no plotting dependencies."""

from html import escape
from pathlib import Path

INK, MUTED, GRID = "#152e42", "#4b6071", "#cdd9e0"
TEAL, BLUE, PLUM, RUST = "#006c5f", "#235a98", "#74488b", "#aa401b"
WIDTH = 1080
ROUTES = {"ask": "Learned", "fixed": "Fixed", "random": "Random"}


def percent(value):
    return "—" if value is None else f"{value:.1f}%"


def signed(value):
    return f"{value:+.6f}" if abs(value) >= 0.0000005 else "0.000000"


class Chart:
    def __init__(self, title, detail, height):
        subtitle = (
            "199 development tasks   ·   Mean scaled CRPS   ·   Lower scores are better"
        )
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" role="img" aria-labelledby="title description">',
            f'<title id="title">{escape(title)}</title>',
            f'<desc id="description">{escape(subtitle)}. {escape(detail)}</desc>',
            f'<rect width="{WIDTH}" height="{height}" fill="white"/>',
            '<g font-family="Helvetica, Arial, sans-serif">',
        ]
        self.text(30, 42, title, 30, bold=True)
        self.text(30, 71, subtitle, 18, MUTED)
        self.line(30, 91, WIDTH - 30, 91, GRID)

    def text(self, x, y, value, size=18, color=INK, anchor="start", bold=False):
        self.parts.append(
            f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-size="{size}" '
            f'font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(str(value))}</text>'
        )

    def line(self, x, y, end, bottom, color=GRID, width=1):
        self.parts.append(
            f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{end:.2f}" y2="{bottom:.2f}" '
            f'stroke="{color}" stroke-width="{width}"/>'
        )

    def dot(self, x, y, color, radius=5):
        self.parts.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius}" stroke="white" fill="{color}"/>'
        )

    def heads(self, y, columns):
        for x, label in columns:
            self.text(x, y, label, 16, MUTED, "end", bold=True)

    def group(self, y, name, color):
        self.line(31, y - 16, 31, y + 2, color, 4)
        self.text(43, y, name, 18, color, bold=True)

    def note(self, y, *lines):
        for i, line in enumerate(lines):
            self.text(30, y + 23 * i, line, 16, MUTED)

    def svg(self):
        return "\n".join([*self.parts, "</g></svg>", ""])


def scale(values, left, right):
    low, high = min(values), max(values)
    if high == low:
        return lambda _: (left + right) / 2
    return lambda v: left + (v - low) * (right - left) / (high - low)


def diagnosis(summary):
    d = summary["diagnosis"]
    ref = d["current"][-1]
    gap = ref - d["gold"]
    chart = Chart(
        "How much of the listener’s loss can an oracle remove?",
        "Dots farther left indicate lower error. Each contrast uses the cross-fitted PWD2 listener as reference.",
        705,
    )
    rows = [
        ("TimesFM history", d["timesfm"], MUTED),
        ("Frozen pooled listener", d["pool"][-1], BLUE),
        ("Cross-fitted pooled listener", ref, BLUE),
        ("Add all supporting documents", d["retrieval"][-1], RUST),
        ("Filter the original kept set", d["select_current"], RUST),
        ("Filter and supply matched times", d["time_current"], RUST),
        ("Add and filter", d["select_retrieval"], RUST),
        ("Add, filter and supply matched times", d["time_retrieval"], RUST),
        ("Supplied evidence · stack", d["stack"], TEAL),
        ("Supplied evidence · loop reader", d["gold"], TEAL),
    ]
    values = [v for _, v, _ in rows]
    pos = scale(values, 390, 743)
    chart.heads(122, [(891, "Score"), (1048, "Gap closed")])
    for v in (min(values), ref, max(values)):
        chart.line(pos(v), 139, pos(v), 559, BLUE if v == ref else GRID)
    for i, (name, value, color) in enumerate(rows):
        y = 154 + i * 43
        chart.text(31, y + 6, name, color=color, bold=i in (2, 9))
        chart.dot(pos(value), y, color, 7)
        chart.text(891, y + 6, f"{value:.6f}", anchor="end")
        fraction = 100 * (ref - value) / gap if gap > 0 else None
        chart.text(
            1048, y + 6, percent(fraction) if i >= 2 else "—", color=color, anchor="end"
        )
    chart.line(30, 577, WIDTH - 30, 577)
    chart.note(
        608,
        "Blue line marks the cross-fitted listener at round 3. Gap closure is measured against the supplied loop reader.",
        "Orange rows use privileged evidence. Filtering keeps supporting documents. For timing, a unique match is required.",
        "Each percentage measures a separate change from the blue line. The interventions overlap and cannot be summed.",
    )
    return chart


def curves(summary):
    groups = [
        (
            "Search and reading",
            TEAL,
            [
                ("documents", "Pooled listener"),
                ("open", "Open search"),
                ("open_reader", "Open search + PWD3 reader"),
            ],
        ),
        (
            "One change to the listener",
            BLUE,
            [
                ("no_record", "Fresh record each round"),
                ("mixed", "Single mixed reading"),
                ("checks", "Code checks only"),
                ("no_time", "Legacy time binding"),
            ],
        ),
        (
            "Simulated messages and people",
            PLUM,
            [
                ("chat", "Chat rewrites"),
                *((key, f"{name} routing") for key, name in ROUTES.items()),
            ],
        ),
    ]
    rows = []
    for group, color, arms in groups:
        rows.append((group, color, None))
        for arm, name in arms:
            modes = (
                ("raw", "stopped")
                if arm in ("documents", "open", "open_reader")
                else ("raw",)
            )
            for mode in modes:
                label = name if mode == "raw" else name + " · stop"
                rows.append((label, color, summary["arms"][arm][mode]["mean"]))
    height = 145 + 52 * len(rows) + 77
    c = Chart(
        "Error by round, with a shared history stop",
        "All miniature plots use one scale. Upward movement means higher error. A stop row uses only historical backtests.",
        height,
    )
    xs = [677, 800, 923, 1046]
    c.heads(
        125, list(zip(xs, ["History", "Round 1", "Round 2", "Round 3"], strict=True))
    )
    pos = scale([v for _, _, vs in rows if vs for v in vs], 18, -18)
    for i, (label, color, values) in enumerate(rows):
        y = 158 + 52 * i
        if values is None:
            c.group(y + 6, label, color)
            continue
        stop = label.endswith(" · stop")
        c.text(31, y + 6, label, 17, color if stop else INK, bold=stop)
        for j, (x, v) in enumerate(zip(xs, values, strict=True)):
            c.text(x, y + 6, f"{v:.6f}", color=color if stop else INK, anchor="end")
            px = 365 + 59 * j
            if j:
                c.line(px - 59, y + pos(values[j - 1]), px, y + pos(v), color, 2.5)
            c.dot(px, y + pos(v), color, 4.5)
        c.line(31, y + 26, 1047, y + 26)
    c.note(
        height - 46,
        "Each line uses the same vertical scale. Down means less error. Rows marked “stop” apply the backtest rule.",
        "Each routing arm starts with one pooled search. The next two rounds each allow one question.",
    )
    return c


def ablations(summary):
    c = Chart(
        "What changes when one component is removed?",
        "Points show mean reductions in error. Lines span paired 95% block bootstrap intervals.",
        640,
    )
    arms = summary["arms"]
    primary = arms["documents"]["stopped"]["mean"][-1]
    rows = []
    for k, name in [
        ("no_record", "Fresh record each round"),
        ("mixed", "Single mixed reading"),
        ("checks", "Code checks only"),
        ("no_time", "Legacy time binding"),
    ]:
        result = arms[k]["stopped"]
        rows.append((name, result["mean"][-1], result["vs_primary"]))
    taps = summary["routes"]["ask"]
    rows.append(("Two questions vs none", taps[-1]["score"], taps[-1]["vs_first"]))
    pos = scale(
        [0] + [v for _, _, d in rows for v in d["interval"] + [d["gain"]]], 290, 582
    )
    c.group(128, f"Stopped listener at round 3   ·   {primary:.6f}", TEAL)
    c.heads(167, [(697, "Score"), (816, "Gain"), (1046, "95% interval")])
    c.text(pos(0), 167, "0", 16, MUTED, "middle")
    c.line(pos(0), 178, pos(0), 383, MUTED)
    c.line(pos(0), 466, pos(0), 508, MUTED)
    c.group(
        438,
        f"Simulated people   ·   Learned routing after round 1   ·   Starting score {taps[0]['score']:.6f}",
        PLUM,
    )
    for i, (name, value, delta) in enumerate(rows):
        y = 201 + 52 * i if i < 4 else 486
        lo, hi = delta["interval"]
        color = TEAL if i < 4 else PLUM
        c.text(31, y + 6, name)
        c.line(pos(lo), y, pos(hi), y, color, 3)
        c.dot(pos(delta["gain"]), y, color, 7)
        c.text(697, y + 6, f"{value:.6f}", 17, INK, "end")
        c.text(816, y + 6, signed(delta["gain"]), 17, color, "end", True)
        c.text(1046, y + 6, f"[{lo:+.5f}, {hi:+.5f}]", 17, INK, "end")
    c.line(30, 528, 1048, 528)
    c.note(
        559,
        "Top rows show each variant’s score. Positive gain favors the complete listener over that variant.",
        "The last row compares two questions with the first search alone, without stopping. Positive gain favors asking.",
        "Bars span paired 95% block bootstrap intervals. They hold fitted models and predictions fixed.",
    )
    return c


def asking(summary):
    c = Chart(
        "How do questions change errors with simulated people?",
        "Simulated routing policies share one initial search. Each dot shows a question budget’s error.",
        650,
    )
    routes = summary["routes"]
    xs = [505, 631, 737, 866, 1048]
    c.heads(
        127,
        list(
            zip(
                xs,
                ["Score", "Recovered", "Taps", "Wrong desk", "Gain per tap"],
                strict=True,
            )
        ),
    )
    pos = scale([row["score"] for rows in routes.values() for row in rows], 213, 375)
    for i, (k, name) in enumerate(ROUTES.items()):
        y = 167 + i * 141
        c.group(y, name + " routing", PLUM)
        for j, d in enumerate(routes[k]):
            yy = y + 31 + 34 * j
            c.text(43, yy + 6, ["No questions", "One question", "Two questions"][j], 17)
            c.line(213, yy, 375, yy)
            c.dot(pos(d["score"]), yy, PLUM, 6)
            per = d["gain_per_tap"]
            for x, value in zip(
                xs,
                [
                    f"{d['score']:.7f}",
                    percent(d["recovery"]),
                    d["questions"],
                    d["wrong"],
                    "—" if per is None else f"{per:+.7f}",
                ],
                strict=True,
            ):
                c.text(x, yy + 6, value, 17, INK, "end")
    c.line(30, 575, 1048, 575)
    c.note(
        604,
        "Each route starts with the same pooled read. Dots farther left mean less error. A wrong desk holds no supporting file.",
        "Recovery uses the supplied stack’s gain over TimesFM. Gain per tap counts all questions, including unanswered ones.",
    )
    return c


def worlds(summary):
    d, arms = summary["diagnosis"], summary["arms"]
    base, ref = d["timesfm"], d["stack"]
    groups = [
        ("Supplied evidence", TEAL, [("Stack", ref), ("Loop reader", d["gold"])]),
        (
            "Corpus with look-alikes",
            BLUE,
            [
                ("Pooled listener · stopped", arms["documents"]["stopped"]["mean"][-1]),
                ("Open search · round 1", arms["open"]["raw"]["mean"][1]),
                ("Open search · stopped", arms["open"]["stopped"]["mean"][-1]),
                (
                    "Open + PWD3 reader · stopped",
                    arms["open_reader"]["stopped"]["mean"][-1],
                ),
            ],
        ),
        (
            "Simulated chats and people",
            PLUM,
            [
                ("Chat rewrites · stopped", arms["chat"]["stopped"]["mean"][-1]),
                (
                    "First pooled read · no questions",
                    summary["routes"]["ask"][0]["score"],
                ),
                *(
                    (
                        f"{name} routing · two questions",
                        summary["routes"][key][-1]["score"],
                    )
                    for key, name in ROUTES.items()
                ),
            ],
        ),
    ]
    c = Chart(
        "How much does context improve on history?",
        "Each bar starts at zero. Bars to the right show reductions in scaled CRPS relative to TimesFM.",
        831,
    )
    pos = scale([0] + [base - v for _, _, rows in groups for _, v in rows], 343, 672)
    c.text(30, 126, f"TimesFM history  ·  {base:.6f}", 18, INK, bold=True)
    c.heads(126, [(791, "Score"), (914, "Gain"), (1048, "Recovered")])
    y = 137
    for group, color, rows in groups:
        y += 43
        c.group(y, group, color)
        c.line(pos(0), y + 17, pos(0), y + 43 * len(rows) + 17, MUTED)
        for name, value in rows:
            y += 43
            gain = base - value
            c.text(31, y + 6, name, 17)
            c.line(pos(0), y, pos(gain), y, color if gain >= 0 else RUST, 14)
            recovery = 100 * gain / (base - ref) if base > ref else None
            for x, label in [
                (791, f"{value:.6f}"),
                (914, signed(gain)),
                (1048, percent(recovery)),
            ]:
                c.text(x, y + 6, label, 17, INK, "end")
    c.line(30, 766, 1048, 766)
    c.note(
        795,
        "Bars right of zero show lower error than TimesFM. Recovery divides that gain by the supplied stack’s gain.",
    )
    return c


def render(summary, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for draw in (diagnosis, curves, ablations, asking, worlds):
        (directory / f"{draw.__name__}.svg").write_text(
            draw(summary).svg(), encoding="utf-8"
        )
