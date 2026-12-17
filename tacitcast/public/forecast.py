"""Single-series forecasting. Apply the company's numerical primitives to sample paths."""

import re
from datetime import datetime

import numpy as np

from facts import StatedChange
from routes import apply_change, apply_limit, apply_stated, mask_history

PATHS = 100
PERIOD = {"1 hour": 24, "1 day": 7, "1 minute": 60, "5 minutes": 12, "1 second": 60}


def _base(values, task, method, seed):
    rng = np.random.default_rng(seed)
    horizon = len(task.future)
    clean = values[np.isfinite(values)]
    if not len(clean):
        raise ValueError("No history available")
    if callable(method):
        return method(values, horizon)
    if method == "naive":
        # Appendix G. Do not invent a first difference across a gap.
        increments = np.diff(values)
        valid = increments[np.isfinite(increments)]
        steps = rng.choice(valid if len(valid) else [0.0], size=(PATHS, horizon))
        return clean[-1] + steps.cumsum(axis=1)
    if method != "seasonal":
        raise ValueError("Unknown base model")
    # Sample whole aligned cycles with replacement. Keep the clock through missing data.
    period = min(PERIOD[task.frequency], len(values))
    cycles = values[-(len(values) // period) * period :].reshape(-1, period)
    choice = rng.integers(len(cycles), size=(PATHS, (horizon + period - 1) // period))
    samples = cycles[choice].reshape(PATHS, -1)[:, :horizon]
    for phase in range(min(period, horizon)):
        pool = cycles[:, phase]
        pool = pool[np.isfinite(pool)]
        part = samples[:, phase::period]
        part[~np.isfinite(part)] = np.median(pool if len(pool) else clean)
    return samples


def _window(stamps, fact):
    start, stop = fact.bounds()
    return np.array([start <= t < stop for t in stamps])


# A date alone can denote a weather observation or structural break. Require the
# quoted window itself to describe a distortion before suppressing observations.
EXCEPTION = re.compile(
    r"\b(anomal\w*|outage|unreliable|spike|noise|noisy|corrupt\w*|glitch|malfunction\w*|"
    r"error[s]?|bug|maintenance|fault\w*|temporary|closure|closed|deadline|"
    r"higher than normal|lower than normal|ren+ovation|shutdown)\b",
    re.IGNORECASE,
)


def forecast(task, result, method="naive", *, seed=1731):
    """Return paths and applied, traceable facts. Same seed and missingness rule in every arm."""
    past = tuple(map(datetime.fromisoformat, task.past))
    future = tuple(map(datetime.fromisoformat, task.future))
    history = np.array(task.history, float)
    texts = {s.id: s.text for s in result.sources}
    masked = np.zeros(len(history), bool)
    applied, direct = [], []
    for fact in result.facts:
        fact.check(texts)
        if fact.route == "mask":
            if not any(EXCEPTION.search(field.quote) for field in fact.fields()):
                continue
            use = _window(past, fact)
            if (use & ~masked & np.isfinite(history)).any() and (
                ~use & ~masked & np.isfinite(history)
            ).any():
                masked |= use
                applied.append(fact)
        else:
            direct.append(fact)
    history = mask_history(history, masked)
    samples = _base(history, task, method, seed)
    claimed = np.zeros(len(future), bool)
    for fact in direct:
        use = _window(future, fact)
        if not use.any() or (claimed & use).any():
            continue
        if fact.route == "limit":
            samples = apply_limit(samples, use, lower=0, upper=0)
        elif fact.route == "share":
            # "20% of" differs from "down by 20%". Only the former uses a level ratio.
            samples = apply_change(samples, use, factor=fact.magnitude() / 100)
        else:
            change = StatedChange(
                value=fact.magnitude(),
                unit="factor" if fact.route == "factor" else "percent",
                direction="down"
                if fact.route == "down" or (fact.route == "factor" and fact.magnitude() < 1)
                else "up",
                quote=fact.effect.quote,
            )
            samples = apply_stated(samples, use, change)
        claimed |= use
        applied.append(fact)
    if not np.isfinite(samples).all():
        raise ValueError("Nonfinite paths")
    return samples, applied


def _repair(history, masked, period, repair):
    """Drop a censored prefix and fill other gaps by interpolation or clock phase."""
    if repair not in ("phase", "linear"):
        raise ValueError("Invalid history fill rule")
    if not masked.any():
        return history
    x = mask_history(history, masked)
    finite = np.isfinite(x)
    if not finite.any():
        raise ValueError("No unaffected history")
    first = int(np.argmax(finite))
    out = x.copy()
    # Do not let a fill become a donor. An unobserved phase uses linear interpolation.
    index = np.arange(len(x))
    for i in np.flatnonzero(masked & (index >= first)):
        donors = x[finite & ((index - i) % period == 0)]
        out[i] = (
            np.median(donors)
            if repair == "phase" and len(donors)
            else np.interp(i, index[finite], x[finite])
        )
    return out[first:]


def _prepare(task, effects, sources, repair):
    from dataclasses import asdict

    from effects import check, resolve

    texts = {s.id: s.text for s in sources}
    if len(texts) != len(sources):
        raise ValueError("Duplicate source IDs")
    h = np.array(task.history, float)
    masked = np.zeros(len(h), bool)
    used = masked.copy()
    audit = []
    future = []
    for e in effects:
        entry = {"effect": asdict(e), "status": "pending"}
        audit.append(entry)
        try:
            check(e, texts, frequency=task.frequency)
            if e.kind != "correction":
                future.append((e, entry))
                continue
            select = resolve(e.window, task.past, task.past[-1])
            if e.shape == "drift":
                # Never restart an accumulated error after a gap, overlap or clipped start.
                ids = np.flatnonzero(select)
                if (
                    not len(ids)
                    or datetime.fromisoformat(e.window.start)
                    != datetime.fromisoformat(task.past[ids[0]])
                    or not (np.diff(ids) == 1).all()
                    or (select & (used | ~np.isfinite(h))).any()
                ):
                    raise ValueError("Drift needs an intact interval from its observed start")
            if e.shape == "zeros":
                select &= h == 0
            select &= ~used & np.isfinite(h)
            if not select.any() or not (np.isfinite(h) & ~masked & ~select).any():
                raise ValueError("Empty, overlapping or exhaustive historical window")
            if e.shape == "drift":
                sign = 1 if e.direction == "up" else -1
                h[select] -= sign * e.value * np.arange(1, 1 + int(select.sum()))
            else:
                masked |= select
            used |= select
            entry.update(status="applied", steps=np.flatnonzero(select).tolist())
        except (ValueError, OverflowError) as exc:
            entry.update(status="rejected", reason=str(exc))
    clean = _repair(h, masked, PERIOD[task.frequency], repair)
    return clean, mask_history(h, masked), future, audit


def forecast_effects(task, effects, sources, method, trust, *, seed=1731, repair="linear"):
    """V2. Only a detached Task, checked sources, base and design-frozen trust.

    A source may supply timing separately. Apply stated claims first, then
    historical analogs, then guesses. The first accepted claim owns each step.
    """
    from dataclasses import replace

    from effects import adjust, resolve

    clean, history, future, audit = _prepare(task, effects, sources, repair)
    samples = _base(clean, task, method, seed)
    if (
        samples.ndim != 2
        or not samples.size
        or samples.shape[1] != len(task.future)
        or not np.isfinite(samples).all()
    ):
        raise ValueError("Incomplete base forecast")
    claimed = np.zeros(len(task.future), bool)
    order = {"stated": 0, "history": 1, "guess": 2}
    for e, entry in sorted(future, key=lambda pair: order[pair[0].tier]):
        try:
            use = resolve(e.window, task.future, task.past[-1])
            if e.shape == "impulse" and use.any():
                use[np.argmax(use) + 1 :] = False
            if (use & claimed).any():
                raise ValueError("Overlapping forecast claims")
            if not use.any():
                raise ValueError("Outside horizon")
            if e.tier == "history":
                donors = resolve(e.reference, task.past, task.past[-1]) & np.isfinite(history)
                if not donors.any():
                    raise ValueError("No valid analog")
                e = replace(e, value=float(history[donors].mean()))
                entry.update(donors=np.flatnonzero(donors).tolist(), computed=e.value)
            weight = trust.get(e.kind, 0.0) if e.tier == "guess" else None
            if e.tier == "guess":
                entry["trust"] = weight
                if not weight:
                    raise ValueError("No design support")
            scale = float(np.nanstd(history))
            if e.unit == "direction":
                entry["computed"] = scale
            samples = adjust(samples, use, e, trust=weight, scale=scale)
            claimed |= use
            entry.update(status="applied", steps=np.flatnonzero(use).tolist())
        except (ValueError, OverflowError) as exc:
            entry.update(status="rejected", reason=str(exc))
    return samples, audit
