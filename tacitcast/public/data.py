"""Verified Dr-CiK input. Only Task and detached message text go to the listener."""

import json
import math
import re
import tarfile
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

REVISION = "00fbe820ff7a221e4aca71883219ef27f8223050"
ARCHIVE = Path("build/Dr-CiK_public.tar.gz")
URL = f"https://huggingface.co/datasets/ServiceNow/Dr-CiK/resolve/{REVISION}/{ARCHIVE.name}"
SHA256 = "324a95f1da5a8530ece5c66dea291ea954acd33a1ced6fc67045f245ac54998d"


@dataclass(frozen=True)
class Task:
    id: str
    entity: str
    variable: str
    description: str
    frequency: str
    past: tuple[str, ...]
    history: tuple[float, ...]
    future: tuple[str, ...]


@dataclass(frozen=True)
class Source:
    id: str
    text: str


@dataclass(frozen=True)
class Record:
    """Evaluator only. Never pass this object or raw archive members to a policy."""

    task: Task
    messages: tuple[Source, ...]
    target: tuple[float, ...]
    evidence: tuple[Source, ...]


def _verify(blob):
    if sha256(blob).hexdigest() != SHA256:
        raise ValueError("Dr-CiK archive checksum mismatch")
    return blob


def download(path=ARCHIVE):
    path = Path(path)
    if path.exists():
        _verify(path.read_bytes())
        return
    with urlopen(URL, timeout=120) as response:
        blob = _verify(response.read())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob)


def messages(documents):
    # The release groups supporting documents first. Content hashes break that ordering.
    return tuple(
        sorted(
            (Source(sha256(d["content"].encode()).hexdigest(), d["content"]) for d in documents),
            key=lambda s: s.id,
        )
    )


def _read(row):
    s, m, profile = row["series"], row["task_metadata"], row["showcase"]
    task = Task(
        row["benchmark_id"],
        profile["entity"]["name"],
        profile["time_series_variable"]["name"],
        m["target_description"],
        m["frequency"],
        tuple(s["history_timestamps"]),
        tuple(s["history_values"]),
        tuple(s["future_timestamps"]),
    )
    target = tuple(s["future_values"])
    evidence = tuple(Source(e["id"], e["evidence"]) for e in row["annotations"]["gt_evidence"])
    if (
        len(task.history) != len(task.past)
        or len(task.future) != m["prediction_length"]
        or any(map(math.isinf, task.history))
        or not any(map(math.isfinite, task.history))
        or not all(map(math.isfinite, target))
        or row["labels_public"] != (row["origin"] == "synthetic")
        or (row["labels_public"] and (len(target) != len(task.future) or not evidence))
        or (not row["labels_public"] and (target or evidence))
    ):
        raise ValueError(f"Bad series or split for {task.id}")
    return Record(task, messages(row["documents"]), target, evidence)


def load(path=ARCHIVE):
    """No implicit network. Parse only task JSON, never extract tar paths."""
    with tarfile.open(fileobj=BytesIO(_verify(Path(path).read_bytes())), mode="r|gz") as archive:
        rows = [
            _read(json.load(archive.extractfile(item)))
            for item in archive
            if item.isfile() and re.fullmatch(r"Dr-CiK_public/tasks/task_\d+\.json", item.name)
        ]
    if (
        len(rows) != 279
        or len({r.task.id for r in rows}) != 279
        or sum(bool(r.target) for r in rows) != 199
        or sum(len(r.messages) for r in rows) != 10342
    ):
        raise ValueError("Unexpected release inventory")
    return sorted(rows, key=lambda r: int(r.task.id.split("_")[1]))


if __name__ == "__main__":
    download()
    print(f"Verified {len(load())} tasks at {REVISION}")


SPLIT = Path(__file__).with_name("split-v2.json")


def family(task):
    """Proxies only. The release drops the source labels (Dr-CiK A.2)."""
    return "GIFT-CTX-like" if task.past[0].startswith("2025-") else "CiK-like"


def group(task):
    """Keep clock-matched ATM and altered freeway histories together too."""
    if task.variable == "number of cash withdrawals" or (
        task.variable in ("traffic", "occupancy rate") and task.frequency == "1 hour"
    ):
        return "clock", task.past
    return "history", task.history


def make_split(tasks):
    """Deterministic subset sums within strata. Takes inputs, never labels."""
    from collections import defaultdict

    cells = defaultdict(lambda: defaultdict(list))
    for task in tasks:
        v = task.variable
        # The same five freeway histories occur with both names and injected anomalies.
        if v == "occupancy rate":
            v = "traffic"
        cells[family(task), v, task.frequency][group(task)].append(task.id)

    # For each attainable total in each source, minimize within-cell squared
    # imbalance. Ties use a fixed hash ordering, preferring earlier subsets.
    by_source = {}
    counts = defaultdict(int)
    for (source, _, _), groups in sorted(cells.items()):
        ordered = sorted(
            (sorted(ids) for ids in groups.values()),
            key=lambda ids: sha256(("1731/" + ",".join(ids)).encode()).digest(),
        )
        possible = {0: []}
        for ids in ordered:
            extended = {i + len(ids): subset + ids for i, subset in possible.items()}
            if "task_108" in ids:  # already chosen for a worked example
                possible = extended
            else:
                possible = extended | possible
        size = sum(map(len, ordered))
        counts[source] += size
        best = {}
        for n, (cost, old) in by_source.get(source, {0: (0, [])}).items():
            for i, ids in possible.items():
                total = cost + (size - 2 * i) ** 2
                if n + i not in best or total < best[n + i][0]:
                    best[n + i] = total, old + ids
        by_source[source] = best
    design = set()
    for source, n in counts.items():
        design.update(by_source[source][(n + 1) // 2][1])
    return {
        label: sorted((t.id for t in tasks if (t.id in design) == flag), key=lambda k: int(k[5:]))
        for label, flag in (("design", True), ("heldout", False))
    }


def cohort(split="design", path=ARCHIVE):
    """V2 evaluator entry point. Refuse changes to the task assignment."""
    if split not in ("design", "heldout"):
        raise ValueError("Choose design or heldout")
    assignment = json.loads(SPLIT.read_text())
    rows = [r for r in load(path) if r.target]
    if assignment != make_split([r.task for r in rows]):
        raise ValueError("Split differs from protocol v2")
    ids = set(assignment[split])
    return [r for r in rows if r.task.id in ids]
