"""Only the evaluation side may load the generated answers."""

import json
import sqlite3
from contextlib import closing
from hashlib import sha256


def read_answers(root):
    return {
        name: json.loads((root / "truth" / f"{name}.json").read_text(encoding="utf-8"))
        for name in ("events", "knowledge", "people")
    }


def fingerprints(root):
    """Compare complete fixture trees including the private answer key."""
    return {
        str(f.relative_to(root)): sha256(f.read_bytes()).hexdigest()
        for f in root.rglob("*")
        if f.is_file()
    }


def read_trace(root):
    """Private annotations for the simulated respondents and offline scoring only."""
    return json.loads((root / "truth" / "messages.json").read_text(encoding="utf-8"))


def trace_inputs(root, answers):
    """Tie respondents to the company and inbox used to create their annotations."""
    digest = sha256(json.dumps(answers, sort_keys=True).encode())
    for name in (
        "data/sales/orders.json",
        "data/messages/inbox.jsonl",
        "data/erp/items.csv",
        "data/erp/production.csv",
    ):
        digest.update((root / name).read_bytes())
    # Hash the logical inter-depot sales, independent of SQLite file format.
    path = (root / "data/warehouse/warehouse.sqlite").resolve().as_uri()
    with closing(sqlite3.connect(path + "?mode=ro", uri=True)) as db:
        moves = db.execute("""
            SELECT day, origin, destination, bin, units FROM loads WHERE kind='sale'
            AND destination IN (SELECT DISTINCT origin FROM loads WHERE kind='sale')
            ORDER BY day, origin, destination, bin, units
        """).fetchall()
    digest.update(json.dumps(moves).encode())
    return digest.hexdigest()
