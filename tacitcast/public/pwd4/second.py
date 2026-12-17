"""Every published PWD4 result that is not a run on the benchmark's tasks, by file name, and the offline command that rewrites it.

    python -m public.pwd4.second list                # the file names and their commands
    python -m public.pwd4.second prepare             # once, in a fresh checkout: rebuild what the commands read
    python -m public.pwd4.second replay              # rewrite each offline; result files must not change

`prepare` replays the recorded model calls into the build folder: the notes each stand-in assistant filed, the
company and answers cases, PWD3's reader on true texts, the retail claims and the draft's runs. It needs the
development inputs (`judge prepare`, `stream`, `pooled`) and makes no model call.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

from .study import OFF, SAMPLE, STRONG

RESULTS = Path(__file__).with_name("results")
ROWS = ",".join(map(str, SAMPLE))
R3, R4 = OFF[3], OFF[4]  # the record's switches as rounds 3 and 4 left them
R5 = "parts=0,arbiter=0,wary=0,when=0"  # round 5's record, as the answer-tool results state it

# The arguments after `python -m`. `intake.json` is not here: it is rewritten by `python -m public.pwd4.audit intake`.
FILES = {
    "company-plain-cheap-r3.json": ["public.pwd4.company", "score", "--rules", R3, "--name", "r3"],
    "company-plain-cheap-r4.json": ["public.pwd4.company", "score", "--rules", R4, "--name", "r4"],
    "company-plain-cheap-r7.json": ["public.pwd4.company", "score", "--name", "r7"],
    "company-plain-cheap-t3-r7.json": ["public.pwd4.company", "score", "--tool", "3", "--name", "r7"],
    "company-plain-other-r7.json": ["public.pwd4.company", "score", "--model", "other", "--name", "r7"],
    "company-plain-other-t3-r7.json": ["public.pwd4.company", "score", "--model", "other", "--tool", "3", "--name", "r7"],
    "answers-answer-plain-cheap.json": ["public.pwd4.answers", "score", "--tool", "answer", "--model", "cheap"],
    "answers-answer-plain-cheap-r5rules.json": [
        *["public.pwd4.answers", "score", "--tool", "answer", "--model", "cheap"],
        *["--rules", R5, "--name", "answer-plain-cheap-r5rules"],
    ],
    "answers-answer-plain-other.json": ["public.pwd4.answers", "score", "--tool", "answer", "--model", "other"],
    "answers-answer-plain-strong.json": ["public.pwd4.answers", "score", "--tool", "answer", "--model", "strong"],
    "answers-answer-terse-cheap.json": ["public.pwd4.answers", "score", "--tool", "answer", "--habit", "terse"],
    "answers-note-plain-cheap.json": ["public.pwd4.answers", "score", "--tool", "note", "--rules", R5],
    "answers-note-plain-cheap-r6rules.json": ["public.pwd4.answers", "score", "--tool", "note", "--name", "note-plain-cheap-r6rules"],
    "answers-note-plain-other.json": ["public.pwd4.answers", "score", "--tool", "note", "--model", "other", "--rules", R5],
    "answers-note-terse-cheap.json": ["public.pwd4.answers", "score", "--tool", "note", "--habit", "terse", "--rules", R5],
    "audit-plain-cheap-own.json": ["public.pwd4.audit", "plain-cheap", "own", "--rows", ROWS],  # the 45 sampled tasks of 133
    "audit-eager-cheap-own.json": ["public.pwd4.audit", "eager-cheap", "own"],
    "audit-plain-other-own.json": ["public.pwd4.audit", "plain-other", "own"],
    "audit-plain-strong-own.json": ["public.pwd4.audit", "plain-strong", "own"],
    "audit-terse-cheap-own.json": ["public.pwd4.audit", "terse-cheap", "own"],
    "ties.json": ["public.pwd4.ties"],
    "ahead.json": ["public.pwd4.ahead", "score"],
    "stockout.json": ["public.pwd4.stockout"],
    "gap.json": ["public.pwd4.gap", "verify"],
    "ceiling.json": ["public.pwd4.judge", "ceiling"],
}
# Results under `results/final`: made after the configuration was frozen. The locked scoring itself is rewritten
# only by `python -m public.pwd4.final score`, which refuses to write different numbers.
FINAL = {
    "draft.json": ["public.pwd4.final", "human"],
    "draft-times.json": ["public.pwd4.audit", "times", "build/pwd4/human", "pooled", str(RESULTS / "final" / "draft-times.json")],
    "gap.json": ["public.pwd4.gap", "verify", "--locked"],  # opens the locked tasks: runs only once `locked.json` exists
    "after.json": ["public.pwd4.after"],  # arithmetic on the two scored tables
    "review.json": ["public.pwd4.review"],  # the counts the cold review asked for; opens the locked set's inputs
    "arrays.json": ["public.pwd4.arrays"],  # digests of the locked run's saved arrays of paths, for a rerun elsewhere
}
SLOW = ()  # file names whose command takes more than two minutes; every command here takes under ten seconds

# What the commands above read from the build folder, in the order it has to be made. Every line replays
# recordings: none has `--record`, so a missing recording stops it.
PREPARE = [
    ["public.pwd4.fills", "own"],
    ["public.pwd4.fills", "own", "--habit", "eager", "--rows", ROWS],
    ["public.pwd4.fills", "own", "--habit", "terse", "--rows", ROWS],
    ["public.pwd4.fills", "own", "--model", "other", "--rows", ROWS],
    ["public.pwd4.fills", "own", "--model", "strong", "--rows", ",".join(map(str, STRONG))],
    ["public.pwd4.company", "prepare"],
    ["public.pwd4.company", "fill"],
    ["public.pwd4.company", "fill", "--tool", "3"],
    ["public.pwd4.company", "fill", "--model", "other"],
    ["public.pwd4.company", "fill", "--model", "other", "--tool", "3"],
    ["public.pwd4.answers", "prepare"],
    ["public.pwd4.answers", "run", "--tool", "answer", "--model", "cheap"],
    ["public.pwd4.answers", "run", "--tool", "answer", "--model", "other"],
    ["public.pwd4.answers", "run", "--tool", "answer", "--model", "strong"],
    ["public.pwd4.answers", "run", "--tool", "answer", "--habit", "terse"],
    ["public.pwd4.answers", "run", "--tool", "note", "--model", "cheap"],
    ["public.pwd4.answers", "run", "--tool", "note", "--model", "other"],
    ["public.pwd4.answers", "run", "--tool", "note", "--habit", "terse"],
    ["public.pwd4.ceiling"],
    ["public.pwd4.ahead", "prepare"],
    ["public.pwd4.ahead", "forecast"],
    ["public.pwd4.final", "human-prepare"],
    ["public.pwd4.final", "human-run"],
]


def prepare():
    """Run each preparing command offline, in order. Stops at the first that fails."""
    env = {k: v for k, v in os.environ.items() if k not in ("OPENROUTER_API_KEY", "LLM_API_KEY")}
    env.update(CUDA_VISIBLE_DEVICES="", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    for args in PREPARE:
        print("python -m", " ".join(args), flush=True)
        done = subprocess.run([sys.executable, "-m", *args], env=env, capture_output=True, text=True, check=False)
        if done.returncode:
            print(done.stderr[-1500:], flush=True)
            return False
    return True


def replay(slow=False):
    """Rewrite each file offline, one after another. Returns the names that changed and the names that failed."""
    env = {k: v for k, v in os.environ.items() if k not in ("OPENROUTER_API_KEY", "LLM_API_KEY")}
    env.update(CUDA_VISIBLE_DEVICES="", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    changed, failed, count = [], [], 0
    for name, args in [*FILES.items(), *((f"final/{k}", v) for k, v in FINAL.items())]:
        if name in SLOW and not slow:
            continue
        count += 1
        path = RESULTS / name
        before = path.read_bytes() if path.exists() else None
        done = subprocess.run([sys.executable, "-m", *args], env=env, capture_output=True, text=True, check=False)
        if done.returncode:
            failed.append(name)
            print(f"failed  {name}\n{done.stderr[-300:]}", flush=True)
        elif path.exists() and path.read_bytes() == before:
            print(f"same    {name}", flush=True)
        else:
            changed.append(name)
            print(f"changed {name}", flush=True)
    print(f"{count} files: {len(changed)} changed, {len(failed)} failed")
    return changed, failed


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=["list", "prepare", "replay"])
    p.add_argument("--slow", action="store_true", help="include the commands that take more than two minutes")
    a = p.parse_args()
    if a.step == "list":
        for name, args in [*FILES.items(), *((f"final/{k}", v) for k, v in FINAL.items())]:
            print(f"{name:42s} python -m {' '.join(args)}")
    elif a.step == "prepare":
        sys.exit(0 if prepare() else 1)
    else:
        changed, failed = replay(a.slow)
        sys.exit(1 if changed or failed else 0)
