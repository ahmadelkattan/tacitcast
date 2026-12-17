"""Reproduce the acquisition experiment offline. Subprocess boundaries also isolate supplied evidence."""

import argparse
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

from public.model import STACK_ROOT

from .clients import ROOT
from .joint import ARCHIVED, RELEASE, check_files, frozen_names
from .tracecheck import verify_traces

HIDDEN = "5837b9c62a99a4c5ce61dad68d762874866db107535d34378447bdfc46ae0327"
DESIGN = {
    "design.json": "473bb9b3f5d8d0b2814170d40323b073262343007366ee674689ec3cf521720d",
    "design.jsonl": "81268f222b03e2a512598b7be1606bf39930c2f7693f848e6ffec67db3e0ec4f",
}


def run(module, *args):
    print(module, *args, flush=True)
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("LLM_API_KEY", "OPENROUTER_API_KEY")
    }
    env.update(HF_HUB_OFFLINE="1", LLM_MODE="replay", TRANSFORMERS_OFFLINE="1")
    if "." not in module:
        module = "public.acquisition." + module
    subprocess.run([sys.executable, "-m", module, *args], env=env, check=True)


def replay(split, workers):
    run("inputs", split)
    options = ["--workers", str(workers)]
    if split == "hidden":
        run("predict", "hidden", "pool", *options)
        run("joint", "hidden")
        verify_traces("hidden")
        run("submission", "--sha256", HIDDEN)
        run("submission", "--check", "--sha256", HIDDEN)
        return
    if split == "design":
        run("public.baselines.study")
        for file, h in DESIGN.items():
            if sha256((Path("build/stack") / file).read_bytes()).hexdigest() != h:
                raise ValueError(f"{file} differs from stack design")
        run("fit", "--detectors")
        run("predict", "design", "learn0", "ask0", "--initial", *options)
        run("fit")
    run("predict", split, "gold", *options)
    run("predict", split, *options)
    if split == "heldout":
        run("joint", split, "--verify")
    run("analysis", split)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("splits", nargs="*", help="design heldout hidden (default all)")
    p.add_argument("--workers", type=int, default=5)
    a = p.parse_args()
    if set(a.splits) - {"design", "heldout", "hidden"} or a.workers < 1:
        p.error("Expected known splits and a positive worker count")
    frozen_names()
    for folder in (STACK_ROOT, ROOT, ARCHIVED, RELEASE):
        check_files(folder)
    for s in a.splits or ["design", "heldout", "hidden"]:
        replay(s, a.workers)
