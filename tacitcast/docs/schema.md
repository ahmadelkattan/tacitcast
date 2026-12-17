# The operating data contract

Call `sources.load_tables(Path("data"))` for a dictionary of data frames. To use another company's exports, adapt the five readers in [sources.py](../sources.py), including their native totals, and describe its routes and owners in [chain.yaml](../chain.yaml). The forecast code can then read its tables unchanged.

Dates are local ISO days. A case is an integer quantity of one SKU. Warehouse bin codes map to ERP SKUs via [items.csv](../samples/items.csv). Divide retail units by the SKU's pack size. Unknown mappings and partial cases raise an error. Empty reasons and independent-store chain names are blank strings.

## Activity

| Table | Columns in order | One row means |
| --- | --- | --- |
| orders | date, depot, customer, sku, cases | Requested cases on a store ticket, before stock constraints. Missing items on a complete day have zero demand. |
| production_plan | issued, date, line, sku, planned_cases | Regular work scheduled for date, published at the preceding Sunday close (issued). |
| production | date, line, sku, planned_cases, cases, downtime_minutes, reason | Regular plan and actual output per line and item. Sum minutes across work orders to get line minutes. |
| stock | date, site, sku, opening, received, shipped, cases, unfilled | Daily ledger for Central (the central warehouse, which receives production) or a depot. Cases are closing stock. Unfilled cases are lost orders. |
| dispatches | date, origin, destination, kind, sku, cases | Physical load line. The warehouse classifies the movement as `replenishment` or `sale`. Preserve the source classification. |
| receipts | date, purchase, ordered, material, ordered_kits, kits | One purchase joined to its receipt. Date is receipt day and ordered is the purchase day. Multiple receipts may arrive together. |
| invoices | date, dispatch_date, depot, customer, sku, cases | Customer line posted on date for goods shipped on dispatch_date. |
| allocations | date, depot, sku, cases | Planned weekly release from Central. Date is the Monday starting the week. |
| messages | timestamp, channel, speaker, thread, text | One utterance. The company-only build starts with an empty directory on a fresh checkout. |

## Reference data

| Table | Columns in order | Meaning |
| --- | --- | --- |
| items | sku, item, storage, units_per_case, stockout_cost, leftover_cost | The two costs are fictional currency units per short or excess case for later plan scoring. |
| customers | customer, depot, channel, chain | Each physical shop has a customer code (N, E, S or W for its depot, then a number; S01-S12 are shops, unrelated to snack products S01-S04). Shared banners group branches across regions. |
| materials | material, supplier, opening_kits | A kit is enough of one input to make one finished case. |
| calendar | date, holiday | A known calendar flag, 1 during each holiday and 0 otherwise. |

## Files and time

* **ERP** writes CSV masters, calendar, purchases, receipts, production and invoices. Both filling lines use one concentrate portion and one closures kit per case. The snack line needs grain and wrappers. The opening pipeline includes purchases before day one. The final invoices post one day after the last dispatch.
* **Warehouse** keeps the SQLite tables `movements` and `loads` in `warehouse/warehouse.sqlite`. Production enters Central. Depots receive same-day releases, then pick in route order. Transfers affect both depots. For each site and SKU, opening plus receipts minus shipments equals closing stock. The next day starts at that balance.
* **Planning** keeps `allocation/weekly.xlsx`. One tab per depot, row 7 headers, dates in B, products in C through L, display totals in M. The planner rolls four completed weeks forward with a holiday allowance, starting from an opening budget. Actual releases respond to orders, available production and buffer stock.
* **Sales** writes `sales/orders.json`, an array of daily store tickets. Each ticket has a date, depot, customer and a `units` object keyed by SKU.
* **Messages** arrive as UTF-8 `messages/*.jsonl`. Each line contains a UTC ISO timestamp ending in Z, channel `ai` or `whatsapp`, speaker ID, thread ID and plain text. The adapter returns only those five fields. In this simulation the business clock is UTC. `ai/<owner>/<id>` pairs the owner with speaker `assistant`. A `wa/<a>/<b>` thread lists the two people in lexical order. The other person receives the message at its timestamp. [See the conversation contract](people.md).

For weekly replay, filter by what was available at the cutoff. Use invoice posting day for visibility, then dispatch day to match sales. Allocations become visible on Monday. Receipts enter on receipt day. Only the calendar is known for the entire horizon. The production plan is visible from its issue day. Its normal seasonal budget includes weekly item-level error and an inventory adjustment based on Sunday closing stock. Actual output and downtime become visible at daily close. The full export contains later observations, so a replay must apply its cutoff before computing any features.

## Which numbers tie?

`trust.reconcile(tables, root=Path("data"), as_of=None)` returns `as_of, date, source, figure, actual, expected, status, reason`. Each source except messages issues a separate `totals.csv` at extraction. The totals use cases, kits or minutes before the adapters run. The separate ERP `schedule_totals.csv` controls the advance production plan by Sunday issue date, including its initial pre-horizon issue. Regenerate earlier company exports with `python build.py` before reconciling. Checks compare native totals by operating day, weekly for allocations, and count raw message records through the cutoff. Master data provides keys and conversion factors.

A second check compares warehouse sales against invoiced cases by dispatch day, depot and SKU. The report lists each day's total and identifies the mismatched depot and SKU in the reason. A sale to a depot can reconcile to the warehouse's own report and still fail against billing. Read both checks before using that figure. A posting still pending at the cutoff stays unreconciled. A tie establishes agreement at that grain, without proving every row correct.

## Answer key

Only [the evaluator](../evaluator/) reads the generated `truth/` files. The simulator writes them from the in-memory run. `events.json` records inclusive start and end dates, stage, scope, causes, effects, timing details and a `fact_type`. Each row is an event, a control or background. The persistent store change runs to the end of observation with no known source. `people.json` maps owner IDs to roles, stages, regions, reliability and willingness. `knowledge.json` maps event IDs to people, earliest knowledge dates and probabilities of volunteering the information. An empty list means no human source. Zero probability allows a person to know something silently. A deliberately mistaken statement carries `is_true: false`. The combined build adds `messages.json` with private event and trap annotations, the seed, product lines and a digest binding the answers, orders and inbox. These annotations stay out of public tables.

The simulator and tour are offline tools. The operational readers depend on neither the generator nor its settings. [Boundary tests](../tests/test_boundary.py) exercise the generator, readers and checks with file reads under the answer directory blocked.
