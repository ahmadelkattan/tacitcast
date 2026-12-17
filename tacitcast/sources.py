"""Public data boundary. See docs/schema.md for units, grain and dates."""

import json
import sqlite3
from pathlib import Path

import pandas as pd

from allocation_book import read_allocations


def erp(folder):
    def read(name):
        return pd.read_csv(folder / f"{name}.csv", keep_default_na=False)

    items = read("items")
    receipts = (
        read("receipts")
        .merge(
            read("purchases").rename(columns={"kits": "ordered_kits"}),
            on="purchase",
            validate="one_to_one",
            how="left",
        )
        .rename(columns={"received": "date"})
    )
    production = read("production").rename(
        columns={
            "planned": "planned_cases",
            "made": "cases",
            "minutes": "downtime_minutes",
        }
    )
    invoices = read("invoices").rename(columns={"posted": "date", "dispatched": "dispatch_date"})
    return {
        "items": items.drop(columns="warehouse_code"),
        "customers": read("customers"),
        "calendar": read("calendar"),
        "materials": read("materials"),
        "receipts": receipts[["date", "purchase", "ordered", "material", "ordered_kits", "kits"]],
        "production_plan": read("production_plan"),
        "production": production.drop(columns="work_order"),
        "invoices": invoices.drop(columns="invoice"),
    }, items.set_index("warehouse_code")["sku"].to_dict()


def _to_cases(frame, fields, packs):
    pack = frame.sku.map(packs)
    if pack.isna().any() or (pack <= 0).any():
        raise ValueError("Missing or invalid case pack or warehouse item mapping")
    for field in fields:
        if (frame[field] % pack != 0).any():
            raise ValueError(f"{field} includes a partial case")
        frame[field] = frame[field] // pack
    return frame


def warehouse(folder, codes, packs):
    path = (folder / "warehouse.sqlite").resolve().as_uri() + "?mode=ro"
    db = sqlite3.connect(path, uri=True)
    try:
        moves = pd.read_sql_query(
            """SELECT day AS date, site, bin AS sku, opening,
            inbound AS received, outbound AS shipped, closing AS cases, short AS unfilled
            FROM movements""",
            db,
        )
        loads = pd.read_sql_query(
            """SELECT day AS date, origin, destination, kind,
            bin AS sku, units AS cases FROM loads""",
            db,
        )
    finally:
        db.close()
    for frame in (moves, loads):
        frame["sku"] = frame.sku.map(codes)
    return {
        "stock": _to_cases(moves, moves.columns[3:], packs),
        "dispatches": _to_cases(loads, ["cases"], packs),
    }


def allocation(folder):
    rows = read_allocations(folder / "weekly.xlsx")
    return pd.DataFrame(rows, columns=["date", "depot", "sku", "cases"])


def sales(folder, packs):
    with (folder / "orders.json").open(encoding="utf-8") as file:
        orders = json.load(file)
    lines = (
        (row["date"], row["depot"], row["customer"], sku, units)
        for row in orders
        for sku, units in row["units"].items()
    )
    frame = pd.DataFrame(lines, columns=["date", "depot", "customer", "sku", "cases"])
    return _to_cases(frame, ["cases"], packs)


def messages(folder):
    fields = ["timestamp", "channel", "speaker", "thread", "text"]
    rows = []
    for path in sorted(folder.glob("*.jsonl")):
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                raw = json.loads(line)
                rows.append([raw[key] for key in fields])
    return pd.DataFrame(rows, columns=fields)


def load_tables(root=Path("data")):
    """Load only operational feeds. Consumers supply a directory containing five sources."""
    root = Path(root)
    tables, codes = erp(root / "erp")
    packs = tables["items"].set_index("sku")["units_per_case"].to_dict()
    tables.update(warehouse(root / "warehouse", codes, packs))
    tables["allocations"] = allocation(root / "allocation")
    tables["orders"] = sales(root / "sales", packs)
    tables["messages"] = messages(root / "messages")
    return tables
