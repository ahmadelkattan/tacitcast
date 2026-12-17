"""When does a person know, and when do the orders show it? No forecast, plan or cost.

The detection rule is written to favour the data. It is told the true stores,
products and direction of every event, which no working monitor would know.

For a trailing window of w days ending at close d, take the scope's requested
cases divided by the same products' cases at every other store (the peers).
The reference is that ratio over the 182 closes before the true start. Onset is
shown at the first close on or after the start where the ratio sits three
reference standard deviations from the reference mean, in the true direction,
for any w in 1, 3 or 7. The end of a temporary event is shown at the first
close after the true end where the ratio has moved three of the same standard
deviations back from its own mean during the event. An end counts only in a
year whose onset was shown.
"""

import json
import tempfile
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from company.catalog import CUSTOMERS, SKUS
from company.design import configuration
from company.scenarios import write_answers
from company.simulation import demand, simulate, window
from evaluator.development import DEV_SEEDS

WINDOWS = (1, 3, 7)
REFERENCE = 182
SIGMAS = 3.0
EVENTS = ("fridge", "south", "renovation", "hotel", "kiosks", "promotion", "shelf", "cooler")


def _days(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def shown(scope, peers, start, end, direction):
    """Indexes of the closes at which onset and end are shown, or None."""
    onset = finish = None
    for w in WINDOWS:
        kernel = np.ones(w)
        top = np.convolve(scope, kernel)[w - 1 : len(scope)]
        bottom = np.convolve(peers, kernel)[w - 1 : len(peers)]
        ratio = top / np.maximum(bottom, 1)
        # ratio[i] closes on day i + w - 1.
        close = np.arange(len(ratio)) + w - 1
        before = ratio[(close >= start - REFERENCE) & (close < start)]
        mean, sd = before.mean(), before.std()
        if sd == 0:
            continue
        z = direction * (ratio - mean) / sd
        hit = close[(close >= start) & (z >= SIGMAS) & ((end is None) | (close <= (end or 0)))]
        if len(hit) and (onset is None or hit[0] < onset):
            onset = int(hit[0])
        if end is None:
            continue
        inside = ratio[(close >= start + w - 1) & (close <= end)]
        if not len(inside):
            continue
        back = -direction * (ratio - inside.mean()) / sd
        hit = close[(close > end) & (back >= SIGMAS)]
        if len(hit) and (finish is None or hit[0] < finish):
            finish = int(hit[0])
    # Orders cannot show the end of something they never showed.
    return onset, None if onset is None else finish


def notice(seed):
    """One row per event for one company. Reads the answer key, never a forecast."""
    cfg = configuration(seed)
    run = simulate(cfg, seed)
    with tempfile.TemporaryDirectory() as path:
        write_answers(Path(path), cfg, run)
        knowledge = json.loads((Path(path) / "knowledge.json").read_text())
    days = run.days
    first_day = days[0].isoformat()
    orders = run.orders.reshape(len(days), len(CUSTOMERS), len(SKUS))
    year = np.array([d.isoformat() >= "2024-12-30" for d in days])
    annual = orders[year].sum()
    rows = []
    for key in EVENTS:
        spec = cfg["events"][key]
        stores = np.isin(CUSTOMERS, spec["customers"])
        products = np.isin(SKUS, spec["products"])
        active = window(days, spec)
        start = int(np.flatnonzero(active)[0])
        lasting = bool(spec.get("lasting"))
        end = None if lasting else int(np.flatnonzero(active)[-1])
        direction = 1 if "gain" in spec else -1
        scope = orders[:, stores][:, :, products].sum((1, 2)).astype(float)
        peers = orders[:, ~stores][:, :, products].sum((1, 2)).astype(float)
        onset, finish = shown(scope, peers, start, end, direction)

        without = {k: v for k, v in cfg["events"].items() if k != key}
        plain, _, _ = demand(cfg | {"events": without}, days, seed)
        plain = plain.reshape(orders.shape)
        change = (orders - plain).sum()
        # The same rule on the same year and noise with the event taken out.
        false_onset, _ = shown(
            plain[:, stores][:, :, products].sum((1, 2)).astype(float),
            plain[:, ~stores][:, :, products].sum((1, 2)).astype(float),
            start,
            end,
            direction,
        )

        people = knowledge[key]
        first = min(people, key=lambda r: r["known_from"])
        known = _days(first_day, first["known_from"])
        planner = next((r for r in people if r["person"] == "planner"), None)
        said_end = first["belief"]["end"]
        rows.append(
            {
                "seed": seed,
                "event": key,
                "start": days[start].isoformat(),
                "days": None if lasting else end - start + 1,
                "cases": int(change),
                "share": change / annual,
                "chilled": float(
                    np.isin(np.array(SKUS)[products], SKUS[:4]).mean()
                ),
                "who": first["person"],
                "volunteers": first["mention_probability"],
                # Negative means before the start.
                "known": known - start,
                "planner": None
                if planner is None
                else _days(first_day, planner["known_from"]) - start,
                "onset_shown": None if onset is None else onset - start,
                "onset_gap": None if onset is None else onset - known,
                "end_error": None
                if lasting or said_end is None
                else _days(first_day, said_end) - end,
                "end_shown": None if finish is None else finish - end,
                "end_gap": None if finish is None else finish - known,
                # Days from first knowledge to the true end, if nothing in the data shows it.
                "left": None if lasting else end - known,
                "false_onset": None if false_onset is None else false_onset - start,
                # Sunday closes, counted from the one that fixes the start week's plan.
                # A report learned on day x is on the ledger from close x // 7 + 1.
                "heard_close": known // 7 + 1 - start // 7,
                "planner_close": None
                if planner is None
                else (_days(first_day, planner["known_from"])) // 7 + 1 - start // 7,
                "orders_close": None if onset is None else onset // 7 + 1 - start // 7,
            }
        )
    return rows


def panel(seeds=DEV_SEEDS):
    return pd.DataFrame([row for seed in seeds for row in notice(seed)])


def _span(values, digits=0):
    x = pd.Series(values).dropna()
    if not len(x):
        return "never"
    fmt = f"{{:+.{digits}f}}" if digits == 0 else f"{{:.{digits}f}}"
    mid, lo, hi = x.median(), x.min(), x.max()
    return f"{fmt.format(mid)} ({fmt.format(lo)} to {fmt.format(hi)})"


def table(frame):
    """Median (lowest to highest) over the 16 development years, in days."""
    from evaluator.headroom import table as markdown

    dev = frame[frame.seed != DEV_SEEDS[0]]
    rows = []
    for key in EVENTS:
        e = dev[dev.event == key]
        n = len(e)
        rows.append(
            [
                key,
                f"{e.cases.mean():+,.0f}",
                f"{e.share.mean():+.3%}",
                f"{e.who.iloc[0]}, {e.volunteers.iloc[0]:.0%}",
                _span(e.known),
                _span(e.planner),
                f"{_span(e.onset_shown)}, {e.onset_shown.notna().sum()}/{n}",
                _span(e.onset_gap),
                _span(e.end_error),
                f"{_span(e.end_shown)}, {e.end_shown.notna().sum()}/{n}",
                _span(e.end_gap),
                _span(e.left),
            ]
        )
    return markdown(
        [
            "Event",
            "Cases",
            "Of the year",
            "First to know, volunteers",
            "Knows (days from start)",
            "Planner knows",
            "Orders show onset, years shown",
            "Onset gap",
            "Stated end error",
            "Orders show end (days after), years shown",
            "End gap",
            "Known before true end",
        ],
        rows,
    )


def clock(frame):
    """The same events on the Sunday clock, in years of the 16, and the rule without the event."""
    from evaluator.headroom import table as markdown

    dev = frame[frame.seed != DEV_SEEDS[0]]
    rows = []
    for key in EVENTS:
        e = dev[dev.event == key]
        told = e.planner_close.notna()
        seen = e.orders_close.notna()
        rows.append(
            [
                key,
                f"{(e.heard_close <= 0).sum()}",
                f"{(e.planner_close[told] <= 0).sum()}" if told.any() else "not told",
                f"{(e.heard_close[told] < e.planner_close[told]).sum()}" if told.any() else "not told",
                f"{(e.heard_close[seen] < e.orders_close[seen]).sum()}",
                f"{(e.heard_close[seen] == e.orders_close[seen]).sum()}",
                f"{(e.heard_close[seen] > e.orders_close[seen]).sum()}",
                f"{(~seen).sum()}",
                "lasting" if e.end_error.isna().all() else f"{(e.end_error.abs() <= 3).sum()}",
                f"{e.false_onset.notna().sum()}",
            ]
        )
    return markdown(
        [
            "Event",
            "First to know is in time for the start week's plan",
            "Planner is in time",
            "First to know reaches a close before the planner",
            "First to know reaches a close before the orders show it",
            "The same close",
            "A later close",
            "Orders never show it",
            "First stated end within three days of the true end",
            "Orders 'show' it with the event removed",
        ],
        rows,
    )


if __name__ == "__main__":
    data = panel()
    print(table(data))
    print()
    print(clock(data))
    tour = data[data.seed == DEV_SEEDS[0]]
    print()
    print(tour.drop(columns=["seed"]).to_string(index=False))
