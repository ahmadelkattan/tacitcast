"""Small review table from the pinned evaluator rows, one owner-week per row."""

import csv
import json
from hashlib import sha256
from io import StringIO
from pathlib import Path

from .export import HERE
from .run import MODES
from .score import BURDEN, STAGES


def review(table):
    out = StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(
        [
            "scope",
            "case",
            "week",
            "owner",
            "arm",
            "move",
            "accuracy",
            "cases",
            "demand",
            *STAGES,
            "fact",
            "used",
            *BURDEN,
            "reset_move",
            "reset_cases",
            "missed",
            "expired",
            "fee",
            "attention",
            "premium",
            "total",
            "ceiling",
            "matched",
            "net_vs_records",
            "net_vs_ordinary",
        ]
    )
    for line in table.splitlines():
        row = json.loads(line)
        if row["mode"] != MODES[0]:
            continue
        start, final, stage = row["start"], row["final"], row["stage"]
        terms, burden, cost = row["terms"], row["burden"], row["cost"]
        reset = row.get("reset", {})
        writer.writerow(
            [
                "48 chosen pairs only",
                row["case"],
                row["week"],
                terms["owner"],
                row["arm"],
                start["move"],
                start["accuracy"],
                final["cases"],
                100 + terms["extra"] * row["awarded"],
                *[int(stage[k]) for k in STAGES],
                stage.get("fact"),
                int(stage.get("used", False)),
                *[int(burden[k]) for k in BURDEN],
                reset.get("start", {}).get("move"),
                reset.get("final", {}).get("cases"),
                *[
                    cost[k]
                    for k in (
                        "missed",
                        "expired",
                        "fee",
                        "attention",
                        "premium",
                        "total",
                    )
                ],
                row["ceiling"],
                row["reference"]["cost"],
                row["net"],
                row["vs_ordinary"],
            ]
        )
    return out.getvalue()


if __name__ == "__main__":
    data = Path("build/pw4/result/decisions.jsonl").read_bytes()
    if (
        sha256(data).hexdigest()
        != json.loads((HERE / "summary.json").read_text())["rows_sha256"]
    ):
        raise ValueError("Check replay before exporting the table")
    (HERE / "decisions.csv").write_bytes(review(data.decode()).encode())
