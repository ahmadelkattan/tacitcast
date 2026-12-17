"""A plant, a buyer and four depots that all plan from the same forecast.

At each Sunday close the company fixes three things:

* the plant's schedule for Monday to Sunday, within each line's capacity;
* one purchase order per material, due on a Monday some weeks later;
* seven order-up-to targets for each depot and product.

Each day the plant makes its own schedule times that day's yield, Central tops
every depot up to its target, and orders are served from depot stock. Chilled
cases expire after LIFE selling days. A path is one policy. Paths never
interact, and none sees what the historical plant made.

Nothing is owed from one day to the next. A sale the plan expects to miss is
lost, and each day's quantity is worked out afresh from the stock the plan
expects to have.
"""

from typing import NamedTuple

import numpy as np

from plan import Inventory, Outlets, allocate

LIFE = 7  # selling days for a chilled case, counting the day it is made
MARGIN = 0.26  # lost contribution per missed case
WASTE = 1 - MARGIN  # per case written off
NIGHT = WASTE * 0.0737 / 365  # financing per case-night
# US Census Bureau, Annual Survey of Manufactures 2021, food manufacturing (NAICS 311):
# cost of materials $552.7 billion of $904.1 billion shipped.
MATERIALS = 552.7 / 904.1
KIT = MATERIALS / (2 * WASTE)  # one of a case's two kits, as a share of the case's cost
# Federal Reserve G.17, 1972-2025 average utilisation: beverage and tobacco, food.
UTILISATION = {"Fill A": 0.748, "Fill B": 0.748, "Pack": 0.822}
# docs/schema.md: one ingredient portion and one packaging kit per case.
RECIPE = {
    "Concentrate": ("Fill A", "Fill B"),
    "Closures": ("Fill A", "Fill B"),
    "Grain": ("Pack",),
    "Wrappers": ("Pack",),
}
UNLIMITED = 10**12


class Plant(NamedTuple):
    names: tuple  # line names
    line: np.ndarray  # line of each product
    capacity: np.ndarray  # weekday × line, whole cases a day
    materials: tuple
    bom: np.ndarray  # product × material, kits per case
    kits: np.ndarray  # materials on hand at the snapshot's close


def plant(tables, archive, h, utilisation=None, *, replay_pw2d=False):
    """Lines and their capacity, and the materials on hand at the snapshot's close.

    Rate each weekday from the completed weeks before simulation starts.
    Only the frozen PW2d exhibits use the whole first year, which included
    ten weeks of production after the opening stock snapshot.
    """
    utilisation = UTILISATION | (utilisation or {})
    production = tables["production"]
    made = production[production.date <= h.cutoff].drop_duplicates("sku").set_index("sku").line
    names = tuple(dict.fromkeys(made))
    line = np.array([names.index(made[sku]) for sku in h.skus])
    if replay_pw2d and archive.n < 364:
        raise ValueError("PW2d needs the first year of production records")
    output = archive.made[:364] if replay_pw2d else h.made[:h.n]
    if not len(output) or len(output) % 7:
        raise ValueError("Need complete weeks of production records")
    first = np.stack([output[:, line == i].sum(1) for i in range(len(names))], axis=1)
    weekday = first.reshape(-1, 7, len(names)).mean(0)
    capacity = np.floor(weekday / np.array([utilisation[x] for x in names])).astype(np.int64)
    materials = tuple(tables["materials"].material)
    bom = np.array([[int(names[i] in RECIPE[m]) for m in materials] for i in line])
    receipts = tables["receipts"]
    received = receipts[receipts.date <= h.cutoff].groupby("material").kits.sum()
    opening = tables["materials"].set_index("material").opening_kits
    kits = np.array([opening[m] + received.get(m, 0) for m in materials]) - h.made.sum(0) @ bom
    if (kits < 0).any():
        raise ValueError("Material records do not reconcile")
    return Plant(names, line, capacity, materials, bom, kits.astype(np.int64))


def yields(archive):
    """Each day's cases made per case planned. The only trace of history a path meets."""
    planned = archive.planned[: archive.n]
    return np.divide(
        archive.made, planned, out=np.ones(planned.shape), where=planned > 0
    )


def _serve(bins, demand):
    """Take demand from the oldest cases first. Return what could not be served."""
    short = np.maximum(demand - bins.sum(-1), 0)
    left = bins.cumsum(-1) - demand[..., None]
    np.clip(left, 0, bins, out=bins)
    return short


def _age(bins, chilled):
    """Close a day. Chilled cases on their last day expire. Ambient ones carry over."""
    carried = np.where(chilled, 0, bins[..., 0])
    bins[..., :-1] = bins[..., 1:]
    bins[..., -1] = 0
    bins[..., 0] += carried


def _within(cases, capacity, line):
    """Share each line's capacity among its products in proportion to what was asked."""
    out = cases.copy()
    for i, limit in enumerate(capacity):
        ix = line == i
        asked = cases[:, ix]
        over = asked.sum(1) > limit
        if over.any():
            cap = np.full((int(over.sum()), 1), limit, dtype=np.int64)
            out[np.ix_(over, ix)] = allocate(asked[over][..., None], cap)[..., 0]
    return out


def _spare(more, made, capacity, line):
    """Add work to a day already planned, within the room each line has left."""
    out = made.copy()
    for i, limit in enumerate(capacity):
        ix = line == i
        asked = more[:, ix]
        room = np.maximum(limit - made[:, ix].sum(1), 0)
        tight = asked.sum(1) > room
        if tight.any():
            asked = asked.copy()
            asked[tight] = allocate(asked[tight][..., None], room[tight][:, None])[..., 0]
        out[:, ix] += asked
    return out


def schedule(
    bins, demand, cover, chilled, factory, *, fixed=None, days=7, prebuild=False, delay=0
):
    """Daily output that keeps `cover` days of forecast in the system.

    bins: path × product × age, the system's stock after tonight's close.
    demand: path × day × product, the forecast from tomorrow, a Monday.
    cover: path × product, days.
    fixed: path × day × product already scheduled, which is kept as it is.

    A day's quantity is what the forecast says would run short over the next
    `cover` days if nothing more were made, leaving out stock that would
    expire first. A line asked for more than its capacity shares it between
    its products, and the next day starts again from the stock that is left.

    With prebuild, work beyond a line's capacity is first moved to earlier
    days. Each day then makes what it needs itself, and the moved work only
    where the line still has room, so building ahead never displaces a need.

    With delay 1 a day's output can be sold only from the next day, so each
    day's quantity looks at the days that follow it.
    """
    paths, horizon, products = demand.shape
    reach = int(np.ceil(cover.max()))
    span = days + (7 if prebuild else 0)
    if delay not in (0, 1):
        raise ValueError("Output is ready the same day or the next")
    if horizon < span + reach + delay or cover.shape != (paths, products) or (cover < 0).any():
        raise ValueError("The forecast does not reach the cover days")
    held = 0 if fixed is None else fixed.shape[1]

    def run(length, limited, floor=None):
        state = bins.astype(float)
        out = np.zeros((paths, length, products), dtype=np.int64)
        for d in range(length):
            if delay:
                _serve(state, demand[:, d])
            if d < held:
                make = fixed[:, d]
            else:
                trial, short = state.copy(), np.zeros((paths, products))
                if delay:
                    _age(trial, chilled)
                for j in range(reach):
                    short += _serve(trial, demand[:, d + delay + j] * np.clip(cover - j, 0, 1))
                    _age(trial, chilled)
                make = np.rint(short).astype(np.int64)
                if limited:
                    make = _within(make, factory.capacity[d % 7], factory.line)
                if floor is not None:
                    more = np.maximum(floor[:, d] - make, 0)
                    make = _spare(more, make, factory.capacity[d % 7], factory.line)
            out[:, d] = make
            state[..., -1] += make
            if not delay:
                _serve(state, demand[:, d])
            _age(state, chilled)
        return out

    if not prebuild:
        return run(days, True)
    ahead = run(span, False)  # what a plant without limits would make
    for d in range(span - 1, held, -1):
        allowed = _within(ahead[:, d], factory.capacity[d % 7], factory.line)
        ahead[:, d - 1] += ahead[:, d] - allowed
        ahead[:, d] = allowed
    return run(days, True, ahead)


class Company:
    """Independent paths through one year. Call plan at each Sunday close, then seven days."""

    def __init__(
        self, h, factory, paths, *, lead=4, frozen=0, prebuild=False, life=LIFE, next_day=False
    ):
        if h.n % 7 or lead < 1 or frozen < 0:
            raise ValueError("Start at a Sunday close with a positive purchasing lead")
        self.factory, self.lead, self.frozen, self.prebuild = factory, lead, frozen, prebuild
        # next_day: today's output reaches Central only after today's dispatch.
        self.next_day = next_day
        self.outlets = Outlets(h)
        self.stock = Inventory(h, self.outlets, paths, life)
        self.chilled = h.storage == "chilled"
        self.kits = np.tile(factory.kits, (paths, 1))
        self.due = self.fixed = self.targets = self.today = None
        self._reset()

    def _reset(self):
        paths, sites, products = self.stock.stock.shape
        self.week = {
            "lost": np.zeros((paths, sites - 1, products), dtype=np.int64),
            "waste": np.zeros((paths, sites, products), dtype=np.int64),
            "nights": np.zeros((paths, sites, products), dtype=np.int64),
            "kit_nights": np.zeros(self.kits.shape, dtype=np.int64),
            "made": np.zeros((paths, products), dtype=np.int64),
            "over_capacity": np.zeros((paths, products), dtype=np.int64),
            "no_materials": np.zeros((paths, products), dtype=np.int64),
            "full": np.zeros((paths, len(self.factory.names)), dtype=np.int64),
            "short_days": np.zeros((paths, len(self.factory.names)), dtype=np.int64),
            "sent": np.zeros((paths, sites - 1, products), dtype=np.int64),
        }
        self.opening = self.stock.stock.sum(1)

    def plan(self, depots, system, buy, buffer, cover, materials):
        """Fix next week's targets, schedule and purchase orders.

        depots: path × 7 × depot × product, expected cases a day, for the targets.
        system: path × day × product, expected company cases a day, for the plant.
        buy: path × (lead + 1) × product, expected cases a week, for the buyer.
        buffer: path × depot × product, in units of sqrt(expected cases).
        cover: path × product, plant cover in days.
        materials: path, material cover in weeks.
        """
        if self.stock.open_day or self.stock.n % 7 or self.today is not None:
            raise ValueError("Plan once at each Sunday close")
        paths, sites, products = self.stock.stock.shape
        if (
            depots.shape != (paths, 7, sites - 1, products)
            or buy.shape != (paths, self.lead + 1, products)
            or buffer.shape != (paths, sites - 1, products)
            or materials.shape != (paths,)
            or any((x < 0).any() or not np.isfinite(x).all() for x in (depots, system, buy, buffer))
        ):
            raise ValueError("Expected finite nonnegative forecasts for every path")
        self.targets = self.outlets.targets(depots, buffer[:, None])

        use = buy @ self.factory.bom
        if self.due is None:
            # Orders already in flight match the use expected in their weeks.
            self.due = np.rint(use[:, : self.lead]).astype(np.int64)
        level = use.sum(1) + materials[:, None] * use.mean(1)
        order = np.maximum(0, np.rint(level - self.kits - self.due.sum(1))).astype(np.int64)
        self.due = np.concatenate((self.due, order[:, None]), axis=1)

        made = schedule(
            self.stock.bins.sum(1),
            system,
            cover,
            self.chilled,
            self.factory,
            fixed=self.fixed,
            days=7 * (self.frozen + 1),
            prebuild=self.prebuild,
            delay=int(self.next_day),
        )
        self.today, self.fixed = made[:, :7], made[:, 7:] if self.frozen else None
        f = self.factory
        for i in range(len(f.names)):
            filled = self.today[:, :, f.line == i].sum(-1) >= f.capacity[:, i]
            self.week["full"][:, i] = filled.sum(1)
        # PW2c capped a week's releases at Central stock plus planned output. Here
        # each day's release is limited only by the cases Central really holds.
        self.stock.approve(np.full((paths, products), float(UNLIMITED)))
        return order

    def step(self, orders, ratio):
        """One day: receipts, output, depot refills, then orders by depot and product."""
        if self.today is None:
            raise ValueError("Plan the week first")
        t = self.stock.n % 7
        f = self.factory
        if t == 0:
            self.kits = self.kits + self.due[:, 0]
            self.due = self.due[:, 1:]
        asked = np.maximum(0, np.rint(self.today[:, t] * ratio)).astype(np.int64)
        want = _within(asked, f.capacity[t], f.line)
        share = np.minimum(1, self.kits / np.maximum(1, want @ f.bom))
        made = np.floor(want * np.where(f.bom > 0, share[:, None, :], 1).min(-1)).astype(np.int64)
        self.kits = self.kits - made @ f.bom
        if self.next_day:
            sent, _ = self.stock.issue(np.zeros_like(made), self.targets[:, t])
            flows = self.stock.close(orders, receipt=made)
        else:
            sent, _ = self.stock.issue(made, self.targets[:, t])
            flows = self.stock.close(orders)
        w = self.week
        w["lost"] += flows.lost
        w["waste"] += flows.expired
        w["nights"] += flows.kept
        w["kit_nights"] += self.kits
        w["made"] += made
        w["over_capacity"] += asked - want
        w["no_materials"] += want - made
        for i in range(len(f.names)):
            w["short_days"][:, i] += (want - made)[:, f.line == i].sum(1) > 0
        w["sent"] += sent
        self.demand = getattr(self, "demand", 0) + orders.sum(0)
        if self.stock.n % 7 == 0:
            self.today = None
        self.last = {"made": made, "sent": sent, "loaded": flows.loaded, "lost": flows.lost}
        return made

    def settle(self):
        """The closed week's flows by path, after checking every case is accounted for."""
        if self.stock.n % 7 or self.today is not None or self.stock.open_day:
            raise ValueError("Settle a completed week")
        w = self.week
        expected = (
            self.opening + w["made"] - self.demand + w["lost"].sum(1) - w["waste"].sum(1)
        )
        if not np.array_equal(expected, self.stock.stock.sum(1)) or (self.stock.bins < 0).any():
            raise ValueError("Stock did not reconcile")
        if (self.kits < 0).any():
            raise ValueError("Materials did not reconcile")
        self.demand = 0
        self._reset()
        return w


def cost(week, holding=1.0, kit=KIT, margin=MARGIN):
    """Charges for one settled week, by path.

    holding scales the financing rate. kit is a material kit's cost as a
    share of a finished case's. margin is what one lost case is charged.
    """
    return (
        margin * week["lost"].sum((1, 2))
        + WASTE * week["waste"].sum((1, 2))
        + holding * NIGHT * week["nights"].sum((1, 2))
        + holding * kit * NIGHT * week["kit_nights"].sum(1)
    )
