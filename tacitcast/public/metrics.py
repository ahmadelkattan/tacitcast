"""Local implementation of Tang et al., Appendix H.2. The official scorer is private."""

import numpy as np


def score(samples, target, *, cap=True):
    x, y = np.asarray(samples, float), np.asarray(target, float)
    if (
        x.ndim != 2
        or not x.size
        or y.shape != (x.shape[1],)
        or not np.isfinite(x).all()
        or not np.isfinite(y).all()
    ):
        raise ValueError("Expected finite paths × horizon and one nonempty target")
    scale = np.abs(y).mean()
    if not scale:
        raise ValueError("Undefined scale for a zero target")
    error = x.mean(axis=0) - y
    # Sum_{i<j}(x[j]-x[i]) after sorting. The empirical denominator is S^2.
    n = len(x)
    spread = (2 * np.arange(n) + 1 - n) @ np.sort(x, axis=0) / n**2
    raw = {
        "sMAE": np.abs(error).mean(),
        "sRMSE": np.sqrt((error**2).mean()),
        "sCRPS": (np.abs(x - y).mean(axis=0) - spread).mean(),
    }
    return {k: min(float(v / scale), 5.0 if cap else np.inf) for k, v in raw.items()}


def paired(history, baseline, arm):
    """Paired mean reduction. Keep a sampled group's full task weight on each draw."""
    groups = {}
    for h, base, test in zip(history, baseline, arm, strict=True):
        groups.setdefault(tuple(h), []).append(base - test)
    sizes = np.array([len(g) for g in groups.values()])
    totals = np.array([sum(g) for g in groups.values()])
    draws = np.random.default_rng(1731).integers(len(groups), size=(10000, len(groups)))
    differences = totals[draws].sum(1) / sizes[draws].sum(1)
    return {
        "groups": len(groups),
        "gain": float(totals.sum() / sizes.sum()),
        "interval": np.quantile(differences, [0.025, 0.975]).tolist(),
        "equal_history_gain": float((totals / sizes).mean()),
    }
