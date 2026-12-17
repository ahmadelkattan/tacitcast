"""PW2d: one forecast feeds the plant, the buyer and the depots. No loop, no model client.

`python -m evaluator.value` rebuilds every PW2d exhibit in docs/headroom.md from
the generator alone and fails if one differs. Add --write to refresh them.
"""

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from datetime import date, timedelta
from functools import lru_cache
from itertools import combinations, product
from math import factorial
from pathlib import Path as PathLib
from types import SimpleNamespace
from typing import NamedTuple

import numpy as np
import pandas as pd

import supply
from evaluator.development import DEV_SEEDS, fixture
from evaluator.measure import _delayed, probes, scales
from evaluator.notice import EVENTS, notice
from facts import as_of
from forecast import scope
from history import history
from outlook import Rule, calendar, outlook
from replay import phase

TOUR, PANEL = DEV_SEEDS[0], DEV_SEEDS[1:]
START = 364  # the Sunday close before the charged year
YEAR = 52
WARM = 16  # closed weeks of forecast errors behind every buffer
LEAD_IN = 10  # weeks each policy runs before the charged year, from the stock it inherits
ORIGIN = START - 7 * (LEAD_IN + WARM)  # the first close forecast: 26 weeks of records, the least a rule needs
AHEAD = 10  # weeks forecast at each close, enough for the longest purchasing lead and cover
KNOWN = "Every order known"


@lru_cache(maxsize=1)
def company(seed):
    """One open company, crossed over the evaluation boundary once."""
    tables, said, items, planner, oracle, labels = fixture(seed)
    archive = history(tables, tables["calendar"].date.max(), next_week=False)
    if archive.n != START + 7 * YEAR:
        raise ValueError("Expected two full years of records")
    return SimpleNamespace(
        seed=seed,
        tables=tables,
        archive=archive,
        said=said,
        planner=planner,
        oracle=oracle,
        items=items,
        labels=labels,
        # Public holidays are on the calendar. None falls after the records end.
        holiday=np.r_[archive.holiday, np.zeros(7 * AHEAD, bool)],
    )


class Arm(NamedTuple):
    """One ledger's forecasts, a row per Sunday close."""

    stores: np.ndarray  # close × store × product, the first week's cases
    depots: np.ndarray  # close × 7 × depot × product
    system: np.ndarray  # close × day ahead × product
    conflicts: tuple  # per close, reports that were set aside and why
    used: tuple  # per close, reports that moved a forecast or its history
    withdrawn: tuple  # per close, reports the orders contradicted at that close


def forecast(c, rule, ledgers, *, recover=True, first=ORIGIN, truths=None, rolling=None):
    """Forecast every ledger at every close from `first`. Ledgers that show the same reports share a fit.

    rolling names ledgers in which an end nobody gave (OPEN) is taken, at each
    close, to lie that many days past the close.

    truths names ledgers whose forecast is overwritten with the orders that
    were actually placed, inside given stores, products and days. Only the
    evaluator can do that. It bounds what a perfect size could add. A truth
    that names reports is written in only at a close where one of them is in
    the ledger, so a size never arrives before the report it belongs to.
    """
    names = list(ledgers)
    truths, rolling = truths or {}, rolling or {}
    state = {k: {} for k in names}
    rows = {k: [] for k in names}
    a = c.archive
    for n in range(first, a.n, 7):
        h = a.through(n)
        fitted = calendar(h, AHEAD, c.holiday[n : n + 7 * AHEAD])
        done = {}
        for k in names:
            ledger = [state[k].get(f.id, f) for f in ledgers[k]]
            visible = frozenset(as_of(ledger, h.cutoff))
            if k in rolling:
                until = _shift(h.cutoff, rolling[k])
                visible = frozenset(
                    replace(f, end=max(f.start, until)) if f.end == OPEN else f for f in visible
                )
            key = (visible, k if k in truths else None)
            if key not in done:
                o = outlook(
                    h, tuple(visible), rule=rule, weeks=AHEAD, recover=recover, fitted=fitted
                )
                stores = o.stores
                for mask, start, end, *reports in truths.get(k, ()):
                    if reports and not reports[0] & {f.id for f in visible}:
                        continue
                    days = np.arange(max(start, n), min(end + 1, n + 7 * AHEAD, a.n))
                    if len(days):
                        stores = stores.copy()
                        stores[days - n] = np.where(mask, a.orders[days], stores[days - n])
                used = {i for ids in (o.direct_ids, o.history_ids) for v in ids.values() for i in v}
                done[key] = (
                    stores[:7].sum(0),
                    h.by_depot(stores[:7]),
                    stores.sum(1),
                    tuple(sorted(o.conflicts.items())),
                    tuple(sorted(used)),
                    tuple(sorted(f.id for f in o.withdrawn)),
                    o.withdrawn,
                )
            *row, withdrawn = done[key]
            # A report the orders contradict stays withdrawn in this ledger from now on.
            state[k].update((f.id, f) for f in withdrawn)
            rows[k].append(row)
    return {
        k: Arm(*(np.stack(x) for x in zip(*(r[:3] for r in v))), *zip(*(r[3:] for r in v)))
        for k, v in rows.items()
    }


def accuracy(c, arms):
    """One-week errors by close in the charged year, overall and inside each event's scope.

    Store errors are scaled as the frozen gate scales them. Depot errors are
    the week's absolute miss for each depot and product an event touches,
    which is what the depots and the plant read.
    """
    a = c.archive
    stores, products = len(a.customers), len(a.skus)
    by_depot = a.by_depot(a.orders)
    rows = []
    for w in range(YEAR):
        n = START + 7 * w
        monday = str(a.days[n])
        weekly = a.orders[:n].reshape(-1, 7, stores, products).sum(1)
        scale = scales(weekly)
        actual = a.orders[n : n + 7].sum(0)
        depots = by_depot[n : n + 7].sum(0)
        masks, cells = {}, {}
        for f in c.oracle:
            which = phase(f, monday)
            if which:
                inside = np.outer(*scope(a, f))
                masks[which] = masks.get(which, False) | inside
                cells[which] = cells.get(which, False) | (a.by_depot(inside.astype(int)) > 0)
        for name, arm in arms.items():
            mine = arm.stores[len(arm.stores) - YEAR + w]
            error = np.abs(mine - actual)
            scaled = error / scale
            miss = np.abs(a.by_depot(mine) - depots)
            row = {
                "seed": c.seed,
                "date": monday,
                "method": name,
                "ae": error.sum(),
                "cells": error.size,
                "scaled": np.nansum(scaled),
                "valid": np.isfinite(scaled).sum(),
            }
            for which in ("event", "after"):
                mask, cell = masks.get(which), cells.get(which)
                row |= {
                    f"{which}_ae": error[mask].sum() if mask is not None else 0.0,
                    f"{which}_cells": int(mask.sum()) if mask is not None else 0,
                    f"{which}_scaled": np.nansum(scaled[mask]) if mask is not None else 0.0,
                    f"{which}_valid": int(np.isfinite(scaled[mask]).sum())
                    if mask is not None
                    else 0,
                    f"{which}_depot": miss[cell].sum() if cell is not None else 0.0,
                    f"{which}_depot_cases": depots[cell].sum() if cell is not None else 0,
                }
            rows.append(row)
    return rows


@dataclass(frozen=True)
class Setting:
    """The five buffers a planner chooses."""

    buffer: tuple = (2.0, 2.0)  # depot buffer in spreads of its own forecast error: chilled, ambient
    cover: tuple = (2.0, 7.0)  # plant cover in days: chilled, ambient
    materials: float = 1.0  # material cover in weeks


@dataclass(frozen=True)
class Path:
    """Which ledger each decision reads, and the buffers."""

    depots: str
    plant: str
    buyer: str
    setting: Setting = Setting()

    @classmethod
    def all(cls, name, setting=Setting()):
        return cls(name, name, name, setting)


class Case(NamedTuple):
    """What a simulation needs from one company. Small enough to pass between processes."""

    seed: int
    start: object  # the snapshot at the close where every policy starts
    factory: supply.Plant
    yields: np.ndarray  # day × product
    orders: np.ndarray  # day × depot × product


def case(c, *, utilisation=None, lead_in=LEAD_IN, replay_pw2d=False):
    """Every policy starts lead_in weeks before the charged year, from the stock on record that day."""
    a = c.archive
    h = a.through(START - 7 * lead_in)
    factory = supply.plant(c.tables, a, h, utilisation, replay_pw2d=replay_pw2d)
    return Case(c.seed, h, factory, supply.yields(a), a.by_depot(a.orders))


def spreads(k, arm):
    """Root mean square of a ledger's scaled daily depot errors over the WARM weeks before each close."""
    actual = k.orders[ORIGIN:].reshape(-1, 7, *k.orders.shape[1:])
    if len(arm.depots) != len(actual):
        raise ValueError("A ledger must be forecast from the first close")
    error = (actual - arm.depots) / np.sqrt(np.maximum(arm.depots, 1))
    square = np.r_[np.zeros((1, *error.shape[2:])), (error**2).sum(1).cumsum(0)]
    return np.sqrt((square[WARM:] - square[:-WARM]) / (7 * WARM))  # row i: the close WARM + i


def simulate(
    k,
    arms,
    paths,
    *,
    lead=4,
    frozen=0,
    prebuild=False,
    life=supply.LIFE,
    next_day=False,
    holding=1.0,
    kit=supply.KIT,
    margin=supply.MARGIN,
    shared=None,
    daily=None,
):
    """Run every path from the case's start to the end of the records.

    Returns the charged year's weeks, with a leading week × path. The weeks
    before it are run and not charged. Each path's depot buffer comes from
    the errors of the ledger its depots read, or of `shared` for every path.
    daily, an empty list, receives each charged day's targets, output, loads and lost cases.
    """
    h = k.start
    chilled = h.storage == "chilled"
    names = list(dict.fromkeys(x for p in paths for x in (p.depots, p.plant, p.buyer)))
    rank = {x: i for i, x in enumerate(names)}
    row = (h.n - ORIGIN) // 7  # the arm row of the first close
    if row < WARM:
        raise ValueError("Too early for sixteen weeks of forecast errors")
    weeks = (len(k.orders) - h.n) // 7
    depots = np.stack([arms[x].depots[row:] for x in names])
    system = np.stack([arms[x].system[row:] for x in names])
    spread = np.stack([spreads(k, arms[shared or x])[row - WARM :] for x in names])
    pick = {
        role: np.array([rank[getattr(p, role)] for p in paths])
        for role in ("depots", "plant", "buyer")
    }
    size = np.where(chilled, *np.array([p.setting.buffer for p in paths]).T[..., None])
    cover = np.where(chilled, *np.array([p.setting.cover for p in paths]).T[..., None])
    materials = np.array([p.setting.materials for p in paths], dtype=float)
    firm = supply.Company(
        h,
        k.factory,
        len(paths),
        lead=lead,
        frozen=frozen,
        prebuild=prebuild,
        life=life,
        next_day=next_day,
    )
    # The plant makes a product `cover` days before the orders it is for, so the
    # materials a week uses follow the forecast that many days further on, a week at most.
    further = np.minimum(np.ceil(cover), 7).astype(int)
    days = np.arange(7 * (lead + 1))[None, :, None] + further[:, None, :]
    if days.max() >= system.shape[2]:
        raise ValueError("The forecast does not reach the buyer's weeks")
    out = []
    for w in range(weeks):
        n = h.n + 7 * w
        buffer = size[:, None, :] * spread[pick["depots"], w]
        ahead = np.take_along_axis(system[pick["buyer"], w], days, axis=1)
        buy = ahead.reshape(len(paths), lead + 1, 7, -1).sum(2)
        bought = firm.plan(
            depots[pick["depots"], w], system[pick["plant"], w], buy, buffer, cover, materials
        )
        plan = firm.today
        for t in range(7):
            firm.step(k.orders[n + t], k.yields[n + t])
            if daily is not None and n >= START:
                daily.append(firm.last | {"target": firm.targets[:, t], "plan": plan[:, t]})
        week = firm.settle()
        week["bought"] = bought
        week["cost"] = supply.cost(week, holding, kit, margin)
        out.append(week)
    year = {key: np.stack([week[key] for week in out[-YEAR:]]) for key in out[0]}
    before = out[:-YEAR]
    for key in ("cost", "waste", "lost"):
        total = sum(week[key].reshape(len(paths), -1).sum(1) for week in before)
        year[f"{key} before"] = total + np.zeros(len(paths))
    return year


def base_case(seed, rule, utilisation=None, lead_in=LEAD_IN, *, replay_pw2d=False):
    """A company's case and its no-report arm under one rule."""
    c = company(seed)
    plain = forecast(c, rule, {NONE: ()})[NONE]
    return case(c, utilisation=utilisation, lead_in=lead_in, replay_pw2d=replay_pw2d), plain


# ---------------------------------------------------------------------------
# Forecast choices, made on one-week store error alone. No cost is computed here.

NONE, PLANNER, SAID, ORACLE = "None", "Planner", "Perfect as said", "Perfect oracle"
DECISIONS = ("depots", "plant", "buyer")


def _blend(weeks, share, decay=1.0):
    return Rule("blend", weeks, share, decay, level=True)


BLENDS = tuple(_blend(w, s / 10) for w in (2, 4, 6, 8) for s in range(2, 9))
# Amendment D's grid starts at two weeks. One and three weeks check that its edge is a true low.
BESIDE = tuple(_blend(w, s / 10) for w in (1, 3) for s in range(2, 9))
DECAYS = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0)
# The choices below are what the full run finds. It fails if it finds anything else.
BLEND = _blend(2, 0.4)
DECAY = 0.8
RULES = {
    "Calendar": Rule("calendar", level=True),
    "Adaptive": Rule("adaptive", level=True),
    "Adjusted 4": Rule("short", 4, level=True),
    "Blend": BLEND,
}
# Not candidates for the base. Each is shown so that its effect can be read.
BESIDES = {
    "Damped blend": _blend(BLEND.weeks, BLEND.share, DECAY),
    "Calendar as released": Rule("calendar"),
}
BASE = "Blend"


def _errors(rows):
    """Scaled one-week error per company, then the mean over companies."""
    frame = pd.DataFrame(rows)
    by_seed = frame.groupby(["method", "seed"]).sum(numeric_only=True)
    out = pd.DataFrame(
        {
            "MASE": by_seed.scaled / by_seed.valid,
            "During": by_seed.event_scaled / by_seed.event_valid,
            "After": by_seed.after_scaled / by_seed.after_valid,
            "MAE": by_seed.ae / by_seed.cells,
            "Depot during": by_seed.event_depot / by_seed.event_depot_cases,
            "Depot after": by_seed.after_depot / by_seed.after_depot_cases,
        }
    )
    return out.groupby("method").mean()


def _blend_seed(seed):
    c = company(seed)
    arms = {
        f"{r.weeks}/{r.share:.1f}": forecast(c, r, {"": ()}, first=START)[""]
        for r in (*BLENDS, *BESIDE)
    }
    return accuracy(c, arms)


def _recovery_seed(job):
    seed, blend = job
    c = company(seed)
    rows = []
    for name, rule in (RULES | {"Blend": blend}).items():
        arms = forecast(
            c, rule, {"no reports": (), "planner": c.planner, "rescale": c.said}, first=START
        )
        arms["leave out"] = forecast(c, rule, {"": c.said}, recover=False, first=START)[""]
        rows += [r | {"method": f"{name} · {r['method']}"} for r in accuracy(c, arms)]
    return rows


def pool_map(function, jobs, workers):
    if workers <= 1:
        return [function(job) for job in jobs]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(function, jobs))


def choose_blend(workers=4):
    """The blend on Amendment D's grid with the lowest one-week store error."""
    rows = [r for part in pool_map(_blend_seed, PANEL, workers) for r in part]
    table = _errors(rows).sort_values("MASE")
    on_grid = [f"{r.weeks}/{r.share:.1f}" for r in BLENDS]
    weeks, share = table.loc[on_grid].MASE.idxmin().split("/")
    return _blend(int(weeks), float(share)), table


def recovery(blend, workers=4):
    """Perfect as said under both treatments of a reported window, for every rule."""
    jobs = [(seed, blend) for seed in PANEL]
    rows = [r for part in pool_map(_recovery_seed, jobs, workers) for r in part]
    return _errors(rows)


def _horizon_seed(job):
    """Store error and signed company error by weeks ahead, without reports."""
    seed, rules = job
    c = company(seed)
    a = c.archive
    stores, products = len(a.customers), len(a.skus)
    rows = []
    for n in range(START, a.n, 7):
        h = a.through(n)
        fitted = calendar(h, AHEAD, c.holiday[n : n + 7 * AHEAD])
        scale = scales(a.orders[:n].reshape(-1, 7, stores, products).sum(1))
        for name, rule in rules.items():
            ahead = outlook(h, rule=rule, weeks=AHEAD, fitted=fitted).stores
            for j in range(min(5, (a.n - n) // 7)):
                actual = a.orders[n + 7 * j : n + 7 * j + 7].sum(0)
                mine = ahead[7 * j : 7 * j + 7].sum(0)
                rows.append(
                    {
                        "seed": seed,
                        "method": name,
                        "ahead": j + 1,
                        "scaled": np.nansum(np.abs(mine - actual) / scale),
                        "valid": np.isfinite(scale).sum(),
                        "company": abs(mine.sum(0) - actual.sum(0)).sum(),
                        "signed": mine.sum() - actual.sum(),
                        "cases": actual.sum(),
                    }
                )
    return rows


def horizons(rules, workers=4):
    """By weeks ahead: scaled store error, company error per case, and company forecast over orders."""
    jobs = [(seed, rules) for seed in PANEL]
    frame = pd.DataFrame([r for part in pool_map(_horizon_seed, jobs, workers) for r in part])
    by_seed = frame.groupby(["method", "ahead", "seed"]).sum()
    out = pd.DataFrame(
        {
            "MASE": by_seed.scaled / by_seed.valid,
            "company": by_seed.company / by_seed.cases,
            "bias": by_seed.signed / by_seed.cases,
        }
    )
    return out.groupby(["method", "ahead"]).mean().unstack("ahead")


def _world(c, event):
    """The same company and noise with one event removed from the orders."""
    from company.design import configuration
    from company.simulation import demand

    cfg = configuration(c.seed)
    first = date.fromisoformat(cfg["start"])
    days = [first + timedelta(days=i) for i in range(cfg["weeks"] * 7)]
    without = {k: v for k, v in cfg["events"].items() if k != event}
    plain, _, _ = demand(cfg | {"events": without}, days, c.seed)
    archive = replace(c.archive, orders=plain.reshape(c.archive.orders.shape))
    return SimpleNamespace(**(vars(c) | {"archive": archive}))


def _reports_seed(job):
    """What the frozen 5% rule does with each event's reports, with the event and without it."""
    seed, rule = job
    c = company(seed)
    rows = []
    for e in EVENTS:
        own = tuple(f for f in c.said if c.labels[f.id] == e)
        real = forecast(c, rule, {"": own}, first=START)[""]
        fake = forecast(_world(c, e), rule, {"": own}, first=START)[""]
        rows.append(
            {
                "seed": seed,
                "event": e,
                "moved": any(real.used),
                "withdrawn": any(real.withdrawn),
                "moved without the event": any(fake.used),
            }
        )
    return rows


def reports(rule, workers=4):
    """Years of 16 in which an event's own reports moved a forecast or were withdrawn."""
    jobs = [(seed, rule) for seed in PANEL]
    frame = pd.DataFrame([r for part in pool_map(_reports_seed, jobs, workers) for r in part])
    return frame.groupby("event").sum(numeric_only=True).drop(columns="seed").loc[list(EVENTS)]


# ---------------------------------------------------------------------------
# The base: each rule's buffers tuned with no reports, then the cheapest rule.


def _steps(low, high, step):
    return tuple(round(low + step * i, 6) for i in range(round((high - low) / step) + 1))


GRIDS = {
    "buffer chilled": _steps(0, 8, 0.25),
    "buffer ambient": _steps(0, 8, 0.25),
    "cover chilled": _steps(1, 6, 0.25),
    "cover ambient": (*_steps(1, 8, 0.5), 10.0, 14.0, 21.0, 28.0),
    # The year's cost is steepest in material cover, so its grid is finest where the low lies.
    "materials": (*_steps(0, 1, 0.02), *_steps(1.1, 4, 0.1)),
}
# One step past each edge, taken if the best value sits on that edge, as Amendment D wrote.
BEYOND = {
    "buffer chilled": (None, 8.25),
    "buffer ambient": (None, 8.25),
    "cover chilled": (0.75, 6.25),
    "cover ambient": (0.5, 35.0),
    "materials": (None, 4.1),
}


def adjust(setting, name, value):
    kind, _, group = name.partition(" ")
    if kind == "materials":
        return replace(setting, materials=value)
    pair = list(getattr(setting, kind))
    pair[group == "ambient"] = value
    return replace(setting, **{kind: tuple(pair)})


def _value(setting, name):
    kind, _, group = name.partition(" ")
    return setting.materials if kind == "materials" else getattr(setting, kind)[group == "ambient"]


def around(setting, grids):
    """Every setting within one grid step of this one, in any combination of the five buffers."""
    options = []
    for name, grid in grids.items():
        i = grid.index(_value(setting, name))
        options.append([grid[j] for j in (i - 1, i, i + 1) if 0 <= j < len(grid)])
    out = []
    for combo in product(*options):
        near = setting
        for name, value in zip(grids, combo, strict=True):
            near = adjust(near, name, value)
        out.append(near)
    return out


def annual(cases, setting_list, **terms):
    """Mean annual no-report cost over companies for each setting."""
    paths = [Path.all(NONE, s) for s in setting_list]
    total = np.zeros(len(paths))
    for k, plain in cases:
        total += simulate(k, {NONE: plain}, paths, **terms)["cost"].sum(0)
    return total / len(cases)


def tune(cases, start=Setting(), floor=0.0, **terms):
    """Coordinate descent over the committed grids. A tie goes to the smaller buffer.

    One buffer at a time can stop short when two buffers trade off, so the
    search ends only where no setting within one step of it, in any
    combination, is cheaper. floor holds material cover at that many weeks or more.
    """
    current, grids, trail = start, {k: list(v) for k, v in GRIDS.items()}, []
    grids["materials"] = [v for v in grids["materials"] if v >= floor]
    current = replace(current, materials=max(current.materials, floor))
    for sweep in range(60):
        before = current
        for name, grid in grids.items():
            while True:
                costs = annual(cases, [adjust(current, name, v) for v in grid], **terms)
                best = int(np.argmin(costs))
                low, high = BEYOND[name]
                if best == 0 and low is not None and low < grid[0]:
                    grid.insert(0, low)
                elif best == len(grid) - 1 and high is not None and high > grid[-1]:
                    grid.append(high)
                else:
                    break
            current = adjust(current, name, grid[best])
            trail.append((sweep, name, grid[best], float(costs[best])))
        if current != before:
            continue
        near = around(current, grids)
        costs = annual(cases, near, **terms)
        here = float(costs[near.index(current)])
        if costs.min() >= here - 1e-9:
            return current, here, trail
        current = near[int(np.argmin(costs))]
        trail.append((sweep, "around", current, float(costs.min())))
    raise ValueError("The search did not settle")


TERMS = ("lead", "frozen", "prebuild", "life", "next_day", "holding", "kit", "margin", "shared")


def _terms(spec):
    return {k: spec[k] for k in TERMS if k in spec}


def _pw2d_case(c, spec=None):
    """Preserve the published sensitivity, including its original capacity window."""
    spec = spec or {}
    return case(
        c, utilisation=spec.get("utilisation"), lead_in=spec.get("lead_in", LEAD_IN), replay_pw2d=True
    )


def _cases(spec, seeds=PANEL):
    rule = (RULES | BESIDES)[spec.get("rule", BASE)]
    job = (rule, spec.get("utilisation"), spec.get("lead_in", LEAD_IN))
    return [base_case(seed, *job, replay_pw2d=True) for seed in seeds]


def _retune(spec):
    setting, cost, _ = tune(_cases(spec), floor=spec.get("floor", 0.0), **_terms(spec))
    return setting, cost


def retune(specs, workers=4):
    """The committed tuning rule under each set of terms. Returns (setting, cost) per label."""
    return dict(zip(specs, pool_map(_retune, list(specs.values()), workers), strict=True))


def _parts_seed(job):
    """One company's year under the base without reports, and with every order known."""
    seed, spec, setting = job
    c = company(seed)
    rule = (RULES | BESIDES)[spec.get("rule", BASE)]
    everything = np.ones((len(c.archive.customers), len(c.archive.skus)), bool)
    arms = forecast(
        c, rule, {NONE: (), KNOWN: ()}, truths={KNOWN: [(everything, 0, c.archive.n)]}
    )
    k = _pw2d_case(c, spec)
    who = {"Base, no reports": (NONE, NONE, NONE), "All three": (KNOWN, KNOWN, KNOWN)}
    for i, d in enumerate(DECISIONS):
        who[f"{d} alone"] = tuple(KNOWN if j == i else NONE for j in range(3))
    year = simulate(k, arms, [Path(*x, setting=setting) for x in who.values()], **_terms(spec))
    chilled = k.start.storage == "chilled"
    f = k.factory
    weekly = f.capacity.sum(0)
    made = np.stack([year["made"][:, :, f.line == i].sum(-1) for i in range(len(f.names))], -1)
    # Weeks of the charged year with three or more public holidays.
    holiday = c.archive.holiday[START : START + 7 * YEAR].reshape(YEAR, 7).sum(1) >= 3
    rows = []
    for i, name in enumerate(who):
        row = {
            "seed": seed,
            "arm": name,
            "cost": year["cost"][:, i].sum(),
            "lost sales": supply.MARGIN * year["lost"][:, i].sum(),
            "write-offs": supply.WASTE * year["waste"][:, i].sum(),
            "finished stock": spec.get("holding", 1.0) * supply.NIGHT * year["nights"][:, i].sum(),
            "materials": spec.get("holding", 1.0)
            * spec.get("kit", supply.KIT)
            * supply.NIGHT
            * year["kit_nights"][:, i].sum(),
            "cases": k.orders[START:].sum(),
            "lost cases": year["lost"][:, i].sum(),
            "lost chilled": year["lost"][:, i][..., chilled].sum(),
            "holiday week lost": year["lost"][:, i][holiday].sum(),
            "written off": year["waste"][:, i].sum(),
            "written off before": year["waste before"][i],
            "chilled days": year["nights"][:, i][..., chilled].sum()
            / k.orders[START:][..., chilled].sum(),
            "ambient days": year["nights"][:, i][..., ~chilled].sum()
            / k.orders[START:][..., ~chilled].sum(),
            "material weeks": year["kit_nights"][:, i].sum() / (7 * (year["made"][:, i] @ f.bom).sum()),
            "held back": year["no_materials"][:, i].sum(),
            "weeks held back": (year["no_materials"][:, i].sum(1) > 0).sum(),
        }
        for j, line in enumerate(f.names):
            row[f"full {line}"] = year["full"][:, i, j].sum() / (7 * YEAR)
            row[f"peak load {line}"] = np.sort(made[:, i, j] / weekly[j])[-13:].mean()
        rows.append(row)
    # Every case the base loses where and when an event could have mattered.
    lost = year["lost"][:, 0]
    a = c.archive
    union = np.zeros(lost.shape, bool)
    for fact in c.oracle:
        stores, products = scope(a, fact)
        cells = np.outer(np.isin(a.depots, np.unique(a.regions[stores])), products)
        first = (np.searchsorted(a.days, np.datetime64(fact.start)) - START) // 7
        last = YEAR if fact.end is None else (
            np.searchsorted(a.days, np.datetime64(fact.end)) - START
        ) // 7 + 5
        window = np.zeros(YEAR, bool)
        window[max(first, 0) : last] = True
        inside = window[:, None, None] & cells
        union |= inside
        rows.append(
            {"seed": seed, "arm": f"scope {c.labels[fact.id]}", "lost cases": lost[inside].sum()}
        )
    rows.append({"seed": seed, "arm": "scope of any event", "lost cases": lost[union].sum()})
    return rows


def parts(spec, setting, seeds=PANEL, workers=4):
    """Where the base's cost comes from, and what knowing every order would save at the same buffers."""
    jobs = [(seed, spec, setting) for seed in seeds]
    return pd.DataFrame([r for part in pool_map(_parts_seed, jobs, workers) for r in part])


def _known_case(job):
    seed, spec = job
    c = company(seed)
    rule = (RULES | BESIDES)[spec.get("rule", BASE)]
    everything = np.ones((len(c.archive.customers), len(c.archive.skus)), bool)
    arm = forecast(c, rule, {KNOWN: ()}, truths={KNOWN: [(everything, 0, c.archive.n)]})[KNOWN]
    return _pw2d_case(c, spec), arm


def known_tuned(spec, workers=4):
    """Every order known, with the buffers tuned for that. What all the information could be worth."""
    cases = pool_map(_known_case, [(seed, spec) for seed in PANEL], workers)
    setting, cost, _ = tune(cases, **_terms(spec))
    return setting, cost


def _halves(job):
    """Tune on one half of the development years and cost the other half."""
    spec, tuned_on = job
    half = PANEL[:8] if tuned_on == 0 else PANEL[8:]
    other = PANEL[8:] if tuned_on == 0 else PANEL[:8]
    setting, own = tune(_cases(spec, half), **_terms(spec))[:2]
    return setting, own, float(annual(_cases(spec, other), [setting], **_terms(spec))[0]), other


def holdout(spec, setting, workers=4):
    """How much dearer the base is on years its buffers were not tuned on."""
    rows = []
    for tuned, own, away, other in pool_map(_halves, [(spec, 0), (spec, 1)], workers):
        here = float(annual(_cases(spec, other), [setting], **_terms(spec))[0])
        rows.append(
            {
                "tuned on": "12001 to 12008" if other == PANEL[8:] else "12009 to 12016",
                "setting": tuned,
                "cost on its own years": own,
                "cost on the other years": away,
                "other years, tuned on all sixteen": here,
            }
        )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# The comparison. Nothing above this line costs a policy that reads a report.

ANSWERS = ("whether", "end", "start", "where", "size")
OPEN = "2026-12-27"  # an end nobody gave: a year past the records
# Two other things a forecaster could assume of a report with no end (Amendment G): days past each close.
ROLLING = {"end, a week more": 7, "end, two weeks more": 14}
AROUND, APART = "Reports used only around South", "Reports used except around South"
TUNED = {
    "Calendar": Setting((4.75, 6.0), (4.0, 5.0), 0.24),
    "Adaptive": Setting((4.75, 5.75), (4.0, 5.0), 0.2),
    "Adjusted 4": Setting((4.75, 6.0), (4.0, 5.0), 0.22),
    "Blend": Setting((5.0, 5.75), (4.0, 4.5), 0.24),
    "Damped blend": Setting((5.0, 6.0), (4.0, 4.5), 0.26),
    "Calendar as released": Setting((4.5, 6.0), (4.5, 5.0), 0.52),
}


def _shift(day, days):
    return (date.fromisoformat(day) + timedelta(days=days)).isoformat()


def _move_ends(facts, days):
    """Every stated end of a temporary event, moved and never before its start."""
    return tuple(
        f if f.end is None else replace(f, end=max(f.start, _shift(f.end, days))) for f in facts
    )


def _first_word(facts):
    """Each event as first reported, with no later correction."""
    return tuple(
        replace(f, status="active", ended_on=None) for f in facts if f.revision_of is None
    )


def ledgers(c, detail=True):
    """Every set of reports the study forecasts from, and the truth overlays some need."""
    said, labels = c.said, c.labels
    everything = np.ones((len(c.archive.customers), len(c.archive.skus)), bool)
    books = {NONE: (), PLANNER: c.planner, SAID: said, ORACLE: c.oracle, KNOWN: ()}
    truths = {KNOWN: [(everything, 0, c.archive.n)]}
    if not detail:
        return books, truths
    wrong, rejected = probes(c.items)
    books |= {
        "Rejected": (*said, *rejected),
        "Unverified": (*said, wrong),
        "A week late": _delayed(said),
        "Ends said a week early": _move_ends(said, -7),
        "Ends said a week late": _move_ends(said, 7),
        "Reopening said a week late": tuple(
            replace(f, end=_shift(f.end, 7)) if f.fact_type == "closure" else f for f in said
        ),
        "First word only": _first_word(said),
    }
    shown = {r["event"]: r for r in notice(c.seed)}
    actual = {labels[f.id]: f for f in c.oracle}
    for e in EVENTS:
        own = [f for f in said if labels[f.id] == e]
        rest = tuple(f for f in said if labels[f.id] != e)
        # What Sela hears herself stays, whoever else is silent.
        hers = tuple(f for f in c.planner if labels[f.id] == e)
        books[e, "whether"] = (*rest, *hers)
        if own[0].fact_type != "lasting_change":
            books[e, "end"] = (*rest, *(replace(f, end=OPEN) for f in own))
            if e == "south":
                books |= {(e, name): books[e, "end"] for name in ROLLING}
        # Without a start, the window opens on the day the orders first show it.
        lag = shown[e]["onset_shown"]
        late = []
        if lag is not None and not np.isnan(lag):
            first = _shift(shown[e]["start"], int(lag))
            for f in own:
                learned = max(f.learned, first)
                if (f.end is None or first <= f.end) and (f.ended_on is None or learned <= f.ended_on):
                    late.append(replace(f, start=first, learned=learned))
        books[e, "start"] = (*rest, *late)
        if all(f.depot and f.customers for f in own):
            # Without its shops a closure cannot be applied ahead. It is then a drop
            # somewhere in the depot, sized from the orders like any other drop.
            books[e, "where"] = (
                *rest,
                *(
                    replace(
                        f,
                        customers=(),
                        fact_type="temporary_drop" if f.fact_type == "closure" else f.fact_type,
                    )
                    for f in own
                ),
            )
        # An upper bound on a size: the orders themselves, inside the true scope and window.
        truth = actual[e]
        mask = np.outer(*scope(c.archive, truth))
        days = c.archive.days
        first = int(np.searchsorted(days, np.datetime64(truth.start)))
        last = c.archive.n if truth.end is None else int(np.searchsorted(days, np.datetime64(truth.end)))
        books[e, "size"] = said
        # Written in only where the event's report is in the ledger: a size, not a warning.
        truths[e, "size"] = [(mask, first, last, frozenset(f.id for f in own))]
    return books, truths


def routes(books, setting):
    """Every path the study simulates: label -> which ledger each decision reads."""

    def split(full, less):
        return {
            (full, less, part): Path(
                *(full if d in part else less for d in DECISIONS), setting=setting
            )
            for r in range(len(DECISIONS) + 1)
            for part in combinations(DECISIONS, r)
        }

    out = {(name, name, ()): Path.all(name, setting) for name in books}
    for full in (SAID, ORACLE, KNOWN):
        out |= split(full, PLANNER)
    for name in books:
        if isinstance(name, tuple):
            # A size is added to what was said. Every other answer is taken away from it.
            out |= split(name, SAID) if name[1] == "size" else split(SAID, name)
    return out


def shapley(cost):
    """Each decision's share of a saving. cost: the decisions reading the fuller ledger -> cost."""
    n = len(DECISIONS)
    share = dict.fromkeys(DECISIONS, 0.0)
    for d in DECISIONS:
        others = [x for x in DECISIONS if x != d]
        for r in range(n):
            for part in combinations(others, r):
                weight = factorial(r) * factorial(n - r - 1) / factorial(n)
                with_d = tuple(x for x in DECISIONS if x in part or x == d)
                share[d] += weight * (cost[part] - cost[with_d])
    return share


def _label(name):
    return " · ".join(name) if isinstance(name, tuple) else name


def spliced(c, arms):
    """Every report's forecast at some closes and the comparator's at the rest (Amendment G).

    AROUND takes every report's forecast at the closes from South's first week
    to four weeks after its last day. APART takes it at every other close.
    South's true dates are the evaluator's: this shows where a loss sits and
    is not a policy anyone could run.
    """
    south = next(r for r in notice(c.seed) if r["event"] == "south")
    first = int(np.searchsorted(c.archive.days, np.datetime64(south["start"])))
    last = first + int(south["days"]) - 1
    told, base = arms[SAID], arms[PLANNER]
    close = ORIGIN + 7 * np.arange(len(told.stores))
    near = (close + 6 >= first) & (close <= last + 28)

    def mix(mask):
        def pick(x, y):
            return np.where(mask.reshape(-1, *[1] * (x.ndim - 1)), x, y)

        return base._replace(
            stores=pick(told.stores, base.stores),
            depots=pick(told.depots, base.depots),
            system=pick(told.system, base.system),
        )

    return {AROUND: mix(near), APART: mix(~near)}


def study(job):
    """One company under one set of terms. Returns small frames."""
    seed, spec = job
    spec = {"rule": BASE, "detail": True} | spec
    rule = (RULES | BESIDES)[spec["rule"]]
    setting = spec.get("setting") or TUNED[spec["rule"]]
    c = company(seed)
    # answers: single-answer ledgers a run without detail still costs.
    keep = tuple(spec.get("answers", ()))
    books, truths = ledgers(c, spec["detail"] or bool(keep))
    if not spec["detail"]:
        names = {NONE, PLANNER, SAID, ORACLE, KNOWN, *keep}
        books = {name: facts for name, facts in books.items() if name in names}
        truths = {name: cells for name, cells in truths.items() if name in names}
    rolling = {name: ROLLING[name[1]] for name in books if isinstance(name, tuple) and name[1] in ROLLING}
    arms = forecast(
        c, rule, books, truths=truths, recover=spec.get("recover", True), rolling=rolling
    )
    k = _pw2d_case(c, spec)
    paths = routes(books, setting)
    if spec["detail"]:
        arms |= spliced(c, arms)
        paths |= {(name, name, ()): Path.all(name, setting) for name in (AROUND, APART)}
    unique = list(dict.fromkeys(paths.values()))
    run = simulate(k, arms, unique, **_terms(spec))
    at = {p: i for i, p in enumerate(unique)}
    chilled = k.start.storage == "chilled"
    holding = spec.get("holding", 1.0) * supply.NIGHT
    margin = spec.get("margin", supply.MARGIN)
    rows = []
    for (full, less, part), p in paths.items():
        i = at[p]
        rows.append(
            {
                "seed": seed,
                "full": _label(full),
                "less": _label(less),
                "part": "+".join(part),
                "cost": run["cost"][:, i].sum(),
                "lost sales": margin * run["lost"][:, i].sum(),
                "write-offs": supply.WASTE * run["waste"][:, i].sum(),
                "finished stock": holding * run["nights"][:, i].sum(),
                "materials": holding * spec.get("kit", supply.KIT) * run["kit_nights"][:, i].sum(),
                "lost chilled": run["lost"][:, i][..., chilled].sum(),
                "lost ambient": run["lost"][:, i][..., ~chilled].sum(),
                "waste": run["waste"][:, i].sum(),
                "no materials": run["no_materials"][:, i].sum(),
                "weeks short": int((run["no_materials"][:, i].reshape(YEAR, -1).sum(1) > 0).sum()),
            }
        )
    out = {"paths": pd.DataFrame(rows)}
    if not spec["detail"]:
        return out
    main = {name: at[paths[name, name, ()]] for name in (NONE, PLANNER, SAID, ORACLE, KNOWN)}
    monday = c.archive.days[START::7].astype(str)
    south = list(k.start.depots).index("South")
    out["weekly"] = pd.DataFrame(
        [
            {
                "seed": seed,
                "date": monday[w],
                "method": name,
                "cost": run["cost"][w, i],
                "lost": run["lost"][w, i].sum(),
                "waste": run["waste"][w, i].sum(),
                "south lost": run["lost"][w, i][south].sum(),
            }
            for name, i in main.items()
            for w in range(YEAR)
        ]
    )
    less = "south", "whether"
    i, j = at[paths[SAID, SAID, ()]], at[paths[less, less, ()]]
    told, untold = arms[SAID].system[-YEAR:], arms[less].system[-YEAR:]
    out["south"] = pd.DataFrame(
        [
            {
                "seed": seed,
                "date": monday[w],
                "cost with": run["cost"][w, i],
                "cost without": run["cost"][w, j],
                "lost with": run["lost"][w, i].sum(),
                "lost without": run["lost"][w, j].sum(),
                "forecast with": told[w, :7].sum(),
                "forecast without": untold[w, :7].sum(),
            }
            for w in range(YEAR)
        ]
    )
    scored = {x: arms[x] for x in (NONE, PLANNER, SAID, ORACLE, "Rejected")}
    # The frozen gate compares with the released Calendar rule, without reports.
    scored["Calendar alone"] = forecast(c, Rule("calendar"), {NONE: ()}, first=START)[NONE]
    out["accuracy"] = pd.DataFrame(accuracy(c, scored))
    # Specificity: inert items admit nothing and move nothing, anywhere.
    a, b = arms[SAID], arms["Rejected"]
    i, j = at[paths[SAID, SAID, ()]], at[paths["Rejected", "Rejected", ()]]
    wrong, rejected = probes(c.items)
    moved = 0
    for values in run.values():
        moved += int((values[:, i] != values[:, j]).sum() if values.ndim > 1 else values[i] != values[j])
    out["specific"] = pd.DataFrame(
        [
            {
                "seed": seed,
                "admitted": sum(len(as_of(rejected, str(d))) for d in c.archive.days[START - 1 :: 7]),
                "forecast": int(sum((x != y).sum() for x, y in zip(a[:3], b[:3], strict=True))),
                "plan": moved,
                "false claim used": sum(wrong.id in used for used in arms["Unverified"].used),
            }
        ]
    )
    out["notice"] = pd.DataFrame(notice(seed))
    finance = []
    actual = k.orders.sum(1)
    # The company forecast for each charged week, made at its own close and four closes earlier.
    level = []
    for name in (NONE, PLANNER, SAID, ORACLE):
        system = arms[name].system
        for w in range(YEAR):
            n, row = START + 7 * w, len(system) - YEAR + w
            level.append(
                {
                    "seed": seed,
                    "date": monday[w],
                    "method": name,
                    "orders": actual[n : n + 7].sum(),
                    "one": system[row, :7].sum(),
                    "five": system[row - 4, 28:35].sum(),
                }
            )
    out["level"] = pd.DataFrame(level)
    for name in (NONE, PLANNER, SAID, ORACLE):
        system = arms[name].system[-YEAR:]
        for w in range(YEAR - 4):
            n = START + 7 * w
            finance.append(
                {
                    "seed": seed,
                    "method": name,
                    "error": abs(system[w, :28].sum() - actual[n : n + 28].sum()),
                    "cases": actual[n : n + 28].sum(),
                }
            )
    out["finance"] = pd.DataFrame(finance)
    return out


def run(spec=None, seeds=DEV_SEEDS, workers=4):
    parts = pool_map(study, [(seed, spec or {}) for seed in seeds], workers)
    return {k: pd.concat([p[k] for p in parts], ignore_index=True) for k in parts[0]}


# ---------------------------------------------------------------------------
# One command.

JUICE = ("Fill A", "Fill B")
ROBUST = {
    "Calendar as the base": {"rule": "Calendar"},
    "Adaptive as the base": {"rule": "Adaptive"},
    "Adjusted 4 as the base": {"rule": "Adjusted 4"},
    "Damped blend as the base": {"rule": "Damped blend"},
    "Juice lines tighter, 85.2% used": {"utilisation": dict.fromkeys(JUICE, 0.852)},
    "Juice lines looser, 63.3% used": {"utilisation": dict.fromkeys(JUICE, 0.633)},
    "Purchasing lead one week, the shortest the model can run": {"lead": 1},
    "Purchasing lead two weeks": {"lead": 2},
    "Purchasing lead eight weeks": {"lead": 8},
    "Schedule fixed a week further ahead": {"frozen": 1},
    "Plant builds ahead of a peak": {"prebuild": True},
    "Output can be sold only from the next day": {"next_day": True},
    "Chilled life five selling days": {"life": 5},
    "Chilled life fourteen selling days": {"life": 14},
    "Holding costs 25% a year, not 7.37%": {"holding": 25 / 7.37},
    "Material cover held at a week or more": {"floor": 1.0},
    "A kit carried at half a case, as Amendment D had it": {"kit": 0.5},
    "Every arm's buffer from the no-report errors, as Amendment D had it": {"shared": NONE},
    "No lead-in: the year starts from inherited stock, as Amendment D had it": {"lead_in": 0},
    "Buffers left where the search started": {"setting": Setting()},
    # Added after the final review (Amendment G).
    "Reported weeks left out of the level, as PW2c did": {"recover": False, "setting": TUNED[BASE]},
    "A lost sale charged at three times its margin": {"margin": 3 * supply.MARGIN},
    "A lost sale charged at ten times its margin": {"margin": 10 * supply.MARGIN},
}
FLOOR = "Material cover held at a week or more"
SOUTH_END = ("south", "end")
DOC = PathLib(__file__).resolve().parents[1] / "docs" / "headroom.md"
CHECKS = ("All three", *(f"{d} alone" for d in DECISIONS))


def setup(workers=4):
    """Every choice made before reports are compared. Fails if one is not the registered one."""
    blend, blends = choose_blend(workers)
    faded = {f"Blend, decay {d:g}": _blend(blend.weeks, blend.share, d) for d in DECAYS}
    horizon = horizons(RULES | BESIDES | faded, workers)
    later = horizon["MASE"][[2, 3, 4, 5]].mean(axis=1)
    decay = min(DECAYS, key=lambda d: later[f"Blend, decay {d:g}"])
    rescued = recovery(blend, workers)
    tuned = retune({name: {"rule": name} for name in RULES | BESIDES}, workers)
    cheapest = min(RULES, key=lambda name: tuned[name][1])
    found = (blend, decay, {k: v[0] for k, v in tuned.items()}, cheapest)
    if found != (BLEND, DECAY, TUNED, BASE):
        raise SystemExit(f"The setup no longer reproduces: {found}")
    known = parts({}, TUNED[BASE], workers=workers)
    worse = dearer(known)
    if worse:
        raise SystemExit(f"Knowing every order costs more than the base does: {worse}")
    return {
        "blends": blends,
        "horizon": horizon,
        "recovery": rescued,
        "tuned": tuned,
        "parts": known,
        "known tuned": known_tuned({}, workers),
        "holdout": holdout({}, TUNED[BASE], workers),
        "reports": reports(RULES[BASE], workers),
        "lean": lean({}, TUNED[BASE], workers),
    }


def dearer(known):
    """Decisions for which knowing every order costs more than the base, at the base's buffers.

    All three together must save on average. One decision alone fails only if
    its paired 95% interval lies wholly below zero.
    """
    from scipy.stats import ttest_rel

    wide = known[known.arm.isin(("Base, no reports", *CHECKS))].pivot(
        index="seed", columns="arm", values="cost"
    )
    base = wide["Base, no reports"]
    worse = [] if (base - wide["All three"]).mean() > 0 else ["All three"]
    for name in CHECKS:
        if ttest_rel(base, wide[name]).confidence_interval().high < 0:
            worse.append(name)
    return sorted(set(worse))


OWN = (PLANNER, SAID, ORACLE)
CROSSED = "Comparator at the buffers tuned for every report"
FACTORS = (0.97, 0.99, 0.995, 1.005, 1.01, 1.03)


def _own(job):
    """One ledger's forecast on every development year, the buffers tuned for it, each year's cost."""
    name, setting = job
    cases = []
    for seed in PANEL:
        c = company(seed)
        books, _ = ledgers(c, detail=False)
        cases.append((_pw2d_case(c), forecast(c, RULES[BASE], {name: books[name]})[name]))
    if setting is None:
        setting = tune(cases)[0]
    year = [
        float(simulate(k, {NONE: arm}, [Path.all(NONE, setting)])["cost"].sum()) for k, arm in cases
    ]
    return setting, year


def own_tuned(workers=4):
    """Each ledger with buffers tuned for it by the same rule, on the same years (Amendment F).

    CROSSED moves the comparator alone to the buffers tuned for every report:
    a change of buffers with no change of reports (Amendment G).
    """
    out = dict(zip(OWN, pool_map(_own, [(name, None) for name in OWN], workers), strict=True))
    out[CROSSED] = pool_map(_own, [(PLANNER, out[SAID][0])], workers)[0]
    return out


def _lean_seed(job):
    """One company's year with the no-report forecast scaled, for each decision and for all three."""
    seed, spec, setting = job
    rule = (RULES | BESIDES)[spec.get("rule", BASE)]
    k, plain = base_case(
        seed, rule, spec.get("utilisation"), spec.get("lead_in", LEAD_IN), replay_pw2d=True
    )
    arms = {NONE: plain}
    for f in FACTORS:
        arms[f"{f:g}"] = plain._replace(
            stores=plain.stores * f, depots=plain.depots * f, system=plain.system * f
        )
    labels, paths = [("", 1.0)], [Path.all(NONE, setting)]
    for f in FACTORS:
        for who in ("all", *DECISIONS):
            labels.append((who, f))
            reads = (f"{f:g}" if who in ("all", d) else NONE for d in DECISIONS)
            paths.append(Path(*reads, setting=setting))
    year = simulate(k, arms, paths, **_terms(spec))
    return [
        {"seed": seed, "reads": who, "factor": f, "cost": year["cost"][:, i].sum()}
        for i, (who, f) in enumerate(labels)
    ]


def lean(spec, setting, workers=4):
    """What a forecast that is merely lower or higher costs, with no report at all (Amendment G)."""
    jobs = [(seed, spec, setting) for seed in PANEL]
    return pd.DataFrame([r for part in pool_map(_lean_seed, jobs, workers) for r in part])


def robustness(workers=4):
    """The comparison under each changed term, with buffers retuned by the same rule."""
    again = {k: v for k, v in ROBUST.items() if "rule" not in v and "setting" not in v}
    settings = {k: v[0] for k, v in retune(again, workers).items()}
    runs = {}
    for label, spec in ROBUST.items():
        setting = spec.get("setting") or settings.get(label) or TUNED[spec["rule"]]
        terms = spec | {"detail": False, "setting": setting, "answers": (SOUTH_END,)}
        frames = run(terms, seeds=PANEL, workers=workers)
        runs[label] = (setting, frames["paths"])
    return runs


def main(write=False, workers=4):
    from evaluator import value_report as report

    chosen = setup(workers)
    data = run({}, workers=workers)
    runs = robustness(workers)
    own = own_tuned(workers)
    floor = lean(ROBUST[FLOOR], runs[FLOOR][0], workers)
    blocks = (
        report.setup(chosen)
        | report.exhibits(data, chosen)
        | report.after(data["paths"], runs, own, floor)
    )
    page = original = DOC.read_text()
    for name, text in blocks.items():
        start, end = f"<!-- {name} -->", f"<!-- /{name} -->"
        if page.count(start) != 1 or page.count(end) != 1:
            raise ValueError(f"Missing or duplicate exhibit {name}")
        i, j = page.index(start) + len(start), page.index(end)
        page = page[:i] + "\n" + text + "\n" + page[j:]
    if write:
        DOC.write_text(page)
    elif page != original:
        raise SystemExit("PW2d exhibits differ from this run. Check the change before refreshing.")
    print(blocks["pw2d-decision"])
    return data, runs, chosen, own, floor


def trace(seed=TOUR, monday="2025-03-17", depot="South", sku="J01"):
    """One week of one product at one depot, under the comparator and with every report."""
    c = company(seed)
    arms = forecast(c, RULES[BASE], {NONE: (), PLANNER: c.planner, SAID: c.said})
    k = _pw2d_case(c)
    names = (PLANNER, SAID)
    daily = []
    result = simulate(k, arms, [Path.all(x, TUNED[BASE]) for x in names], daily=daily)
    days = c.archive.days
    w = int(np.searchsorted(days, np.datetime64(monday)) - START) // 7
    d, j = list(k.start.depots).index(depot), list(k.start.skus).index(sku)
    juice = k.factory.materials.index("Concentrate")
    rows = []
    for t in range(7):
        n = START + 7 * w + t
        day = daily[7 * w + t]
        for i, name in enumerate(names):
            rows.append(
                {
                    "day": str(days[n]),
                    "method": name,
                    "orders": int(k.orders[n, d, j]),
                    "forecast": round(float(arms[name].depots[w - YEAR, t, d, j]), 1),
                    "target": int(day["target"][i, d, j]),
                    "loaded": int(day["loaded"][i, d, j]),
                    "lost": int(day["lost"][i, d, j]),
                    "plant plan": int(day["plan"][i, j]),
                    "plant made": int(day["made"][i, j]),
                }
            )
    totals = {
        name: {
            "week forecast, company": round(float(arms[name].system[w - YEAR, :7, j].sum()), 1),
            "concentrate ordered that Sunday": int(result["bought"][w, i, juice]),
            "week cost": round(float(result["cost"][w, i]), 2),
            "event weeks cost": round(float(result["cost"][w - 1 : w + 4, i].sum()), 2),
            "year cost": round(float(result["cost"][:, i].sum()), 2),
        }
        for i, name in enumerate(names)
    }
    return pd.DataFrame(rows), totals


def weeks(seed):
    """One company's charged year week by week, under the comparator and with every report.

    Chilled-juice orders, each forecast of them made at the week's own close,
    and each company's cost, lost cases and write-offs.
    """
    c = company(seed)
    names = (PLANNER, SAID)
    arms = forecast(c, RULES[BASE], {PLANNER: c.planner, SAID: c.said})
    k = _pw2d_case(c)
    result = simulate(k, arms, [Path.all(x, TUNED[BASE]) for x in names])
    chilled = k.start.storage == "chilled"
    rows = []
    for w in range(YEAR):
        n = START + 7 * w
        orders = int(k.orders[n : n + 7][..., chilled].sum())
        row = {"monday": str(c.archive.days[n]), "chilled orders": orders}
        for i, name in enumerate(names):
            ahead = arms[name].system[w - YEAR, :7][:, chilled].sum()
            row |= {
                f"{name}: forecast over orders": ahead / orders - 1,
                f"{name}: cost": result["cost"][w, i],
                f"{name}: lost": int(result["lost"][w, i].sum()),
                f"{name}: written off": int(result["waste"][w, i].sum()),
            }
        rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Refresh the PW2d tables")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    main(args.write, args.workers)
