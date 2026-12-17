"""Evaluator side only. Reconstruct the development inputs without any historical draft or scoring run."""

import json
import tarfile
from dataclasses import asdict
from datetime import datetime
from io import BytesIO
from pathlib import Path

from public import data
from public.acquisition.inputs import project
from public.audit import _dev_roles
from public.pwd4.lock import locked_ids
from public.pwd4.stream import arrivals

from . import colleague, opportunity

BUILD = Path("build/pwd6")
INPUT = Path("build/pwd5/inputs")


def development():
    """Only decode archive members listed in the published PWD4 development table."""
    a = json.loads(Path("public/pwd4/results/ceiling.json").read_bytes())["per_task"]
    b = json.loads(Path("public/pwd5/results/tasks.json").read_bytes())
    ids = {x["id"] for x in a}
    if len(ids) != 133 or ids.intersection(locked_ids()):
        raise ValueError("Wrong rotation")
    tasks = {}
    wanted = {f"Dr-CiK_public/tasks/{i}.json": i for i in ids}
    with tarfile.open(fileobj=BytesIO(data._verify(data.ARCHIVE.read_bytes())), mode="r|gz") as archive:
        for member in archive:
            if member.isfile() and member.name in wanted:
                row = data._read(json.load(archive.extractfile(member)))
                if not row.target or row.task.id != wanted[member.name] or row.task.id in tasks:
                    raise ValueError("Wrong development archive member")
                tasks[row.task.id] = row
    if tasks.keys() != ids:
        raise ValueError("Missing development row")
    for i, (x, y) in enumerate(zip(a, b, strict=True)):
        if y["index"] != i or y["scores"]["history"] != x["timesfm"]:
            raise ValueError("Reference alignment changed")
        scores = {"timesfm": x["timesfm"], "stack": y["stack"], "gold": x["reader"]}
        yield tasks[x["id"]], {"block": y["block"], "scores": scores}


def detach(path, value):
    """Reuse an earlier prepared rotation byte for byte. Never overwrite an existing mismatch."""
    raw = (json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n").encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != raw:
            raise ValueError(f"{path} differs from development rotation")
    else:
        with path.open("xb") as out:
            out.write(raw)


def prepare():
    rows = [r for r, _ in development()]
    roles = _dev_roles(data.ARCHIVE, {r.task.id for r in rows})
    pool = {s.id: s.text for r in rows for s in r.messages}
    series, strict, known, desks, labels = [], [], [], [], []
    thin = {1: [], 2: []}
    for i, r in enumerate(rows):
        t = project(r.task)
        keys = sorted({s.id for s in r.messages})
        dates = [datetime.fromisoformat(x) for x in t.future]
        _, received = arrivals(
            keys, pool, datetime.fromisoformat(t.past[0]), dates[0], dates[-1] + (dates[-1] - dates[-2])
        )
        support = [k for k in keys if k in received and roles[r.task.id, k] == "supporting"]
        series.append(asdict(t))
        strict.append(received)
        known.append(support)
        for limit, output in thin.items():
            kept = [k for k in received if k in support][:limit]
            output.append([k for k in received if k not in support or k in kept])
        desk = colleague.holdings(i, t, received, pool)
        desks.append(desk)
        fields = {k: opportunity.fields(t.variable, pool[k]) for k in support}
        lists = {"listener": received, "oracle": support, "colleague": desk}
        labels.append({name: opportunity.opportunity(fields, values) for name, values in lists.items()})
    if labels != json.loads(opportunity.OUTPUT.read_bytes()):
        raise ValueError("Frozen field labels changed")
    detach(INPUT / "tasks.json", series)
    detach(INPUT / "strict.json", strict)
    for count, values in thin.items():
        detach(INPUT / f"thin{count}.json", values)
    detach(INPUT.parent / "full/inputs/known.json", known)
    detach(BUILD / "colleague.json", desks)
    detach(BUILD / "pool.json", {k: pool[k] for k in sorted({k for keys in strict for k in keys})})
    print(len(series), "development tasks, labels and desk assignments reproduced")


if __name__ == "__main__":
    prepare()
