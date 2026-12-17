"""The planner works in whole cases. Ration each product independently."""

from typing import NamedTuple

import numpy as np
import pandas as pd

from forecast import Forecast


def ration(requested, available):
    """Proportional allocation with largest remainders, stable depot tie-break."""
    q = np.asarray(requested)
    cap = np.asarray(available)
    if (
        q.ndim != 2
        or cap.shape != (q.shape[1],)
        or not np.issubdtype(q.dtype, np.integer)
        or not np.issubdtype(cap.dtype, np.integer)
        or (q < 0).any()
        or (cap < 0).any()
    ):
        raise ValueError("Expected whole nonnegative cases by depot × SKU and supply by SKU")
    # Do the quota products in Python integers. Even a small weekly order can
    # overflow its input dtype (e.g. 300 cases times an int16 cap of 299).
    issued = q.copy()
    for k in range(q.shape[1]):
        amounts = [int(x) for x in q[:, k]]
        total, limit = sum(amounts), int(cap[k])
        if total <= limit:
            continue
        parts = [divmod(x * limit, total) for x in amounts]
        base = [x for x, _ in parts]
        priority = sorted(range(len(parts)), key=lambda i: -parts[i][1])
        for i in priority[: limit - sum(base)]:
            base[i] += 1
        issued[:, k] = base
    return issued


class Quantities(NamedTuple):
    demand: np.ndarray
    lower: np.ndarray
    upper: np.ndarray
    buffer: np.ndarray
    requested: np.ndarray
    available: np.ndarray
    releases: np.ndarray


def quantities(prediction: Forecast) -> Quantities:
    """Shared calculation for reviewed proposals and accept-all comparisons."""
    h = prediction.snapshot
    demand = prediction.depots
    scale = np.sqrt(np.maximum(demand, 1))
    quantiles = h.shortage / (h.shortage + h.leftover)
    low, high = np.quantile(prediction.residuals, [0.1, 0.9])
    buffer = np.maximum(0, np.quantile(prediction.residuals, quantiles) * scale)
    stock = h.stock[-1, 1:]
    requested = np.maximum(0, np.rint(demand + buffer - stock)).astype(int)
    available = np.floor(prediction.available).astype(int)
    releases = ration(requested, available)
    return Quantities(
        demand,
        np.maximum(0, demand + low * scale),
        np.maximum(0, demand + high * scale),
        buffer,
        requested,
        available,
        releases,
    )


def plan(prediction: Forecast) -> pd.DataFrame:
    """One row per depot and product, in cases, before planner review."""
    h = prediction.snapshot
    demand, lower, upper, buffer, requested, available, releases = quantities(prediction)
    stock = h.stock[-1, 1:]
    index = pd.MultiIndex.from_product([h.depots, h.skus], names=["depot", "sku"])
    return pd.DataFrame(
        {
            "date": str(h.days[h.n]),
            "depot_rank": np.repeat(np.arange(len(h.depots)), len(h.skus)),
            "forecast": demand.ravel(),
            "lower": lower.ravel(),
            "upper": upper.ravel(),
            "buffer": buffer.ravel(),
            "stock": stock.ravel(),
            "requested": requested.ravel(),
            "central_available": np.tile(available, len(h.depots)),
            "proposed": releases.ravel(),
            "cases": releases.ravel(),
            "covered": [prediction.covered.get(key, []) for key in index],
            "direct_ids": [prediction.direct_ids.get(key, []) for key in index],
            "history_ids": [prediction.history_ids.get(key, []) for key in index],
        },
        index=index,
    ).reset_index()


def valid_reason(text):
    return isinstance(text, str) and bool(text.strip()) and len(text.splitlines()) == 1


def record_action(proposal, review, *, fallback=None):
    """Apply a planner review. None means ignored, with an explicit replacement plan.

    The original proposal, each requested edit and the rationed result survive
    together. A reviewer's 'before' guards against applying an edit twice.
    """
    rows = proposal.set_index(["depot", "sku"]).copy()
    if not rows.index.is_unique:
        raise ValueError("Duplicate depot and product")
    if "action" in rows or rows.date.nunique() != 1:
        raise ValueError("Review one new weekly proposal at a time")
    rows["why"] = ""
    if review is None:
        action = "ignored"
        if fallback is None:
            rows["cases"] = pd.NA
        else:
            replacement = fallback.set_index(["depot", "sku"])
            if (
                not replacement.index.is_unique
                or not replacement.index.symmetric_difference(rows.index).empty
                or "date" not in replacement
                or replacement.date.isna().any()
                or not replacement.date.eq(rows.date.iloc[0]).all()
            ):
                raise ValueError("Replacement must match the week, depots and products")
            rows["cases"] = replacement.cases
    else:
        edits = review["edits"]
        if not isinstance(review["accepted"], bool) or review["accepted"] == bool(edits):
            raise ValueError("Accept the plan or supply edits with reasons")
        action = "accepted" if review["accepted"] else "edited"
        for edit in edits:
            key = edit["depot"], edit["sku"]
            if (
                key not in rows.index
                or rows.at[key, "cases"] != edit["before"]
                or rows.at[key, "why"]
            ):
                raise ValueError("Unknown, stale or repeated edit")
            why = edit.get("why")
            if (
                not valid_reason(why)
                or type(edit["cases"]) is not int
                or edit["cases"] < 0
                or edit["cases"] == edit["before"]
            ):
                raise ValueError("Supply nonnegative whole cases and a one-line reason")
            rows.at[key, "cases"] = edit["cases"]
            rows.at[key, "why"] = why.strip()
    rows["action"] = action
    rows["review_cases"] = rows.cases
    if action != "ignored" or fallback is not None:
        depots = rows.sort_values("depot_rank").index.get_level_values("depot").unique()
        products = rows.index.get_level_values("sku").unique()
        ordered = pd.MultiIndex.from_product([depots, products])
        requested = rows.cases.reindex(ordered).to_numpy().reshape(len(depots), -1)
        available = rows.central_available.groupby(level="sku").first().loc[products].to_numpy()
        rows["cases"] = pd.Series(ration(requested, available).ravel(), index=ordered)
    return rows.reset_index()


def daily_profile(prediction: Forecast, facts=(), *, calendar=None):
    """Recover the dated shape behind an issued forecast, preserving its weekly total.

    Pass the same as-of ledger (including withdrawals) as at issue. A standalone
    statistical method with no ledger inherits the common weekday profile.
    """
    from facts import as_of
    from forecast import _calendar, _effects

    h = prediction.snapshot
    exposure, lift = _calendar(h) if calendar is None else calendar
    weights = exposure[-7:, None, :]
    if facts or prediction.direct_ids or prediction.history_ids:
        visible = as_of(facts, h.cutoff)
        effects = _effects(h, visible, exposure, lift)
        if effects[6:8] != (prediction.direct_ids, prediction.history_ids):
            raise ValueError("Use the same visible ledger as the issued forecast")
        weights = weights * effects[2]
    total = weights.sum(0)
    if np.any((total == 0) & (prediction.stores > 0)):
        raise ValueError("Day profile conflicts with the issued forecast")
    return weights / np.where(total > 0, total, 1) * prediction.stores


def allocate(request, limit):
    """Batched ration for bounded company quantities (..., destinations, SKU)."""
    request, limit = np.asarray(request), np.asarray(limit)
    if (
        request.ndim < 2
        or request.shape[:-2] + request.shape[-1:] != limit.shape
        or any(x.dtype.kind != "i" or np.any(x < 0) for x in (request, limit))
    ):
        raise ValueError("Expected matched nonnegative signed case counts")
    request = request.astype(np.int64, copy=False)
    # Fall back to the Python-integer reference before totals or quota
    # products can overflow. The fast path covers ordinary company volumes.
    bound = max(request.shape[-2], int(limit.max(initial=0)), 1)
    if int(request.max(initial=0)) > np.iinfo(np.int64).max // bound:
        out = np.empty_like(request)
        for ix in np.ndindex(request.shape[:-2]):
            out[ix] = ration(request[ix], limit[ix])
        return out
    total = request.sum(-2, keepdims=True)
    if np.all(total <= limit[..., None, :]):
        return request.copy()
    cap = np.minimum(total, limit[..., None, :])
    base, rem = np.divmod(request * cap, np.maximum(1, total))
    rank = (-rem).argsort(axis=-2, kind="stable").argsort(axis=-2)
    return base + (rank < cap - base.sum(-2, keepdims=True))


class Outlets:
    """Map the stable company master to stock pools, independently of any incidents."""

    def __init__(self, h, job="Daily"):
        if job not in ("Daily", "Weekly", "Van", "Accounts"):
            raise ValueError("Unknown replenishment job")
        self.job = job
        groups, depots, vans = [], [], []
        for i, d in enumerate(h.depots):
            ids = np.flatnonzero(h.regions == d)
            # The first seven local codes are supermarkets. The rest are independents.
            ids = ids[np.argsort(h.customers[ids])]
            if job in ("Daily", "Weekly"):
                parts = [ids]
            elif job == "Van":
                parts = [ids[:7], ids[7:]]
                vans.append(len(groups) + 1)
            else:
                parts = [*np.split(ids[:7], 7), ids[7:]]
            groups.extend(parts)
            depots.extend([i] * len(parts))
        self.vans = np.array(vans, dtype=int)
        self.depot = np.array(depots)
        self.first = np.r_[0, np.cumsum([len(x) for x in groups])[:-1]]
        self.order = np.concatenate(groups)
        self.starts = np.unique(self.depot, return_index=True)[1]
        self.capacity = (
            np.ceil(
                np.quantile(self.group(h.orders[:364])[:, self.vans].sum(-1), 0.95, axis=0)
            ).astype(int)
            if vans
            else None
        )

    def group(self, stores):
        return np.add.reduceat(stores[..., self.order, :], self.first, axis=-2)

    def rollup(self, values):
        return np.add.reduceat(values, self.starts, axis=-2)

    def opening(self, h):
        shares = self.group(h.orders[-28:].sum(0))
        result = np.empty_like(shares)
        for i, stock in enumerate(h.stock[-1, 1:]):
            ix = self.depot == i
            y = shares[ix]
            y[:, y.sum(0) == 0] = 1
            base, rem = np.divmod(y * stock, y.sum(0))
            ranks = (-rem).argsort(axis=0, kind="stable").argsort(axis=0)
            result[ix] = base + (ranks < stock - base.sum(0))
        return result

    def targets(self, mean, service):
        """Whole order-up-to levels before looking at today's output or requests."""
        target = np.rint(mean + np.maximum(service, 0) * np.sqrt(mean)).astype(int)
        if self.capacity is not None:
            v = target[..., self.vans, :]
            cap = np.broadcast_to(self.capacity, v.shape[:-1])
            target[..., self.vans, :] = allocate(v[..., None], cap[..., None])[..., 0]
        return target


class DailyErrors:
    """Sixteen past Calendar weeks only. Update after all seven days close."""

    def __init__(self, h, outlets):
        from forecast import CALIBRATION, predict

        self.outlets = outlets
        self.errors = []
        self.n = h.n - CALIBRATION * 7
        self.shape = (7, *h.orders.shape[1:])
        if h.n < (26 + CALIBRATION) * 7:
            raise ValueError("Need completed calibration weeks")
        for t in range(h.n - 7 * CALIBRATION, h.n, 7):
            base = predict(h.through(t), residuals=np.empty(0))
            self.close(daily_profile(base), h.orders[t : t + 7])

    def close(self, forecast_days, actual_days):
        if (
            forecast_days.shape != self.shape
            or actual_days.shape != self.shape
            or not np.isfinite(forecast_days).all()
            or (forecast_days < 0).any()
            or actual_days.dtype.kind != "i"
            or (actual_days < 0).any()
        ):
            raise ValueError("Calibration requires a complete matched week")
        mean = self.outlets.group(forecast_days)
        error = (self.outlets.group(actual_days) - mean) / np.sqrt(np.maximum(mean, 1))
        self.errors = [*self.errors[-15:], error.ravel()]
        self.n += 7

    def service(self, h):
        if h.n != self.n:
            raise ValueError("Calibration does not end at issue")
        return np.quantile(self.errors, h.shortage / (h.shortage + h.leftover))


class Flows(NamedTuple):
    sent: np.ndarray
    loaded: np.ndarray
    lost: np.ndarray
    returns: np.ndarray
    expired: np.ndarray
    kept: np.ndarray


class Inventory:
    """One or more independent paths. Bucket zero is the last saleable day.

    The first location is Central. Stock moves oldest first, retaining its
    production age. Call issue before today's demand and close after service.
    """

    def __init__(self, h, outlets, paths=1, life=7):
        if life < 1:
            raise ValueError("Need positive commercial life")
        self.outlets = outlets
        self.chilled = h.storage == "chilled"
        start = np.vstack((h.stock[-1, 0], outlets.opening(h)))
        self.bins = np.zeros((paths, *start.shape, life), dtype=np.int64)
        self.bins[..., -1] = start
        self.n = h.n
        self.open_day = False
        self.limit = None
        self.pending = None

    @property
    def stock(self):
        return self.bins.sum(-1)

    def approve(self, output, target=None):
        """Cap the week's releases against own carried Central balance and projected output."""
        if self.open_day or self.n % 7 or self.limit is not None:
            raise ValueError("Approve only once at Sunday close")
        if (
            output.shape != self.bins[:, 0, :, 0].shape
            or not np.isfinite(output).all()
            or (output < 0).any()
        ):
            raise ValueError("Invalid production projection")
        if (target is not None) != (self.outlets.job == "Weekly"):
            raise ValueError("Only weekly releases need a weekly target")
        if target is not None and (
            target.shape != self.bins[:, 1:, :, 0].shape
            or target.dtype.kind != "i"
            or np.any(target < 0)
        ):
            raise ValueError("Supply whole nonnegative weekly targets")
        stock = self.stock
        self.limit = stock[:, 0] + np.floor(output).astype(int)
        if target is not None:
            self.pending = allocate(np.maximum(target - stock[:, 1:], 0), self.limit)

    def issue(self, production, target=None, *, ship=True):
        """Release before tickets arrive. Returns local intake and cases available for sale."""
        if self.open_day or self.limit is None or ((target is None) != (self.pending is not None)):
            raise ValueError("Match target and timing to approval")
        # One row serves every path. A row per path lets each make its own schedule.
        if (
            production.shape not in (self.limit.shape, self.limit.shape[1:])
            or production.dtype.kind != "i"
            or np.any(production < 0)
        ):
            raise ValueError("Supply whole cases of today's production")
        if target is not None and (
            target.shape != self.bins[:, 1:, :, 0].shape
            or target.dtype.kind != "i"
            or np.any(target < 0)
        ):
            raise ValueError("Supply whole nonnegative daily targets")
        if self.outlets.capacity is not None and np.any(
            target[:, self.outlets.vans].sum(-1) > self.outlets.capacity
        ):
            raise ValueError("Load exceeds route capacity")
        central = self.bins[:, 0]
        local = self.bins[:, 1:]
        central[..., -1] += production
        on_hand = local.sum(-1)
        need = self.pending if target is None else np.maximum(target - on_hand, 0)
        sent = (
            allocate(need, np.minimum(self.limit, central.sum(-1))) if ship else np.zeros_like(need)
        )
        self.limit -= sent.sum(1)
        if self.pending is not None:
            self.pending -= sent

        # Intersect each destination's interval with consecutive age buckets.
        # Rotate the first destination daily so it does not always get the oldest lots.
        offset = self.n % sent.shape[1]
        ends = np.roll(sent, -offset, axis=1).cumsum(1)
        before = central.cumsum(-1) - central
        through = np.clip(ends[..., None] - before[:, None], 0, central[:, None])
        central -= through[:, -1]
        through[:, 1:] -= through[:, :-1]
        local += np.roll(through, offset, axis=1)
        loaded = on_hand + sent
        vans = self.outlets.vans
        if vans.size:
            loaded[:, vans] = np.minimum(loaded[:, vans], target[:, vans])
        self.open_day = True
        self.sent, self.loaded = sent, loaded
        return sent.copy(), loaded.copy()

    def close(self, orders, *, receipt=None):
        if (
            not self.open_day
            or orders.shape != self.loaded.shape[1:]
            or orders.dtype.kind != "i"
            or np.any(orders < 0)
        ):
            raise ValueError("Expected whole requests for the open day")
        if receipt is not None:
            if (
                receipt.shape not in (self.limit.shape, self.limit.shape[1:])
                or receipt.dtype.kind != "i"
                or np.any(receipt < 0)
            ):
                raise ValueError("Invalid close-of-day receipt")
            # No backfilling. Today counts as the first day of commercial life.
            self.bins[:, 0, :, -1] += receipt
        sold = np.minimum(self.loaded, orders)
        returns = np.zeros_like(sold)
        vans = self.outlets.vans
        returns[:, vans] = self.loaded[:, vans] - sold[:, vans]
        local = self.bins[:, 1:]
        remaining = local.cumsum(-1) - sold[..., None]
        np.clip(remaining, 0, local, out=local)
        expired = self.bins[..., 0] * self.chilled
        # Ambient stock never expires. Carry its oldest balance through the roll.
        ambient = self.bins[..., 0] - expired
        self.bins[..., :-1] = self.bins[..., 1:]
        self.bins[..., -1] = 0
        self.bins[..., 0] += ambient
        self.n += 1
        self.open_day = False
        if self.n % 7 == 0:
            self.limit = self.pending = None
        return Flows(self.sent, self.loaded, orders - sold, returns, expired, self.stock)


def daily_plan(prediction, facts=()):
    """Operational depot worksheet from one issued Sunday forecast and the same ledger."""
    from facts import as_of
    from forecast import predict

    h = prediction.snapshot
    visible = as_of(facts, h.cutoff)
    if prediction.direct_ids or prediction.history_ids:
        refit = predict(h, visible, residuals=prediction.residuals)
        if not (
            np.array_equal(refit.stores, prediction.stores)
            and np.array_equal(refit.output, prediction.output)
        ):
            raise ValueError("Report contents do not reproduce the Sunday forecast")
    outlets = Outlets(h)
    days = outlets.group(daily_profile(prediction, visible))
    targets = outlets.targets(days, DailyErrors(h, outlets).service(h))
    index = pd.MultiIndex.from_product(
        [h.days[-7:].astype(str), h.depots, h.skus], names=["date", "depot", "sku"]
    )
    return pd.DataFrame(
        {"forecast": days.ravel(), "target": targets.ravel()}, index=index
    ).reset_index()
