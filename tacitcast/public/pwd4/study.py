"""Every published PWD4 run, by name, and how to rerun it from the recordings.

A run is a world (which texts arrive), an assistant (who files the notes), a person (who answers) and the
record's switches. Each improvement round left the switches in one state, listed in `OFF`. A round's
configuration is the final code with that round's switches, so every round can be rerun from one checkout.

This is a rerun, not the code as it stood in that round: correctness fixes made later apply to every round.
On the development tasks the rerun gives each round's published per-task scores, with the exceptions listed
in `docs/loop-core.md` (round 1: two tasks, by at most 0.002; three arms that are not a round's main run).

    python -m public.pwd4.study list                 # the names
    python -m public.pwd4.study run own-r7           # one development run, offline, then scored
    python -m public.pwd4.study replay               # all of them, offline; result files must not change

The locked check set has its own list (`LOCKED`) and is run only by `public.pwd4.final`.
"""

import argparse
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RESULTS = Path(__file__).with_name("results")

# The record's switches as each improvement round left them, written as what is still switched off.
OFF = {
    1: "one_off=0,shapes=0,spans=0,shares=0,real=0,restated=0,parts=0,arbiter=0,wary=0,maybe=0",
    2: "one_off=0,shapes=0,spans=0,shares=0,real=0,restated=0,parts=0,arbiter=0,wary=0,maybe=0",
    3: "shapes=0,spans=0,shares=0,real=0,restated=0,parts=0,arbiter=0,wary=0,maybe=0",
    4: "real=0,restated=0,parts=0,arbiter=0,wary=0,maybe=0",
    5: "parts=0,arbiter=0,wary=0,maybe=0",
    6: "maybe=0",
    7: "",
}
ROUNDS = {
    1: "the write tool, times and sizes read by code, a record that joins and votes (no asking)",
    2: "the record asks its open questions and confirms before acting",
    3: "one-off events in the past that the readings show are left out of what the forecaster learns from",
    4: "the intake reads every shape of tool call; lasting and run-together times; shares",
    5: "an answer is taken for what it restates",
    6: "an answer tool whose reply has parts; the readings break ties about the past; wary after a denial",
    7: "a dated claim a text only calls possible is put to the person",
}
# Round 8 kept no new rule (its two candidates are in `ROUND8`), so the final loop is round 7's switches.
FINAL = 7

# A seeded sample of the 133 unlocked tasks for comparing assistants: random.Random("pwd4-assistants").sample(range(133), 45).
SAMPLE = (2, 4, 7, 8, 9, 11, 13, 14, 18, 23, 24, 32, 33, 35, 41, 42, 43, 44, 46, 47, 62, 64, 66, 67, 70, 72, 78, 79, 80, 81,
          83, 84, 90, 91, 92, 98, 99, 104, 111, 112, 116, 120, 125, 129, 132)  # fmt: skip
# The strong model's notes exist for the 26 sampled tasks its capped run finished (round 3). Not chosen by outcome.
STRONG = (2, 4, 7, 8, 9, 11, 13, 14, 18, 23, 24, 32, 33, 35, 41, 42, 43, 44, 46, 47, 62, 64, 66, 67, 72, 78)
ASSISTANTS = {
    "plain45": {"rows": SAMPLE},
    "terse45": {"habit": "terse", "rows": SAMPLE},
    "eager45": {"habit": "eager", "rows": SAMPLE},
    "other45": {"model": "other", "rows": SAMPLE},
    "strong26": {"model": "strong", "rows": STRONG},
}
# Zero-question ablations of the record: one switch moved at a time.
ABLATIONS = {
    "no-votes": "votes=0",  # every complete note is applied alone
    "one-text": "confirm=1",  # one text is enough for a forecast change
    "no-subject": "subject=0",  # notes about other subjects are kept
    "no-history": "history=0",  # claims that overlap the readings are not tested against them
    "no-one-off": "one_off=0",
    "no-arbiter": "arbiter=0",
    "no-hint": "hint=0",
    "two-for-faults": "past_alone=0",  # a fault in past readings needs two texts too
    "season": "season=1",  # tested in round 2 and dropped
    "rare20": "rare=0.2",  # the sensitivity reported in round 3
}
PEOPLE = {
    "silent": {"silent": 0.3},  # no answer to 30% of questions
    "careless": {"strong_person": False},  # the cheap model answers
    "confused": {"confused": 0.2},  # 20% of answers come from look-alike papers
}
# Round 8 tested two rules about asking and kept neither. Their runs stay here so that the comparison can be rerun.
ROUND8 = {
    "settled": "settled=1",  # never ask the person to check a claim enough texts agree on
    "weigh": "weigh=1",  # a bare no does not remove a claim enough texts agree on
}


def settings(k, world, *, extra="", **more):
    """Arguments of `listen.run` for round `k`'s configuration in one world."""
    rules = ",".join(x for x in (OFF[k], extra) if x)
    out = {"world": world, "rules": rules, "rounds": 0 if k == 1 else 2, "strong_person": k > 1, "answer_tool": k >= 6}
    out.update(more)
    return out


def development():
    """Name -> settings for every published run on the unlocked tasks."""
    runs = {}
    for k in OFF:
        for world in ("own", "true"):
            runs[f"{world}-r{k}"] = settings(k, world)
    runs["strict-r7"] = settings(7, "strict")
    runs["pooled-r7"] = settings(7, "pooled")
    for name, who in ASSISTANTS.items():
        runs[f"own-{name}-r3"] = settings(3, "own", rounds=0, strong_person=False, **who)  # round 3 measured zero questions only
        for k in (4, 5, 6, 7):
            runs[f"own-{name}-r{k}"] = settings(k, "own", **who)
    for name, how in PEOPLE.items():
        runs[f"own-r2-{name}"] = settings(2, "own", **how)
        runs[f"own-r7-{name}"] = settings(7, "own", **how)
        runs[f"strict-r7-{name}"] = settings(7, "strict", **how)
    for name, switch in ROUND8.items():
        for world in ("strict", "own", "pooled", "true"):
            runs[f"{world}-r8-{name}"] = settings(7, world, extra=switch)
        for who, how in PEOPLE.items():
            for world in ("strict", "own"):
                runs[f"{world}-r8-{name}-{who}"] = settings(7, world, extra=switch, **how)
    runs["own-r2-no-check"] = settings(2, "own", extra="check=0")
    for world in ("own", "true"):
        runs[f"{world}-r5-half"] = settings(5, world, extra="belief=0.5")
        runs[f"{world}-r6-when"] = settings(6, world, extra="when=1")
    for name, switch in ABLATIONS.items():
        runs[f"strict-r7-{name}"] = settings(7, "strict", extra=switch, rounds=0, strong_person=False)
    return runs


def locked():
    """Name -> settings for the one run on the locked check set. Frozen in `frozen.json` before it is opened."""
    runs = {world + "-r7": settings(7, world) for world in ("strict", "own", "true", "pooled")}
    for k in (1, 2, 3, 4, 5, 6):
        runs[f"own-r{k}"] = settings(k, "own")
    for name, who in (("terse", {"habit": "terse"}), ("eager", {"habit": "eager"}), ("other", {"model": "other"})):
        runs[f"strict-r7-{name}"] = settings(7, "strict", **who)
    runs["strict-r7-strong"] = settings(7, "strict", model="strong", rows="third")
    runs["strict-r7-plain-third"] = settings(7, "strict", rows="third")  # the plain assistant on the same third
    for name, how in PEOPLE.items():
        runs[f"strict-r7-{name}"] = settings(7, "strict", **how)
    runs["own-r7-half"] = settings(7, "own", extra="belief=0.5")
    runs["own-r7-when"] = settings(7, "own", extra="when=1")
    for name, switch in ROUND8.items():  # the two rules round 8 dropped, with the careful and the two unreliable persons
        runs[f"strict-r8-{name}"] = settings(7, "strict", extra=switch)
        for who in ("careless", "confused"):
            runs[f"strict-r8-{name}-{who}"] = settings(7, "strict", extra=switch, **PEOPLE[who])
    for name, switch in ABLATIONS.items():
        runs[f"strict-r7-{name}"] = settings(7, "strict", extra=switch, rounds=0, strong_person=False)
    return runs


def command(name, run, *, root=None, record=False, limit=None, workers=None):
    """The `listen` command line for one run."""
    args = [sys.executable, "-m", "public.pwd4.listen", run["world"], "--name", name, "--rules", run["rules"]]
    args += ["--rounds", str(run["rounds"])]
    args += ["--habit", run.get("habit", "plain"), "--model", run.get("model", "cheap")]
    for flag in ("strong_person", "answer_tool"):
        if run.get(flag):
            args.append("--" + flag.replace("_", "-"))
    for key in ("silent", "confused"):
        if run.get(key):
            args += ["--" + key, str(run[key])]
    if run.get("rows"):
        args += ["--rows", ",".join(map(str, run["rows"]))]
    if root:
        args += ["--root", str(root)]
    if record:
        args.append("--record")
    if limit is not None:
        args += ["--limit", str(limit)]
    if workers:
        args += ["--workers", str(workers)]
    return args


def execute(name, run, **how):
    """Run one development run and score it. Returns the result file's text."""
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": "", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"}
    args = command(name, run, **how)
    if how.get("record") and env.get("PUBLIC_MODEL_PYTHON"):
        args[0] = env["PUBLIC_MODEL_PYTHON"]  # a new masked history needs the forecaster itself, which lives in its own environment
    done = subprocess.run(args, env=env, capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(f"{name}: {done.stdout[-400:]} {done.stderr[-800:]}")
    scored = subprocess.run([sys.executable, "-m", "public.pwd4.judge", "run", name], env=env, capture_output=True, text=True)
    if scored.returncode:
        raise RuntimeError(f"{name}: {scored.stderr[-800:]}")
    return (RESULTS / f"run-{name}.json").read_text()


def replay(names=None, jobs=4, record=False, limit=0.3):
    """Rerun development runs. Offline unless `record`. Reports the result files that changed."""
    runs = development()
    names = names or list(runs)
    before = {n: (RESULTS / f"run-{n}.json").read_text() if (RESULTS / f"run-{n}.json").exists() else None for n in names}

    def one(n):
        try:
            return n, execute(n, runs[n], record=record, limit=limit if record else None), None
        except RuntimeError as error:
            return n, None, str(error)

    changed, failed = [], []
    with ThreadPoolExecutor(jobs) as pool:
        for n, text, error in pool.map(one, names):
            if error:
                failed.append(n)
                print("FAILED", error[:600], flush=True)
            elif before[n] is None:
                print("new    ", n, flush=True)
            elif before[n] != text:
                changed.append(n)
                print("CHANGED", n, flush=True)
            else:
                print("same   ", n, flush=True)
    print(f"{len(names)} runs: {len(changed)} changed, {len(failed)} failed")
    return changed, failed


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=["list", "run", "replay"])
    p.add_argument("names", nargs="*")
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--record", action="store_true", help="fill missing recordings (paid)")
    p.add_argument("--limit", type=float, default=0.3, help="dollars each run may add when recording")
    args = p.parse_args()
    if args.step == "list":
        for name, run in development().items():
            print(f"{name:28s} {run}")
    else:
        changed, failed = replay(args.names or None, args.jobs, args.record, args.limit)
        sys.exit(1 if failed or (changed and args.step == "replay" and not args.record) else 0)
