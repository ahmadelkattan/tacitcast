"""Generate the complete tables from local outputs without opening raw outcomes."""

import json
from collections import Counter

from .analysis import ABLATIONS, CONDITIONS
from .inputs import BUILD
from .predict import VARIANTS


def table(head, rows):
    def row(seq):
        return "| " + " | ".join(map(str, seq)) + " |"

    header = head.split("|")
    return "\n".join(
        [
            row(header),
            row(["---"] + ["---:"] * (len(header) - 1)),
            *(row(r) for r in rows),
        ]
    )


def interval(comp):
    return "[{:+.5f}, {:+.5f}]".format(*comp["interval"])


def pct(v):
    return "undefined" if v is None else f"{100 * v:.1f}%"


def contrast(d, b, a):
    return next(v for v in d["comparisons"] if v["control"] == b and v["arm"] == a)


def error(d, arm):
    return d["models"][arm]["sCRPS"]


def all_arms(d):
    rows = []
    for k, m in d["models"].items():
        c = d["changes"][k]
        rows.append(
            [
                k,
                *(f"{m[f]:.6f}" for f in ("sCRPS", "sMAE", "sRMSE", "uncapped")),
                f"{c['gain']:+.6f}",
                interval(c),
                f"{c['equal_history_gain']:+.6f}",
                pct(c["relative"]),
                f"{c['better']}/{c['worse']}/{c['ties']}",
            ]
        )
    return table(
        "Arm|sCRPS|sMAE|sRMSE|Uncapped CRPS¹|Gain|95% interval|Equal block gain|Relative|W/L/T",
        rows,
    )


def curves(d, names=CONDITIONS):
    data = []
    for k in names:
        arm = "loop/" + k + "/r3"
        a = Counter(d["audit"][k])
        data.append(
            [
                k,
                f"{error(d, 'timesfm'):.6f}",
                *(f"{error(d, c['arm']):.6f}" for c in d["steps"][k]),
                pct(d["recovery"][arm]),
                f"{a['taps_r2'] / d['n']:.2f}",
                f"{a['taps'] / d['n']:.2f}",
            ]
        )
    return table("Arm|R0|R1|R2|R3|Stack gain recovered|Taps/task by R2|By R3", data)


def learning(d):
    data = []
    for level, tasks in [(0, 0), (11, 24), (22, 52), (43, 100)]:
        row = [level, tasks]
        for k, last in [("learn", "pool"), ("ask", "ask")]:
            arm = k + str(level) if level != 43 else last
            score = error(d, "loop/" + arm + "/r3")
            c = (
                contrast(d, f"loop/{arm}/r3", f"loop/{last}/r3")
                if level != 43
                else None
            )
            row.extend([f"{score:.6f}", interval(c) if c else "reference"])
        row.append(f"{d['audit'][arm].get('taps', 0) / d['n']:.2f}")
        data.append(row)
    return table(
        "Blocks|Tasks|Listen|Full gain 95% interval|Ask|Full gain 95% interval|Taps/task",
        data,
    )


def compare_rows(comparisons):
    return table(
        "Control|Candidate|Gain|95% interval|Equal block gain|Relative|W/L/T",
        [
            [
                c["control"],
                c["arm"],
                f"{c['gain']:+.6f}",
                interval(c),
                f"{c['equal_history_gain']:+.6f}",
                pct(c["relative"]),
                f"{c['better']}/{c['worse']}/{c['ties']}",
            ]
            for c in comparisons
        ],
    )


def ablations(d):
    data = []
    for k in [*ABLATIONS, "fixed", "prior"]:
        key = f"loop/{k}/r3"
        ref = "ask" if k in ("fixed", "prior") else "pool"
        c = contrast(d, key, f"loop/{ref}/r3")
        a = Counter(d["audit"][k])
        data.append(
            [
                k,
                ref,
                f"{error(d, key):.6f}",
                f"{c['gain']:+.6f}",
                interval(c),
                a["samples"],
                a["calls/repair"],
                a["applied"],
            ]
        )
    return table(
        "Variant|Full arm|Variant sCRPS|Full gain|95% interval|Draws|Repairs|Effects",
        data,
    )


def ask(d, names=("ask", "prior", "fixed")):
    data = []
    for k in names:
        a = Counter(d["audit"][k])
        taps = a["taps"]
        first = error(d, "loop/" + k + "/r1")
        final = error(d, "loop/" + k + "/r3")
        inc = (first - final) * d["n"]
        data.append(
            [
                k,
                taps,
                a["wrong_person"],
                a["unsure"],
                a["reply/distractor"],
                a["repeat"],
                a["new_selected"],
                a["new_support"],
                a["resolved"],
                a["reward_positive"],
                f"{inc / taps:+.6f}" if taps else "—",
            ]
        )
    return table(
        "Arm|Taps|Wrong desk|Unsure|Distractor reply|Repeated|New kept|New support|Resolved|Positive reward|Gain/tap",
        data,
    )


def sources(d, names=CONDITIONS):
    data = []
    for k in names:
        a = Counter(d["audit"][k])
        data.append(
            [
                k,
                a["seen_support"],
                a["kept/supporting"],
                a["kept/distractor"],
                a["kept/outside"],
                a["applied/supporting"],
                a["applied/distractor"],
                a["applied/outside"],
                a["applied"],
                a["resolved"],
                a["applied_tasks"],
            ]
        )
    return table(
        "Arm|Support seen|Kept S|Kept D|Kept O|Used S|Used D|Used O|Effects|Resolved|Tasks with effects",
        data,
    )


def work(d, names=CONDITIONS):
    data = []
    for k in names:
        a = Counter(d["audit"][k])
        data.append(
            [
                k,
                d["audit"]["pool"]["opens"] if k == "dated" else a["opens"],
                d["audit"]["pool"]["samples"] if k == "dated" else a["samples"],
                a["calls/repair"],
                a["calls"],
                f"{a['prompt']:,}",
                f"{a['completion']:,}",
                f"${a['usd']:.4f}",
            ]
        )
    return table(
        "Arm|Document exposures|Extraction draws|Repairs|Calls|Input tokens|Output tokens|Receipt value",
        data,
    )


def render(d, label):
    groups = d["changes"]["stack"]["groups"]
    return (
        "\n\n".join(
            [
                f"# {label} · {d['n']} tasks in {groups} blocks",
                "Means use all tasks. Lower error is better. Gain is control minus candidate. Intervals use 10,000 paired block draws with task weights. Equal block gain gives each block one vote. W/L/T counts tasks with lower, higher or identical error.",
                "## All forecast arms",
                "TimesFM is the common control. ¹ The uncapped column still divides by the mean absolute target. Other error columns cap at five per task.",
                all_arms(d),
                "## Rounds and cumulative taps",
                "All arms start at zero taps. An unused round carries the previous forecast forward.",
                curves(d, list(VARIANTS)),
                "## Adjacent rounds",
                compare_rows(
                    v for comparisons in d["steps"].values() for v in comparisons
                ),
                "## Direct comparisons",
                compare_rows(d["comparisons"]),
                "## Stack decision controls",
                compare_rows([*d["decision"]["clear"], *d["decision"]["near"]]),
                "## Design prefixes",
                "Full gain compares the last row with the indicated prefix at round three.",
                learning(d),
                "## Switches",
                ablations(d),
                "## Attribution",
                f"S = local supporting document, D = local distractor, O = other task. The local inventory contains {d['audit']['pool']['support_available']} supporting task–document pairs. Count each pair once. Used means a date or size cited in a final applied effect. Resolved requires distinct supporting sources for timing and effect. The released document labels do not establish that the specific effect was correct.",
                sources(d, list(VARIANTS)),
                "## Questions",
                "Wrong desk means no supporting local document in that person's files. A repeated reply uses an already opened document. New support counts only replies newly seen and retained that round. Gain per tap is the total reduction from R1 to R3 divided by all taps, including unanswered taps.",
                ask(d, ["ask", "prior", "fixed", "ask0", "ask11", "ask22"]),
                "## Work including cache hits",
                "Values charge the recorded cost on every use. Shared requests are paid once. Dated includes acquisition in its calls and tokens. Its document exposures and extraction are those of pool.",
                work(d, [*VARIANTS, "gold", "dated", "dated_control"]),
            ]
        )
        + "\n"
    )


if __name__ == "__main__":
    for split, name in [("design", "Design"), ("heldout", "Held-out")]:
        result = json.loads((BUILD / (split + "-analysis.json")).read_bytes())
        (BUILD / (split + ".md")).write_text(render(result, name))
