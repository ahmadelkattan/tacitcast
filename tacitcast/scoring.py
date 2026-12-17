"""Outcomes are loaded after the plan. No feedback into the forecast."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from forecast import Forecast
from history import History, history
from plan import plan, ration, valid_reason


@dataclass(frozen=True)
class Score:
    stores: pd.DataFrame
    depots: pd.DataFrame
    supply: pd.DataFrame

    @property
    def cost(self):
        return float(self.depots.cost.sum())


def _errors(rows, actual):
    rows["actual"] = actual.ravel()
    rows["error"] = rows.forecast - rows.actual
    rows["absolute_error"] = rows.error.abs()


def score(prediction: Forecast, dispatch: pd.DataFrame, tables) -> Score:
    """Settle an independent week from its observed Sunday close, including lost requests."""
    h = prediction.snapshot
    monday, sunday = str(h.days[h.n]), str(h.days[-1])
    actuals = tables if isinstance(tables, History) else history(tables, sunday, next_week=False)
    if actuals.n < h.n + 7:
        raise ValueError("Missing complete outcomes")
    # Identical keys and dates do not ensure we are settling the same company.
    # Check only information already visible when this forecast was issued.
    prefix = actuals.through(h.n)
    if any(not np.array_equal(value, getattr(prefix, key)) for key, value in vars(h).items()):
        raise ValueError("Outcomes do not match the forecast snapshot")
    if "action" not in dispatch or dispatch.cases.isna().any():
        raise ValueError("Record an action and the releases used before scoring")
    keys = pd.MultiIndex.from_product([h.depots, h.skus], names=["depot", "sku"])
    rows = dispatch.set_index(["depot", "sku"]).reindex(keys).reset_index()
    if len(dispatch) != len(keys) or rows.date.isna().any() or not rows.date.eq(monday).all():
        raise ValueError("Expected one dispatch per depot and item for the forecast week")
    proposal = plan(prediction)
    fixed = proposal.columns.drop("cases")
    if not rows[fixed].equals(proposal[fixed]):
        raise ValueError("Action does not match the proposal from this forecast")
    action = rows.action.iloc[0]
    if action not in ("accepted", "edited", "ignored") or not rows.action.eq(action).all():
        raise ValueError("Expected one valid action per weekly plan")
    changed = rows.review_cases.ne(rows.proposed)
    if action == "accepted" and changed.any():
        raise ValueError("Accepted cases differ from the proposal")
    if action == "edited" and (
        not changed.any() or "why" not in rows or not rows.why[changed].map(valid_reason).all()
    ):
        raise ValueError("Each change needs a reason")
    approved = ration(
        rows.review_cases.to_numpy().reshape(len(h.depots), -1),
        np.floor(prediction.available).astype(int),
    )
    if not np.array_equal(rows.cases.to_numpy(), approved.ravel()):
        raise ValueError("Dispatch differs from the rationed review")
    week = slice(h.n, h.n + 7)
    demand = actuals.orders[week].sum(0)
    stores = prediction.store_rows()
    _errors(stores, demand)
    actual = h.by_depot(demand)
    rows["forecast"] = prediction.depots.ravel()
    _errors(rows, actual)
    rows["covered_80"] = rows.actual.between(rows.lower, rows.upper)
    rows["covered_buffer"] = rows.actual <= rows.forecast + rows.buffer
    releases = rows.cases.to_numpy().reshape(actual.shape)
    remaining, missed, local = execute(
        h, releases, actuals.made[week], h.by_depot(actuals.orders[week])
    )
    available = h.stock[-1, 0] + actuals.made[week].sum(0)
    rows["delivered"] = rows.cases - remaining.ravel()
    rows["short"] = missed.ravel()
    rows["left"] = local.ravel()
    rows["short_cost"] = rows.short * np.tile(h.shortage, len(h.depots))
    rows["left_cost"] = rows.left * np.tile(h.leftover, len(h.depots))
    rows["cost"] = rows.short_cost + rows.left_cost
    supply = pd.DataFrame(
        {
            "date": monday,
            "sku": h.skus,
            "forecast": prediction.available,
            "binding": rows.requested.to_numpy().reshape(actual.shape).sum(0)
            > np.floor(prediction.available),
        }
    )
    supply["review_binding"] = rows.review_cases.to_numpy().reshape(actual.shape).sum(0) > np.floor(
        prediction.available
    )
    _errors(supply, available)
    return Score(stores, rows, supply)


def execute(h, releases, production_days, order_days):
    """Settle an approved release. Daily orders here are already at depot level."""
    # The Monday decision fixes weekly quantities. Dispatch the outstanding
    # balance each day before picks. A later receipt cannot fill a lost order.
    remaining = releases.copy()
    central = h.stock[-1, 0].copy()
    local = h.stock[-1, 1:].copy()
    missed = np.zeros_like(local)
    for production, orders in zip(production_days, order_days, strict=True):
        central += production
        released = ration(remaining, central)
        central -= released.sum(0)
        remaining -= released
        local += released
        missed += np.maximum(orders - local, 0)
        local = np.maximum(0, local - orders)
    return remaining, missed, local
