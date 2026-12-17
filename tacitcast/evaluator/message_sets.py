"""Private readers. Never pass labels, pairs, seed or variant IDs into extraction."""

import json
from pathlib import Path

HERE = Path(__file__).parent
HELD_OUT = HERE / "held_out"
COUNTERFACTUAL = HERE / "counterfactuals"
HELD_SEEDS = (1731, 12001)
OTHER_WRITER = "google/gemini-2.5-flash-lite"


def read_held_out(seed):
    if seed not in HELD_SEEDS:
        raise ValueError("No held-out year for that seed")
    return json.loads((HELD_OUT / f"{seed}.json").read_text(encoding="utf-8"))


def read_pairs():
    return json.loads((COUNTERFACTUAL / "pairs.json").read_text(encoding="utf-8"))
