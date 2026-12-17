"""Pack only new response receipts. No requests, credentials or benchmark inputs."""

import argparse
import json
from collections import defaultdict
from hashlib import sha256

from .io import ROOT, read, receipts


def pack():
    for folder in sorted(ROOT.iterdir()):
        if not folder.is_dir() or folder.name == "paths":
            continue
        dest = folder / "archive.jsonl"
        stored = (
            dict(json.loads(s) for s in dest.read_text().splitlines())
            if dest.exists()
            else {}
        )
        sources = sorted(folder.glob("*.json"))
        if not sources:
            continue
        for path in sources:
            row = read(path)
            if (
                set(row)
                != {"text", "model", "cost", "prompt_tokens", "completion_tokens"}
                or stored.get(path.stem, row) != row
            ):
                raise ValueError(f"Unexpected receipt at {path}")
            stored[path.stem] = row
        text = "".join(
            json.dumps(
                [k, v], ensure_ascii=False, allow_nan=False, separators=(",", ":")
            )
            + "\n"
            for k, v in sorted(stored.items())
        )
        tmp = dest.with_suffix(".tmp")
        tmp.write_text(text)
        if dict(json.loads(s) for s in tmp.read_text().splitlines()) != stored:
            raise ValueError("Lossy archive")
        tmp.replace(dest)
        for path in sources:
            path.unlink()


def bill():
    def blank():
        return {"calls": 0, "cost": 0.0, "prompt_tokens": 0, "completion_tokens": 0}

    out = defaultdict(blank)
    seen = set()
    for stage, key, row in receipts():
        if key in seen:
            raise ValueError("Duplicate receipt")
        seen.add(key)
        for group in ("total", stage, row["model"]):
            line = out[group]
            line["calls"] += 1
            for field in ("cost", "prompt_tokens", "completion_tokens"):
                line[field] += row[field]
    for v in out.values():
        v["cost"] = round(v["cost"], 10)
    return dict(out)


def manifest(root):
    return "".join(
        f"{sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root)}\n"
        for p in sorted(root.rglob("*"))
        if p.is_file() and p != root / "SHA256SUMS"
    )


def verify(root):
    if (root / "SHA256SUMS").read_text() != manifest(root):
        raise ValueError(f"Changed archive inventory or content at {root}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--pack", action="store_true")
    if p.parse_args().pack:
        pack()
        (ROOT / "SHA256SUMS").write_text(manifest(ROOT))
    verify(ROOT)
    print(json.dumps(bill(), indent=2))
