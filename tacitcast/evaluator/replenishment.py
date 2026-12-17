"""Registered continuous-stock comparisons. No messages, loop or model client."""

from concurrent.futures import ProcessPoolExecutor
from itertools import product
from types import SimpleNamespace

import numpy as np
import pandas as pd

from evaluator.development import DEV_SEEDS
from evaluator.measure import (
    METHODS,
    ORACLE,
    SAID,
    _controls,
    _union,
    measure,
    validate,
)
from forecast import _calendar
from plan import DailyErrors, Inventory, Outlets, daily_profile

JOBS = ("Daily", "Weekly", "Van", "Accounts")
POLICIES = (*METHODS, "Delayed", "Without South", "Late", "Rejected")
STRESSES = {"Five days": 5, "Fourteen days": 14, "Monday": 7}
MARGIN = 0.26
WASTE = 1 - MARGIN
NIGHT = WASTE * 0.0737 / 365
RETURN = 0.036


class Candidate:
    """One balance sheet per path, including every full-year omission."""

    def __init__(self, h, job, count):
        self.outlets = Outlets(h, job)
        self.calibration = None if job == "Weekly" else DailyErrors(h, self.outlets)
        self.stock = Inventory(h, self.outlets, count)
        self.stress = {
            k: Inventory(h, self.outlets, 2, life) for k, life in (STRESSES | {"Close": 7}).items()
        }

    def issue(self, h, profiles, output, weekly, pair):
        if self.stock.n != h.n:
            raise ValueError("Nonconsecutive decisions")
        if self.calibration is None:
            self.daily = None
        else:
            service = self.calibration.service(h)
            self.daily = self.outlets.targets(self.outlets.group(profiles), service)
            weekly = None
        self.stock.approve(output, weekly)
        for state in self.stress.values():
            state.approve(output[pair], weekly[pair] if weekly is not None else None)

    def settle(self, state, days, made, orders, *, monday=False, late=False):
        flows = []
        opening = state.stock.sum(1)
        for t in range(7):
            ready = np.zeros(made.shape[1], dtype=int) if late else made[t]
            state.issue(ready, None if days is None else days[:, t], ship=not monday or t == 0)
            flows.append(
                state.close(self.outlets.group(orders[t]), receipt=made[t] if late else None)
            )
        sent, loaded, lost, returns, expired, kept = (
            np.stack(col) for col in zip(*flows, strict=True)
        )
        # Path by SKU conservation, including Central and all unsold van cases.
        expected = (
            opening + made.sum(0) - orders.sum((0, 1)) + lost.sum((0, 2)) - expired.sum((0, 2))
        )
        if not np.array_equal(expected, kept[-1].sum(1)) or (state.bins < 0).any():
            raise ValueError("Stock did not reconcile")
        physical = {
            "lost": lost.sum((0, 2, 3)),
            "waste": expired.sum((0, 2, 3)),
            "central": expired[:, :, 0].sum((0, 2)),
            "nights": kept.sum((0, 2, 3)),
            "returns": returns.sum((0, 2, 3)),
            "closing": kept[-1].sum((1, 2)),
            "sent": sent.sum((0, 2, 3)),
        }
        total = (
            MARGIN * physical["lost"]
            + WASTE * physical["waste"]
            + NIGHT * physical["nights"]
            + RETURN * physical["returns"]
        )
        local = self.outlets.rollup(
            MARGIN * lost.sum(0)
            + WASTE * expired[:, :, 1:].sum(0)
            + NIGHT * kept[:, :, 1:].sum(0)
            + RETURN * returns.sum(0)
        )
        return total, local, physical, sent, loaded


class Study:
    def __init__(self, seed):
        self.seed = seed
        self.jobs = {}
        self.rows = {k: [] for k in ("operations", "omissions", "movement", "stress", "trace")}

    def issue(self, h, predictions, proposals, ledgers):
        """Pass only original Sunday inputs to the worker. Use identical forecasts everywhere."""
        if not self.jobs:
            self.names = [*POLICIES, *(k for k in predictions if isinstance(k, tuple))]
            self.idx = {k: i for i, k in enumerate(self.names)}
            self.pair = [self.idx["Planner"], self.idx[SAID]]
            self.jobs = {k: Candidate(h, k, len(self.names)) for k in JOBS}
        calendar = _calendar(h)
        self.profiles = np.stack(
            [
                daily_profile(predictions[k], ledgers.get(k, ()), calendar=calendar)
                for k in self.names
            ]
        )
        self.weekly = np.stack(
            [np.rint(proposals[k].demand + proposals[k].buffer).astype(int) for k in self.names]
        )
        output = np.stack([predictions[k].output for k in self.names])
        for job in self.jobs.values():
            job.issue(h, self.profiles, output, self.weekly, self.pair)

    def close(self, h, predictions, proposals, made, orders, items, groups, phases, masks):
        idx = self.idx
        monday = str(h.days[-7])
        said, rejected = idx[SAID], idx["Rejected"]
        for job, c in self.jobs.items():
            row = {"seed": self.seed, "date": monday, "job": job}
            total, local, physical, sent, loaded = c.settle(c.stock, c.daily, made, orders)
            if c.calibration is not None:
                c.calibration.close(self.profiles[idx["Calendar"]], orders)
            targets = self.weekly if c.daily is None else c.daily
            # Rejected controls must not affect any day, stock age or history.
            for values in (
                targets,
                self.profiles,
                c.stock.bins,
                sent.swapaxes(0, 1),
                loaded.swapaxes(0, 1),
                total,
            ):
                if not np.array_equal(values[said], values[rejected]):
                    raise ValueError("Ineligible input changed the policy")
            for method in POLICIES:
                i = idx[method]
                self.rows["operations"].append(
                    dict(
                        **row,
                        method=method,
                        cost=total[i],
                        **{k: v[i] for k, v in physical.items()},
                    )
                )
            for label, state in c.stress.items():
                days = None if c.daily is None else c.daily[self.pair]
                charges, _, metrics, _, _ = c.settle(
                    state, days, made, orders, monday=label == "Monday", late=label == "Close"
                )
                self.rows["stress"].append(
                    dict(
                        **row,
                        variant=label,
                        planner=charges[0],
                        said=charges[1],
                        lost=metrics["lost"][0],
                        waste=metrics["waste"][0],
                        central=metrics["central"][0],
                        sent=metrics["sent"][0],
                    )
                )
            for method in (SAID, ORACLE):
                i, ref = idx[method], idx["Calendar"]
                different = (sent[:, i] != sent[:, ref]) | (loaded[:, i] != loaded[:, ref])
                different |= targets[i] != targets[ref]
                movement = c.outlets.rollup(different.any(0).astype(int))
                before = SimpleNamespace(demand=proposals["Calendar"].demand, releases=movement * 0)
                after = SimpleNamespace(demand=proposals[method].demand, releases=movement)
                for v in _controls(
                    h, items, predictions["Calendar"], predictions[method], before, after
                ):
                    self.rows["movement"].append(dict(**row, method=method, **v))
                for (group, key), ids in groups.items():
                    active = [k for k in ids if phases[k]]
                    other = idx[method, ids]
                    change = local[other] - local[i]
                    if active:
                        cells = h.by_depot(_union(masks, active)) > 0
                        saved = change[cells].sum()
                    else:
                        saved = 0.0
                    self.rows["omissions"].append(
                        dict(
                            **row,
                            method=method,
                            group=group,
                            id=key,
                            saved=saved,
                            system=total[other] - total[i],
                            active=bool(active),
                        )
                    )

            if self.seed == 1731 and job == "Daily" and monday == "2025-03-17":
                region = list(h.depots).index("South")
                k = list(h.skus).index("J01")
                for name in ("Planner", SAID):
                    i = idx[name]
                    q = proposals[name]
                    for t in range(7):
                        self.rows["trace"].append(
                            dict(
                                **row,
                                method=name,
                                day=str(h.days[-7 + t]),
                                requested=h.by_depot(orders[t])[region, k],
                                forecast=h.by_depot(self.profiles[i, t])[region, k],
                                target=targets[i, t, region, k],
                                intake=sent[t, i, region, k],
                                available=loaded[t, i, region, k],
                                weekly=q.releases[region, k],
                                old_forecast=q.demand[region, k],
                                local=local[i, region, k],
                                system=total[i],
                            )
                        )


def compare(seed):
    study = Study(seed)
    old = measure(seed, study=study)
    return old | {name: pd.DataFrame(rows) for name, rows in study.rows.items() if rows}


def run(workers=3):
    with ProcessPoolExecutor(max_workers=workers) as pool:
        parts = list(pool.map(compare, DEV_SEEDS))
    results = {
        k: pd.concat([part[k] for part in parts if k in part], ignore_index=True) for k in parts[0]
    }
    check(results)
    return results


def check(results, seeds=DEV_SEEDS):
    validate(results, seeds)
    dates = pd.date_range("2024-12-30", periods=52, freq="W-MON").strftime("%Y-%m-%d")
    base = ["seed", "date", "job"]

    def require(name, keys, expected):
        frame = results[name]
        rows = set(frame[keys].itertuples(index=False, name=None))
        if len(rows) != len(frame) or rows != set(expected):
            raise ValueError(f"Bad {name} panel")
        if not np.isfinite(frame.select_dtypes(include=np.number)).all().all():
            raise ValueError(f"Invalid {name} measurement")

    require("operations", [*base, "method"], product(seeds, dates, JOBS, POLICIES))
    require("stress", [*base, "variant"], product(seeds, dates, JOBS, (*STRESSES, "Close")))
    control_keys = ["seed", "date", "method", "id"]
    require(
        "movement",
        [*control_keys, "job"],
        (
            (*r, job)
            for r in results["controls"][control_keys].itertuples(index=False, name=None)
            for job in JOBS
        ),
    )
    effects = results["effects"]
    groups = set(zip(effects.group, effects.id, strict=True))
    require(
        "omissions",
        [*base, "method", "group", "id"],
        ((*r, *g) for r in product(seeds, dates, JOBS, (SAID, ORACLE)) for g in groups),
    )
    keys = ["seed", "date", "method", "group", "id"]
    active = effects[effects.method != "Calendar"][keys]
    require_active = {(*r, j) for r in active.itertuples(index=False, name=None) for j in JOBS}
    om = results["omissions"]
    if set(om[om.active][[*keys, "job"]].itertuples(index=False, name=None)) != require_active:
        raise ValueError("Omission windows differ")
