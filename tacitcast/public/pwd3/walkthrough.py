"""Read a verified development trace after replay. No fitting or scoring."""

import argparse
import json

from .archive import verify
from .check import array_hash, fingerprint, load_run, verify_fits
from .io import BUILD, read, series
from .results import RESULTS


def show(task):
    verify(RESULTS)
    verify_fits()
    entries = [
        json.loads(s) for s in (RESULTS / "tasks.jsonl").read_text().splitlines()
    ]
    names = [e["id"] for e in entries]
    if task not in names:
        raise ValueError("Choose one of the 199 development tasks")
    i = names.index(task)
    ref = entries[i]["arms"]["documents"]
    t = series(read(BUILD / "inputs.json")[i]["series"])
    x, log = load_run("documents", t, read(BUILD / "weights.json")[i], i)
    if ref["paths"] != array_hash(x) or ref["trace"] != fingerprint(log):
        raise ValueError("Unexpected paths or evidence")
    print(task, "· fold", entries[i]["fold"], "·", t.entity, "·", t.variable)
    for n in log["needs"]:
        print(n["kind"], n["start"], "to", n["end"], "· priority", n["value"])
    for a in log["turns"]:
        print("\nRound", a["round"], "·", a["gap"]["query"])
        for k in a["new"]:
            c = log["cards"][k]
            print(
                "  Card", k[:8], c["event"], "· judge", c["judge"], "· rank", c["logit"]
            )
            if c["quotes"]:
                print("   ", json.dumps(c["quotes"], ensure_ascii=False))
            if c["unquoted"]:
                print("    Discarded quote fields", ", ".join(c["unquoted"]))
        for group in a["chains"]:
            print("  Second read", " + ".join(k[:8] for k in group))
        print(
            "  Unexecuted proposals",
            len(a["inferences"]),
            "· comparisons with prior facts",
            len(a["comparisons"]),
        )
        for d in a["decisions"]:
            f = d["candidate"]
            print(
                "  Decision",
                f["source"][:8],
                f["kind"],
                f["value"],
                f["score"],
                "vs 0.5 ·",
                d["status"],
            )
        for f in a["record"]:
            print(
                "  Retained",
                f["source"][:8],
                "from round",
                f["learned"],
                f["shape"],
                f["direction"],
                f["value"],
                f["window"],
                "· affected ticks",
                len(f["ticks"]),
                "· validation ticks",
                f["validation_ticks"],
            )
    print("\nChosen round", log["stop"])
    for j in (0, log["stop"]):
        print(
            f"R{j} · first forecast mean {x[j, :, 0].mean():.6f} · scaled CRPS {ref['raw'][j]:.6f}"
        )
    print("Full trace", BUILD / "runs" / "documents" / f"{i}.json")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("task", nargs="?", default="task_189")
    show(p.parse_args().task)
