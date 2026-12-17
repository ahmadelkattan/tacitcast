"""Write or verify the pooled listener's local forecast draft. No submission API."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from public import submission as previous
from public.data import load
from public.forecast import PATHS

DEST = previous.DEST
PREDICTIONS = Path("build/loop/hidden")
METADATA = {
    **previous.METADATA,
    "method": "Context loop / pooled documents + TimesFM 2.5",
    "type": "agentic",
    "base_model": "TimesFM 2.5 200M",
    "notes": "Forecasting only. The frozen listener searches the pooled document text. "
    "DeepSeek V4 Pro reads sources. DeepSeek V4 Flash and Qwen 3.8 Flash extract evidence for checked forecast changes. "
    "Round three supplies all 100 paths. No human questions or hidden test feedback.",
}


def _files(folder):
    forecasts, metadata = folder / "forecasts.jsonl", folder / "metadata.json"
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError("Expected a local submission folder")
    contents = set(folder.iterdir())
    if contents and (
        contents != {forecasts, metadata}
        or any(p.is_symlink() or not p.is_file() for p in contents)
    ):
        raise ValueError("Unexpected content in submission folder")
    return forecasts, metadata


def _validate(records, path, expected):
    digest = previous.validate(path, records)
    if expected is not None and digest != expected:
        raise ValueError("Forecast SHA-256 differs from expected digest")
    return digest


def check(records, folder=DEST, *, expected=None):
    """Verify a draft offline without reading prediction arrays or writing files."""
    path, meta = _files(folder)
    if not meta.exists() or json.loads(meta.read_text()) != METADATA:
        raise ValueError("Missing or unexpected metadata")
    return _validate(records, path, expected)


def _write(rows, root, draft):
    # Input numbering follows the benchmark loader, rather than a lexical sort.
    inputs = [root / f"pool-{i}.npy" for i in range(len(rows))]
    if set(inputs) != set(root.glob("pool-*.npy")):
        raise ValueError("Expected exactly one pooled prediction file per task")
    with draft.open("x") as stream:
        for record, path in zip(rows, inputs, strict=True):
            if path.is_symlink() or not path.is_file():
                raise ValueError("Expected a regular prediction file")
            x = np.load(path, allow_pickle=False)
            if (
                not isinstance(x, np.ndarray)
                or x.shape != (4, PATHS, len(record.task.future))
                or x.dtype.kind not in "iuf"
                or not np.isfinite(x).all()
            ):
                raise ValueError(
                    f"Expected rounds 0-3 with complete finite paths in {path}"
                )
            row = {"benchmark_id": record.task.id, "samples": x[3].tolist()}
            print(json.dumps(row, separators=(",", ":"), allow_nan=False), file=stream)


def prepare(records, folder=DEST, *, root=PREDICTIONS, expected=None):
    """Create the draft, replay it identically, or upgrade a verified v1 draft."""
    rows = [r for r in records if not r.target]
    if len(rows) != 80 or len({r.task.id for r in rows}) != 80:
        raise ValueError("Expected the complete hidden split")
    folder.mkdir(parents=True, exist_ok=True)
    path, meta = _files(folder)
    existing = None
    if meta.exists():
        supplied = json.loads(meta.read_text())
        if supplied == previous.METADATA:
            _validate(rows, path, previous.EXPECTED)
        elif supplied == METADATA:
            existing = check(rows, folder)
        else:
            raise ValueError("Preserving customized metadata, use a fresh folder")
    with TemporaryDirectory(dir=folder.parent) as tmp:
        draft, info = Path(tmp) / path.name, Path(tmp) / meta.name
        _write(rows, root, draft)
        digest = _validate(rows, draft, expected)
        if existing is not None:
            if digest != existing:
                raise ValueError("Preserving different forecasts, use a fresh folder")
            return digest
        info.write_text(json.dumps(METADATA, indent=2) + "\n")
        draft.replace(path)
        info.replace(meta)
    return digest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Verify only, without regenerating"
    )
    parser.add_argument("--sha256", help="Require this SHA-256 of forecasts.jsonl")
    parser.add_argument("--folder", type=Path, default=DEST)
    args = parser.parse_args()
    action = check if args.check else prepare
    print(args.folder, action(load(), args.folder, expected=args.sha256))
