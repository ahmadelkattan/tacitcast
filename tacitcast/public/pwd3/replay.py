"""Rebuild PWD3 offline, after python -m public.acquisition.replay."""

import argparse
import os
import runpy
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor


def deny_connections(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("Network disabled in offline replay")


def child():
    sys.addaudithook(deny_connections)
    module = sys.argv.pop(1)
    runpy.run_module(module, run_name="__main__", alter_sys=True)


def run(command):
    name, *args = command.split()
    print(command, flush=True)
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("LLM_API_KEY", "OPENROUTER_API_KEY")
    }
    env.update(HF_HUB_OFFLINE="1", LLM_MODE="replay", TRANSFORMERS_OFFLINE="1")
    if "." not in name:
        name = "public.pwd3." + name
    subprocess.run(
        [
            sys.executable,
            "-c",
            "from public.pwd3.replay import child; child()",
            name,
            *args,
        ],
        env=env,
        check=True,
    )


def rebuild(jobs):
    from public.acquisition import joint, tracecheck
    from public.model import STACK_ROOT

    from . import archive
    from .check import verify_fits
    from .io import BUILD, HERE, OLD, ROOT, read

    def group(*commands):
        with ThreadPoolExecutor(jobs) as pool:
            list(pool.map(run, commands))

    sys.addaudithook(deny_connections)
    if not (BUILD.parent / "loop" / "design").exists():
        raise FileNotFoundError("Run python -m public.acquisition.replay first")
    for folder in (STACK_ROOT, OLD, joint.ARCHIVED, joint.RELEASE):
        joint.check_files(folder)
    for split in ("design", "heldout", "hidden"):
        tracecheck.verify_traces(split)
    archive.verify(ROOT)
    if archive.bill() != read(HERE / "results/costs.json"):
        raise ValueError("Cost mismatch")
    run("public.acquisition.joint heldout --verify")
    run("history")
    run("prepare")
    group("baseline current", "baseline retrieval", "examples", "directory")
    run("prepare --selected")
    group("selection current", "selection retrieval", "train")
    verify_fits()
    # Separate the primary process from the simulated directory and all privileged runs.
    group(
        "diagnose",
        "predict documents",
        "predict documents --hidden",
        "predict open open_reader",
        "predict chat",
    )
    group(
        "predict no_record",
        "predict checks",
        "predict mixed",
        "predict no_time",
        "predict ask fixed random",
        "challenge",
    )
    group("evaluate", "sensitivity", "submission")
    run("submission --check")
    run("results")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", type=int, default=3, choices=range(1, 7))
    rebuild(p.parse_args().jobs)
