"""Reproduce the development comparisons from operational exports."""

from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from datetime import date, timedelta
from itertools import product
from types import SimpleNamespace

import numpy as np
import pandas as pd

from company.design import shift
from company.scenarios import RETAIL
from evaluator.development import DEV_SEEDS, configuration, fixture
from evaluator.realism import south_exposure
from facts import Fact, as_of
from forecast import _calendar, _level, predict, scope
from plan import quantities, ration
from replay import _issue, origins, phase
from scoring import execute

SIMPLE = ("Seasonal naive", "Mean 4", "Mean 13", "Holiday 4", "Adjusted 4", "Adaptive")
SAID, ORACLE = "Perfect as said", "Perfect oracle"
CORE = ("Calendar", "Issued", "Planner", SAID, ORACLE)
METHODS = (*SIMPLE, *CORE)
PLAN_METHODS = (*METHODS, "Delayed", "Without South", "Unverified", "Silent shop", "Rejected")


def adaptive(h, exposure):
    """Development challenger with an additional short-run storage-group response."""
    rate = _level(h, exposure, np.zeros_like(h.orders, bool))
    y = h.orders[-28:]
    x = exposure[h.n - 28 : h.n, None, :]
    for group in np.unique(h.storage):
        mask = h.storage == group
        change = np.ones(len(h.customers))
        for days, weight in ((7, 0.4), (28, 0.6)):
            actual = y[-days:, :, mask].sum(axis=(0, 2))
            expected = (x[-days:, :, mask].sum(axis=0) * rate[:, mask]).sum(1)
            gap = actual - expected
            # Shrink noise-sized deviations before treating them as a new level.
            signal = np.sign(gap) * np.maximum(0, abs(gap) - 2 * np.sqrt(expected))
            change += weight * signal / np.maximum(expected, 1)
        rate[:, mask] *= np.maximum(0, change[:, None])
    return rate * exposure[h.n :].sum(0)


def scales(weekly):
    """Lag-52 scale from this training prefix only. NaN denotes ineligible."""
    if len(weekly) < 60:
        return np.full(weekly.shape[1:], np.nan)
    denom = np.abs(weekly[52:] - weekly[:-52]).mean(0)
    return np.where(denom > 0, denom, np.nan)


def _forecasts(h, plain, weekly):
    exposure, lift = _calendar(h)
    weight = np.where(h.holiday, lift, 1)
    holiday = weekly[-4:].sum(0) / weight[-35:-7].sum() * weight[-7:].sum()
    adjusted = weekly[-4:].sum(0) / exposure[-35:-7].sum(0) * exposure[-7:].sum(0)
    candidates = [
        weekly[-52],
        weekly[-4:].mean(0),
        weekly[-13:].mean(0),
        holiday,
        adjusted,
        adaptive(h, exposure),
    ]
    return {
        label: replace(plain, stores=values)
        for label, values in zip(SIMPLE, candidates, strict=True)
    }


def _delayed(facts):
    def shift(day):
        return (date.fromisoformat(day) + timedelta(days=7)).isoformat() if day else None

    return tuple(replace(f, learned=shift(f.learned), ended_on=shift(f.ended_on)) for f in facts)


def _groups(events, labels):
    # Reuse an omission only for literally identical sets of underlying events.
    groups = {}
    for f in events:
        groups[("event", labels[f.id])] = frozenset([labels[f.id]])
        key = ("type", f.fact_type)
        groups[key] = groups.get(key, frozenset()) | {labels[f.id]}
    return groups


def _arms(said, oracle, planner, groups, labels):
    arms = {
        SAID: said,
        ORACLE: oracle,
        "Planner": planner,
        "Delayed": _delayed(said),
        "Without South": tuple(f for f in said if labels[f.id] != "south"),
    }
    for method in (SAID, ORACLE):
        for ids in dict.fromkeys(groups.values()):
            arms[method, ids] = tuple(f for f in arms[method] if labels[f.id] not in ids)
    return arms


def _controls(h, items, base, full, before, after):
    """Any change in a control scope, including history, coincidence and spillovers."""
    for item in items:
        if item["kind"] == "event":
            continue
        start = item.get("second_start", item["start"])
        end = item.get("second_end", item["end"])
        if start > str(h.days[-1]) or end < str(h.days[h.n]):
            continue
        stores = (
            np.isin(h.customers, item["customers"])
            if item["customers"]
            else np.ones(len(h.customers), bool)
        )
        products = np.isin(h.skus, item["products"])
        depots = np.isin(h.depots, item["places"])
        if item["stage"] in ("plant", "suppliers"):
            depots[:] = True
            change = (full.available - base.available)[products]
        elif item["stage"] == "depots":
            change = (after.demand - before.demand)[np.ix_(depots, products)]
        else:
            change = (full.stores - base.stores)[np.ix_(stores, products)]
        mask = np.ix_(depots, products)
        yield {
            "id": item["id"],
            "target": bool(np.any(abs(change) > 1e-8)),
            "dispatch": bool((before.releases[mask] != after.releases[mask]).any()),
        }


def _loss(error, scale):
    valid = np.isfinite(scale)
    return {
        "mae": np.abs(error).mean(),
        "bias": error.mean(),
        "mase": (np.abs(error[valid]) / scale[valid]).mean() if valid.any() else np.nan,
    }


def _outcome(h, q, made, daily):
    remaining, missed, local = execute(h, q.releases, made, daily)
    short = missed * h.shortage
    left = local * h.leftover
    return short + left, short.sum(), left.sum(), remaining, missed.sum(), local.sum()


def _monday(h, q, made, orders):
    cap = h.stock[-1, 0] + made[0]
    shipped = ration(q.releases, cap)
    net = h.stock[-1, 1:] + shipped - orders
    cost = (np.maximum(net, 0) * h.leftover + np.maximum(-net, 0) * h.shortage).sum()
    return cost, shipped.sum()


def _union(masks, ids):
    return np.logical_or.reduce([masks[key] for key in ids])


def probes(items):
    """Offer the same human claim twice, admitted vs quarantined. Other non-events are observations."""
    claim = next(i for i in items if i["id"] == "false_claim")
    wrong = Fact(
        "stress",
        "promotion",
        "retail",
        claim["start"],
        claim["end"],
        claim["start"],
        "rep_se",
        "conversation",
        1.0,
        depot=claim["places"][0],
        customers=tuple(claim["customers"]),
        products=tuple(claim["products"]),
    )
    rejected = [replace(wrong, kind="rejected")]
    for item in items:
        if item["kind"] == "event" or item is claim:
            continue
        start = item.get("second_start", item["start"])
        rejected.append(
            Fact(
                "observation-" + str(len(rejected)),
                "none",
                item["stage"],
                start,
                item.get("second_end", item["end"]),
                start,
                "records",
                "answered",
                1.0,
                customers=tuple(item["customers"]),
                products=tuple(item["products"]),
            )
        )
    return wrong, tuple(rejected)


def measure(seed, *, study=None):
    """Accept-all policies. Each distinct ledger gets its own withdrawal state."""
    tables, said, items, planner, oracle, labels = fixture(seed)
    events = {labels[f.id] for f in oracle}
    expected = {i["id"] for i in items if i["kind"] == "event"}
    if (
        events != expected
        or {labels[f.id] for f in said} != expected
        or {labels[f.id] for f in planner} != {"renovation", "promotion"}
    ):
        raise ValueError("Check missing reports or control contamination")
    south_peak = next(i["gain"] for i in items if i["id"] == "south")
    groups = _groups(oracle, labels)
    arms = _arms(said, oracle, planner, groups, labels)
    wrong, rejected = probes(items)
    arms["Unverified"] = (*said, wrong)
    arms["Rejected"] = (*said, *rejected)
    if study is not None:
        arms["Late"] = tuple(
            replace(f, end=shift(f.end, 7)) if f.fact_type == "closure" else f for f in said
        )
    corrections = {name: {} for name in arms}
    results = {name: [] for name in ("accuracy", "plans", "windows", "effects", "controls")}
    for h, pool, archive in origins(tables):
        monday = str(h.days[h.n])
        common = {"seed": seed, "date": monday}
        weekly = h.orders.reshape(-1, 7, len(h.customers), len(h.skus)).sum(1)
        depot_weeks = h.by_depot(weekly)
        scale, depot_scale = scales(weekly), scales(depot_weeks)
        base = predict(h, residuals=pool)
        predictions = {
            "Calendar": base,
            "Silent shop": replace(
                base, stores=np.where(weekly[-1].sum(axis=1, keepdims=True) == 0, 0, base.stores)
            ),
            "Issued": replace(base, output=h.planned[h.n :].sum(0)),
            **_forecasts(h, base, weekly),
        }
        # The evaluator alone sees the actual windows. Issue every policy before
        # reading outcomes, even in weeks with no event or no omission score.
        for key, inputs in arms.items():
            predictions[key] = _issue(h, inputs, pool, corrections[key])
        proposals = {key: quantities(p) for key, p in predictions.items()}

        if study is not None:
            ledgers = {
                k: as_of((corrections[k].get(f.id, f) for f in inputs), h.cutoff)
                for k, inputs in arms.items()
            }
            study.issue(h, predictions, proposals, ledgers)
        week = slice(h.n, h.n + 7)
        made = archive.made[week]
        actual = archive.orders[week].sum(0)
        daily = h.by_depot(archive.orders[week])
        orders = daily.sum(0)
        phases = {labels[f.id]: phase(f, monday) for f in oracle}
        masks = {labels[f.id]: np.outer(*scope(h, f)) for f in oracle}
        if study is not None:
            study.close(
                h,
                predictions,
                proposals,
                archive.made[week],
                archive.orders[week],
                items,
                groups,
                phases,
                masks,
            )
            del predictions["Late"]
        costs = {}
        active = [key for key, v in phases.items() if v == "event"]
        depot_mask = (
            h.by_depot(_union(masks, active)) > 0 if active else np.zeros_like(orders, bool)
        )
        for method, p in predictions.items():
            if isinstance(method, tuple) and not any(phases[k] for k in method[1]):
                continue
            q = proposals[method]
            costs[method], short, left, remaining, missed, closing = _outcome(h, q, made, daily)
            if isinstance(method, tuple):
                continue
            covered = (q.lower <= orders) & (orders <= q.upper)
            monday_cost, first_day = _monday(h, q, made, orders)
            results["plans"].append(
                dict(
                    **common,
                    method=method,
                    peak=south_peak,
                    cost=short + left,
                    short=short,
                    left=left,
                    monday_cost=monday_cost,
                    first_day=first_day,
                    admitted=len(as_of(rejected, h.cutoff)) if method == "Rejected" else 0,
                    coverage=covered.mean(),
                    binding=(q.requested.sum(0) > q.available).sum(),
                    recapped=np.count_nonzero(remaining),
                    demand=orders.sum(),
                    delivered=(q.releases - remaining).sum(),
                    lost=missed,
                    gap=archive.stock[h.n + 6, 1:].sum() - closing,
                    historical=archive.unfilled[week].sum(),
                    event_cells=depot_mask.sum(),
                    event_interval=covered[depot_mask].sum(),
                    withdrawals=len(p.withdrawn),
                    release_change=int(np.abs(q.releases - proposals[SAID].releases).sum()),
                    forecast_change=int((np.abs(p.stores - predictions[SAID].stores) > 1e-8).sum()),
                    conflicts=len(p.conflicts),
                )
            )
            if method not in METHODS:
                continue
            diff = p.stores - actual
            for level, error, denominator in (
                ("Store", diff, scale),
                ("Depot", q.demand - orders, depot_scale),
            ):
                results["accuracy"].append(
                    dict(**common, method=method, level=level, **_loss(error, denominator))
                )
            for window in ("event", "after"):
                selected = [k for k, v in phases.items() if v == window]
                if not selected:
                    continue
                mask = _union(masks, selected)
                scaled = np.abs(diff[mask]) / scale[mask]
                results["windows"].append(
                    dict(
                        **common,
                        method=method,
                        window=window,
                        ae=np.abs(diff[mask]).sum(),
                        cells=mask.sum(),
                        scaled=np.nansum(scaled),
                        valid=np.isfinite(scaled).sum(),
                    )
                )
        for method in (SAID, ORACLE):
            for row in _controls(
                h, items, base, predictions[method], proposals["Calendar"], proposals[method]
            ):
                results["controls"].append(dict(**common, method=method, **row))
        for (group, label), ids in groups.items():
            selected = [k for k in ids if phases[k]]
            if not selected:
                continue
            store_mask = _union(masks, selected)
            depots = h.by_depot(store_mask) > 0
            for method in ("Calendar", SAID, ORACLE):
                expense = costs[method][depots].sum()
                omit = costs[method, ids][depots].sum() if method != "Calendar" else expense
                err = np.abs(predictions[method].stores - actual)
                results["effects"].append(
                    dict(
                        **common,
                        group=group,
                        phase=phases[label] if group == "event" else "",
                        id=label,
                        method=method,
                        cost=expense,
                        saved=omit - expense,
                        ae=err[store_mask].sum(),
                        cells=store_mask.sum(),
                    )
                )
    # A retrospective generator diagnostic only. Never feed these values to a policy.
    initial = next(f for f in said if labels[f.id] == "south" and not f.revision_of)
    results["exposure"] = [south_exposure(seed, initial, tables["customers"], archive)]
    return {k: pd.DataFrame(v) for k, v in results.items()}


def validate(data, seeds=DEV_SEEDS):
    """Fail closed on dropped policies, incident windows, controls, weeks or losses."""
    dates = pd.date_range("2024-12-30", periods=52, freq="W-MON").strftime("%Y-%m-%d")

    def check(name, keys, expected):
        frame = data[name]
        rows = set(frame[keys].itertuples(index=False, name=None))
        if len(rows) != len(frame) or rows != set(expected):
            raise ValueError(f"Missing, extra or duplicate {name} rows")
        numbers = frame.select_dtypes(include=np.number)
        if name == "accuracy":
            if not frame.mase.isna().equals(frame.date < dates[8]):
                raise ValueError("Unexpected MASE coverage")
            numbers = numbers.fillna({"mase": 0.0})
        if not np.isfinite(numbers.to_numpy()).all():
            raise ValueError(f"Nonfinite {name} measure")

    base = ["seed", "date", "method"]
    check("plans", base, product(seeds, dates, PLAN_METHODS))
    check("accuracy", [*base, "level"], product(seeds, dates, METHODS, ("Store", "Depot")))
    check("exposure", ["seed"], product(seeds))
    windows, effects, controls = set(), set(), set()
    for seed in seeds:
        cfg = configuration(seed)
        for key, spec in cfg["events"].items():
            end = None if spec.get("lasting") else shift(spec["start"], spec["days"] - 1)
            event = SimpleNamespace(start=spec["start"], end=end)
            for day in dates:
                which = phase(event, day)
                if which:
                    windows.update((seed, day, m, which) for m in METHODS)
                    for m in ("Calendar", SAID, ORACLE):
                        effects.add((seed, day, m, "event", key, which))
                        effects.add((seed, day, m, "type", RETAIL[key][0], ""))
        for key, spec in (cfg["controls"] | cfg["background"]).items():
            start = shift(spec["start"], spec.get("cycle_days", 0))
            end = shift(start, spec["days"] - 1)
            for day in dates:
                if day <= end and shift(day, 6) >= start:
                    controls.update((seed, day, m, key) for m in (SAID, ORACLE))
    check("windows", [*base, "window"], windows)
    check("effects", [*base, "group", "id", "phase"], effects)
    check("controls", [*base, "id"], controls)
    cells = data["windows"].groupby(["seed", "date", "window"])[["cells", "valid"]]
    if (cells.nunique() != 1).any().any():
        raise ValueError("Window populations differ by method")


def run(workers=3):
    """Process whole companies independently. Preserve seed order and all failures."""
    with ProcessPoolExecutor(max_workers=workers) as pool:
        parts = list(pool.map(measure, DEV_SEEDS))
    return {k: pd.concat([part[k] for part in parts], ignore_index=True) for k in parts[0]}


if __name__ == "__main__":
    result = run()
    print(result["plans"].groupby(["seed", "method"]).cost.sum().unstack().round().to_string())
