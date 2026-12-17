"""One acquisition per question. Exchange and reader replays use the same detached data."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import islice

import numpy as np

from public.pwd4.io import checked, save
from public.pwd5.forecast import general

from .contact import People, accept
from .direct import revise
from .inputs import BUILD, guard, inputs, numbers, record, trace
from .tape import Tape

PEOPLE = ("colleague", "oracle")
BOOKS = ("issuer", "pwd4")


def predict(model, t, notes, pool, q, chats, base):
    paths, log = {}, {}
    for mode in BOOKS:
        for name, question, chat, entries in (
            ("ordinary", general(t), chats["ordinary"], []),
            ("both", general(t), chats["ordinary"], notes),
            ("target", q, chats["target"], notes),
        ):
            b = record(t, entries, pool, mode, baseline=np.median(base, axis=0))
            if mode == "issuer" and question["id"] != "general" and b.questions() != [q]:
                raise ValueError("Question drift")
            accept(b, chat)
            key = mode + "_" + name
            paths[key] = checked([b.forecast(model)], t, 1)[0]
            log[key] = trace(b)
            log[key].pop("entries", None)
            log[key]["reply_id"] = chat["reply_id"]
    return paths, log


def run(record_calls=False, collect=False, workers=1, limit=8, write=False, take=133):
    if record_calls and not collect:
        raise ValueError("Record exchanges separately before forecasting")
    if not 0 < take <= 133:
        raise ValueError("Development only")
    folder = BUILD / "comparison"
    folder.mkdir(exist_ok=True, parents=True)
    stats = Counter()
    with Tape(record_calls, limit) as tape, ThreadPoolExecutor(workers) as executor:
        guard(desks=True)
        model = numbers(write)
        jobs = iter(inputs())
        desks = None

        def work(job):
            i, t, notes, pool = job
            base = model(t.history, len(t.future))
            paths, log = {"history": base}, {}
            selector = record(t, notes, pool, baseline=np.median(base, axis=0))
            qs = selector.questions()
            q0 = general(t)
            q1 = qs[0] if qs else q0
            flags = Counter()
            if not collect:
                for mode in BOOKS:
                    b = record(t, notes, pool, mode)
                    paths[mode + "_listen"] = checked([b.forecast(model)], t, 1)[0]
                    log[mode + "_listen"] = trace(b)
            for person in PEOPLE:
                ordinary = desks.exchange(tape, person, i, t, q0)
                target = desks.exchange(tape, person, i, t, q1) if qs else ordinary
                chats = {"ordinary": ordinary, "target": target}
                log[person] = chats
                for arm, chat in list(chats.items()):
                    direct, detail = revise(tape, t, base, notes if arm == "target" else [], chat)
                    paths[f"{person}_direct_{arm}"] = checked([direct], t, 1)[0]
                    chats["direct_" + arm] = detail
                    if arm == "ordinary" or qs:
                        flags.update(
                            replies=1,
                            bad_reply=chat["invalid"],
                            bad_relay=chat["bad_relay"],
                        )
                    flags.update(direct=1, bad_direct=not detail["valid"])
                if not collect:
                    forecasts, audit = predict(model, t, notes, pool, q1, chats, base)
                    paths.update({person + "_" + k: v for k, v in forecasts.items()})
                    chats["records"] = audit
            if not collect:
                save(folder / f"{i}.json", log)
                np.savez_compressed(folder / f"{i}.npz", **paths)
            return flags

        for start in range(0, take, 10):
            batch = list(islice(jobs, min(take - start, 10)))
            if desks is None:
                desks = People(batch[0][-1])
            for counts in executor.map(work, batch):
                stats.update(counts)
            print(
                start + len(batch),
                "development tasks",
                dict(stats),
                "$",
                tape.spent,
                flush=True,
            )
            for bad, total in (
                ("bad_reply", "replies"),
                ("bad_relay", "replies"),
                ("bad_direct", "direct"),
            ):
                if stats[total] >= 20 and stats[bad] * 4 > stats[total]:
                    raise RuntimeError(f"Unusable {bad} channel")
        if take == 133 and not tape.writer:
            unused = {k for k in tape.rows if k[0] != "native"} - tape.used
            if unused:
                raise ValueError(f"{len(unused)} unaccounted recordings")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--record", dest="record_calls", action="store_true")
    p.add_argument("--collect", action="store_true")
    p.add_argument("--write", action="store_true", help="local numerical model only")
    p.add_argument("--take", type=int, default=133)
    p.add_argument("--limit", type=float, default=8)
    p.add_argument("--workers", type=int, default=1)
    run(**vars(p.parse_args()))
