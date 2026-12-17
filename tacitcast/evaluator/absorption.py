"""One change at a time around the PW2b policy. These probes cannot win selection."""

from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace

import numpy as np
import pandas as pd

from company.design import shift
from evaluator.development import DEV_SEEDS, configuration, fixture
from evaluator.measure import SAID, _forecasts
from facts import as_of
from forecast import _calendar, predict, scope
from plan import daily_profile, quantities, ration
from replay import _issue, origins, phase
from scoring import execute

SWITCHES = (
    "PW2b",
    "Daily",
    "Separate",
    "No buffer",
    "Carry",
    "Write off",
    "Calendar",
    "Adaptive",
)


def _reserve(h):
    """Partition opening stock exactly by recent ticket share, with stable ties."""
    stock = np.zeros_like(h.orders[0])
    for i, depot in enumerate(h.depots):
        ix = h.regions == depot
        y = h.orders[-28:, ix].sum(0)
        y[:, y.sum(0) == 0] = 1
        total = y.sum(0)
        base, remainder = np.divmod(y * h.stock[-1, i + 1], total)
        rank = (-remainder).argsort(axis=0, kind="stable").argsort(axis=0)
        stock[ix] = base + (rank < h.stock[-1, i + 1] - base.sum(0))
    return stock


def _settle(pred, q, made, daily, *, separate=False, carry=None, targets=None, zero=False):
    h = pred.snapshot
    central, local = (h.stock[-1, 0].copy(), h.stock[-1, 1:].copy()) if carry is None else carry
    mean = q.demand
    buffer = 0 if zero else q.buffer
    if separate:
        local = _reserve(h)
        region = np.array([list(h.depots).index(d) for d in h.regions])
        mean = pred.stores
        buffer = mean * (q.buffer / np.maximum(q.demand, 1))[region]
    limit = np.floor(central + pred.output).astype(int)

    def need(target):
        return np.maximum(0, np.rint(target - local)).astype(int)

    pending = ration(need(mean + buffer), limit)
    missed = np.zeros_like(local)
    for t, production in enumerate(made):
        if targets is not None:
            # Release up to the daily target against remaining projected supply.
            pending = ration(need(targets[t]), limit)
        central += production
        sent = ration(pending, central)
        limit -= sent.sum(0)
        central -= sent.sum(0)
        pending -= sent
        available = local + sent
        missed += np.maximum(daily[t] - available, 0)
        local = np.maximum(available - daily[t], 0)
    cost = missed * h.shortage + local * h.leftover
    return (h.by_depot(cost) if separate else cost), (central, local)


def diagnose(seed):
    tables, said, _, planner, oracle, labels = fixture(seed)
    carry, corrections, rows = {}, {"Planner": {}, SAID: {}}, []
    for h, pool, archive in origins(tables):
        monday = str(h.days[h.n])
        week = slice(h.n, h.n + 7)
        base = predict(h, residuals=pool)
        weekly = h.orders.reshape(-1, 7, *h.orders.shape[1:]).sum(1)
        challenger = _forecasts(h, base, weekly)["Adaptive"]
        calendar = _calendar(h)
        arms = {}
        for name, facts in (("Planner", planner), (SAID, said)):
            pred = _issue(h, facts, pool, corrections[name])
            visible = as_of((corrections[name].get(f.id, f) for f in facts), h.cutoff)
            q = quantities(pred)
            shape = h.by_depot(daily_profile(pred, visible, calendar=calendar))
            targets = shape + q.buffer * np.sqrt(shape / np.maximum(q.demand, 1))
            arms[name] = pred, q, targets

        made, tickets = archive.made[week], archive.orders[week]
        daily = h.by_depot(tickets)

        def legacy(q, write_off=False, h=h, made=made, daily=daily):
            _, missed, local = execute(h, q.releases, made, daily)
            price = np.where(h.storage == "chilled", h.shortage * 74 / 26, h.leftover)
            return missed * h.shortage + local * (price if write_off else h.leftover)

        costs = {}
        for name, (pred, q, targets) in arms.items():
            rolled, carry[name] = _settle(pred, q, made, daily, carry=carry.get(name))
            costs[name] = {
                "PW2b": legacy(q),
                "Daily": _settle(pred, q, made, daily, targets=targets)[0],
                "Separate": _settle(pred, q, made, tickets, separate=True)[0],
                "No buffer": _settle(pred, q, made, daily, zero=True)[0],
                "Carry": rolled,
                "Write off": legacy(q, True),
            }
        diff = {k: v - costs[SAID][k] for k, v in costs["Planner"].items()}
        for name, pred in (("Calendar", base), ("Adaptive", challenger)):
            costs["Planner"][name] = legacy(quantities(pred))
            diff[name] = costs["Planner"][name] - costs[SAID]["PW2b"]
        masks = {"Year": np.ones_like(diff["PW2b"], bool)}
        for f in oracle:
            if phase(f, monday):
                masks[labels[f.id]] = h.by_depot(np.outer(*scope(h, f))) > 0
        rows.append(
            dict(
                seed=seed,
                date=monday,
                event="Comparator",
                **{k: v.sum() for k, v in costs["Planner"].items()},
            )
        )
        for key, mask in masks.items():
            rows.append(
                dict(
                    seed=seed,
                    date=monday,
                    event=key,
                    **{k: v[mask].sum() for k, v in diff.items()},
                )
            )
    return pd.DataFrame(rows)


def run(workers=3):
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return pd.concat(pool.map(diagnose, DEV_SEEDS[1:]), ignore_index=True)


def summary(rows):
    dates = pd.date_range("2024-12-30", periods=52, freq="W-MON").strftime("%Y-%m-%d")
    expected = {
        (seed, day, key)
        for seed in DEV_SEEDS[1:]
        for day in dates
        for key in ("Comparator", "Year")
    }

    for seed in DEV_SEEDS[1:]:
        for key, spec in configuration(seed)["events"].items():
            end = None if spec.get("lasting") else shift(spec["start"], spec["days"] - 1)
            event = SimpleNamespace(start=spec["start"], end=end)
            expected.update((seed, day, key) for day in dates if phase(event, day))
    actual = set(rows[["seed", "date", "event"]].itertuples(index=False, name=None))
    if (
        actual != expected
        or len(rows) != len(expected)
        or not np.isfinite(rows[list(SWITCHES)]).all().all()
    ):
        raise ValueError("Incomplete or invalid diagnostic panel")
    by_seed = rows.groupby(["seed", "event"])[list(SWITCHES)].sum()
    return by_seed.groupby("event").mean()


if __name__ == "__main__":
    print(summary(run()).round(2).to_string())
