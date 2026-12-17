"""One week ahead at store × SKU. All fits take a Sunday snapshot."""

from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from facts import PLANT, Fact, as_of, company_effect
from history import History, history
from routes import apply_change, apply_limit, mask_history

CALIBRATION = 16  # prior, completed one-step forecasts
LEVEL = 26  # weeks
Model = Callable[[History], np.ndarray]


@dataclass(frozen=True)
class Forecast:
    snapshot: History
    stores: np.ndarray
    output: np.ndarray
    residuals: np.ndarray
    conflicts: dict[str, str]
    covered: dict[tuple[str, str], list[str]]
    withdrawn: tuple[Fact, ...] = ()
    direct_ids: dict = field(default_factory=dict)
    history_ids: dict = field(default_factory=dict)

    @property
    def depots(self):
        return self.snapshot.by_depot(self.stores)

    @property
    def available(self):
        return self.snapshot.stock[-1, 0] + self.output

    def store_rows(self):
        h = self.snapshot
        return pd.DataFrame(
            {
                "date": str(h.days[h.n]),
                "depot": np.repeat(h.regions, len(h.skus)),
                "customer": np.repeat(h.customers, len(h.skus)),
                "sku": np.tile(h.skus, len(h.customers)),
                "forecast": self.stores.ravel(),
            }
        )


def _calendar(h):
    """Fit common SKU exposure with weekday weights, a moving holiday and annual harmonics."""
    n = h.n
    total = h.orders.sum(axis=(1, 2)).astype(float)
    holiday = h.holiday[:n]
    # Compare each observed holiday day with nearby ordinary same weekdays.
    observed = np.flatnonzero(holiday)
    ratios = []
    for t in observed:
        peers = t + np.array([-14, -7, 7, 14])
        peers = peers[(0 <= peers) & (peers < n)]
        peers = peers[~holiday[peers]]
        if len(peers):
            ratios.append(total[t] / max(total[peers].mean(), 1))
    multiplier = np.mean(ratios) if ratios else 1.0
    lift = np.where(h.holiday, multiplier, 1)
    weekday = (total / lift[:n]).reshape(-1, 7).mean(0)
    weights = np.resize(weekday / max(weekday.mean(), 1), n + 7) * lift

    # Pool across depots with a median, so one abnormal depot has less leverage.
    weeks = min(52, n // 7)
    wk = h.orders[-weeks * 7 :].reshape(weeks, 7, len(h.customers), -1).sum(axis=1)
    daily = h.by_depot(wk) / weights[:n][-weeks * 7 :].reshape(weeks, 7).sum(1)[:, None, None]
    shape = np.median(daily / np.maximum(daily.mean(0), 1), axis=1)
    time = np.arange(-weeks, 1) / 52
    design = np.column_stack(
        (np.ones_like(time), time, np.cos(2 * np.pi * time), np.sin(2 * np.pi * time))
    )
    x = design[:-1]
    # Regularize the slope, especially with less than one annual cycle.
    beta = np.linalg.solve(x.T @ x + np.diag([0, 0.3, 0.1, 0.1]), x.T @ shape)
    seasonal = np.maximum(0.1, design @ beta)
    exposure = weights[:, None] * np.ones((1, len(h.skus)))
    exposure[-7 * (weeks + 1) :] *= seasonal.repeat(7, axis=0)
    return exposure, multiplier


def _trimmed(samples):
    trim = round(0.15 * len(samples))
    return np.sort(samples, axis=0)[trim : len(samples) - trim].mean(0)


def _level(h, exposure, exclude):
    """Estimate recent weekly rates after removing the tails and explained weeks."""
    weeks = h.orders[-LEVEL * 7 :].reshape(LEVEL, 7, len(h.customers), -1).sum(1)
    weights = exposure[h.n - LEVEL * 7 : h.n].reshape(LEVEL, 7, -1).sum(1)
    samples = weeks / weights[:, None, :]
    rate = _trimmed(samples)
    if exclude.any():
        excluded = exclude[-LEVEL * 7 :].reshape(LEVEL, 7, len(h.customers), -1).any(1)
        masked = mask_history(samples, excluded)
        for i, j in zip(*np.where(excluded.any(0))):
            column = masked[:, i, j]
            clean = column[~np.isnan(column)]
            if len(clean):
                rate[i, j] = _trimmed(clean)
            else:
                older = ~exclude[: -LEVEL * 7, i, j]
                total = h.orders[: -LEVEL * 7, i, j][older].sum()
                rate[i, j] = total / max(1, exposure[: h.n - LEVEL * 7, j][older].sum())
    return rate


def scope(h, fact):
    """Resolve labels strictly, so an unmapped scope cannot expand to all stores."""
    if fact.stage == "retail" and not (fact.customers or fact.depot or fact.all_customers):
        raise ValueError("Missing retail scope")
    if (
        set(fact.customers) - set(h.customers)
        or set(fact.products) - set(h.skus)
        or (fact.depot is not None and fact.depot not in h.depots)
        or (fact.storage is not None and fact.storage not in h.storage)
    ):
        raise ValueError("Unknown scope")
    stores = (
        np.isin(h.customers, fact.customers) if fact.customers else np.ones(len(h.customers), bool)
    )
    products = np.isin(h.skus, fact.products) if fact.products else np.ones(len(h.skus), bool)
    if fact.depot is not None:
        if fact.customers and (h.regions[stores] != fact.depot).any():
            raise ValueError("Customers outside the stated depot")
        stores &= h.regions == fact.depot
    if fact.storage is not None:
        if fact.products and (h.storage[products] != fact.storage).any():
            raise ValueError("Products outside the stated storage group")
        products &= h.storage == fact.storage
    if not stores.any() or not products.any():
        raise ValueError("Empty scope")
    return stores, products


def _evidence(h, fact, days, stores, products, exposure):
    """Return observed vs normal, or None for advance information."""
    seen = np.flatnonzero(days[: h.n])
    if not len(seen):
        return None
    if fact.stage == "plant":
        ix = np.ix_(seen, products)
        return h.made[ix].sum() / max(1, h.planned[ix].sum())
    actual = h.orders[np.ix_(seen, stores, products)].sum()
    if fact.fact_type == "closure":
        return float(actual)
    first = seen[0]
    prior = np.arange(max(0, first - 28), first)
    if len(prior) < 7:
        raise ValueError("Insufficient pre-event orders")
    base = h.orders[np.ix_(prior, stores, products)].sum(axis=(0, 1))
    rate = base / exposure[np.ix_(prior, products)].sum(0)
    expected = (rate * exposure[np.ix_(seen, products)].sum(0)).sum()
    return actual / max(1, expected)


class Contradiction(ValueError):
    """The data opposes a claim. Scope problems and overlaps can be revisited."""


def _check(fact, ratio):
    if ratio is None:
        return
    if fact.fact_type == "closure":
        if ratio > 0:
            raise Contradiction("Orders recorded during reported stop")
        return
    up = fact.fact_type in ("promotion", "borrowed_demand") or (
        fact.fact_type in PLANT | {"lasting_change"} and fact.direction == "up"
    )
    if fact.fact_type == "lasting_change" and fact.direction is None:
        up = ratio > 1
    signed = (ratio - 1) * (1 if up else -1)
    if signed < -0.05:
        raise Contradiction("Observed change opposes the stated direction")
    if signed <= 0.05:
        raise ValueError("Insufficient evidence of a change")


def _effects(h, facts, exposure, holiday_lift):
    """Censor exceptional history and form multipliers only over the stated scope."""
    excluded = np.zeros_like(h.orders, bool)
    down = np.zeros_like(h.made, bool)
    demand = np.ones((7, *h.orders.shape[1:]))
    capacity = np.full((7, len(h.skus)), np.nan)
    claimed = np.zeros_like(demand, dtype=bool)
    withdrawn = []
    conflicts, covered, direct_ids, history_ids = {}, {}, {}, {}
    candidates = [f for f in facts if f.start <= str(h.days[-1])]
    if len({f.id for f in candidates}) != len(candidates):
        raise ValueError("Duplicate fact ID")
    for f in sorted(candidates, key=lambda a: (-a.confidence, a.learned, a.id)):
        try:
            stores, products = scope(h, f)
            active = h.days >= np.datetime64(f.start)
            if f.end:
                active &= h.days <= np.datetime64(f.end)
            if f.weekdays:
                active &= np.isin(np.arange(len(h.days)) % 7, f.weekdays)
            observed = _evidence(h, f, active, stores, products, exposure)
            _check(f, observed)
            effect = company_effect(f, observed, holiday_lift=holiday_lift)
        except ValueError as exc:
            if isinstance(exc, Contradiction):
                withdrawn.append(f.withdraw(h.cutoff))
            conflicts[f.id] = str(exc)
            continue
        past, future = active[: h.n], active[h.n :]
        if f.stage == "plant":
            ix = np.ix_(future, products)
            if np.isfinite(capacity[ix]).any():
                conflicts[f.id] = "Overlapping capacity assertions"
                continue
            down[np.ix_(past, products)] = True
            if effect.value is not None:
                if effect.kind == "excursion":
                    # Let a disruption unwind over its last scheduled week.
                    remaining = (np.datetime64(effect.window.end) - h.days[h.n :][future]).astype(int)
                    weight = np.minimum(1, (remaining + 0.5) / 7)
                    capacity[ix] = 1 + (effect.value - 1) * weight[:, None]
                else:
                    capacity[ix] = effect.value
            elif effect.kind == "seasonal_change" and effect.direction == "up":
                # A new weekend shift can restore a typical weekday's run.
                regular = h.planned[h.n :, products]
                capacity[ix] = np.maximum(1, regular[:5].mean(0) / np.maximum(regular[future], 1))
            else:
                ratios = h.made[-28:, products] / np.maximum(h.planned[h.n - 28 : h.n, products], 1)
                capacity[ix] = np.quantile(ratios, 0.1 if f.direction == "down" else 0.9, axis=0)
        else:
            ix = np.ix_(future, stores, products)
            free = ~claimed[ix]
            if not free.all():
                conflicts[f.id] = "Overlapping demand assertions"
                if not free.any():
                    continue
            claimed[ix] = True
            excluded[np.ix_(past, stores, products)] = True
            # Apply the same signed-series primitives to the daily multipliers.
            # In this company only orders, calendar and stated physical limits
            # determine the numbers. A rep's guessed magnitude is never a fit.
            if effect.kind == "stop":
                demand[ix] = apply_limit(demand[ix], free, upper=0)
            elif effect.kind == "bounds":
                demand[ix] = apply_limit(demand[ix], free, upper=effect.upper)
            elif effect.value is not None:
                demand[ix] = apply_change(demand[ix], free, factor=effect.value)
        used_history = past[-14:].any() if f.stage == "plant" else past[-LEVEL * 7 :].any()
        for depot in np.unique(h.regions[stores]):
            for sku in h.skus[products]:
                key = depot, sku
                in_scope = (
                    f.stage == "plant"
                    or free[:, h.regions[stores] == depot, :][:, :, h.skus[products] == sku].any()
                )
                if future.any() and in_scope:
                    covered.setdefault(key, []).append(f.fact_type)
                    direct_ids.setdefault(key, []).append(f.id)
                if used_history:
                    history_ids.setdefault(key, []).append(f.id)
    return (
        excluded,
        down,
        demand,
        capacity,
        conflicts,
        covered,
        direct_ids,
        history_ids,
        tuple(withdrawn),
    )


def predict(h: History, facts=(), *, model: Model | None = None, residuals=None):
    """Optional model(snapshot) provides a standalone, context-free weekly challenger."""
    if h.n < LEVEL * 7 or len(h.days) != h.n + 7:
        raise ValueError("Need 26 completed weeks and the issued week ahead")
    if residuals is None and h.n < (LEVEL + CALIBRATION) * 7:
        raise ValueError("Need 42 completed weeks to fit the level and calibrate the plan")
    if model is not None and facts:
        raise ValueError("Challengers are evaluated without facts")
    exposure, lift = _calendar(h)
    mask, down, factors, capacity, conflicts, covered, direct_ids, history_ids, withdrawn = (
        _effects(h, as_of(facts, h.cutoff), exposure, lift)
    )
    if model is None:
        level = _level(h, exposure, mask)
        stores = level * (exposure[h.n :, None, :] * factors).sum(0)
    else:
        stores = np.asarray(model(h), dtype=float)
        if (
            stores.shape != h.orders.shape[1:]
            or (stores < 0).any()
            or not np.isfinite(stores).all()
        ):
            raise ValueError("Expected finite nonnegative store × product forecasts")
    valid = ~down[-14:]
    planned = h.planned[h.n - 14 : h.n]
    denominator = (planned * valid).sum(0)
    recent = np.divide(
        (h.made[-14:] * valid).sum(0), denominator, out=np.ones(len(h.skus)), where=denominator > 0
    )
    output = (h.planned[h.n :] * np.where(np.isnan(capacity), recent, capacity)).sum(0)
    if residuals is None:
        residuals = calibrate(h)
    return Forecast(
        h, stores, output, residuals, conflicts, covered, withdrawn, direct_ids, history_ids
    )


def calibrate(h):
    """Pool signed, variance-stabilized errors from past no-fact origins."""
    errors = []
    for n in range(h.n - 7 * CALIBRATION, h.n, 7):
        past = predict(h.through(n), residuals=np.empty(0))
        actual = h.by_depot(h.orders[n : n + 7].sum(0))
        errors.append((actual - past.depots) / np.sqrt(np.maximum(past.depots, 1)))
    return np.array(errors).ravel()


def forecast(tables, cutoff: str, facts: tuple[Fact, ...] = (), *, model: Model | None = None):
    """Issue a Monday–Sunday forecast after the named Sunday close."""
    return predict(history(tables, cutoff), as_of(facts, cutoff), model=model)
