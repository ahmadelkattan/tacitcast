"""Generate operational exports and a separate, write-only answer key."""

import argparse
from pathlib import Path

from company.design import DEFAULT_SETTINGS, configuration
from company.exports import publish
from company.scenarios import write_answers
from company.simulation import simulate


def build(root=Path("."), seed=None, settings=DEFAULT_SETTINGS):
    cfg = configuration(seed, settings)
    seed = cfg["seed"]
    simulation = simulate(cfg, seed)
    publish(root / "data", cfg, simulation)
    write_answers(root / "truth", cfg, simulation)
    return seed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--settings", type=Path, default=DEFAULT_SETTINGS)
    args = parser.parse_args()
    used = build(args.root, args.seed, args.settings)
    print(f"Built {args.root / 'data'} and {args.root / 'truth'} with seed {used}")
