"""Evaluator side. Refit PWD3's learned parts on the unlocked tasks only.

PWD3 fitted a document verifier and a routing score by five-fold cross-validation over all 199 labelled
tasks. A locked task's fold fit therefore saw other locked tasks. For the final comparison its listener is
run on the locked tasks with one fit that saw no locked task: the same features, the same fixed ridge and
the same code (`public.pwd3.train.fit`), on the 133 unlocked tasks. Labels are read here and only the
coefficients are written.
"""

import json
from hashlib import sha256
from pathlib import Path

from public.acquisition.analysis import roles_for
from public.acquisition.inputs import project
from public.pwd3 import train
from public.pwd3.io import identity, read, save

from . import judge

OLD = Path("build/pwd3")
OUT = Path("build/pwd4/fit/weights.json")
AUDIT = Path(__file__).with_name("results") / "fit.json"


def build():
    rows = judge.development()  # unlocked rows only, with PWD3's row index
    roles = roles_for([r for _, r, _ in rows])
    wanted = {i for i, _, _ in rows}
    people = {i: x for i, x in enumerate(read(OLD / "people.json")) if i in wanted}
    expected = {i: x for i, x in enumerate(read(OLD / "labels" / "people.json")) if i in wanted}
    pool = read(OLD.parent / "loop" / "pool.json")
    verifier, routing = [], []
    for i, r, _ in rows:
        t = project(r.task)
        ex = read(OLD / "examples" / f"{i}.json")
        if ex["input"] != identity(t):
            raise ValueError("Misaligned features")
        for item in ex["rows"]:
            truth = roles.get((r.task.id, item["key"])) == "supporting"
            verifier.extend((x, truth, 1 / len(item["x"])) for x in item["x"])
        routing.extend(train.routing(t, people[i], expected[i], pool, ex["topics"][0]))
    params = {"verifier": train.fit(verifier), "routing": train.fit(routing)}
    save(OUT, params)
    audit = {
        "tasks": len(rows),
        "verifier": {"n": len(verifier), "positives": sum(int(x[1]) for x in verifier)},
        "routing": {"n": len(routing), "positives": sum(int(x[1]) for x in routing)},
        "digest": sha256(json.dumps(params, sort_keys=True).encode()).hexdigest(),
        "note": "PWD3's verifier and routing score, refitted on the unlocked tasks only with PWD3's own code",
    }
    AUDIT.write_text(json.dumps(audit, indent=1) + "\n")
    print(audit)


if __name__ == "__main__":
    build()
