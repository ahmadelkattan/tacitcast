"""Small forecast-tool agent, inspired by Liu et al., Appendix D.1.

The adjustment language is deliberately loop-free. No Python evaluation, file
paths, imports, callbacks or access to the evaluator from a program.
"""

import numpy as np

from .direct import inputs

TOOL = """You have access to a TimesFM 2.5 forecasting tool. Read the history and any supporting evidence. Call it for the full future horizon. Choose the most useful additional reference from the tool: "recent" for recent values, "phase" for aligned historical seasonal averages, or "tails" for base quantile bands. Return {"call":"forecast","reference":"phase"} with your choice."""
PROGRAM = """You have called the forecast tool. Review its mean vector and extra reference. Write a short adjustment program to improve the probabilistic forecast. Use the context's causal implications, exact clock, historical distortions and applicable level changes. Preserve good baseline predictions. Return {"program":[]} to keep the forecast or emit up to 32 instructions, each [op,start,end,value]. Zero-based forecast indices, BOTH endpoints inclusive. Numbers only after op. Ops applied in sequence to ALL paths within the interval:
"mul" multiplies by a factor (e.g. 0.3 for 30% of usual), "add" shifts by an amount, "set" sets all paths to a level (0 for a stop), "center" shifts the mean to a value, "ramp" shifts the mean progressively to a final level, "floor" raises small values to a bound, "cap" caps at a bound, "spread" scales deviations about the step mean, "lag" copies historical values from a positive integer lag, cycling them. For example {"program":[["mul",2,3,2],["floor",0,23,0]]}. Never invent unprovided evidence. The forecast mean already reflects the historical series. Avoid repeating a change already reflected in that forecast."""


def execute(paths, history, program):
    """Bounded interpreter. Reject the entire program if any instruction fails."""
    x = np.array(paths, float, copy=True)
    if x.ndim != 2 or not x.size or not np.isfinite(x).all():
        raise ValueError("Invalid forecast")
    if not isinstance(program, list) or len(program) > 32:
        raise ValueError("Invalid program")
    for line in program:
        if not isinstance(line, list) or len(line) != 4:
            raise ValueError("Invalid instruction")
        op, i, j, v = line
        if (
            type(i) is not int
            or type(j) is not int
            or not 0 <= i <= j < x.shape[1]
            or type(v) not in (int, float)
            or not abs(v) < 1e50
        ):
            raise ValueError("Invalid argument")
        y = x[:, i : j + 1]
        if op == "mul":
            y *= v
        elif op == "add":
            y += v
        elif op == "set":
            y[:] = v
        elif op == "center":
            y += v - y.mean(0)
        elif op == "ramp":
            y += (v - y[:, -1].mean()) * np.arange(1, j - i + 2) / (j - i + 1)
        elif op == "floor":
            np.maximum(y, v, out=y)
        elif op == "cap":
            np.minimum(y, v, out=y)
        elif op == "spread" and v >= 0:
            y += (v - 1) * (y - y.mean(0))
        elif op == "lag" and type(v) is int and 0 < v <= len(history):
            y[:] = np.asarray(history)[-v + np.arange(i, j + 1) % v]
        else:
            raise ValueError("Unknown operation or invalid parameter")
        if not (np.abs(y) < 1e100).all():
            raise ValueError("Invalid result")
    return x


REVIEW = (
    PROGRAM
    + """ You may revise your first program ONCE. The preview rows are [index, time, base mean, edited mean]. Audit dates, interval ends, relative sizes, signs, stated constraints and baseline plausibility. Apply each temporary change only at the named times. If there is no relevant new information or the first program damages the forecast, prefer the unmodified forecast. Return the complete program to apply to the ORIGINAL forecast, even when keeping your first answer."""
)


def predict(task, sources, client, method, *, review=False):
    from ..forecast import PERIOD

    data = inputs(task, sources)
    call = client.request("tool", TOOL, data, tokens=120)
    n = len(task.future)
    x = method(task.history, n)
    choice = call.get("reference")
    if call.get("call") != "forecast" or choice not in ("phase", "recent", "tails"):
        return x, {"call": call, "fallback": "invalid call"}
    history = np.array(task.history)
    if choice == "phase":
        period = min(len(history), PERIOD[task.frequency])
        cycles = history[-(len(history) // period) * period :].reshape(-1, period)
        extra = np.resize(cycles.mean(0), n)
    elif choice == "tails":
        extra = np.quantile(x, [0.1, 0.9], axis=0)
    else:
        extra = history[-n:]
    data["forecast"] = {"mean": x.mean(0).round(6).tolist(), choice: extra.round(6).tolist()}
    program = client.request("agent", PROGRAM, data, tokens=5000).get("program")
    audit = {"call": call, "program": program, "fallback": None}
    try:
        edited = execute(x, history, program)
    except ValueError as exc:
        audit["fallback"] = str(exc)
        edited = x
    if not review:
        return edited, audit
    data["first_program"] = program
    data["error"] = audit["fallback"]
    data["preview"] = [
        [i, t, round(float(a), 6), round(float(b), 6)]
        for i, (t, a, b) in enumerate(zip(task.future, x.mean(0), edited.mean(0), strict=True))
    ]
    revised = client.request("review", REVIEW, data, tokens=3500).get("program")
    audit.update(first=program, first_error=audit["fallback"], program=revised, fallback=None)
    try:
        return execute(x, history, revised), audit
    except ValueError as exc:
        audit["fallback"] = str(exc)
        return x, audit
