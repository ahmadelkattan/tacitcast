"""Several weeks ahead by day, store and product, from one Sunday snapshot.

A plain rule sets each store and product's normal rate from recent orders. A
report never sets a size. It says where and when to read one off the orders:

* a temporary event's days are rescaled to normal in the history the rule
  learns from, so the rate returns to normal when the event ends;
* a lasting change rescales the days before it, so the new level is kept;
* a shop that is shut tells nothing about its normal rate, so those days are
  left out.

forecast.predict is the earlier one-week worker and stays as released.
"""

from dataclasses import dataclass, field

import numpy as np

from facts import PLANT, Fact, as_of
from forecast import LEVEL, Contradiction, _check, scope
from history import History

SHORT = 7  # latest days of a temporary event that size it going forward
SETTLED = 28  # latest days of a lasting change that size it
LIMITS = (0.25, 4.0)  # a weekly ratio outside this is too thin to rescale
UP = ("promotion", "borrowed_demand")
RULES = ("calendar", "adaptive", "short", "blend")


@dataclass(frozen=True)
class Rule:
    """A plain forecasting rule.

    calendar: the trimmed mean of 26 calendar-adjusted weeks, as forecast.predict.
    adaptive: calendar with the short response from evaluator.measure.adaptive.
    short: the calendar-adjusted mean of the latest weeks.
    blend: calendar moved a share of the way to short.

    decay is the part of a rule's move away from calendar that is kept for each
    further week ahead. At 1 the same rate is used for every week.

    A trimmed mean resists odd weeks but reads low on skewed orders. level
    scales every shop's 26-week rate so that each depot's total for each
    product equals its plain mean. The released rules leave it off.
    """

    name: str = "calendar"
    weeks: int = 4
    share: float = 1.0
    decay: float = 1.0
    level: bool = False

    def __post_init__(self):
        if self.name not in RULES:
            raise ValueError("Unknown rule")
        if not 1 <= self.weeks <= LEVEL or not 0 <= self.share <= 1 or not 0 <= self.decay <= 1:
            raise ValueError("Invalid memory, share or decay")


CALENDAR = Rule("calendar")
ADAPTIVE = Rule("adaptive")
ADJUSTED4 = Rule("short", 4)


@dataclass(frozen=True)
class Outlook:
    snapshot: History
    stores: np.ndarray  # day ahead × store × product, expected cases
    conflicts: dict[str, str]
    withdrawn: tuple[Fact, ...] = ()
    direct_ids: dict = field(default_factory=dict)
    history_ids: dict = field(default_factory=dict)

    @property
    def depots(self):
        return self.snapshot.by_depot(self.stores)

    @property
    def week(self):
        """The first week's store totals, comparable with forecast.predict."""
        return self.stores[:7].sum(0)


def calendar(h, weeks=1, holiday=None):
    """forecast._calendar continued past the first week.

    holiday flags the days ahead. Public holidays are on the calendar long
    before they arrive. Without it, only the snapshot's own week is flagged.
    """
    n = h.n
    ahead = np.zeros(7 * weeks, bool)
    ahead[:7] = h.holiday[n:]
    if holiday is not None:
        ahead = np.asarray(holiday, bool)
        if ahead.shape != (7 * weeks,) or not np.array_equal(ahead[:7], h.holiday[n:]):
            raise ValueError("Holiday flags must cover the horizon and match the snapshot")
    flags = np.r_[h.holiday[:n], ahead]
    total = h.orders.sum(axis=(1, 2)).astype(float)
    ratios = []
    for t in np.flatnonzero(flags[:n]):
        peers = t + np.array([-14, -7, 7, 14])
        peers = peers[(0 <= peers) & (peers < n)]
        peers = peers[~flags[peers]]
        if len(peers):
            ratios.append(total[t] / max(total[peers].mean(), 1))
    multiplier = np.mean(ratios) if ratios else 1.0
    lift = np.where(flags, multiplier, 1)
    weekday = (total / lift[:n]).reshape(-1, 7).mean(0)
    weights = np.resize(weekday / max(weekday.mean(), 1), n + 7 * weeks) * lift

    past = min(52, n // 7)
    wk = h.orders[-past * 7 :].reshape(past, 7, len(h.customers), -1).sum(axis=1)
    daily = h.by_depot(wk) / weights[:n][-past * 7 :].reshape(past, 7).sum(1)[:, None, None]
    shape = np.median(daily / np.maximum(daily.mean(0), 1), axis=1)
    time = np.arange(-past, weeks) / 52
    design = np.column_stack(
        (np.ones_like(time), time, np.cos(2 * np.pi * time), np.sin(2 * np.pi * time))
    )
    x = design[:past]
    beta = np.linalg.solve(x.T @ x + np.diag([0, 0.3, 0.1, 0.1]), x.T @ shape)
    seasonal = np.maximum(0.1, design @ beta)
    exposure = weights[:, None] * np.ones((1, len(h.skus)))
    exposure[-7 * (past + weeks) :] *= seasonal.repeat(7, axis=0)
    return exposure, multiplier


def _trimmed(samples):
    """Mean of each column after dropping 15% from each tail of its finite values."""
    count = np.isfinite(samples).sum(0)
    trim = np.rint(0.15 * count).astype(int)
    ordered = np.sort(samples, axis=0)  # NaN sorts last
    rank = np.arange(len(samples)).reshape(-1, *([1] * (samples.ndim - 1)))
    keep = (rank >= trim) & (rank < count - trim)
    total = np.where(keep, ordered, 0).sum(0)
    return np.divide(total, keep.sum(0), out=np.full(total.shape, np.nan), where=keep.any(0))


def _weekly(clean, exposure, n, weeks):
    """Cases and exposure by week, counting only the days that were kept."""
    days = clean[n - weeks * 7 : n]
    kept = np.isfinite(days)
    shape = (weeks, 7, *days.shape[1:])
    cases = np.where(kept, days, 0).reshape(shape).sum(1)
    weight = (kept * exposure[n - weeks * 7 : n, None, :]).reshape(shape).sum(1)
    return cases, weight


def _level(rule, h, clean, exposure):
    """Each store and product's rate per unit of exposure, and the calendar rule's."""
    n = h.n
    cases, weight = _weekly(clean, exposure, n, LEVEL)
    samples = np.divide(cases, weight, out=np.full(cases.shape, np.nan), where=weight > 0)
    long = _trimmed(samples)
    empty = ~np.isfinite(long)
    if empty.any():
        # Nothing recent was kept. Use every earlier day that was.
        older = clean[: n - LEVEL * 7]
        kept = np.isfinite(older)
        total = np.where(kept, older, 0).sum(0)
        scale = (kept * exposure[: n - LEVEL * 7, None, :]).sum(0)
        long = np.where(empty, total / np.maximum(scale, 1), long)
    if rule.level:
        top, bottom = cases.sum(0), weight.sum(0)
        plain = np.divide(top, bottom, out=long.copy(), where=bottom > 0)
        depot = np.array([list(h.depots).index(x) for x in h.regions])
        trimmed = h.by_depot(long)
        ratio = np.divide(h.by_depot(plain), trimmed, out=np.ones(trimmed.shape), where=trimmed > 0)
        long = np.where(trimmed[depot] > 0, long * ratio[depot], plain)
    if rule.name == "calendar":
        return long, long
    if rule.name == "adaptive":
        rate = long.copy()
        recent = clean[n - 28 : n]
        kept = np.isfinite(recent)
        y = np.where(kept, recent, 0)
        x = kept * exposure[n - 28 : n, None, :]
        for group in np.unique(h.storage):
            mask = h.storage == group
            change = np.ones(len(h.customers))
            for days, share in ((7, 0.4), (28, 0.6)):
                actual = y[-days:, :, mask].sum(axis=(0, 2))
                expected = (x[-days:, :, mask].sum(axis=0) * long[:, mask]).sum(1)
                gap = actual - expected
                # Shrink noise-sized deviations before treating them as a new level.
                signal = np.sign(gap) * np.maximum(0, abs(gap) - 2 * np.sqrt(expected))
                change += share * signal / np.maximum(expected, 1)
            rate[:, mask] *= np.maximum(0, change[:, None])
        return rate, long
    top, bottom = cases[-rule.weeks :].sum(0), weight[-rule.weeks :].sum(0)
    short = np.where(bottom > 0, top / np.maximum(bottom, 1e-12), long)
    if rule.name == "short":
        return short, long
    return long + rule.share * (short - long), long


def _context(h, facts, exposure, lift, ahead, recover):
    """History with reported days set aside, and multipliers for the days ahead."""
    n = h.n
    days = np.r_[h.days[:n], h.days[n - 1] + np.arange(1, ahead + 1)]
    clean = h.orders.astype(float)
    factor = np.ones((ahead, *h.orders.shape[1:]))
    taken = np.zeros_like(h.orders, bool)
    claimed = np.zeros_like(factor, bool)
    withdrawn, conflicts, direct_ids, history_ids = [], {}, {}, {}
    candidates = [f for f in facts if f.start <= str(days[-1])]
    if len({f.id for f in candidates}) != len(candidates):
        raise ValueError("Duplicate fact ID")
    for f in sorted(candidates, key=lambda a: (-a.confidence, a.learned, a.id)):
        if f.fact_type in PLANT:
            conflicts[f.id] = "Plant reports belong to the plan"
            continue
        try:
            stores, products = scope(h, f)
            active = days >= np.datetime64(f.start)
            if f.end:
                active &= days <= np.datetime64(f.end)
            if f.weekdays:
                active &= np.isin(np.arange(len(days)) % 7, f.weekdays)
            seen = np.flatnonzero(active[:n])
            rate = None
            if len(seen) and f.fact_type != "closure":
                prior = np.arange(max(0, seen[0] - 28), seen[0])
                if len(prior) < 7:
                    raise ValueError("Insufficient pre-event orders")
                base = h.orders[np.ix_(prior, stores, products)].sum(axis=(0, 1))
                rate = base / exposure[np.ix_(prior, products)].sum(0)

            def actual(index, stores=stores, products=products):
                return float(h.orders[np.ix_(index, stores, products)].sum())

            def ratio(index, rate=rate, products=products, actual=actual):
                expected = (rate * exposure[np.ix_(index, products)].sum(0)).sum()
                return actual(index) / max(1.0, expected)

            observed = None
            if len(seen):
                observed = actual(seen) if f.fact_type == "closure" else ratio(seen)
            _check(f, observed)
        except ValueError as exc:
            if isinstance(exc, Contradiction):
                withdrawn.append(f.withdraw(h.cutoff))
            conflicts[f.id] = str(exc)
            continue

        up = f.fact_type in UP or (f.fact_type == "lasting_change" and f.direction == "up")
        if f.fact_type == "lasting_change" and f.direction is None:
            up = observed is not None and observed > 1

        def bound(value, up=up):
            return max(1.0, value) if up else min(1.0, value)

        lasting = f.fact_type == "lasting_change"
        past, future = active[:n], active[n:]
        ix = np.ix_(future, stores, products)
        free = ~claimed[ix]
        forward = not (lasting and recover)
        if forward and not free.all():
            conflicts[f.id] = "Overlapping demand assertions"
            if not free.any():
                continue

        if f.fact_type == "closure":
            size = 0.0
        elif len(seen):
            size = bound(ratio(seen[-(SETTLED if lasting else SHORT) :]))
        elif f.fact_type == "promotion":
            size = max(1.0, lift)  # the company's own holiday lift, as forecast.predict
        else:
            size = 1.0  # known ahead, with nothing yet to size it from
        if forward:
            claimed[ix] = True
            factor[ix] = np.where(free, factor[ix] * size, factor[ix])

        if lasting and recover:
            # Keep the new level. Rescale what came before it, never what follows.
            if len(seen):
                block = np.ix_(np.arange(seen[0]), stores, products)
                clean[block] *= size
        elif len(seen):
            block = np.ix_(seen, stores, products)
            open_ = ~taken[block]
            if recover and f.fact_type != "closure":
                # Set each event week aside at its own observed size.
                scale = np.full(len(seen), np.nan)
                for week in np.unique(seen // 7):
                    index = seen[seen // 7 == week]
                    own = bound(ratio(index))
                    if LIMITS[0] <= own <= LIMITS[1]:
                        scale[seen // 7 == week] = 1 / own
                clean[block] = np.where(open_, clean[block] * scale[:, None, None], clean[block])
            else:
                clean[block] = np.where(open_, np.nan, clean[block])
            taken[block] = True

        used = past[-LEVEL * 7 :].any() or (lasting and recover and len(seen) > 0)
        for depot in np.unique(h.regions[stores]):
            for sku in h.skus[products]:
                key = depot, sku
                inside = free[:, h.regions[stores] == depot, :][:, :, h.skus[products] == sku]
                if forward and future.any() and inside.any():
                    direct_ids.setdefault(key, []).append(f.id)
                if used:
                    history_ids.setdefault(key, []).append(f.id)
    return clean, factor, conflicts, tuple(withdrawn), direct_ids, history_ids


def outlook(
    h: History, facts=(), *, rule=CALENDAR, weeks=1, holiday=None, recover=True, fitted=None
):
    """Expected cases for each of the next 7 × weeks days.

    recover=False leaves every reported day out of the history, as
    forecast.predict does, instead of rescaling it. fitted passes one
    calendar(h, weeks, holiday) to several calls on the same snapshot.
    """
    if h.n < LEVEL * 7 or len(h.days) != h.n + 7:
        raise ValueError("Need 26 completed weeks and the next week's calendar")
    exposure, lift = calendar(h, weeks, holiday) if fitted is None else fitted
    if exposure.shape != (h.n + 7 * weeks, len(h.skus)):
        raise ValueError("The calendar does not cover the horizon")
    clean, factor, conflicts, withdrawn, direct_ids, history_ids = _context(
        h, as_of(facts, h.cutoff), exposure, lift, 7 * weeks, recover
    )
    level, long = _level(rule, h, clean, exposure)
    if rule.decay < 1:
        kept = rule.decay ** (np.arange(7 * weeks) // 7)
        level = long + kept[:, None, None] * (level - long)
    stores = level * exposure[h.n :, None, :] * factor
    return Outlook(h, stores, conflicts, withdrawn, direct_ids, history_ids)
