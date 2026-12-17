"""Populate the separate replay cache explicitly. Run development before hidden inputs."""

import argparse
import time
from concurrent.futures import ThreadPoolExecutor

from .data import load
from .harness import ask, listen
from .model import Client, costs
from .respondent import Respondent


def context(r, arm, client):
    if arm == "listen":
        return listen(r.task, r.messages, client)
    if not r.target:
        raise ValueError("Development only")
    if arm == "gold":
        return listen(r.task, r.evidence[1:], client)
    if arm == "ask":
        person = Respondent(r.task.id, r.evidence[1:], client, r.task.past[-1])
        return ask(r.task, person, client)
    raise ValueError("Unknown arm")


def _run(job):
    r, arm = job
    for attempt in range(3):
        try:
            context(r, arm, Client("record"))
            return
        except RuntimeError as err:
            print("Incomplete request", r.task.id, arm, err, flush=True)
            if attempt == 2:
                raise
            time.sleep(2**attempt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=["dev", "hidden"])
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    dev = args.split == "dev"
    rows = load()
    jobs = [
        (r, a)
        for a in (["gold", "ask", "listen"] if dev else ["listen"])
        for r in rows
        if bool(r.target) == dev
    ]
    with ThreadPoolExecutor(min(args.workers, 12)) as pool:
        for i in range(0, len(jobs), 12):
            if sum(v["cost"] for v in costs().values()) >= 8.5:
                raise RuntimeError("Stop before the budget ceiling")
            list(pool.map(_run, jobs[i : i + 12]))
            print(i, costs(), flush=True)


if __name__ == "__main__":
    main()
