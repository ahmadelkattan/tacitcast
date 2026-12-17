"""Post-release integrity check for reporting traces, separate from the pre-score path hashes."""

import json
from hashlib import sha256
from pathlib import Path

from .inputs import BUILD

MANIFEST = Path(__file__).parent / "release" / "trace-hashes.json"


def canonical(value):
    """Round diagnostic floats only. Decisions, document IDs and strings remain exact."""
    if isinstance(value, float):
        return round(value, 9) or 0.0
    if isinstance(value, list):
        return [canonical(v) for v in value]
    if isinstance(value, dict):
        return {k: canonical(v) for k, v in value.items()}
    return value


def fingerprint(folder):
    digest = sha256()
    for path in sorted(folder.glob("*.json")):
        trace = canonical(json.loads(path.read_bytes()))
        line = json.dumps([path.name, trace], sort_keys=True, allow_nan=False)
        digest.update((line + "\n").encode())
    return digest.hexdigest()


def verify_traces(split):
    expected = json.loads(MANIFEST.read_bytes())[split]
    if fingerprint(BUILD / split) != expected:
        raise ValueError(f"{split} reporting traces differ from the published audit")
