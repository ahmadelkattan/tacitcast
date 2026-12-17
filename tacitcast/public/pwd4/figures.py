"""Static charts of the PWD4 results, with no plotting dependencies."""

import json
from html import escape
from pathlib import Path

RESULTS = Path(__file__).with_name("results")
FIGURES = Path(__file__).with_name("figures")

INK, MUTED, GRID = "#152e42", "#4b6071", "#cdd9e0"
TEAL, BLUE, PLUM, RUST = "#006c5f", "#235a98", "#74488b", "#aa401b"
WIDTH = 1080


def count(value):
    return len(value) if isinstance(value, list | dict) else value


def pct(value, digits=1):
    return f"{100 * value:.{digits}f}%"


class Chart:
    def __init__(self, title, subtitle, detail, height):
        self.height = height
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

    def text(
        self, x, y, value, size=18, color=INK, anchor="start", bold=False, halo=False
    ):
        halo_attrs = (
            ' stroke="white" stroke-width="4" paint-order="stroke"' if halo else ""
        )
        self.parts.append(
            f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-size="{size}" '
            f'font-weight="{700 if bold else 400}" text-anchor="{anchor}"{halo_attrs}>{escape(str(value))}</text>'
        )

    def line(self, x, y, end, bottom, color=GRID, width=1, opacity=None, dash=None):
        extra = ""
        if opacity is not None:
            extra += f' stroke-opacity="{opacity}"'
        if dash:
            extra += f' stroke-dasharray="{dash}"'
        self.parts.append(
            f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{end:.2f}" y2="{bottom:.2f}" '
            f'stroke="{color}" stroke-width="{width}"{extra}/>'
        )

    def dot(self, x, y, color, radius=5, hollow=False):
        if hollow:
            self.parts.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius}" fill="white" stroke="{color}" stroke-width="2"/>'
            )
        else:
            self.parts.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius}" fill="{color}" stroke="white"/>'
            )

    def polyline(self, points, color):
        joined = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
        self.parts.append(
            f'<polyline points="{joined}" fill="none" stroke="{color}" stroke-width="2.5"/>'
        )

    def triangle(self, points, color):
        joined = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
        self.parts.append(
            f'<polygon points="{joined}" fill="{color}" fill-opacity="0.45"/>'
        )

    def group(self, y, name, color):
        self.line(31, y - 16, 31, y + 2, color, 4)
        self.text(43, y, name, 18, color, bold=True)

    def note(self, y, *lines):
        for i, line in enumerate(lines):
            self.text(30, y + 23 * i, line, 16, MUTED)

    def svg(self):
        return "\n".join([*self.parts, "</g></svg>", ""])


def load(path):
    return json.loads(path.read_text())


def rounds(dev, locked):
    chart = Chart(
        "What each round changed",
        "Share of the supplied stack's gain over TimesFM · the task's own texts as a pile · higher is better",
        "Two panels give the share of the supplied stack's gain for rounds 1 to 7, without a question and after asking, "
        "for the development tasks and for the locked check set.",
        680,
    )
    chart.dot(40, 116, BLUE)
    chart.text(52, 121, "No question", 15, MUTED)
    chart.dot(160, 116, TEAL)
    chart.text(172, 121, "After asking", 15, MUTED)
    chart.line(290, 106, 290, 126, INK, 2, 0.45)
    chart.text(300, 121, "95% interval, paired block bootstrap", 15, MUTED)

    top, bottom = 185.0, 485.0
    low, high = -0.5, 1.3

    def y_of(v):
        v = min(max(v, low), high)
        return bottom - (v - low) * (bottom - top) / (high - low)

    panels = (
        (
            115.0,
            dev,
            f"Development · {count(dev['tasks'])} tasks · the rules were written on these",
            "pwd3_listener_cv:stopped",
            "PWD3 listener (cross-validated)",
        ),
        (
            625.0,
            locked,
            f"Locked check set · {count(locked['tasks'])} tasks · scored once",
            "pwd3_listener_refit:stopped",
            "PWD3 listener (refitted on unlocked tasks)",
        ),
    )
    inner = 410.0
    for left, data, heading, listener, listener_label in panels:
        arms = data["arms"]
        right = left + inner
        chart.text(left - 85, 156, heading, 16, INK, bold=True)

        def x_of(r, left=left):
            return left + 30 + (r - 1) * (inner - 60) / 6

        for tick in (-0.5, 0.0, 0.5, 1.0):
            reference = tick in (0.0, 1.0)
            chart.line(
                left, y_of(tick), right, y_of(tick), MUTED if reference else GRID
            )
            chart.text(
                left - 8, y_of(tick) + 5, f"{round(100 * tick)}%", 14, MUTED, "end"
            )
        chart.text(left + 4, y_of(1.0) - 6, "supplied stack", 12, MUTED, halo=True)
        chart.text(left + 4, y_of(0.0) - 6, "TimesFM", 12, MUTED, halo=True)
        for r in range(1, 8):
            chart.text(x_of(r), bottom + 22, r, 14, MUTED, "middle")
        chart.text((left + right) / 2, bottom + 44, "Round", 14, MUTED, "middle")

        listener_value = arms[listener]["share_of_stack_gain"]
        chart.line(
            left, y_of(listener_value), right, y_of(listener_value), PLUM, 2, dash="6 5"
        )
        chart.text(
            left + 4, y_of(listener_value) + 17, listener_label, 14, PLUM, halo=True
        )

        series = (
            ("No question", BLUE, -6, "zero", range(1, 8), bottom + 80),
            ("After asking", TEAL, 6, "asked2", range(1, 8), bottom + 102),
        )
        for label, color, offset, suffix, span, row_y in series:
            points = []
            chart.text(left - 6, row_y, label, 14, color, "end")
            for r in span:
                arm = arms.get(f"own-r{r}:{suffix}")
                if arm is None:
                    continue
                value = arm["share_of_stack_gain"]
                lo, hi = arm["share_of_stack_gain_interval"]
                x = x_of(r) + offset
                chart.line(x, y_of(lo), x, y_of(hi), color, 2, 0.45)
                points.append((x, y_of(value)))
                chart.text(x_of(r), row_y, pct(value), 14, color, "middle")
            chart.polyline(points, color)
            for x, y in points:
                chart.dot(x, y, color)
    chart.note(
        bottom + 150,
        "Each round is the final code run with that round's switches, on each task's own texts as a pile.",
        "Later reading fixes moved five development figures from what the rounds first published. Intervals are clipped.",
    )
    return chart.svg()


GROUPS = (
    (
        "Reference points",
        MUTED,
        (
            ("TimesFM, history only", "timesfm", "timesfm"),
            ("Supplied evidence · stack", "supplied_stack", "supplied_stack"),
            ("Supplied evidence · reader", "supplied_reader", "supplied_reader"),
        ),
    ),
    (
        "PWD3 on the same tasks · listener and reader refitted on unlocked tasks",
        PLUM,
        (
            (
                "Open search, stopped by its own rule",
                "pwd3_open_search:stopped",
                "pwd3_open_search:stopped",
            ),
            (
                "Listener on the pooled search",
                "pwd3_listener_refit:stopped",
                "pwd3_listener_cv:stopped",
            ),
            (
                "Reader given only the true texts",
                "pwd3_reader_true_texts:stopped",
                "pwd3_reader_true_texts:stopped",
            ),
        ),
    ),
    (
        "New loop, no question",
        BLUE,
        (
            ("True texts only (fair ceiling)", "true-r7:zero", "true-r7:zero"),
            ("Own texts as a pile", "own-r7:zero", "own-r7:zero"),
            ("Strict stream (primary)", "strict-r7:zero", "strict-r7:zero"),
            ("Pooled search", "pooled-r7:zero", "pooled-r7:zero"),
        ),
    ),
    (
        "New loop, after asking",
        TEAL,
        (
            ("True texts only", "true-r7:asked2", "true-r7:asked2"),
            ("Own texts as a pile", "own-r7:asked2", "own-r7:asked2"),
            ("Strict stream (primary)", "strict-r7:asked2", "strict-r7:asked2"),
            ("Pooled search", "pooled-r7:asked2", "pooled-r7:asked2"),
        ),
    ),
)


def worlds(dev, locked):
    row = 34
    n_rows = sum(1 + len(rows) for _, _, rows in GROUPS)
    first = 190.0
    last_bottom = first + n_rows * row
    height = int(last_bottom + 40 + 23 * 3 + 30)
    chart = Chart(
        "The locked check set, scored once",
        f"{count(locked['tasks'])} tasks in {count(locked['blocks'])} blocks · share of the supplied stack's gain over TimesFM · 95% intervals",
        "A dot and interval for each arm on the locked check set, with the development value as a hollow circle.",
        height,
    )
    chart.dot(40, 116, INK, 6)
    chart.text(53, 121, "Locked check set", 15, MUTED)
    chart.dot(200, 116, INK, 5, hollow=True)
    chart.text(212, 121, "Development (rules were written on these tasks)", 15, MUTED)

    left, right = 360.0, 760.0
    low, high = -1.0, 1.5

    def x_of(v):
        return left + (min(max(v, low), high) - low) * (right - left) / (high - low)

    chart.text(left, 160, "Share of the supplied stack's gain", 16, MUTED, bold=True)
    chart.text(905, 160, "Locked", 16, MUTED, "end", bold=True)
    chart.text(1048, 160, "Development", 16, MUTED, "end", bold=True)
    chart.line(30, 170, WIDTH - 30, 170, GRID)

    y = first
    placed = []
    spans = []
    for name, color, rows in GROUPS:
        chart.group(y + row / 2 + 5, name, color)
        y += row
        start = y
        for label, locked_key, dev_key in rows:
            placed.append((y + row / 2, label, locked_key, dev_key, color))
            y += row
        spans.append((start, y))
    # vertical guides, one segment per group so they never run through headings
    for tick in (-1.0, -0.5, 0.5, 1.5, 0.0, 1.0):
        reference = tick in (0.0, 1.0)
        for a, b in spans:
            chart.line(x_of(tick), a, x_of(tick), b, MUTED if reference else GRID)
    for tick in (-1.0, -0.5, 0.0, 0.5, 1.0, 1.5):
        chart.text(
            x_of(tick), last_bottom + 20, f"{round(100 * tick)}%", 14, MUTED, "middle"
        )

    for cy, label, locked_key, dev_key, color in placed:
        arm = locked["arms"][locked_key]
        value = arm["share_of_stack_gain"]
        lo, hi = arm["share_of_stack_gain_interval"]
        bold = "(primary)" in label
        chart.text(43, cy + 5, label, 16, INK, bold=bold)
        if hi > lo:
            chart.line(x_of(lo), cy, x_of(hi), cy, color, 3, 0.45)
            if lo < low:
                x = x_of(low)
                chart.triangle([(x, cy), (x + 9, cy - 6), (x + 9, cy + 6)], color)
            if hi > high:
                x = x_of(high)
                chart.triangle([(x, cy), (x - 9, cy - 6), (x - 9, cy + 6)], color)
        dev_arm = dev["arms"].get(dev_key)
        if dev_arm is not None and low <= dev_arm["share_of_stack_gain"] <= high:
            chart.dot(x_of(dev_arm["share_of_stack_gain"]), cy, color, 5, hollow=True)
        chart.dot(x_of(value), cy, color, 6)
        interval = f"{pct(value)} [{round(100 * lo)}, {round(100 * hi)}]"
        chart.text(905, cy + 5, interval, 15, INK, "end", bold=bold)
        dev_text = "—" if dev_arm is None else pct(dev_arm["share_of_stack_gain"])
        chart.text(1048, cy + 5, dev_text, 15, INK, "end", bold=bold)

    notes = []
    search = locked["arms"]["pwd3_open_search:stopped"]
    lo, hi = search["share_of_stack_gain_interval"]
    clipped = []
    if lo < low:
        clipped.append("far below the axis")
    if hi > high:
        clipped.append("far above the axis")
    if clipped:
        notes.append(
            f"Open search on the locked set: {pct(search['share_of_stack_gain'])} with an interval reaching "
            f"{' and '.join(clipped)}; it is clipped."
        )
    notes.append("The development listener figure is PWD3's cross-validated one.")
    notes.append(
        "Development numbers are fitted: seven rounds of rules were written after reading those tasks."
    )
    chart.note(last_bottom + 52, *notes)
    return chart.svg()


def build():
    dev = load(RESULTS / "development.json")
    locked = load(RESULTS / "final" / "locked.json")
    return {"rounds.svg": rounds(dev, locked), "worlds.svg": worlds(dev, locked)}


def main():
    FIGURES.mkdir(parents=True, exist_ok=True)
    for name, text in build().items():
        path = FIGURES / name
        path.write_text(text, encoding="utf-8")
        print(path)


if __name__ == "__main__":
    main()
