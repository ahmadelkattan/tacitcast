"""One self-checking replay. Network access requires an explicit recording run."""

import argparse
import json
from pathlib import Path

from company.pw4.tape import ROOT, Tape, manifest

from .export import HERE, LABEL, products, verify, write
from .run import collect


def main():
    parser = argparse.ArgumentParser(description=LABEL)
    parser.add_argument(
        "--out", type=Path, help="export all evaluator rows and six branches"
    )
    parser.add_argument(
        "--record",
        action="store_true",
        help="allow new paid model calls on tape misses",
    )
    args = parser.parse_args()
    with Tape(record=args.record) as tape:
        predictions, ablated, resets = collect(tape)
        if tape.failed or tape.used != set(tape.rows):
            raise ValueError("Unresolved or unused receipts")
        files, table = products(predictions, ablated, resets, tape)
        if args.record:
            (ROOT / "SHA256SUMS").write_text(manifest())
            write(files, HERE)
        verify(files)
        if args.out:
            write({**files, "decisions.jsonl": table}, args.out)
        print(LABEL)
        print(f"{len(tape.used)} unique requests, original cost USD {tape.spent}")
        for mode, group in json.loads(files["summary.json"])["results"].items():
            for arm, x in group.items():
                print(
                    f"{mode:13} {arm:9} net / records {x['net'] / 100:+.2f}  "
                    f"calls {x['burden']['sent']:2d}  regret {x['regret'] / 100:.2f}"
                )


if __name__ == "__main__":
    main()
