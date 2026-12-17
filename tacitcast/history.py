"""Time boundary for the numeric worker. Only calendar and issued plans extend ahead."""

from dataclasses import dataclass, fields
from datetime import date, timedelta

import numpy as np
import pandas as pd


def sunday(day):
    cutoff = date.fromisoformat(day)
    if cutoff.weekday() != 6 or cutoff.isoformat() != day:
        raise ValueError("Expected a Sunday close (YYYY-MM-DD)")
    return cutoff


@dataclass(frozen=True)
class History:
    customers: np.ndarray
    regions: np.ndarray  # one depot per store
    depots: np.ndarray
    skus: np.ndarray
    storage: np.ndarray
    shortage: np.ndarray
    leftover: np.ndarray
    days: np.ndarray  # operating days plus up to seven known calendar dates
    holiday: np.ndarray
    planned: np.ndarray  # regular plan by day and product, issued Sunday before the week
    orders: np.ndarray  # through cutoff, day × store × product
    made: np.ndarray
    stock: np.ndarray  # day × site × product, Central first
    unfilled: np.ndarray

    def __post_init__(self):
        # A NumPy slice can expose its full parent through .base. Nothing given
        # to a third-party forecaster may share memory with the outcome archive.
        for field in fields(self):
            values = np.array(getattr(self, field.name), copy=True)
            values.setflags(write=False)
            object.__setattr__(self, field.name, values)

    @property
    def n(self):
        return len(self.orders)

    @property
    def cutoff(self):
        return str(self.days[self.n - 1])

    def through(self, n):
        """Expose a prefix of completed weeks and the next issued schedule only."""
        if n % 7 or not 0 < n <= self.n or n + 7 > len(self.planned):
            raise ValueError("Missing complete weeks or next week's issued plan")
        return History(
            self.customers,
            self.regions,
            self.depots,
            self.skus,
            self.storage,
            self.shortage,
            self.leftover,
            self.days[: n + 7],
            self.holiday[: n + 7],
            self.planned[: n + 7],
            self.orders[:n],
            self.made[:n],
            self.stock[:n],
            self.unfilled[:n],
        )

    def by_depot(self, values):
        """Sum the store axis of (..., store, product)."""
        return np.stack(
            [values[..., self.regions == d, :].sum(axis=-2) for d in self.depots], axis=-2
        )


def history(tables, cutoff: str, *, next_week=True) -> History:
    """Load dated observations only through cutoff. No fitted features here.

    For a backtest load once through the last scored close, then pass through(n)
    to the worker. The separate schedule must be issued on the preceding Sunday.
    """
    close = sunday(cutoff)
    horizon = (close + timedelta(days=7 if next_week else 0)).isoformat()
    cal = tables["calendar"]
    cal = cal.loc[cal.date <= horizon].sort_values("date")
    if not cal.holiday.isin([0, 1]).all():
        raise ValueError("Holiday flags must be zero or one")
    days = cal.date.to_numpy(dtype="datetime64[D]")
    if (
        len(days) == 0
        or len(days) % 7
        or str(days[-1]) != horizon
        or not np.all(np.diff(days) == np.timedelta64(1, "D"))
    ):
        raise ValueError("Expected a continuous calendar of complete weeks")
    n = len(days) - (7 if next_week else 0)
    if n < 7:
        raise ValueError("No complete observations")
    stores, items = tables["customers"], tables["items"]
    customers, regions = stores.customer.to_numpy(), stores.depot.to_numpy()
    depots, skus = np.asarray(stores.depot.unique()), items.sku.to_numpy()
    sites = ["Central", *depots]
    if len(set(customers)) != len(customers) or len(set(skus)) != len(skus):
        raise ValueError("Master keys must be unique")

    if any(
        (items[field] <= 0).any() or not np.isfinite(items[field]).all()
        for field in ("stockout_cost", "leftover_cost")
    ):
        raise ValueError("Item costs must be positive and finite")

    def quantities(values):
        if not pd.api.types.is_integer_dtype(values) or values.isna().any() or (values < 0).any():
            raise ValueError("Expected whole nonnegative cases")
        return values.to_numpy(dtype=np.int64)

    def index(values, keys):
        pos = pd.Index(keys).get_indexer(values)
        if (pos < 0).any():
            raise ValueError("Unknown date, customer, site or product")
        return pos

    def positions(frame, count):
        return index(frame.date.to_numpy(dtype="datetime64[D]"), days[:count]), index(
            frame.sku, skus
        )

    # Absent ticket lines mean zero on a complete operating day. Requested cases
    # already include every unfilled case. Adding it again would double count.
    raw = tables["orders"]
    tickets = raw.loc[raw.date <= cutoff]
    t, k = positions(tickets, n)
    if len(np.unique(t)) != n:
        raise ValueError("A full sales day is absent. Confirm the export before forecasting")
    c = index(tickets.customer, customers)
    if not np.all(regions[c] == tickets.depot.to_numpy()) or (tickets.cases < 0).any():
        raise ValueError("Invalid ticket")
    orders = np.zeros((n, len(customers), len(skus)), dtype=int)
    np.add.at(orders, (t, c, k), quantities(tickets.cases))

    raw = tables["stock"]
    ledger = raw.loc[raw.date <= cutoff]
    t, k = positions(ledger, n)
    site = index(ledger.site, sites)
    stock = np.full((n, len(sites), len(skus)), -1, dtype=int)
    unfilled = np.full_like(stock, -1)
    stock[t, site, k] = quantities(ledger.cases)
    unfilled[t, site, k] = quantities(ledger.unfilled)
    if len(ledger) != stock.size or (stock < 0).any() or (unfilled < 0).any():
        raise ValueError("Incomplete or invalid closing ledger")

    def matrix(frame, count, field):
        t, k = positions(frame, count)
        out = np.full((count, len(skus)), -1, dtype=int)
        out[t, k] = quantities(frame[field])
        if len(frame) != out.size or (out < 0).any():
            raise ValueError(f"Missing, duplicate or invalid {field} in production")
        return out

    raw = tables["production"]
    made = matrix(raw.loc[raw.date <= cutoff], n, "cases")
    raw = tables["production_plan"]
    schedule = raw.loc[(raw.issued <= cutoff) & (raw.date <= horizon)]
    planned = matrix(schedule, len(days), "planned_cases")
    issue_days = schedule.issued.to_numpy(dtype="datetime64[D]")
    expected = days[(positions(schedule, len(days))[0] // 7) * 7] - np.timedelta64(1, "D")
    if not np.array_equal(issue_days, expected):
        raise ValueError("Only schedules issued on the preceding Sunday are supported")
    out = History(
        customers,
        regions,
        depots,
        skus,
        items.storage.to_numpy(),
        items.stockout_cost.to_numpy(),
        items.leftover_cost.to_numpy(),
        days,
        cal.holiday.to_numpy(bool),
        planned,
        orders,
        made,
        stock,
        unfilled[:, 1:],
    )
    if (out.unfilled > out.by_depot(orders)).any():
        raise ValueError("Unfilled orders exceed requested cases, check the sales feed")
    return out
