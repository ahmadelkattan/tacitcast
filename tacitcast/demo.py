# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy==2.4.4", "PyYAML==6.0.3"]
# ///
"""Replay PW4 offline, then follow one allocation gap across two Mondays."""

import argparse
import json

from company.pw4.tape import ROOT, Tape
from evaluator.pw4.export import products, verify
from evaluator.pw4.run import BRANCHES, MODES, collect


def describe(row):
    """Turn one recorded decision step into a line. Prices in the files use hundredths."""
    step = row["step"]
    if step == "detect":
        return f"{row['plan']} Up to {row['uncovered']} uncovered."
    if step == "owner":
        return f"{row['source']} owns {row['region']} {row['field']}."
    if step in ("notice", "reply"):
        return f"{row['source']}  {row['text']}"
    if step == "file":
        return f'Filed "{row["reading"]["quote"]}"'
    if step == "version":
        record = row["record"]
        return f"{record['status']}  {record['key']}"
    if step == "price":
        decision = "Ask now" if row["move"] == "ask" else "Keep the plan"
        return (
            f"Chance of the extra order {row['probability']:.0%}, assumed accuracy {row['accuracy']:.0%}, "
            f"net value of asking {row['values']['ask'] / 100:+.4f}. {decision}."
        )
    if step == "ask":
        return row["question"]
    if step == "no reply":
        return "No reply by close."
    if step == "forecast":
        return f"Chance of the extra order {row['probability']:.2%}, expected demand {row['expected_cases']:.1f}."
    if step == "release":
        text = f"Release {row['cases']} cases."
        if "without_history" in row:
            text += f" A buyer starting fresh: {row['without_history']['cases']}."
        return text
    if step == "feedback":
        return f"Posted extra {row['posted']}. Next assumed accuracy {row['accuracy']:.0%}."
    if step == "outcome":
        return f"Demand {row['demand']}. Net vs records {row['net_over_records'] / 100:+.2f}."
    raise ValueError(f"Unknown trace step {step}")


def show(files, branch):
    summary = json.loads(files["summary.json"])
    primary = summary["results"][MODES[0]]

    def result(arm):
        row = primary[arm]
        return f"{row['net'] / 100:+.2f} ({row['burden']['sent']} calls)"

    print(summary["scope"])
    print(f"Verified {summary['receipts']} recordings and replay outputs offline.")
    print("Net vs records alone, in case sale prices. The loop shown uses the strict record.")
    print(
        f"Primary, {primary['records']['origins']} decisions | "
        f"ordinary {result('ordinary')} | loop {result('pwd6')}"
    )
    path = f"trace/{branch}.jsonl"
    print(f"\n{branch} · UTC · evaluator/pw4/results/{path}")
    for line in files[path].splitlines():
        row = json.loads(line)
        if row["step"] == "detect":
            print(f"\n{row['gap']}")
        print(f"{row['at'][5:16].replace('T', ' ')}  {describe(row)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--branch", choices=BRANCHES.values(), default="on-time")
    args = parser.parse_args()
    if not (ROOT / "SHA256SUMS").is_file():
        parser.error("Missing PW4 recording manifest. See docs/running.md.")
    with Tape(record=False) as tape:
        rows, ablated, resets = collect(tape)
        if tape.failed or tape.used != set(tape.rows):
            raise ValueError("Unresolved or unused receipts")
        files, _ = products(rows, ablated, resets, tape)
        verify(files)
        show(files, args.branch)


if __name__ == "__main__":
    main()
