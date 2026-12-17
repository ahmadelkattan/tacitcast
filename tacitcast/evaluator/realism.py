"""Descriptive weekly diagnostics. No simulation replay or policy fitting."""

import argparse
from zipfile import ZipFile

import numpy as np
import pandas as pd

from history import history
from sources import load_tables


def south_exposure(seed, initial, customers, archive):
    """Where the added orders actually came from, holding all ordinary shocks fixed."""
    from company.simulation import demand
    from evaluator.development import configuration

    cfg = configuration(seed)
    del cfg["events"]["south"]
    untreated, _, _ = demand(cfg, archive.days.astype(object).tolist(), seed)
    effect = (archive.orders - untreated.reshape(archive.orders.shape)).sum(axis=(0, 2))
    chains = customers.set_index("customer").loc[archive.customers].channel.eq("supermarket")
    omitted = ~np.isin(archive.customers, initial.customers)
    return {
        "seed": seed,
        "added": effect.sum(),
        "chains": effect[chains].sum(),
        "omitted": effect[omitted].sum(),
    }


def tour_impacts():
    """Omit one intervention at a time under identical shocks. No forecasting input."""
    from company.catalog import CUSTOMERS, SKUS
    from company.simulation import demand, simulate, window
    from evaluator.development import configuration

    cfg = configuration(1731)
    run = simulate(cfg, 1731)
    rows = []
    for group in ("events", "background"):
        for key, spec in cfg[group].items():
            if "customers" not in spec:
                continue
            omit = {k: v for k, v in cfg[group].items() if k != key}
            baseline, _, _ = demand(cfg | {group: omit}, run.days, 1731)
            ix = np.ix_(
                window(run.days, spec),
                np.isin(CUSTOMERS, spec["customers"]),
                np.isin(SKUS, spec.get("products", SKUS)),
            )
            active, other = (
                y.reshape(len(run.days), len(CUSTOMERS), -1)[ix].sum()
                for y in (run.orders, baseline)
            )
            delta = active - other
            rows.append(
                {
                    "incident": key,
                    "orders": active,
                    "without": other,
                    "change": delta,
                    "outside": (run.orders - baseline).sum() - delta,
                }
            )
    return pd.DataFrame(rows).set_index("incident")


def earlier_notice():
    """Could first word from a rep reach the Sunday plan for onset before Planner?"""
    from datetime import date, timedelta

    from evaluator.development import DEV_SEEDS, configuration

    rows = []
    for seed in DEV_SEEDS:
        cfg = configuration(seed)
        for key in ("promotion", "renovation"):
            start = date.fromisoformat(cfg["events"][key]["start"])
            cutoff = start - timedelta(days=start.weekday() + 1)
            people = cfg["knowledge"][key]
            rep = next(r for r in people if r.startswith("rep_"))

            informed = {
                p: start + timedelta(days=delay) <= cutoff for p, (delay, _) in people.items()
            }

            rows.append(
                {
                    "seed": seed,
                    "incident": key,
                    "rep": informed[rep],
                    "planner": informed["planner"],
                    "earlier": informed[rep] and not informed["planner"],
                }
            )
    return pd.DataFrame(rows)


def retail(path):
    """FOODS, the last 104 Monday–Sunday weeks of M5 sales_train_evaluation."""
    with ZipFile(path) as raw:
        frame = pd.read_csv(
            raw.open("sales_train_evaluation.csv"),
            usecols=["cat_id", "store_id", *[f"d_{i}" for i in range(1214, 1942)]],
        )
    foods = frame.loc[frame.cat_id == "FOODS"]
    y = foods.loc[:, "d_1214":"d_1941"].to_numpy().reshape(-1, 104, 7).sum(axis=2)
    return y, foods.store_id.to_numpy()


def metrics(y, store):
    """Series by 104 weekly totals. Identify the smallest fifth of stores in year one."""
    first = y[:, :52].sum(axis=1)
    small = (
        pd.Series(first).groupby(store).sum().sort_values().head(len(np.unique(store)) // 5).index
    )
    used = first > 0
    low = np.isin(store[used], small)
    y = y[used]
    with np.errstate(divide="ignore", invalid="ignore"):
        cv = y.std(axis=1) / y.mean(axis=1)
        a, b = y[:, :-1], y[:, 1:]
        a, b = a - a.mean(axis=1, keepdims=True), b - b.mean(axis=1, keepdims=True)
        corr = (a * b).sum(axis=1) / np.sqrt((a * a).sum(axis=1) * (b * b).sum(axis=1))
        err = abs(y[:, 52:] - y[:, :52])
        scale = np.cumsum(err, axis=1)[:, 7:-1] / np.arange(8, 52)
        mase = np.nanmean(np.where(scale > 0, err[:, 8:] / scale, np.nan), axis=0).mean()
    return {
        "n": len(y),
        "mean": y.mean(),
        "median": np.median(y),
        "sd": y.std(),
        "cv": np.median(cv),
        "zeros": (y == 0).mean(),
        "small0": (y[low] == 0).mean(),
        "ac1": np.nanmedian(corr),
        "mase": mase,
        "wape": err.sum() / y[:, 52:].sum(),
    }


def company(tables):
    h = history(tables, tables["calendar"].date.max(), next_week=False)
    y = h.orders.reshape(104, 7, -1).sum(axis=1).T
    return metrics(y, np.repeat(h.customers, len(h.skus)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--m5", help="Optional archive containing sales_train_evaluation.csv")
    args = parser.parse_args()
    print(tour_impacts().to_string())
    notice = earlier_notice()
    print(notice[notice.seed == 1731].to_string(index=False))
    print(notice[notice.seed != 1731].groupby("incident")[["rep", "planner", "earlier"]].sum())
    rows = {"Company": company(load_tables())}
    if args.m5:
        y, store = retail(args.m5)
        rows["M5"] = metrics(y, store)
        faster = y[:, :52].mean(axis=1) >= 10
        rows["Faster"] = metrics(y[faster], store[faster])
    print(pd.DataFrame(rows).T.to_string(float_format=lambda value: f"{value:.5f}"))
