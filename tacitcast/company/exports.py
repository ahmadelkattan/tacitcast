"""Publish five operational feeds. Source control reports are taken at close,
before adapters parse any exports. Physical quantities here are in whole cases.
"""

import csv
import json
import sqlite3
from datetime import timedelta
from pathlib import Path

from allocation_book import write_allocations

from .catalog import CUSTOMERS, DEPOTS, ITEMS, LINES, SKUS, stores
from .simulation import MATERIALS


def csv_file(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(rows)


def lines(array):
    """Expand daily depot × store × product tensors into nonempty retail lines."""
    for t, day in enumerate(array.reshape(len(array), len(CUSTOMERS), -1).tolist()):
        for c, basket in enumerate(day):
            for i, qty in enumerate(basket):
                if qty:
                    yield t, DEPOTS[c // 15], CUSTOMERS[c], i, qty


def erp(folder, cfg, s, dates):
    csv_file(
        folder / "items.csv",
        "sku warehouse_code item storage units_per_case stockout_cost leftover_cost",
        (item[:-1] for item in ITEMS),
    )
    csv_file(folder / "customers.csv", "customer depot channel chain", stores())
    csv_file(folder / "calendar.csv", "date holiday", zip(dates, s.holiday.astype(int)))
    csv_file(
        folder / "materials.csv",
        "material supplier opening_kits",
        (
            (key, supplier, opening)
            for (key, supplier), opening in zip(MATERIALS.items(), s.materials_opening, strict=True)
        ),
    )
    order_dates = [
        (d - timedelta(days=cfg["supply"]["material_lead_days"])).isoformat() for d in s.days
    ]
    posted = [(d + timedelta(days=cfg["supply"]["invoice_lag_days"])).isoformat() for d in s.days]
    purchases = [
        (f"P{t:04}{i}", order_dates[t], name, cases)
        for t, row in enumerate(s.receipts)
        for i, (name, cases) in enumerate(zip(MATERIALS, row))
    ]
    csv_file(folder / "purchases.csv", "purchase ordered material kits", purchases)
    csv_file(
        folder / "receipts.csv",
        "purchase received kits",
        ((po, dates[s.arrivals.flat[t]], qty) for t, (po, _, _, qty) in enumerate(purchases)),
    )
    csv_file(
        folder / "schedule_totals.csv",
        "issued planned_cases",
        (
            (s.days[t] - timedelta(days=1), s.plans[t : t + 7].sum())
            for t in range(0, len(dates), 7)
        ),
    )
    csv_file(
        folder / "production_plan.csv",
        "issued date line sku planned_cases",
        (
            (s.days[t - t % 7] - timedelta(days=1), d, LINES[i], sku, s.plans[t, i])
            for t, d in enumerate(dates)
            for i, sku in enumerate(SKUS)
        ),
    )
    csv_file(
        folder / "production.csv",
        "work_order date line sku planned made minutes reason",
        (
            (
                f"W{t:04}{i}",
                d,
                LINES[i],
                sku,
                s.plans[t, i],
                s.output[t, i],
                s.downtime[t, i],
                s.reasons[t, i],
            )
            for t, d in enumerate(dates)
            for i, sku in enumerate(SKUS)
        ),
    )
    csv_file(
        folder / "invoices.csv",
        "invoice posted dispatched depot customer sku cases",
        (
            (f"I{t:04}{c}", posted[t], dates[t], depot, c, SKUS[i], qty)
            for t, depot, c, i, qty in lines(s.filled)
        ),
    )
    csv_file(
        folder / "totals.csv",
        "date receipts.kits receipts.ordered_kits production.planned_cases production.cases "
        "production.downtime_minutes invoices.cases",
        zip(
            dates,
            s.delivered.sum(1),
            s.delivered.sum(1),
            s.plans.sum(1),
            s.output.sum(1),
            s.downtime.sum(1),
            s.filled.sum((1, 2, 3)),
        ),
    )


def warehouse(folder, cfg, s, dates):
    def unit_line(d, origin, destination, kind, i, qty):
        return d, origin, destination, kind, ITEMS[i][1], qty * ITEMS[i][4]

    def dispatches():
        for t, day in enumerate(s.releases.tolist()):
            for depot, release in zip(DEPOTS, day):
                for i, qty in enumerate(release):
                    if qty:
                        yield unit_line(dates[t], "Central", depot, "replenishment", i, qty)
        for t, depot, c, i, qty in lines(s.filled):
            yield unit_line(dates[t], depot, c, "sale", i, qty)
        move = cfg["controls"]["transfers"]
        for t, qty in enumerate(s.transfers.tolist()):
            if qty:
                yield unit_line(
                    dates[t],
                    move["origin"],
                    move["destination"],
                    "sale",
                    SKUS.index(move["sku"]),
                    qty,
                )

    def movements():
        for t, d in enumerate(dates):
            for k, site in enumerate(("Central", *DEPOTS)):
                for i, item in enumerate(ITEMS):
                    amounts = [
                        s.stock[t, k, i],
                        s.inbound[t, k, i],
                        s.outbound[t, k, i],
                        s.stock[t + 1, k, i],
                        s.unfilled[t, k - 1, i] if k else 0,
                    ]
                    yield d, site, item[1], *(int(a) * item[4] for a in amounts)

    db = sqlite3.connect(":memory:")
    try:
        db.execute("""CREATE TABLE movements(day TEXT, site TEXT, bin TEXT,
                   opening INTEGER, inbound INTEGER, outbound INTEGER, closing INTEGER, short INTEGER)""")
        db.execute("""CREATE TABLE loads(day TEXT, origin TEXT, destination TEXT,
                   kind TEXT, bin TEXT, units INTEGER)""")
        db.executemany("INSERT INTO movements VALUES(?,?,?,?,?,?,?,?)", movements())
        db.executemany("INSERT INTO loads VALUES(?,?,?,?,?,?)", dispatches())
        db.commit()
        (folder / "warehouse.sqlite").write_bytes(db.serialize())
    finally:
        db.close()
    csv_file(
        folder / "totals.csv",
        "date stock.opening stock.received stock.shipped stock.cases stock.unfilled "
        "dispatches.cases dispatches.sales",
        zip(
            dates,
            s.stock[:-1].sum((1, 2)),
            s.inbound.sum((1, 2)),
            s.outbound.sum((1, 2)),
            s.stock[1:].sum((1, 2)),
            s.unfilled.sum((1, 2)),
            s.outbound.sum((1, 2)),
            s.outbound[:, 1:].sum((1, 2)),
        ),
    )


def publish(root: Path, cfg, s):
    folders = [root / name for name in ("erp", "warehouse", "allocation", "sales", "messages")]
    for folder in folders:
        folder.mkdir(parents=True, exist_ok=True)
    erp_dir, wms_dir, plan_dir, sales_dir, _ = folders
    dates = [d.isoformat() for d in s.days]
    erp(erp_dir, cfg, s, dates)
    warehouse(wms_dir, cfg, s, dates)
    rows = [
        (dates[w * 7], depot, sku, int(s.targets[w, k, i]))
        for w in range(len(s.targets))
        for k, depot in enumerate(DEPOTS)
        for i, sku in enumerate(SKUS)
    ]
    write_allocations(plan_dir / "weekly.xlsx", rows)
    csv_file(
        plan_dir / "totals.csv", "date allocations.cases", zip(dates[::7], s.targets.sum((1, 2)))
    )

    with (sales_dir / "orders.json").open("w", encoding="utf-8") as file:
        file.write("[\n")
        first = True
        for t, day in enumerate(s.orders.reshape(len(dates), len(CUSTOMERS), -1).tolist()):
            for c, basket in enumerate(day):
                items = {SKUS[i]: qty * ITEMS[i][4] for i, qty in enumerate(basket) if qty}
                if items:
                    ticket = {
                        "date": dates[t],
                        "depot": DEPOTS[c // 15],
                        "customer": CUSTOMERS[c],
                        "units": items,
                    }
                    if not first:
                        file.write(",\n")
                    file.write(json.dumps(ticket, separators=(",", ":")))
                    first = False
        file.write("\n]\n")
    csv_file(sales_dir / "totals.csv", "date orders.cases", zip(dates, s.orders.sum((1, 2, 3))))
