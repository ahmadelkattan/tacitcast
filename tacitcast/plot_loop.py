"""Draw the architecture, its phone layout and the code mapping offline.

    python plot_loop.py           write the figures and the mapping
    python plot_loop.py --check   compare without writing
"""

import argparse
from pathlib import Path

from figures import loop, overview
from figures.architecture import PARTS
from figures.diagram import ACTORS, ICONS, actors, arrow, key, label, span, store
from figures.diagram import document as sheet
from figures.svg import Canvas

ROOT = Path(__file__).resolve().parent
FIGURES = {
    ("wide", "light"): ROOT / "docs/architecture.svg",
    ("wide", "dark"): ROOT / "docs/architecture-dark.svg",
    ("narrow", "light"): ROOT / "site/figures/architecture-narrow.svg",
    ("narrow", "dark"): ROOT / "site/figures/architecture-narrow-dark.svg",
}
OVERVIEWS = {k: path.with_name(path.name.replace("architecture", "overview")) for k, path in FIGURES.items()}
DOC = ROOT / "docs/architecture.md"
START, END = "<!-- loop mapping: start -->", "<!-- loop mapping: end -->"

TITLE = "TacitCast"
DESCRIPTION = (
    "TacitCast across its studies. Backtests score completed history, and a language model reviews "
    "which misses need context. A document search "
    "or a simulated owner's assistant supplies evidence. A language model words the simulated owner's "
    "replies. Code reads dates, units and sizes. The "
    "record tracks sources, versions and agreement. Past corrections feed the forecasting model "
    "and forward effects adjust its output. The supplied benchmarks also test prepared effects. "
    "The purchase desk locates an owner, estimates demand, prices a question and commits a quantity. "
    "The order book updates trust and retry memory. Separate company simulations turn supplied "
    "reports into plans. The evaluator compares runs with and without a fact or reply. Evaluator "
    "scores do not return to the buyer."
)
HALF = 86
H = 32
X = (116, 318, 520, 722, 924)
DROP = 40  # room under the review of misses for the need card
NARROW_DROP = 60


def box(c, key, cx, cy):
    p = PARTS[key]
    c.add(f'<g data-component="{key}">')
    w, h = HALF * 2, H * 2
    x, y = cx - HALF, cy - H
    ink, tone = "ink", "ink2"
    if p.shape in ("page", "stack"):
        sheet(c, x, y, w, h, stack=p.shape == "stack")
    elif p.shape in ("store", "record"):
        dark = p.shape == "record"
        if dark:
            ink, tone = "paper", "paper"
            y, h = cy - 54, 108
        store(c, x, y, w, h, record=dark)
    else:
        fill = {"model": "fill", "human": "mark2"}.get(p.shape, "paper")
        if p.shape == "human":
            tone = "ink"  # Grey on the dark theme's yellow falls below 4.5:1.
        c.rect(x, y, w, h, r=8, fill=fill, stroke="ink",
               width=1.8 if p.shape in ("model", "human") else 1.25, dash="4 4" if p.shape == "end" else None)
        if p.shape == "model":
            c.rect(x+4, y+4, w-8, h-8, r=5, stroke="ink3")
    icons = ICONS[p.actor]
    font = ("serif-semibold", 21) if p.shape == "record" else ("sans-bold", 16)
    width = c.measure(p.title, font) + span(c, icons, 18)
    if width > w - 9:
        raise ValueError(f"{key} title too wide: {width}")
    baseline = cy + (1 if p.shape == "store" else -7 if p.shape == "record" else -3)
    start = actors(c, icons, cx - width / 2, baseline - 5.5, 18, stroke=ink)
    c.text(start, baseline, p.title, font, fill=ink)
    for i, line in enumerate(p.detail.split("|")):
        font = "small" if c.measure(line) > w - 10 else "label"
        if c.measure(line, font) > w-6:
            raise ValueError(f"{key} detail too wide: {line}")
        c.text(cx, baseline+20+i*18, line, font, fill=tone, anchor="middle")
    c.add("</g>")


def need_card(c, cx, y, width=172):
    """A short sheet between the review of misses and the search it guides."""
    p = PARTS["need"]
    x = cx - width / 2
    c.add('<g data-component="need">')
    sheet(c, x, y, width, 46)
    c.text(cx, y+18, p.title, ("sans-bold", 16), anchor="middle")
    c.text(cx, y+37, p.detail, "label", fill="ink2", anchor="middle")
    c.add("</g>")


def given(c, x, y, width):
    """The full GIFT comparison bypasses both the text reader and TimesFM."""
    source = PARTS["gift"]
    c.add('<g data-component="gift">')
    sheet(c, x, y, width, 46, stack=True)
    c.text(x+width/2, y+18, source.title, ("sans-bold", 16), anchor="middle")
    c.text(x+width/2, y+37, source.detail, "label", anchor="middle")
    c.add("</g>")


def row(c, y, names, backwards=False, xs=X):
    """Join consecutive parts. Leave a gap where another lane crosses the row."""
    for i, name in enumerate(names):
        if not name:
            continue
        if i and names[i-1]:
            ends = [(xs[i-1]+HALF, y), (xs[i]-HALF, y)]
            arrow(c, *(ends[::-1] if backwards else ends))
        box(c, name, xs[i], y)


def heading(c, y, title, study):
    x = 14 if c.width == 400 else 30
    c.text(x, y, title, "title")
    c.text(c.width-x, y, study, "small", fill="ink2", anchor="end")


def wide(c):
    c.text(30, 40, "TacitCast architecture", ("serif-semibold", 27))
    key(c, 37, right=1010)
    c.line(30, 57, 1010, 57, stroke="rule")
    heading(c, 86, "(a) Forecasting and diagnosis", "Dr-CiK and GIFT-Eval-CTX")
    row(c, 140, ("task", "model", "executor", "paths", "score"))
    # Scoring past windows and judging which misses need context are separate steps.
    row(c, 240, ("miss", "backtest", None, "extract", "supplied"), backwards=True)
    arrow(c, (284, 172), (284, 208))
    arrow(c, (722, 208), (722, 195), (593, 195), (593, 172))
    need_card(c, 116, 300)
    arrow(c, (116, 272), (116, 300))
    arrow(c, (116, 346), (116, 393))
    # Past repairs go to the model's input. A prospective change bypasses it.
    arrow(c, (480, 371), (480, 346), (419, 346), (419, 194), (355, 194), (355, 172), feedback=True)
    arrow(c, (520, 371), (520, 172))
    label(c, 520, 264, "Future")
    label(c, 520, 281, "effects")
    label(c, 378, 351, "Repair past inputs")
    arrow(c, (636, 349), (563, 349), (563, 172))
    # Below the review the panel keeps its layout, lowered to make room for the need card.
    c.add(f'<g transform="translate(0 {DROP})">')

    # Two ways to acquire a claim converge on the record.
    row(c, 385, ("search", "read", "record"))
    row(c, 385, ("fields", "assistant"), backwards=True, xs=X[3:])
    arrow(c, (636, 385), (606, 385))
    arrow(c, (448, 435), (448, 453), (116, 453), (116, 417), feedback=True)
    label(c, 267, 458, "Search again or request a document")
    given(c, 636, 286, 373)
    label(c, 768, 347, "Dr-CiK need card and text")
    arrow(c, (864, 342), (924, 342), (924, 353))
    arrow(c, (924, 507), (924, 417))
    label(c, 924, 464, overview.INTERACTION)
    arrow(c, (589, 435), (589, 453), (823, 453), (823, 404), (838, 404), feedback=True)
    label(c, 706, 458, "Dr-CiK question and reply")
    # Purchase decision. The request names the field, not the answer.
    heading(c, 483, "(b) Asking and deciding", "")
    c.text(637, 483, "Purchase demonstration", "small", fill="ink2")
    row(c, 539, ("bid", "directory", "gap", None, None))
    row(c, 539, ("ask", "owner"), xs=X[3:])
    arrow(c, (520, 439), (520, 507))
    c.line(419, 534, 419, 544, stroke="paper", width=7)
    arrow(c, (463, 438), (463, 479), (419, 479), (419, 590), (318, 590), (318, 616))
    label(c, 366, 595, "Report")
    row(c, 648, ("book", "belief", "price", "decide", "release"))
    arrow(c, (520, 571), (520, 616))
    arrow(c, (571, 616), (571, 591), (722, 591), (722, 571), feedback=True)
    label(c, 653, 596, "If worth asking")
    arrow(c, (116, 680), (116, 720))
    row(c, 752, ("verify", "memory"))
    arrow(c, (318, 720), (318, 680), feedback=True)
    arrow(c, (385, 680), (385, 697), (722, 697), (722, 680))
    label(c, 624, 702, "Latest estimate at cutoff")
    c.line(520, 692, 520, 702, stroke="paper", width=6)
    arrow(c, (404, 752), (520, 752), (520, 680), feedback=True)
    label(c, 520, 724, "Retry rule")
    label(c, 318, 705, "Next bid")
    c.lines(622, 732, ["A posting overrides a report. After the decision,",
                        "agreement sets the owner's assumed reliability.",
                        "A failed call can block a retry for the same gap."],
            "note", fill="ink2", leading=21)

    c.line(30, 810, 1010, 810, stroke="rule")
    heading(c, 842, "(c) Planning and replay", "Simulated company")
    row(c, 897, ("systems", "checks"))
    row(c, 897, ("weekly", "plan", "dispatch"), xs=X[2:])
    arrow(c, (116, 929), (116, 953), (412, 953), (412, 897), (434, 897))
    label(c, 258, 958, "Orders and stock")
    arrow(c, (504, 865), (504, 839), (722, 839), (722, 865), feedback=True)
    label(c, 612, 844, "Past errors set buffers")
    arrow(c, (560, 929), (560, 951), (624, 951), (624, 916), (606, 916), feedback=True)
    label(c, 719, 955, "Carry withdrawals forward")
    box(c, "paired", 520, 1030)
    box(c, "cost", 924, 1030)
    arrow(c, (924, 929), (924, 978), (520, 978), (520, 998))
    for y, text in ((1008, "With"), (1052, "Without")):
        arrow(c, (606, 1030), (641, 1030), (641, y), (803, y), (803, 1030), (838, 1030))
        label(c, 722, y+5, text)
    c.text(30, 998, "Offline evaluation", ("serif-semibold", 18))
    c.lines(30, 1021, ["For a week, omit one fact and its revisions.",
                        "For a purchase, omit the reply thread and keep",
                        "the cost of the call. Scores stay with the evaluator."],
            "label", fill="ink2", leading=20)
    c.add("</g>")
    c.height = 1090 + DROP


def narrow(c):
    """Unfold the same components in two columns. Repeat the record at the handoff."""
    left, right = 98, 302

    def pair(y, a, b, reverse=False, join=True):
        if join:
            row(c, y, (a, b), reverse, (left, right))
        else:
            box(c, a, left, y)
            box(c, b, right, y)

    def down(x, y, z):
        arrow(c, (x, y+H), (x, z-H))

    def section(y, title, source):
        c.line(12, y-28, 388, y-28, stroke="rule")
        c.text(12, y, title, "title")
        c.text(12, y+22, source, "label", fill="ink2")

    c.text(14, 33, "TacitCast architecture", ("serif-semibold", 25))
    key(c, 61, narrow=True)
    section(152, "(a) Forecasting and diagnosis", "Dr-CiK and GIFT-Eval-CTX")
    pair(241, "task", "model")
    down(right, 241, 342)
    arrow(c, (388, 241), (396, 241), (396, 564+NARROW_DROP), (388, 564+NARROW_DROP))
    pair(342, "miss", "backtest", True)
    need_card(c, left, 397, width=176)
    arrow(c, (left, 374), (left, 397))
    arrow(c, (left, 443), (left, 413+NARROW_DROP))
    arrow(c, (43, 510+NARROW_DROP), (43, 493+NARROW_DROP), (4, 493+NARROW_DROP), (4, 189),
          (302, 189), (302, 209), feedback=True)
    label(c, 272, 194, "Repair past inputs")
    c.add(f'<g transform="translate(0 {NARROW_DROP})">')
    pair(445, "search", "read")
    pair(564, "record", "executor")
    arrow(c, (254, 477), (254, 491), (148, 491), (148, 512))
    arrow(c, (59, 511), (59, 477), feedback=True)
    arrow(c, (302, 596), (302, 654))
    pair(691, "extract", "paths", join=False)
    arrow(c, (98, 659), (98, 637), (258, 637), (258, 596))
    c.line(200, 633, 200, 641, stroke="paper", width=5)
    pair(798, "supplied", "score", join=False)
    arrow(c, (98, 761), (98, 723))
    down(right, 691, 798)
    given(c, 12, 848, 371)
    arrow(c, (200, 843), (200, 582), (216, 582))
    label(c, 200, 918, "Dr-CiK assistants file text and replies to questions.")
    section(956, "(b) Asking and deciding", "Purchase demonstration · " + overview.INTERACTION)
    pair(1036, "bid", "directory")
    pair(1140, "owner", "assistant")
    down(right, 1140, 1241)
    pair(1241, "ask", "fields", join=False)
    arrow(c, (98, 1209), (98, 1172))
    pair(1364, "gap", "record", True)
    arrow(c, (302, 1273), (302, 1310))
    c.line(200, 1135, 200, 1145, stroke="paper", width=6)
    arrow(c, (302, 1068), (302, 1086), (200, 1086), (200, 1301), (98, 1301), (98, 1332))
    arrow(c, (302, 1418), (302, 1455))
    pair(1487, "price", "belief", True)
    down(left, 1364, 1487)
    arrow(c, (12, 1487), (4, 1487), (4, 1288), (55, 1288), (55, 1273), feedback=True)
    arrow(c, (302, 1560), (302, 1519))
    pair(1592, "decide", "book", join=False)
    down(left, 1487, 1592)
    pair(1694, "release", "verify", join=False)
    down(left, 1592, 1694)
    down(right, 1592, 1694)
    box(c, "memory", 302, 1796)
    down(right, 1694, 1796)
    arrow(c, (388, 1796), (396, 1796), (396, 1435), (346, 1435), (346, 1455), feedback=True)
    arrow(c, (216, 1796), (200, 1796), (200, 1502), (184, 1502), feedback=True)
    c.line(195, 1540, 205, 1540, stroke="paper", width=6)
    arrow(c, (258, 1519), (258, 1540), (144, 1540), (144, 1560))
    c.lines(12, 1756, ["A posting sets trust by", "a fixed rule. A failed",
                        "call can block a retry", "for the same gap."], "label", fill="ink2", leading=19)
    section(1888, "(c) Planning and replay", "Simulated company")
    pair(1968, "systems", "checks")
    arrow(c, (175, 2000), (175, 2009), (302, 2009), (302, 2042))
    pair(2074, "plan", "weekly", True)
    arrow(c, (247, 2042), (247, 2026), (98, 2026), (98, 2042), feedback=True)
    label(c, 167, 2031, "Past errors")
    arrow(c, (388, 2074), (396, 2074), (396, 2130), (302, 2130), (302, 2106), feedback=True)
    down(left, 2074, 2196)
    pair(2196, "dispatch", "paired")
    down(right, 2196, 2300)
    box(c, "cost", right, 2300)
    c.lines(12, 2258, ["Compare with and", "without one fact and its",
                       "revisions. For a purchase,", "omit the reply thread",
                       "but keep the call cost."], "label", fill="ink2", leading=19)
    label(c, 218, 2135, "Carry withdrawals")
    c.add("</g>")
    c.height = 2360 + NARROW_DROP


def draw(theme="light", layout="wide"):
    phone = layout == "narrow"
    c = Canvas(400 if phone else 1040, 0, theme, title=TITLE, desc=DESCRIPTION)
    (narrow if phone else wide)(c)
    c.body.insert(0, f'<rect width="100%" height="100%" fill="{c.color("paper")}"/>')
    return c.render()


def mapping():
    """Resolve every function against this checkout when generating or checking the diagram."""
    rows = [
        "### From the cover to the detailed figure",
        "",
        (
            "The cover numbers the designed loop. Each study ran part of it in its own order, and no study "
            "ran the whole loop. Each row lists the detailed components a step covers, so the detailed "
            "figure reads as its close-up. Listen or ask includes document search, the language model's "
            "reading of what it finds, and choosing whether to interrupt someone. Needs come from reviewed "
            "misses and from what the record leaves unresolved. Dr-CiK also adds a forward question for "
            "every task. The dashed return from Score past forecasts stands for the detailed figure's own "
            "returns, which skip the review: actuals withdraw a contradicted report, past errors of the "
            "forecast without facts set the plan's buffers, and the order book sets trust and retry memory "
            "for the next bid. Nothing on this return retrains a model. The evaluator's scores and paired "
            "replay sit outside the loop and never feed back within a run. Earlier listeners were tuned "
            "offline on development folds. The benchmark comparisons that hand documents or effects to "
            "the forecast are not drawn on the cover."
        ),
        "",
        overview.mapping(),
        "",
        "### Detailed components",
        "",
        "| Component | Where tested | Actor or artifact | Role and limits | Implementation |",
        "| --- | --- | --- | --- | --- |",
    ]
    for p in PARTS.values():
        refs = "<br>".join(f"[{loop.label(f, s)}]({loop.link(f, s)})" for f, s in p.refs)
        rows.append(f"| {p.title} | {p.study} | {ACTORS[p.actor]} | {p.role} | {refs} |")
    rows.extend([
        "", "### The purchase demonstration step by step", "",
        "| Element | Role | Implementation |", "| --- | --- | --- |",
    ])
    for item in (*loop.STEPS, loop.RECORD, *loop.AROUND, *loop.EVALUATOR):
        refs = "<br>".join(f"[{loop.label(f, s)}]({loop.link(f, s)})" for f, s in item["code"])
        rows.append(f"| {item['title']} | {item['does']} | {refs} |")
    return "\n".join(rows)


def document(text):
    head, rest = text.split(START, 1)
    _, tail = rest.split(END, 1)
    return f"{head}{START}\n{mapping()}\n{END}{tail}"


def outputs():
    files = {path: draw(theme, layout).encode() for (layout, theme), path in FIGURES.items()}
    for (layout, theme), path in OVERVIEWS.items():
        files[path] = overview.draw(theme, layout).encode()
    files[DOC] = document(DOC.read_text(encoding="utf-8")).encode()
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare without writing")
    args = parser.parse_args()
    for path, data in outputs().items():
        name = path.relative_to(ROOT)
        if args.check:
            if not path.exists() or path.read_bytes() != data:
                raise SystemExit(f"{name} differs from the offline rendering")
            print(f"{name} matches")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
