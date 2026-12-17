"""Daily material issues, production, central releases and retail fulfilment."""

from datetime import date, timedelta
from types import SimpleNamespace

import numpy as np

from .catalog import CUSTOMERS, DEPOTS, ITEMS, LINES, SKUS


def window(days, spec, offset=0, length=None):
    start = date.fromisoformat(spec["start"]) + timedelta(days=offset)
    stop = start + timedelta(days=spec["days"] if length is None else length)
    return np.array([start <= d < stop for d in days])


def demand(cfg, days, seed):
    """Plan from trend and calendar. Only actual demand carries local surprises."""
    rng = np.random.default_rng(seed)
    p = cfg["demand"]
    n = len(days)
    t = np.arange(n)
    year_day = np.array([d.timetuple().tm_yday for d in days])
    summer = np.cos(2 * np.pi * (year_day - p["summer_peak_day"]) / 365.25)
    amplitude = [p["juice_amplitude"] if sku[0] == "J" else p["snack_amplitude"] for sku in SKUS]
    season = (1 + summer[:, None] * amplitude) * (1 + p["annual_growth"] * t[:, None] / 365.25)
    size = np.outer(p["region_scale"], p["store_cases"]).reshape(-1)
    mix = np.outer(size, [item[-1] for item in ITEMS])
    mix *= rng.lognormal(0, p["assortment_noise"], mix.shape)
    base = season[:, None, :] * mix
    plan = base.reshape(n, len(DEPOTS), -1, len(SKUS)).sum(axis=2)
    holiday = cfg["controls"]["holiday"]
    festival = window(days, holiday) | window(days, holiday, holiday["cycle_days"])
    calendar = np.take(p["weekday"], t % 7) * (1 + holiday["gain"] * festival)
    mean = base * calendar[:, None, None]
    mean *= rng.lognormal(0, p["day_noise"], (n, 1, 1))
    mean *= rng.lognormal(0, p["store_noise"], (n, len(CUSTOMERS), 1))

    # Persistent taste and reorder shocks within an item, plus independent
    # weekly batching. Both multipliers have unit expectation.
    weeks = (n // 7, len(CUSTOMERS), len(SKUS))
    z = rng.normal(size=weeks)
    rho = p["weekly_persistence"]
    for w in range(1, len(z)):
        z[w] = rho * z[w - 1] + np.sqrt(1 - rho**2) * z[w]
    sigma = p["weekly_sd"]
    scale = p["batch_cv"] ** 2
    batches = rng.gamma(1 / scale, scale, size=weeks)
    mean *= (batches * np.exp(z * sigma - sigma**2 / 2)).repeat(7, axis=0)

    orders = rng.poisson(mean)
    for name, spec in (cfg["events"] | cfg["background"]).items():
        if "customers" not in spec:
            continue
        rng = np.random.default_rng([seed, 201, *name.encode()])
        stores = np.isin(CUSTOMERS, spec["customers"])
        products = np.isin(SKUS, spec.get("products", SKUS))
        active = window(days, spec)
        ix = np.ix_(active, stores, products)
        if name == "renovation":
            orders[ix] = 0
            continue
        key = "loss" if "loss" in spec else "gain"
        size = spec[key]
        if "ranges" in spec:
            lo, hi = spec["ranges"][key]
            # Bounded variation around the draw. Ramps attenuate this peak.
            sd = min(size - lo, hi - size)
            spread = rng.uniform(-sd, sd, (stores.sum(), products.sum())) if sd > 0 else 0
            shape = profile(name, spec, days, active)
            size = np.maximum(0, size + spread) * shape[:, None, None]
        if key == "loss":
            before = orders[ix]
            if name == "kiosks":
                # Some kiosks also lose hotel guests. Couple by case so changing
                # that flow cannot reroll the diversion at any other kiosk.
                ranks = np.arange(before.max())[:, None, None, None]
                keep = rng.random((len(ranks), *before.shape)) >= size
                orders[ix] = ((ranks < before) & keep).sum(0)
            else:
                orders[ix] = rng.binomial(before, 1 - size)
            if name == "fridge":
                # Some of the actual missed orders return, at most once.
                backlog = rng.binomial((before - orders[ix]).sum(0), spec["recovery"])
                length = spec["rebound_days"]
                for i in range(length):
                    restock = rng.binomial(backlog, 2 / (length + 1 - i))
                    orders[np.ix_(window(days, spec, spec["days"] + i, 1), stores, products)] += (
                        restock
                    )
                    backlog -= restock
        else:
            orders[ix] += rng.poisson(mean[ix] * size)
    return orders.reshape(n, len(DEPOTS), -1, len(SKUS)), plan, festival


def profile(name, spec, days, active):
    """Fraction of the customer/product peak reached on each day."""
    t = np.arange(spec["days"])
    left = spec["days"] - t
    if spec.get("lasting"):
        onset = np.minimum(1, (t + 1) / 8)
        if name == "cooler":
            # The extra capacity matters most on busy weekends.
            dow = np.array([d.weekday() for d, on in zip(days, active) if on])
            onset *= np.where(dow >= 4, 1.0, 0.35)
        return onset
    if name == "promotion":
        return np.minimum(1, (t + 1) / 2) * (1 - 0.30 * t / len(t))
    if name == "fridge":
        return np.minimum(1, (t + 1) / 2)
    ramp = {"south": 4, "hotel": 10, "kiosks": 3}.get(name, 1)
    return np.minimum(1, np.minimum(t + 1, left) / ramp)


def schedule(cfg, days, baseline, rng):
    """Ordinary stops fit inside the scheduled shift allowance."""
    lines = np.array(LINES)
    routine = cfg["background"]["routine"]
    downtime = np.zeros_like(baseline, dtype=int)
    reasons = np.full(baseline.shape, "", dtype=object)
    for line in dict.fromkeys(LINES):
        mask = lines == line
        share = baseline[:, mask] / baseline[:, mask].sum(axis=1, keepdims=True)
        ordinary = window(days, routine) & (rng.random(len(days)) < routine["probability"])
        minutes = rng.integers(1, routine["max_minutes"] + 1, len(days)) * ordinary
        downtime[:, mask] = np.rint(share * minutes[:, None]).astype(int)
        reason = rng.choice(routine["reasons"], len(days))
        reasons[:, mask] = np.where(downtime[:, mask], reason[:, None], "")
    return downtime, reasons


def allocation_targets(orders, run_rate, festival):
    """The workbook rolls four completed weeks forward with a holiday allowance."""
    requested = orders.sum(axis=2)
    weight = 1 + 0.35 * festival[:, None, None]
    targets = []
    for t in range(0, len(orders), 7):
        recent = slice(max(t - 28, 0), t)
        level = (requested[recent] / weight[recent]).mean(axis=0) if t else run_rate[0]
        targets.append(np.rint(level * weight[t : t + 7].sum()).astype(int))
    return np.array(targets)


# Materials are metered as case-equivalent kits. Each case takes one ingredient
# portion and one packaging kit. The two sets of lines draw from separate bins.
MATERIALS = {
    "Concentrate": "Blend supplier",
    "Closures": "Packaging supplier",
    "Grain": "Grain supplier",
    "Wrappers": "Packaging supplier",
}


def materials(plan, p):
    lead = p["material_lead_days"]
    juice = np.array(LINES) != "Pack"
    bom = np.stack([juice, juice, ~juice, ~juice], axis=1).astype(int)
    needs = plan @ bom
    opening = needs[: p["material_cover_days"]].sum(axis=0)
    # Purchase against the regular production calendar, with a pipeline already in flight.
    receipts = np.zeros_like(needs)
    receipts[:lead] = needs[:lead]
    return bom, opening, receipts


def simulate(cfg, seed):
    rng = np.random.default_rng([seed, 100])
    n = cfg["weeks"] * 7
    first = date.fromisoformat(cfg["start"])
    if first.weekday():
        raise ValueError("Start the replay on a Monday")
    days = [first + timedelta(days=i) for i in range(n)]
    orders, run_rate, festival = demand(cfg, days, seed)
    targets = allocation_targets(orders, run_rate, festival)
    p = cfg["supply"]
    speed = np.take(p["plant_weekday"], np.arange(n) % 7)
    # The plant budgets for normal seasonal volume with weekly item-level error.
    budget = rng.normal(1, p["weekly_plan_noise"], (n // 7, len(SKUS)))
    regular = np.rint(run_rate.sum(axis=1) * speed[:, None] * budget.repeat(7, axis=0)).astype(int)
    downtime, reasons = schedule(cfg, days, regular, np.random.default_rng([seed, 101]))
    multiplier = rng.normal(1, p["output_noise"], regular.shape)
    plans = np.zeros_like(regular)
    output = np.zeros_like(regular)
    bom, materials_opening, receipts = materials(regular, p)
    # Keep the original PO and due day, even when two trucks arrive together.
    arrivals = np.broadcast_to(np.arange(n)[:, None], receipts.shape).copy()
    late = cfg["background"]["late_grain"]
    arrivals[window(days, late, length=1), list(MATERIALS).index(late["material"])] += late["days"]
    if arrivals.max() >= n:
        raise ValueError("Delayed receipt outside the operating horizon")
    delivered = np.zeros_like(receipts)
    for i in range(len(MATERIALS)):
        np.add.at(delivered[:, i], arrivals[:, i], receipts[:, i])
    available = materials_opening.copy()
    # Inventory index 0 is Central. Remaining sites follow DEPOTS.
    stock = np.zeros((n + 1, 1 + len(DEPOTS), len(SKUS)), dtype=int)
    stock[0, 0] = np.rint(run_rate[0].sum(axis=0) * p["central_cover_days"])
    stock[0, 1:] = np.rint(run_rate[0] * p["depot_cover_days"])
    inbound = np.zeros_like(stock[:-1])
    outbound = np.zeros_like(inbound)
    releases = np.zeros_like(run_rate, dtype=int)
    filled = np.zeros_like(orders)
    transfers = np.zeros(n, dtype=int)
    controls = cfg["controls"]
    move = controls["transfers"]
    sending, receiving = [DEPOTS.index(move[key]) for key in ("origin", "destination")]
    product = SKUS.index(move["sku"])
    redirect = window(days, move)
    caps = np.full_like(releases, np.iinfo(int).max)
    for short in [controls["stockout"], *cfg["background"].values()]:
        if "max_inbound_cases" in short:
            caps[window(days, short), DEPOTS.index(short["depot"]), SKUS.index(short["sku"])] = (
                short["max_inbound_cases"]
            )
    requested = orders.sum(axis=2)
    for t in range(n):
        rate = run_rate[t].sum(axis=0)
        target = rate * (p["central_cover_days"] + p["depot_cover_days"])
        if t % 7 == 0:
            # The planner corrects a gap gradually over the following four weeks.
            adjustment = (target - stock[t].sum(axis=0)) / p["adjustment_days"]
        plans[t] = np.maximum(0, np.rint(regular[t] + adjustment))
        available += delivered[t]
        wanted = np.maximum(0, np.rint(plans[t] * multiplier[t])).astype(int)
        ratios = np.minimum(1, available / np.maximum(1, wanted @ bom))
        output[t] = np.floor(wanted * np.where(bom, ratios, 1).min(axis=1))
        consumed = output[t] @ bom
        available -= consumed
        due = t + p["material_lead_days"]
        if due < n:
            receipts[due] = consumed
            delivered[arrivals[due], np.arange(len(MATERIALS))] += consumed
        inbound[t, 0] = output[t]

        # Refill toward the depot buffer, sharing scarce stock pro rata.
        review = rng.normal(1, p["depot_review_noise"], run_rate[t].shape)
        cover = np.rint(run_rate[t] * p["depot_cover_days"] * review).astype(int)
        need = np.minimum(caps[t], np.maximum(0, requested[t] + cover - stock[t, 1:]))
        pool = stock[t, 0] + output[t]
        releases[t] = np.floor(need * np.minimum(1, pool / np.maximum(1, need.sum(axis=0))))
        inbound[t, 1:] = releases[t]
        outbound[t, 0] = releases[t].sum(axis=0)
        on_hand = stock[t, 1:] + releases[t]
        if redirect[t]:
            qty = min(move["cases"], on_hand[sending, product])
            transfers[t] = qty
            outbound[t, 1 + sending, product] += qty
            inbound[t, 1 + receiving, product] += qty
            on_hand[sending, product] -= qty
            on_hand[receiving, product] += qty

        # Pick in route order. A lost sale is never invoiced or backlogged.
        before = orders[t].cumsum(axis=1) - orders[t]
        filled[t] = np.minimum(orders[t], np.maximum(0, on_hand[:, None, :] - before))
        outbound[t, 1:] += filled[t].sum(axis=1)
        stock[t + 1] = stock[t] + inbound[t] - outbound[t]
    return SimpleNamespace(
        days=days,
        holiday=festival,
        orders=orders,
        targets=targets,
        plans=plans,
        output=output,
        downtime=downtime,
        reasons=reasons,
        arrivals=arrivals,
        delivered=delivered,
        receipts=receipts,
        materials_opening=materials_opening,
        stock=stock,
        inbound=inbound,
        outbound=outbound,
        releases=releases,
        transfers=transfers,
        filled=filled,
        unfilled=requested - filled.sum(axis=2),
    )
