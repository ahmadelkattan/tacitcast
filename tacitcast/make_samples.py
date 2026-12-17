"""Refresh the small public extracts for the default data tour."""

import csv
import json
import shutil
import sqlite3
from pathlib import Path

import pandas as pd

from company.design import configuration
from sources import load_tables
from trust import reconcile


def interval(event, margin):
    start = pd.Timestamp(event["start"])
    return (
        pd.date_range(start - pd.Timedelta(days=margin), periods=event["days"] + margin * 2)
        .strftime("%Y-%m-%d")
        .tolist()
    )


def south_comparison(event, orders):
    """Match the same products elsewhere and normalize on the preceding fortnight."""
    days = interval(event, 14)
    subset = orders[orders.sku.isin(event["products"])]
    local = subset[subset.customer.isin(event["customers"])]
    others = subset[subset.depot.ne(local.depot.iat[0])]
    totals = pd.DataFrame(
        {
            "south_stores": local.groupby("date").cases.sum(),
            "other_depots": others.groupby("date").cases.sum(),
        }
    ).reindex(days).fillna(0).astype(int)
    prior = totals.iloc[:14].sum()
    totals["scaled_reference"] = totals.other_depots * prior.south_stores / prior.other_depots
    return totals


def main(root=Path("data")):
    cfg = configuration(1731)
    sample = Path("samples")
    sample.mkdir(exist_ok=True)
    t = load_tables(root)
    shutil.copyfile(root / "allocation/weekly.xlsx", sample / "weekly.xlsx")
    shutil.copyfile(root / "erp/items.csv", sample / "items.csv")

    south = cfg["events"]["south"]
    south_comparison(south, t["orders"]).to_csv(
        sample / "south.csv", index_label="date", float_format="%.2f"
    )
    first = pd.Timestamp(south["start"])
    week = pd.date_range(first - pd.Timedelta(days=first.dayofweek), periods=7)
    plant = pd.read_csv(root / "erp/production.csv", keep_default_na=False)
    plant[plant.date.isin(week.strftime("%Y-%m-%d"))].to_csv(sample / "production.csv", index=False)

    event = cfg["events"]["fridge"]
    start = pd.Timestamp(event["start"])
    end = start + pd.Timedelta(days=event["days"] - 1)
    days = pd.date_range(
        start - pd.Timedelta(days=14 + start.dayofweek),
        end + pd.Timedelta(days=13 - end.dayofweek),
    ).strftime("%Y-%m-%d")
    orders = json.loads((root / "sales/orders.json").read_text())
    selected = [o for o in orders if o["date"] in days and o["customer"] in event["customers"]]
    (sample / "orders.json").write_text(json.dumps(selected, indent=2) + "\n")
    items, sales = t["items"], t["orders"]
    products = items.loc[items.storage.eq("chilled"), "sku"]
    chilled = sales.sku.isin(products)
    store = sales.customer.isin(event["customers"])
    depot = t["customers"].set_index("customer").at[event["customers"][0], "depot"]
    region = sales.depot.eq(depot)
    stock = t["stock"]
    local = stock[stock.site.eq(depot) & stock.sku.isin(products)].groupby("date")
    comparison = pd.DataFrame(
        {
            "chilled": sales[store & chilled].groupby("date").cases.sum(),
            "ambient": sales[store & ~chilled].groupby("date").cases.sum(),
            "other_stores_chilled": sales[~store & region & chilled].groupby("date").cases.sum(),
            "min_depot_closing_chilled_per_sku": local.cases.min(),
            "depot_chilled_unfilled": local.unfilled.sum(),
        }
    )
    comparison.loc[days].fillna(0).astype(int).to_csv(sample / "store.csv", index_label="date")

    move = cfg["controls"]["transfers"]
    days = interval(move, 3)
    invoices = pd.read_csv(root / "erp/invoices.csv")
    mask = invoices.depot.eq(move["origin"]) & invoices.sku.eq(move["sku"])
    invoices[mask & invoices.dispatched.eq(move["start"])].to_csv(
        sample / "invoices.csv", index=False
    )
    mappings = pd.read_csv(sample / "items.csv").set_index("sku")
    code = mappings.at[move["sku"], "warehouse_code"]
    db = sqlite3.connect(
        (root / "warehouse/warehouse.sqlite").resolve().as_uri() + "?mode=ro", uri=True
    )
    try:
        loads = db.execute(
            "SELECT * FROM loads WHERE day=? AND origin=? AND bin=?",
            (move["start"], move["origin"], code),
        )
        with (sample / "loads.csv").open("w", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow([col[0] for col in loads.description])
            writer.writerows(loads)
    finally:
        db.close()

    loads = t["dispatches"]
    local = loads[
        loads.origin.eq(move["origin"]) & loads.sku.eq(move["sku"]) & loads.kind.eq("sale")
    ]
    gap = pd.DataFrame(
        {
            "warehouse_sales": local.groupby("date").cases.sum(),
            "invoiced": invoices[mask].groupby("dispatched").cases.sum(),
        }
    ).loc[days]
    gap["difference"] = gap.warehouse_sales - gap.invoiced
    gap.to_csv(sample / "billing.csv", index_label="dispatch_date")
    report = reconcile(t, root)
    report[report.status.eq("unreconciled")].to_csv(sample / "exceptions.csv", index=False)


if __name__ == "__main__":
    main()
