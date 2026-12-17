"""Write the evaluator's answer key from the in-memory run. No read path."""

import json

import numpy as np

from .catalog import CUSTOMERS, DEPOTS, SKUS
from .design import TOUR, shift
from .simulation import window

RETAIL = {
    "fridge": (
        "blocked_demand",
        "The display fridge fails. Staff still serve from a small backup.",
        "Chilled ordering slows. A fraction of missed orders may return after repair.",
    ),
    "south": (
        "borrowed_demand",
        "A rival juice supplier runs out in the South.",
        "Some shoppers switch brands until its deliveries resume.",
    ),
    "renovation": (
        "closure",
        "An independent owner shuts the store for a refit.",
        "The store places no orders while shut.",
    ),
    "hotel": (
        "temporary_drop",
        "A nearby apartment hotel keeps a block shut this summer.",
        "Fewer guests buy juice from the surrounding shops.",
    ),
    "kiosks": (
        "temporary_drop",
        "Road works divert pedestrians from the kiosks.",
        "Passing trade falls while delivery access remains open.",
    ),
    "promotion": (
        "promotion",
        "The independent owner funds a local juice offer.",
        "Orders rise on selected lines and the boost fades.",
    ),
    "shelf": (
        "lasting_change",
        "The new manager reduces chilled facings.",
        "Less display space lowers orders beyond the next few weeks.",
    ),
    "cooler": (
        "lasting_change",
        "The shop used to sell out by midday at weekends. It adds a second cabinet.",
        "Chilled orders can grow, especially on busy days.",
    ),
}


def beliefs(cfg, event, claim):
    """What a source would report. Each update replaces the complete prior belief."""
    key = event["id"]
    spec = cfg["events"].get(key, {})
    stated = {k: event[k] for k in ("start", "end", "places", "customers", "products")}
    if event["fact_type"] == "lasting_change":
        stated["end"] = None
        stated["direction"] = event.get("direction")
    if event["stage"] == "depots":
        # Neither the first missed pick nor a booking error reveals its duration.
        stated["end"] = None
        if key != "transfers":
            stated["start"] = claim["known_from"]
    if key == "holiday":
        stated.update(start=event["second_start"], end=event["second_end"])
    claim.update(belief=stated.copy(), revisions=[])
    if key not in RETAIL:
        return
    first = claim["belief"]
    planner = claim["person"] == "planner"
    central = cfg["seed"] == TOUR
    rng = np.random.default_rng([cfg["seed"], 202, *key.encode()])
    start, end = event["start"], event["end"]
    revision = None
    if key == "renovation" and spec["slip"]:
        first["end"] = shift(end, -spec["slip"])
        # The update misses the first expected reopening, including for the rep.
        revision = shift(first["end"], 3 if planner else 2)
    elif key == "south":
        first["customers"] = first["customers"][:-2]
        first["end"] = shift(end, -3 if central else int(rng.choice([-5, -2, 0, 4, 7])))
        revision = shift(start, 9 if central else int(rng.integers(7, 14)))
        # Better coverage after more calls, still no guarantee about restocking.
        if not central:
            stated["end"] = shift(end, int(rng.choice([-3, 0, 0, 2, 5])))
    elif key == "promotion":
        first["end"] = shift(end, -2)
        if not planner:
            first["quote"] = "I reckon we'll triple our orders."
        revision = shift(start, 6 if planner else 4)
    elif key == "hotel":
        first["customers"] = first["customers"][:-1]
        first["start"] = shift(start, 3)
        first["end"] = shift(end, 7 if central else int(rng.choice([-7, 0, 7])))
    elif key in ("fridge", "kiosks"):
        first["end"] = shift(end, 2 if central else int(rng.choice([-2, 0, 1, 3])))
    elif key == "shelf":
        first["start"] = shift(start, 4 if central else int(rng.integers(0, 7)))
    if revision:
        claim["revisions"].append({"known_from": revision, "belief": stated})


def write_answers(folder, cfg, run):
    folder.mkdir(parents=True, exist_ok=True)
    records, knowledge = [], {}
    specs = cfg["events"] | cfg["controls"] | cfg["background"]
    kinds = {
        key: kind
        for block, kind in [
            ("events", "event"),
            ("controls", "control"),
            ("background", "background"),
        ]
        for key in cfg[block]
    }
    types = {k: v[0] for k, v in RETAIL.items()} | {
        "drift": "lasting_change",
        "false_claim": "promotion",
    }

    def regions(customers):
        return [d for d in DEPOTS if any(c.startswith(d[0]) for c in customers)]

    def add(key, stage, places, products, customers, cause, effect, **extra):
        spec = specs[key]
        start = spec["start"]
        end = shift(start, spec["days"] - 1)
        records.append(
            dict(
                id=key,
                kind=kinds[key],
                fact_type=types.get(key, "none"),
                start=start,
                end=end,
                stage=stage,
                places=places,
                products=products,
                customers=customers,
                cause=cause,
                effect=effect,
                **extra,
            )
        )
        knowledge[key] = []
        for person, (delay, probability) in cfg["knowledge"].get(key, {}).items():
            knowledge[key].append(
                {
                    "person": person,
                    "known_from": shift(start, spec["delay"] if delay == "draw" else delay),
                    "mention_probability": probability,
                }
            )

    for key, spec in cfg["events"].items():
        _, cause, effect = RETAIL[key]
        customers = spec["customers"]
        details = {
            k: spec[k] for k in ("loss", "gain", "recovery", "rebound_days", "slip") if k in spec
        }
        if spec.get("lasting"):
            details["direction"] = "up" if "gain" in spec else "down"
        else:
            details["normal_from"] = shift(spec["start"], spec["days"])
        add(
            key, "retail", regions(customers), spec["products"], customers, cause, effect, **details
        )

    holiday = specs["holiday"]
    second = shift(holiday["start"], holiday["cycle_days"])
    add(
        "holiday",
        "retail",
        DEPOTS,
        SKUS,
        CUSTOMERS,
        "An annual holiday follows a moving calendar.",
        "All stores order more. Both dates are public calendar features.",
        second_start=second,
        second_end=shift(second, holiday["days"] - 1),
        gain=holiday["gain"],
    )
    move = specs["transfers"]
    add(
        "transfers",
        "depots",
        [move["origin"], move["destination"]],
        [move["sku"]],
        [],
        "The warehouse books inter-depot transfers as sales.",
        "Warehouse sales exceed invoiced shipments. Customer demand is unchanged.",
        daily_cases=move["cases"],
        total_cases=int(run.transfers.sum()),
    )
    for key in ("stockout", "short_east", "short_west", "short_south"):
        short = specs[key]
        depot, sku = short["depot"], short["sku"]
        lost = run.unfilled[:, DEPOTS.index(depot), SKUS.index(sku)]
        dates = [
            d.isoformat()
            for d, active, qty in zip(run.days, window(run.days, short), lost)
            if active and qty > 0
        ]
        add(
            key,
            "depots",
            [depot],
            [sku],
            [c for c in CUSTOMERS if c[0] == depot[0]],
            "Replenishment is constrained until the depot exhausts its buffer.",
            "Recorded demand goes unfilled at zero closing stock.",
            unfilled_dates=dates,
            unfilled_cases=int(lost[window(run.days, short)].sum()),
        )
        if dates:
            for knower in knowledge[key]:
                knower["known_from"] = max(knower["known_from"], dates[0])

    add(
        "routine",
        "plant",
        ["Fill A", "Fill B", "Pack"],
        SKUS,
        [],
        "Regular changeovers, cleaning and short mechanical stops.",
        "The plant logs ordinary downtime within the shift allowance.",
    )
    late = specs["late_grain"]
    add(
        "late_grain",
        "suppliers",
        [late["material"]],
        [s for s in SKUS if s.startswith("S")],
        [],
        "One delivery arrives late.",
        "Stock on hand covers production.",
        received=shift(late["start"], late["days"]),
    )
    for key in ("dip", "spike", "drift"):
        spec = specs[key]
        add(
            key,
            "retail",
            regions(spec["customers"]),
            SKUS,
            spec["customers"],
            "No cause recorded.",
            "Lower demand persists to the last observation."
            if key == "drift"
            else "A single day of ordinary store variation.",
            **{k: spec[k] for k in ("gain", "loss") if k in spec},
        )

    claim = specs["false_claim"]
    add(
        "false_claim",
        "retail",
        regions(claim["customers"]),
        SKUS,
        claim["customers"],
        "A rep mistakenly recalls a store promotion.",
        "No promotion was run. Orders follow ordinary demand.",
        actual_gain=0,
        is_true=False,
    )
    knowledge["false_claim"] = [
        {
            "person": claim["speaker"],
            "known_from": claim["start"],
            "is_true": False,
            "mention_probability": claim["mention_probability"],
            "fact": "The store ran a promotion this week.",
        }
    ]

    for event in records:
        for claim in knowledge[event["id"]]:
            beliefs(cfg, event, claim)

    for name, value in [("events", records), ("people", cfg["people"]), ("knowledge", knowledge)]:
        (folder / f"{name}.json").write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
