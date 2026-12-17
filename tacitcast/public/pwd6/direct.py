"""Evidence-matched numerical revision control. No search and no adjudication."""

from dataclasses import asdict

import numpy as np

PROMPT = """Revise a baseline forecast directly from these filings and this exchange. The question is not evidence.
Filings may conflict or be irrelevant. Keep the forecast when unsure. Output JSON {"edits":[]}.
Each edit replaces the median over a non-overlapping run of forecast ticks. Give integer start (zero based),
integer end (exclusive), and exactly one of level (absolute median) or factor (multiply baseline median).
Use only finite numbers. Give at most eight edits. No narrative."""


def apply(base, row):
    edits = row.get("edits")
    if not isinstance(edits, list) or len(edits) > 8:
        return base, False
    result = base.copy()
    taken = set()
    for e in edits:
        if not isinstance(e, dict):
            return base, False
        a, b = e.get("start"), e.get("end")
        if (
            type(a) is not int
            or type(b) is not int
            or not 0 <= a < b <= base.shape[1]
            or taken.intersection(range(a, b))
        ):
            return base, False
        if ("factor" in e) == ("level" in e):
            return base, False
        v = e.get("level", e.get("factor"))
        if type(v) not in (int, float) or not -1e12 <= v <= 1e12:
            return base, False
        center = np.median(base[:, a:b], axis=0)
        new = v if "level" in e else v * center
        result[:, a:b] += new - center
        taken.update(range(a, b))
    return result, True


def revise(tape, t, base, notes, chat):
    data = {
        "entity": t.entity,
        "variable": t.variable,
        "clock": t.future,
        "history": list(zip(t.past, [float(x) if np.isfinite(x) else None for x in t.history])),
        "median": np.median(base, axis=0).tolist(),
        "filings": [{k: v for k, v in asdict(n).items() if v not in (None, "")} for n in notes],
        "question": chat["question"]["question"],
        "answer": chat["words"],
    }
    row, key = tape.request("direct", PROMPT, data, tokens=500)
    paths, ok = apply(base, row)
    return paths, {"id": key, "valid": ok, "edits": row.get("edits")}
