"""Pure numerical routes for one series, sample paths or a company tensor.

Inputs use NumPy broadcasting. Masks must be boolean and True means affected.
The caller resolves authority, scope and knowledge time before using these.
"""

import numpy as np

from facts import StatedChange


def _inputs(values, mask):
    array = np.asarray(values, dtype=float)
    selected = np.asarray(mask)
    if selected.dtype != np.bool_:
        raise ValueError("Use a boolean mask")
    return array, np.broadcast_to(selected, array.shape)


def _parameter(value, shape):
    parameter = np.asarray(value, dtype=float)
    if not np.isfinite(parameter).all():
        raise ValueError("Expected finite route parameters")
    return np.broadcast_to(parameter, shape)


def mask_history(values, mask):
    array, selected = _inputs(values, mask)
    return np.where(selected, np.nan, array)


def apply_limit(values, mask, *, lower=None, upper=None):
    array, selected = _inputs(values, mask)
    if lower is None and upper is None:
        raise ValueError("Supply at least one limit")
    lo = _parameter(lower, array.shape) if lower is not None else -np.inf
    hi = _parameter(upper, array.shape) if upper is not None else np.inf
    if np.any(lo > hi):
        raise ValueError("Inconsistent limits")
    return np.where(selected, np.clip(array, lo, hi), array)


def apply_change(values, mask, *, factor=1.0, offset=0.0):
    array, selected = _inputs(values, mask)
    scaled = array * _parameter(factor, array.shape) + _parameter(offset, array.shape)
    return np.where(selected, scaled, array)


def apply_stated(values, mask, change: StatedChange):
    """Percent is in percentage units. A downward factor of 2 or 0.5 means half."""
    if not isinstance(change, StatedChange):
        raise TypeError("Supply an attributed change")
    signed = change.value if change.direction == "up" else -change.value
    if change.unit == "absolute":
        return apply_change(values, mask, offset=signed)
    if change.unit == "percent":
        return apply_change(
            values, mask, factor=relative_factor("percent", change.value, change.direction)
        )
    factor = change.value
    if change.direction == "down" and factor > 1:
        factor = 1 / factor
    return apply_change(values, mask, factor=factor)


def relative_factor(unit, value, direction=None):
    """Share is percent OF the profile. Percent is a change BY that amount."""
    if unit == "share":
        return value / 100
    if unit == "percent" and direction in ("up", "down"):
        return 1 + (value if direction == "up" else -value) / 100
    if unit == "factor":
        return value
    raise ValueError("Invalid relative effect")
