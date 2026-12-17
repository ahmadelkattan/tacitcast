"""Adapted from Williams et al., CiK DirectPrompt.make_prompt, and Dr-CiK G."""

import numpy as np

from ..forecast import _base

DRAWS = 25
MAX_ATTEMPTS = 32
PROMPT = """Predict a single continuation of a univariate time series. Use the background, constraints and scenario in context if given. The history is in chronological order on a regular clock. Predict one number for EACH successive timestamp from first through last inclusive, in the same units. Give your best realistic trajectory. Return {"forecast":[...]} with exactly horizon numbers in order, without timestamps, placeholders or explanations."""


def inputs(task, sources):
    return {
        "context": [s.text for s in sources],
        "frequency": task.frequency,
        "history_start": task.past[0],
        "history_end": task.past[-1],
        "history": [float(f"{v:.6g}") if np.isfinite(v) else None for v in task.history],
        "first": task.future[0],
        "last": task.future[-1],
        "horizon": len(task.future),
    }


DATED = """Forecast this time series in accordance with the supplied context. Use the background, constraints and scenario when present. History gives (timestamp, value) pairs. Provide a continuation at every requested timestamp in order. Return {"forecast":[...]} with one numeric value for each timestamp in the same order, no timestamps or commentary in the answer."""


def draw(task, sources, client, index, *, dated=False):
    n = len(task.future)
    data = inputs(task, sources)
    if dated:
        data = {
            "context": data["context"],
            "history": list(zip(task.past, data["history"], strict=True)),
            "timestamps": task.future,
            "horizon": n,
        }
    row = client.request(
        "dated" if dated else "direct",
        DATED if dated else PROMPT,
        data,
        temperature=1,
        draw=index,
        tokens=100 + 10 * n,
    ).get("forecast")
    if (
        isinstance(row, list)
        and len(row) == n
        and all(type(v) in (float, int) and abs(v) < 1e100 for v in row)
    ):
        return row
    return None


def predict(task, sources, client, *, dated=False):
    valid = []
    for i in range(MAX_ATTEMPTS):
        row = draw(task, sources, client, i, dated=dated)
        if row is not None:
            valid.append(row)
        if len(valid) == DRAWS:
            break
    paths = (
        np.asarray(valid, float)
        if valid
        else _base(np.asarray(task.history), task, "seasonal", 1731)
    )
    return paths, {"valid": len(valid), "attempts": i + 1, "fallback": not valid}
