"""Recompute the readable development tables and check all published numbers and digests."""

import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from public.acquisition.tracecheck import canonical

from .archive import bill, verify
from .check import array_hash, fingerprint
from .coverage import audit
from .figures import render
from .io import BUILD, HERE, read

RESULTS = HERE / "results"


def tables(s):
    out = [
        "# PWD3 development estimates",
        "",
        "All 199 labelled tasks were previously seen. Each task carries the same weight. Lower scaled CRPS is better. The unlabelled human tasks have no scores. See the [experiment](../../../docs/loop-core.md) and [protocol](../protocol.md).",
        "",
    ]

    def table(heading, columns, rows, caption):
        def row(items):
            return "| " + " | ".join(str(x) for x in items) + " |"

        out.extend(
            [
                "## " + heading,
                "",
                caption,
                "",
                row(columns),
                row(["---"] + ["---:"] * (len(columns) - 1)),
            ]
        )
        out.extend(row(r) for r in rows)
        out.append("")

    def interval(x):
        return "[{:+.6f}, {:+.6f}]".format(*x)

    d = s["diagnosis"]
    ref = d["current"][-1]
    gap = ref - d["gold"]
    rows = []
    for name, value in [
        ("Cross-fitted PWD2", ref),
        ("Add every supporting document", d["retrieval"][-1]),
        ("Filter original pile", d["select_current"]),
        ("Filter original pile and supply matched times", d["time_current"]),
        ("Add and filter", d["select_retrieval"]),
        ("Add, filter and supply matched times", d["time_retrieval"]),
        ("Supplied reader", d["gold"]),
    ]:
        rows.append(
            (
                name,
                f"{value:.6f}",
                f"{ref - value:+.6f}",
                f"{100 * (ref - value) / gap:.2f}%",
            )
        )
    table(
        "Privileged diagnosis",
        ["Intervention", "Score", "Gain", "Gap closed"],
        rows,
        "Each row uses the cross-fitted listener as its baseline. The denominator here is the gap to the supplied reader. The matched-time rows preserve the original source pointer after review.",
    )
    arms = s["arms"]
    for mode in ("raw", "stopped"):
        rows = []
        for name, arm in arms.items():
            a = arm[mode]
            rows.append(
                [
                    name,
                    *(f"{v:.6f}" for v in a["mean"]),
                    f"{a['recovery'][-1]:.2f}%",
                    f"{a['vs_reader']:.2f}%",
                    interval(a["vs_history"]["interval"]),
                ]
            )
        table(
            "Unrestricted rounds" if mode == "raw" else "With the shared history stop",
            [
                "Condition",
                "History",
                "R1",
                "R2",
                "R3",
                "Of stack",
                "Of reader",
                "95% interval vs history",
            ],
            rows,
            "Recovery at round three uses the improvement over history from the supplied stack or the supplied reader. The interval is for the absolute gain in scaled CRPS. Routing uses the unrestricted rows for its fixed question budgets.",
        )
    rows = []
    tests = {
        "History": arms["documents"]["stopped"]["vs_history"],
        **{k: v for k, v in s["contrasts"].items() if not k.startswith("ask_vs")},
        **{k: v["stopped"]["vs_primary"] for k, v in arms.items() if k != "documents"},
    }
    for name, change in tests.items():
        omit = change["omit"].values()
        rows.append(
            [
                name,
                f"{change['gain']:+.6f}",
                interval(change["interval"]),
                f"{change['equal_history_gain']:+.6f}",
                interval((min(omit), max(omit))),
                "/".join(map(str, change["wlt"])),
            ]
        )
    table(
        "Paired comparisons",
        [
            "Reference",
            "Gain",
            "95% interval",
            "Equal blocks",
            "Omit one range",
            "Win/loss/tie",
        ],
        rows,
        "Positive values favor the stopped document listener. Current is the cross-fitted PWD2 listener, old is the historical one, first is PWD3 round one. Named variants use the stop. Intervals use 10,000 paired block draws conditional on predictions. Omission ranges cover all 85 deletions, with fits fixed.",
    )
    table(
        "Variation across folds",
        ["Reference", "Fold 0", "Fold 1", "Fold 2", "Fold 3", "Fold 4"],
        [[name, *(f"{v:+.6f}" for v in d["fold_gain"])] for name, d in tests.items()],
        "Same contrasts and sign as above. Folds contain 40, 40, 40, 40 and 39 tasks. Full curves by fold appear in [summary.json](summary.json).",
    )
    rows = []
    for k, taps in s["routes"].items():
        for q in taps:
            rows.append(
                [
                    k,
                    q["budget"],
                    f"{q['score']:.7f}",
                    f"{q['recovery']:.2f}%",
                    q["questions"],
                    q["wrong"],
                    q["changed"],
                    "—" if not q["questions"] else f"{q['gain_per_tap']:+.7f}",
                    interval(q["vs_first"]["interval"]),
                ]
            )
    table(
        "Simulated questions",
        [
            "Rule",
            "Per task",
            "Score",
            "Of stack",
            "Questions",
            "Wrong person",
            "Changes",
            "Gain per question",
            "95% interval vs zero",
        ],
        rows,
        "The same first search precedes every question. Changes count consecutive forecast changes. The interval compares mean task error to the first search. Each question counts, including abstentions.",
    )
    table(
        "Work before stopping",
        [
            "Condition",
            "Text exposures",
            "Model requests",
            "USD at recorded rates",
            "Choose R0/R1/R2/R3",
        ],
        [
            [
                k,
                v["counts"]["exposures"],
                v["counts"]["calls"],
                f"{v['counts']['logical_usd']:.5f}",
                "/".join(map(str, v["stops"])),
            ]
            for k, v in arms.items()
        ],
        "Full traces include all three rounds even for a stopped policy. Requests include cache hits, and exposure counts include repeated answers. The [purchase ledger](costs.json) counts each new paid response once.",
    )
    return "\n".join(out)


def write(root, out):
    out.mkdir(parents=True, exist_ok=True)
    s = read(root / "summary.json")
    rows = read(root / "tasks.json")
    if len(rows) != 199 or len({t["id"] for t in rows}) != 199:
        raise ValueError("Incomplete task inventory")
    for name, data in [
        ("summary", s),
        ("costs", bill()),
        ("coverage", audit(root)),
        ("training", read(root / "training/audit.json")),
        ("exploratory", read(root / "exploratory.json")),
    ]:
        (out / (name + ".json")).write_text(
            json.dumps(
                data if name == "costs" else canonical(data),
                allow_nan=False,
                indent=2,
                sort_keys=True,
            )
            + "\n"
        )
    (out / "tables.md").write_text(tables(s))
    render(s, out)
    with (
        (out / "tasks.jsonl").open("w") as f,
        (out / "effects.csv").open("w", newline="") as g,
    ):
        w = csv.writer(g, lineterminator="\n")
        fields = [
            "reference",
            "matched",
            "ballot_matches",
            "vote_matches",
            "rejected",
            "applied",
            "lost",
            "final",
            "attempts",
            "unsupported",
            "unique_clocks",
        ]
        w.writerow(["task", "fold", "policy", *fields])
        for i, row in enumerate(rows):
            for name in ("current", "frozen"):
                stats = row[name + "_audit"]
                w.writerow([row["id"], row["fold"], name, *(stats[k] for k in fields)])
            row["checksums"] = {}
            for arm in (
                "current",
                "retrieval",
                "selected-current",
                "selected-retrieval",
            ):
                path = root / ("baseline" if arm == "current" else "oracle") / arm
                row["checksums"][arm] = [
                    array_hash(np.load(path / f"{i}.npy", allow_pickle=False)),
                    fingerprint(read(path / f"{i}.json")),
                ]
            print(
                json.dumps(
                    canonical(row),
                    allow_nan=False,
                    separators=(",", ":"),
                    sort_keys=True,
                ),
                file=f,
            )


def compare():
    verify(RESULTS)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        write(BUILD, folder)
        for p in folder.iterdir():
            if p.read_bytes() != (RESULTS / p.name).read_bytes():
                raise ValueError("Reproduction differs in " + p.name)
        if {p.name for p in RESULTS.iterdir()} != {
            "SHA256SUMS",
            "draft.json",
            *(p.name for p in folder.iterdir()),
        }:
            raise ValueError("Unexpected results inventory")
    print(
        "Verified 199 development tasks, 11 conditions, controls, diagnostics, fits, follow-ups and figures."
    )


if __name__ == "__main__":
    compare()
