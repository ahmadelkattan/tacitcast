"""Small channel check on a frozen sample. No action is executed from a tool call."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from hashlib import sha256

from loop import form
from loop.pwd5 import claims
from public.pwd4.io import read, save, series
from public.pwd5.forecast import filed

from .colleague import _publication
from .inputs import BUILD, INPUT, guard, record
from .tape import Tape

PROMPT = "File all relevant leads with the connected tool. Otherwise do nothing."


def sample():
    tasks, streams = [read(INPUT / f"{name}.json") for name in ("tasks", "strict")]
    pool = read(BUILD / "pool.json")
    for i in sorted(range(len(tasks)), key=lambda j: sha256(f"pwd6-native{j}".encode()).digest()):
        t = series(tasks[i])
        for k in sorted(streams[i]):
            date = _publication(pool[k])
            if date and date <= datetime.fromisoformat(t.future[0]):
                yield i, t, k, pool
                break


def run(record_calls=False):
    with Tape(record_calls) as tape, ThreadPoolExecutor(5) as executor:
        guard()
        tool = claims.tool()
        call = {
            "name": tool["name"],
            "description": tool["description"],
            "parameters": tool["input_schema"],
        }

        def work(job):
            i, t, k, pool = job
            raw, key = tape.request(
                "native",
                PROMPT,
                {"tracking": form.card(t), "shared_text": pool[k]},
                tokens=900,
                native=[{"type": "function", "function": call}],
            )
            native = [n for c in form.calls(raw) if (n := claims.parse(c, k))]
            result = {"row": i, "document": k, "receipt": key}
            for channel, notes in (
                ("native", native),
                ("archived", filed(t, [k], pool)),
            ):
                b = record(t, notes, pool)
                result[channel] = {
                    "parsed": len(notes),
                    "evidence": sum(bool(e.fields) for e in b.entries),
                }
            return result

        data = list(executor.map(work, list(sample())[:20]))
        if len(data) != 20:
            raise ValueError("Missing pilot tasks")
        save(BUILD / "native.json", data)
        for key in ("native", "archived"):
            print(
                key,
                {f: sum(bool(row[key][f]) for row in data) for f in ("parsed", "evidence")},
            )
        print("all stages", tape.spent)
        return data


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--record", dest="record_calls", action="store_true")
    run(**vars(p.parse_args()))
