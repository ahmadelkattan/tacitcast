"""Paired comparisons of losses pooled at each weekly forecast origin."""

import numpy as np


def _weekly(loss):
    values = np.asarray(loss, dtype=float)
    if values.ndim != 1 or len(values) < 2 or not np.isfinite(values).all():
        raise ValueError("Expected at least two finite weekly losses per method")
    return values


def dm(a, b, lag=0):
    """One-step Diebold–Mariano statistic and two-sided Student p-value.

    Positive means higher loss for a. At horizon one the Harvey–Leybourne–
    Newbold correction is sqrt((n - 1) / n). A positive lag adds Bartlett
    autocovariances for a sensitivity check, keeping the horizon at one.
    """
    from scipy.stats import t

    delta = _weekly(a) - _weekly(b)
    n = len(delta)
    if not isinstance(lag, (int, np.integer)) or not 0 <= lag < n:
        raise ValueError("lag must be an integer from zero through n - 1")
    if np.ptp(delta) == 0:
        # Deterministic cases by convention. No variance to estimate.
        return (0.0, 1.0) if delta[0] == 0 else (float(np.copysign(np.inf, delta[0])), 0.0)

    centered = delta - delta.mean()
    variance = centered @ centered / n
    for k in range(1, lag + 1):
        weight = 1 - k / (lag + 1)
        variance += 2 * weight * (centered[k:] @ centered[:-k]) / n
    statistic = delta.mean() * np.sqrt((n - 1) / variance)
    return float(statistic), float(2 * t.sf(abs(statistic), df=n - 1))


def mcs(losses, alpha=0.1, block=4, draws=4999, seed=1729):
    """Hansen–Lunde–Nason model confidence set with the range statistic.

    Pass one aligned vector per method. Resample circular blocks of origins
    jointly across methods and center the differences under equal predictive
    ability. Return surviving labels in sorted order, including ties.
    """
    names = sorted(losses)
    if not names or not 0 < alpha < 1:
        raise ValueError("Supply at least one method and 0 < alpha < 1")
    matrix = np.column_stack([_weekly(losses[name]) for name in names])
    n, methods = matrix.shape
    if methods == 1:
        return names
    if not isinstance(block, (int, np.integer)) or not 1 <= block < n:
        raise ValueError("block must be a positive integer shorter than the sample")
    if not isinstance(draws, (int, np.integer)) or draws < 1:
        raise ValueError("draws must be a positive integer")

    rng = np.random.default_rng(seed)
    starts = rng.integers(n, size=(draws, (n + block - 1) // block))
    indices = ((starts[:, :, None] + np.arange(block)) % n).reshape(draws, -1)[:, :n]

    # One column per unordered pair. Neither the studentization nor the
    # resampled differences change as other methods leave the set.
    i, j = np.triu_indices(methods, 1)
    differences = matrix[:, i] - matrix[:, j]
    means = differences.mean(axis=0)
    centered = differences - means
    centered[:, np.ptp(differences, axis=0) == 0] = 0
    # Gather one pair at a time to bound memory as the field grows.
    null = np.column_stack([pair[indices].mean(axis=1) for pair in centered.T])
    se = np.sqrt(np.mean(null**2, axis=0))
    observed = np.divide(means, se, out=np.zeros_like(means), where=se > 0)
    # A constant nonzero difference dominates its zero-width null.
    fixed = (se == 0) & (means != 0)
    observed[fixed] = np.copysign(np.inf, means[fixed])
    null = np.divide(np.abs(null), se, out=np.zeros_like(null), where=se > 0)

    alive = np.ones(methods, dtype=bool)
    while alive.sum() > 1:
        pairs = alive[i] & alive[j]
        worst = np.argmax(np.where(pairs, abs(observed), -np.inf))
        test = abs(observed[worst])
        exceedances = np.count_nonzero(null[:, pairs].max(axis=1) >= test)
        if (exceedances + 1) / (draws + 1) >= alpha:
            break
        # The higher-loss member of the maximizing pair has maximal signed t.
        loser = i[worst] if observed[worst] > 0 else j[worst]
        alive[loser] = False
    return [name for name, keep in zip(names, alive) if keep]
