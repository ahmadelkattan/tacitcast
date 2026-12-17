"""Forecast inputs only. No imports of the benchmark loader."""

import json
from pathlib import Path

from loop.extract import letter
from loop.search import Index
from loop.types import Series, Source

BUILD = Path("build/loop")
POLICY = Path(__file__).with_name("policies.json")


def corpus():
    return Index(
        Source(k, v) for k, v in json.loads((BUILD / "pool.json").read_text()).items()
    )


def cases(split, pool=None):
    rows = json.loads((BUILD / (split + ".json")).read_text())
    for item in rows:
        s = item["series"]
        for k in ("past", "future", "history"):
            s[k] = tuple(s[k])
        if pool:
            src = tuple(pool.by_id[k] for k in item["sources"])
        else:
            src = tuple(Source(letter(i), v) for i, v in enumerate(item["sources"]))
        yield Series(**s), src
