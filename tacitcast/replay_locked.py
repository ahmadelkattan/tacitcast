"""Reproduce PWD4's locked forecast arrays from prepared inputs, without scoring.

The frozen final.run compares against any local files, including an empty
directory. Use its frozen command builders but stage every output separately
and compare against the publication before touching a previous run.
"""

import argparse
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from public.pwd4 import arrays, final, study


def forecast(root, arms, jobs):
    """Same offline commands as final.run("locked"), operating on a scratch copy."""
    third = final.read(root / "inputs" / "third.json")
    command = [sys.executable, "-m"]
    location = ["--root", str(root)]
    final._call([*command, "public.pwd4.pooled", *location], record=False)
    commands = []
    for name, run in arms.items():
        if run.get("rows") == "third":
            run = dict(run, rows=third)
        commands.append(study.command(name, run, root=root, record=False))
    for arm in ("documents", "ceiling"):
        commands.append([*command, "public.pwd4.old", arm, *location])
    with ThreadPoolExecutor(jobs) as pool:
        futures = [pool.submit(final._call, args, record=False) for args in commands]
        for i, future in enumerate(futures, 1):
            future.result()
            print(f"Verified worker exit {i}/{len(commands)}", flush=True)


def replay(root, jobs):
    arms = final.verify()["arms"]
    if not (root / "inputs" / "third.json").is_file() or not (root / "fit").is_dir():
        raise SystemExit("Missing prepared PWD4 inputs. See docs/running.md.")
    with TemporaryDirectory(prefix="replay-", dir=root.parent) as tmp:
        scratch = Path(tmp)
        for folder in ("inputs", "fit"):
            shutil.copytree(root / folder, scratch / folder)
        forecast(scratch, arms, jobs)
        different = arrays.check(scratch)
        if different:
            raise SystemExit(
                "Differs from published digests in " + ", ".join(different)
            )

        fresh = final._saved(scratch)
        previous = final._saved(root)
        changed = [key for key, value in previous.items() if fresh.get(key) != value]
        if changed:
            raise SystemExit(
                "Replay matches publication but local arrays differ. "
                "Move old outputs aside before retrying. First mismatch in "
                + changed[0]
            )

        for folder in ("runs", "old"):
            shutil.copytree(scratch / folder, root / folder, dirs_exist_ok=True)
        shutil.copy2(scratch / "inputs/pooled.json", root / "inputs/pooled.json")
        print(
            f"{len(fresh)} arrays match published digests. {len(previous)} checked locally."
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    replay(final.ROOTS["locked"], args.jobs)
