"""Record or replay safe inputs. No evaluation, archive loading, training or role labels."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict
from hashlib import sha256
from threading import Lock

import numpy as np

from loop.close import apply
from loop.extract import extract
from loop.policy import Options, execute
from loop.search import Index
from loop.types import Source
from public.baselines.direct import predict as direct

from .clients import Budget, DatedClient, Numerical, Reader
from .detached import BUILD, POLICY, cases, corpus
from .people import Directory, chat, role

PRIMARY = Options()
VARIANTS = {
    "pool": PRIMARY,
    "local": PRIMARY,
    "chat": PRIMARY,
    "open": Options(cards=False, opened=True),
    "ask": Options(taps=2),
    "prior": Options(taps=2),
    "fixed": Options(taps=2, fixed=True),
    "ai": Options(ai_only=True),
    "uncapped": Options(cap=False),
    "one": Options(sample="one"),
    "five": Options(sample="five"),
    "no_history": Options(history=False),
    "no_corroboration": Options(corroborate=False),
    "no_cards": Options(cards=False),
    "learn0": PRIMARY,
    "learn11": PRIMARY,
    "learn22": PRIMARY,
    "ask0": Options(taps=2),
    "ask11": Options(taps=2),
    "ask22": Options(taps=2),
}


def digest(task):
    return sha256(json.dumps(asdict(task), sort_keys=True).encode()).hexdigest()


def expand(x):
    # Every acquired-context direct run must fit the 100-path release shape.
    return x[np.arange(100) * len(x) // 100]


def run(task, local, pool, arm, policies, model, budget):
    client = Reader(budget)
    if arm == "dated_control":
        other = DatedClient(budget)
        x, stats = direct(task, (), other, dated=True)
        return [expand(x)], dict(**stats, calls=other.calls, sources=[])
    if arm == "gold":
        proposals, audit = extract(task, local, client, high=True)
        x, trace = apply(task, local, proposals, model)
        return [x], dict(extraction=audit, **trace, calls=client.calls)
    opts = VARIANTS.get(arm, PRIMARY)
    level = (
        arm.removeprefix("learn").removeprefix("ask")
        if arm.startswith(("learn", "ask"))
        else ""
    )
    policy = policies[level or "43"]
    if arm == "prior":
        policy = {**policy, "theta": []}
    index = pool
    if arm == "chat":
        index = Index([Source(s.id, chat(s.text)) for s in local])
    if arm == "local" or opts.taps:
        index = Index(local)
    # Application boundary: no roster holdings, expected replies or audit go to execute.
    if opts.taps:
        directory = Directory(local, budget=opts.taps)
        channel = {
            "roster": directory.roster,
            "answer": lambda p, q: directory.answer(p, q),
        }
    else:
        channel = {}
    paths, trace, sources = execute(
        task, model, client, policy, index, role, opts, **channel
    )
    trace["calls"] = client.calls
    if arm == "dated":
        other = DatedClient(budget)
        x, stats = direct(task, sources, other, dated=True)
        return [expand(x)], dict(
            **stats,
            calls=other.calls,
            acquisition=client.calls,
            sources=[s.id for s in sources],
        )
    return paths, trace


def batch(split, names, *, workers=8, record=False, initial=False):
    if set(names) - set(VARIANTS) - {"dated", "dated_control", "gold"}:
        raise ValueError("Unknown arm")
    if "gold" in names and names != ["gold"]:
        raise ValueError("Gold must run in its own process")
    if initial and split != "design":
        raise ValueError("Initial training logs are design only")
    if split == "hidden" and names != ["pool"]:
        raise ValueError("Frozen listen only")
    policies = json.loads(((BUILD / "initial.json") if initial else POLICY).read_text())
    model = Numerical(record)
    budget = Budget() if record else None
    pool = None if names == ["gold"] else corpus()
    rows = list(cases(split if pool else split + "-gold", pool))
    root = BUILD / ("fit" if initial else split)
    root.mkdir(exist_ok=True)
    log = Lock()

    def work(i):
        for arm in names:
            t, local = rows[i]
            samples, trace = run(t, local, pool, arm, policies, model, budget)
            if (
                np.shape(samples) != (len(samples), 100, len(t.future))
                or not np.isfinite(samples).all()
            ):
                raise ValueError("Bad forecast")
            trace["input_digest"] = digest(t)
            trace["policy_digest"] = sha256(
                json.dumps(policies, sort_keys=True).encode()
            ).hexdigest()
            trace["arm"] = arm
            stem = root / f"{arm}-{i}"
            np.save(stem.with_suffix(".npy"), samples, allow_pickle=False)
            stem.with_suffix(".json").write_text(json.dumps(trace, allow_nan=False))
            with log:
                print(
                    i,
                    arm,
                    len(trace["calls"]),
                    round(budget.spent, 5) if budget else "replay",
                    flush=True,
                )

    with ThreadPoolExecutor(workers) as executor:
        jobs = [executor.submit(work, i) for i in range(len(rows))]
        try:
            for job in as_completed(jobs):
                job.result()
        except BaseException:
            for job in jobs:
                job.cancel()
            raise


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("split", choices=["design", "heldout", "hidden"])
    p.add_argument("arms", nargs="*")
    p.add_argument("--workers", type=int, default=12)
    p.add_argument("--record", action="store_true")
    p.add_argument("--initial", action="store_true")
    a = p.parse_args()
    from .guard import install

    install(privileged=a.arms == ["gold"])
    batch(
        a.split,
        a.arms or list(VARIANTS) + ["dated", "dated_control"],
        workers=a.workers,
        record=a.record,
        initial=a.initial,
    )
