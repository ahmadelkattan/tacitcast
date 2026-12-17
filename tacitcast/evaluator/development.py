"""Fixed open seeds. The central example is reported separately from the random draws."""

import tempfile
from pathlib import Path

from build import build
from company.design import configuration as draw
from evaluator import read_answers
from evaluator.perfect import indexed_facts
from sources import load_tables

DEV_SEEDS = (1731, *range(12001, 12017))


def configuration(seed):
    if seed not in DEV_SEEDS:
        raise ValueError("Development seeds only")
    return draw(seed)


def fixture(seed):
    """Build fresh operational exports and cross the evaluation boundary once."""
    if seed not in DEV_SEEDS:
        raise ValueError("Development seeds only")
    with tempfile.TemporaryDirectory() as path:
        root = Path(path)
        build(root, seed)
        said, reports = indexed_facts(root)
        planner, owned = indexed_facts(root, source="planner")
        oracle, actual = indexed_facts(root, oracle=True)
        return (
            load_tables(root / "data"),
            said,
            read_answers(root)["events"],
            planner,
            oracle,
            reports | owned | actual,
        )
