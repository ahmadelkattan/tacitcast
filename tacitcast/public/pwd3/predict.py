"""Forecast only, with detached series, opaque text hashes and frozen numerical weights."""

import argparse
import json
from hashlib import sha256

import numpy as np

from effects import Effect, Window
from loop.close import replay
from loop.policy import Options as Legacy
from loop.policy import execute
from public.acquisition.people import role

from .cards import pool_for
from .io import (
    BUILD,
    Budget,
    Client,
    Model,
    batch,
    checked,
    guard,
    identity,
    read,
    save,
    series,
)
from .people import Directory
from .policy import ARMS, listen
from .ranker import Ranker
from .record import stop_at

NAMES = [*ARMS, "open", "open_reader"]


def open_search(t, index, model, client):
    # The legacy open option uses no learned components. Recreate it from receipts,
    # then compute the same chronological history stop for its accepted masks.
    paths, raw, _ = execute(
        t, model, client, {}, index, role, Legacy(cards=False, opened=True)
    )
    turns = []
    for turn in raw["rounds"]:
        masks = []
        for op in turn["operations"]:
            e = op["effect"]
            if op["status"] == "applied" and e["kind"] == "correction":
                masks.append(Effect(**{**e, "window": Window(**e["window"])}))
        gain, n = replay(t, masks, model)
        turns.append({"opened": turn["opened"], "backtest": [round(gain, 10), n]})
    while len(turns) < 3:
        turns.append(
            {"opened": [], "backtest": turns[-1]["backtest"] if turns else [0.0, 0]}
        )
    return paths, {
        "turns": turns,
        "stop": stop_at([a["backtest"] for a in turns]),
        "calls": client.calls,
    }


def digest(params):
    return sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()


def run(arms, hidden=False, record=False, workers=6):
    if hidden and arms != ["documents"]:
        raise ValueError("Frozen human listen only")
    if len(set(arms)) != len(arms) or set(arms) - set(NAMES):
        raise ValueError("Unknown or duplicate condition")
    routing = any(ARMS[k].route for k in arms if k in ARMS)
    guard(routing=routing)
    rows = read(BUILD / ("hidden.json" if hidden else "inputs.json"))
    fitted = (
        [read(BUILD / "final.json")] * len(rows)
        if hidden
        else read(BUILD / "weights.json")
    )
    if len(fitted) != len(rows):
        raise ValueError("Missing fit")
    if routing:
        people = read(BUILD / "people.json")
    pool = pool_for(False)
    chats = pool_for(True) if "chat" in arms else None
    model = Model(record)
    rank = Ranker(record)
    budget = Budget() if record else None
    root = BUILD / ("draft" if hidden else "runs")

    def work(i, row):
        t = series(row["series"])
        params = fitted[i]
        opened = None
        for arm in arms:
            client = Client(budget)
            trace = None
            if arm in ("open", "open_reader"):
                if opened is None:
                    opened = open_search(t, pool, model, Client(budget))
                if arm == "open":
                    paths, trace = opened
                else:
                    searches = [a["opened"] for a in opened[1]["turns"]]
                    paths, trace = listen(
                        t, pool, client, rank, model, params, searches=searches
                    )
                    trace["calls"] = opened[1]["calls"] + trace["calls"]
            else:
                index = chats if arm == "chat" else pool
                opt = ARMS[arm]
                directory = Directory(people[i], pool.by_id) if opt.route else None
                channel = (
                    {"roster": directory.roster, "answer": directory.answer}
                    if directory
                    else {}
                )
                paths, trace = listen(
                    t, index, client, rank, model, params, opt, **channel
                )
                if directory:
                    trace["audit"] = directory.audit
            trace.update(arm=arm, series=identity(t), fit=digest(params))
            save(root / arm / f"{i}.json", trace)
            np.save(root / arm / f"{i}.npy", checked(paths, t, 4), allow_pickle=False)

    try:
        batch(work, rows, workers, budget)
    finally:
        rank.flush()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("arms", nargs="*")
    p.add_argument("--hidden", action="store_true")
    p.add_argument("--workers", type=int, default=5)
    p.add_argument("--record", action="store_true")
    args = p.parse_args()
    args.arms = args.arms or NAMES
    run(**vars(args))
