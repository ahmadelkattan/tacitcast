"""Explicit paid recording. Replaying a completed stage never calls a provider."""

import argparse
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from ..data import cohort
from ..model import STACK_ROOT, StackClient, costs
from .direct import DRAWS, MAX_ATTEMPTS, draw


def guarded(job):
    for attempt in range(4):
        try:
            return job(StackClient("record"))
        except RuntimeError:
            if attempt == 3:
                raise
            time.sleep(2**attempt)


def direct(pool, rows, *, dated=False):
    # Batch over independent draws. Cache sharing uses byte-identical inputs only.
    inputs = {}
    for r in rows:
        t = r.task
        for sources in ((), r.evidence):
            inputs.setdefault((t.history, t.past, t.future, sources), (t, sources))
    remaining = {key: DRAWS for key in inputs}
    for i in range(MAX_ATTEMPTS):
        jobs = {}
        for key, (t, sources) in inputs.items():
            if remaining[key]:
                jobs[
                    pool.submit(
                        guarded,
                        lambda client, t=t, s=sources, i=i: draw(t, s, client, i, dated=dated),
                    )
                ] = key
        if not jobs:
            return
        for job in as_completed(jobs):
            remaining[jobs[job]] -= int(job.result() is not None)
        report(i + 1)


def report(step):
    spend = costs(STACK_ROOT)
    print(step, spend, flush=True)
    if sum(s["cost"] for s in spend.values()) >= 12:
        raise RuntimeError("Stack recording budget reached")


def local(rows):
    """Populate missing numerical recordings without consulting any targets."""
    from ..forecast import forecast_effects
    from ..pretrained import CHECKPOINTS
    from .extract import extract
    from .tape import Tape

    for name in CHECKPOINTS:
        model = Tape(name, record=True)
        for r in rows:
            task = r.task
            model(task.history, len(task.future))
            if name == "timesfm":
                proposals, _ = extract(task, r.evidence, StackClient())
                for repair in ("phase", "linear"):
                    forecast_effects(task, proposals, r.evidence, model, {}, repair=repair)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["direct", "dated", "effects", "agent", "review", "local"])
    parser.add_argument("--split", choices=["design", "heldout"], default="design")
    parser.add_argument("--workers", type=int, default=16)
    args = parser.parse_args()
    rows = cohort(args.split)
    if args.stage == "local":
        return local(rows)
    report(0)
    with ThreadPoolExecutor(max_workers=min(48, args.workers)) as pool:
        if args.stage in ("direct", "dated"):
            direct(pool, rows, dated=args.stage == "dated")
        elif args.stage == "effects":
            from .extract import extract

            list(
                pool.map(
                    guarded, [lambda client, r=r: extract(r.task, r.evidence, client) for r in rows]
                )
            )
            report("effects")
        else:
            from .agent import predict
            from .tape import Tape

            base = Tape("timesfm")
            jobs = [
                lambda client, r=r, s=s: predict(
                    r.task, s, client, base, review=args.stage == "review"
                )
                for r in rows
                for s in ((), r.evidence)
            ]
            for i in range(0, len(jobs), 40):
                list(pool.map(guarded, jobs[i : i + 40]))
                report(i + 40)


if __name__ == "__main__":
    main()
