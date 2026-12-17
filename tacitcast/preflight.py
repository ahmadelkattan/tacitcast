"""Inspect a local setup. No downloads, task decoding, model loading or scoring."""

import argparse
import hashlib
import json
import platform
import shutil
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

PROFILES = {
    "demo": "PW4 demo and fixtures · seconds",
    "company": "company build and development replays · allow tens of minutes",
    "public": "Dr-CiK replays · allow tens of minutes after setup",
    "retail": "FreshRetailNet · runtime varies with panel and memory",
    "gift": "GIFT-Eval-CTX · runtime varies with panel and memory",
    "models": "optional CPU comparisons · runtime depends on the model",
}


def requirements(profile):
    names = ["requirements.txt"]
    if profile == "company":
        names.append("requirements-dev.txt")
    if profile in ("retail", "gift", "models"):
        names.append("requirements-public.txt")
    for path in names:
        for line in Path(path).read_text().splitlines():
            if line.startswith("# uv pip install ") and profile == "models":
                yield from line.removeprefix("# uv pip install ").split()
            if "==" not in line or line.startswith("#"):
                continue
            if profile != "demo" or line.startswith(("numpy==", "PyYAML==")):
                yield line


def inspect_files(label, files):
    size = 0
    errors = []
    for path, digest in files:
        if not path.is_file() or not path.stat().st_size:
            errors.append(f"missing or empty {path}")
            continue
        size += path.stat().st_size
        if digest:
            with path.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                    errors.append(f"wrong SHA-256 for {path}")
    print(f"{label} · {size:,} bytes")
    return errors


def manifest(root):
    entries = (root / "SHA256SUMS").read_text().splitlines()
    if not entries:
        raise ValueError(f"Empty manifest in {root}")
    for line in entries:
        digest, name = line.split(maxsplit=1)
        yield root / name, digest


def inputs(profile):
    if profile == "demo":
        folder = Path("company/recordings/pw4")
        yield "PW4 recordings", manifest(folder)
        results = Path("evaluator/pw4/results")
        files = [Path("chain.yaml"), Path("settings.yaml"), results / "summary.json"]
        files.extend(
            folder / "snapshots" / f"{s}.json" for s in ("confirmation", "replacement")
        )
        yield "settings, snapshots and summary", [(path, None) for path in files]
        hashes = json.loads((results / "summary.json").read_bytes())["trace_sha256"]
        yield (
            "published traces",
            [(results / name, digest) for name, digest in hashes.items()],
        )
    elif profile == "company":
        files = [
            "chain.yaml",
            "settings.yaml",
            "recordings/writer/archive.jsonl",
            "recordings/judge/archive.jsonl",
        ]
        yield "settings and inbox recordings", [(Path(name), None) for name in files]
    elif profile == "public":
        from public import data

        yield "raw benchmark archive", [(data.ARCHIVE, data.SHA256)]
        for stage in ("v2", "stack-heldout", "loop", "pwd3", "pwd4", "pwd5", "pwd6"):
            yield stage, manifest(Path("public/recordings") / stage)
    elif profile in ("retail", "gift"):
        if profile == "retail":
            from public import retail as panel
        else:
            from public import gift as panel
        yield (
            profile,
            [
                (panel.ROOT / f"{name}.parquet", digest)
                for name, digest in panel.SHA256.items()
            ],
        )
    elif profile == "models":
        from public.pretrained import CHECKPOINTS, ROOT

        for model, (_, _, hashes) in CHECKPOINTS.items():
            yield (
                model,
                [
                    (ROOT / "weights" / model / name, digest)
                    for name, digest in hashes.items()
                ],
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=PROFILES, nargs="?", default="demo")
    profile = parser.parse_args().profile
    print(PROFILES[profile])
    print(
        f"Python {platform.python_version()} · {platform.system()} {platform.machine()} · "
        f"{shutil.disk_usage('.').free / 2**30:.1f} GiB free"
    )
    if not hasattr(hashlib, "file_digest"):
        parser.error("Use Python 3.11 or later. See docs/running.md.")
    if not Path("requirements.txt").is_file():
        parser.error("Run from the repository root.")
    if profile in ("company", "public") and (
        sys.version_info[:2] != (3, 13) or platform.machine() != "x86_64"
    ):
        print("Caution · exact historical checks used x86_64 Python 3.13.")
    errors = []
    for pin in requirements(profile):
        package, wanted = pin.split("==")
        try:
            actual = version(package)
        except PackageNotFoundError:
            actual = "missing"
        if actual != wanted:
            errors.append(f"expected {pin}, found {actual}")
    try:
        for label, files in inputs(profile):
            errors.extend(inspect_files(label, files))
    except (OSError, ValueError, ImportError, KeyError) as error:
        errors.append(str(error))
    if errors:
        for error in errors[:10]:
            print(f"  {error}", file=sys.stderr)
        raise SystemExit(f"{len(errors)} issue(s). See docs/running.md.")
    print("Preflight passed.")


if __name__ == "__main__":
    main()
