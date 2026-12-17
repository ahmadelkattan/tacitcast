# What made South order more juice?

A Sunday planner can see a run of big orders. Should the depots carry that level into next month? A rival's delivery date could change the answer. An invoice discrepancy needs a different response.

Vellorusk Foods, its records and its people are fictional. This [dispatch experiment](evaluation-plan.md) demonstrates a mechanism. [Public data](public-data.md) has a separate protocol. The tour uses seed 1731 and includes hindsight. The worker gets only records and assertions available by each Sunday close. The [daily replenishment worksheet](forecast.md#daily-worksheet) uses the same weekly request to set seven daily targets. Actual local and Central stocks then carry forward by age. Historical balances in these exports describe the original policy, not the simulated alternatives.

## The strong-ERP test

Assume a competent distributor. It records customer, item, route and order history, EDI where offered, WMS scans and stock, production orders and changes, quality holds, purchase commitments, supplier confirmations, invoices, promotions it funds and any calendar a chain shares. Trading partners need not send POS, on-shelf availability, competitors' shipments or their own equipment records. Independents here order against need, without a standing delivery, customer portal schedule or vendor-managed inventory. A temporary break in ordering need not trigger a route cancellation.

[GS1 promotion dates](https://www.gs1.org/sites/default/files/docs/eancom/s3/pricat.pdf#page=84), [EDI order changes](https://www.gs1us.org/content/dam/gs1us/documents/industries-insights/by-industry/food/flyer/Retail-Grocery-Best-Practices-for-Order-Changes.pdf#page=5) and [customer receiving schedules](https://help.sap.com/docs/SAP_S4HANA_ON-PREMISE/44e06f22436c43e582db6ccd5250e29b/a29481f773da4f6ba3756c3bb61a4351.html) illustrate what to inspect first. East shop E08 placed an order on each of the 518 days before the refit. A basic missing-order alert would surface the first silent day. Advance notice and expected duration are the potential advantage. The [recorded messages](messages-tour.md#events) explicitly ask Sela, the dispatch planner, to pull E08 off the runs on 29 May and update that instruction on 14 June. The scenario assumes these instructions reach her informally without a timed logistics flag. A diligent team could register them immediately. Omission also removes historical masking. This test has no same-day missing-order alert, only a separate rule, from the earlier PW2b weekly-dispatch study, for a whole silent week. If the owner requests a route suspension, file it in the system and remove that claim from the question queue.

These assumptions set a **higher bar than missing columns in the [five exports](schema.md)**. For example, the fixture has no full CRM, quality database, EDI archive or chain calendar. Assume visit reports exist but informal phone calls and field observations can go unentered or arrive after the decision. [Speier and Venkatesh](https://doi.org/10.1509/jmkg.66.3.98.18510) followed 454 salespeople in two firms and found resistance to automation after deployment. [Interviews with B2B sales staff](https://doi.org/10.3390/admsci16080368) describe parallel records. Neither estimates a delay for a food distributor. A site with timely notes, delivery holds or partner feeds should join those first and retire any redundant question. The test is about what is accessible **at the decision**, even if known later.

The short quotations below illustrate what a person could say. They are not inbox excerpts. In particular South and the fridge have zero volunteering probability.

| Incident | Already recorded and when | Added knowledge, speaker and timing | Decision |
|---|---|---|---|
| south | Our orders at entry, stock at close. An algorithm can detect a regional spike. | South rep after store calls during the run, “Their juice is out round here. Deliveries are due back at month-end.” | Keep. Rival supply and likely reversal are outside our network. No voluntary tip or planner briefing. |
| fridge | Independent's chilled orders taper, other lines still arrive. Our ledger can rule out our own short pick that day. | North rep on the incident day, “They've got the little cabinet left. Engineer's due next week.” | Keep as a low-priority case. Customer owns the cabinet, with no service ticket here. |
| renovation | An independent's order gap appears after work starts. No standing order, delivery hold or master deactivation. | East rep ten days ahead, planner four days ahead, “They're shutting for the refit.” Later, “Builder needs another week.” | Keep only this informal closure. A coordinated chain shutdown would normally reach logistics. |
| promotion | Regular wholesale price, higher tickets as submitted, no trade spend or shared campaign. | North rep five days ahead, planner two days ahead, “The owner is paying for a juice special.” | Keep at one independent. Drop the old supermarket example where account planning might already have it. |
| kiosks | Orders fall on one route. Depot can still deliver. Public road notices may show construction. | West rep after visiting, “They've fenced off the footpath by those kiosks.” | Keep the local diversion, which stands lose passing trade, and the likely duration. A truck access restriction belongs in routing. |
| hotel | Normal season in history, weaker summer orders at some West shops. Hotel is outside the customer master. | West rep after the season starts, “That hotel block isn't taking guests. Those shops usually get the visitors.” | Keep the local link and expected duration. Occupancy feeds could weaken it. |
| shelf | Lower juice orders once the retailer changes displays. Same item listing and terms. | South rep on a later visit, “New manager gave our chilled range fewer facings. Looks permanent.” | Keep at an independent without shared planograms or paid space. |
| cooler | Historical chilled orders, then larger tickets. No distributor shortage. | East rep hears from owner, “We'd sell out by lunch at weekends. Second cabinet's going in.” | Keep. Private equipment and lost shop sales are outside distributor inventory. Count only the observed change in orders. |
| holiday | Published calendar before both occurrences. | No extra report. | Calendar control. |
| transfers | WMS destination at pick, invoice cross-check next day. | Warehouse and finance can confirm the posting mistake. | Data control. Reconcile sale codes without raising demand. |
| stockout | North J03 zero stock and unmet requests at daily close. | Warehouse can confirm lost units then. | Service control. Order tickets already include losses. |
| false_claim | No chain campaign entry. Ordinary tickets can fluctuate. | Rep recalls the wrong deal during that week. | Negative control. Absence of lift alone cannot disprove a campaign. |
| routine | Plant logs cleaning, changeovers and minor stops during each shift. | No additional constraint. | Use production history. |
| short_east | East S01 unmet requests at close. | Warehouse after the first short pick. | Ledger, same rule as stockout. |
| short_west | West J06 balance and short picks at close. | Warehouse on the first loss. | Ledger. |
| short_south | South S04 short picks at close. | Warehouse once affected. | Ledger. |
| late_grain | Purchase date at issue, missed due date, receipt at dock two days later. | Buyer notices the delay. | Buffer covers production. No hidden supply limit. |
| dip | E09 one day's orders at entry. | Rep can repeat the number only. | Ordinary variation. |
| spike | N10 one day's orders at entry. | Rep can repeat the number only. | Ordinary variation. |
| drift | W07 lower orders emerge over weeks. | Nobody supplies a cause. | Adapt numerically. Do not invent a reason. |

Two former plant cases fail the same test. A defective cap lot leaves a quality hold and replacement order, and scheduled overtime changes planned orders before the weekend. A supplier's early warning might beat a confirmation, but simulating a binding restriction would also require dated commitments and a material-constrained schedule. The current comparison uses only retail events. Production still limits dispatch.

The South case in particular depends on what the account team can see. Check the last EDI changes, shared POS, shelf availability, vendor feeds, competitor alerts and dated CRM entries by Sunday. The scenario assumes no timely report of the competing supplier's refill date through these channels. Key accounts produce [82.4% of the added cases](headroom-pw2c.md#pw2b-omissions) across the random draws. For a shelf change check field photos, listings, paid-space agreements and planograms. For cooling equipment check the asset register and service tickets. Either check could turn a proposed question into a lookup.

## One Sunday in South

Start with the [sales app and depot records](schema.md). For each day in [this extract](../samples/south.csv), sum requested cases of juices J01–J06 at South shops S01–S12 (shop codes, not the snack products S01–S04). The comparison uses those same items at the other three depots multiplied by 10,126 / 22,893, the ratio over the preceding fortnight. This comparison uses hindsight to choose the stores. A working detector would have to find them.

From **12 March to 4 April 2025** those stores requested **21,601 cases**, 12.6% above the scaled 19,186. The next fortnight ran 12.4% below its scaled comparison. This is noisy observed volume. The central 23% setting describes a peak before ramps and sampling. [Production](../samples/production.csv) in the first week was 25,054 cases against 24,928 scheduled across all items. Neither series supplies the competitor's return date.

![South juice orders and a comparison scaled to the prior fortnight](charts/south.png)

| Close | Knowledge if the rep is asked | Decision boundary |
|---|---|---|
| Sun 9 March | Nothing yet. | No South adjustment. |
| Sun 16 March | Torin heard on 15 March. He names S01–S10 and expects the shortage through 1 April. | Only those stores and six juices. Estimate any lift from their orders. |
| Sun 23 March | Calls on 21 March extend coverage through S12 and move the expected end to 4 April. | Replace the earlier belief. Keep last week's proposal unchanged. |
| Sun 6 April | The stated end has passed. | Stop the lift. Exclude the exceptional weeks from the local level while they remain in training. |

Neither the planner nor an unsolicited message supplies this answer. In the [daily replay](headroom-pw2c.md#which-gaps-deserve-attention) the "as said" arm (every report taken as spoken) saved the most locally on this gap, but the full-year comparison with the same ledger excluding South reversed sign. A savings test for an actual question must include missed questions, wrong answers and budget use.

The [third study](headroom.md#one-answer-at-a-time) gives every policy its own plant and buyer, and rescales the exceptional weeks where the table above leaves them out. There the one part of this report that matters is its end date, and only to a buyer who orders materials four weeks ahead. The whole report is worth nothing against a planner who never heard of South.

## What else a planner would see

The examples use actual order dates. Shading uses the answer key. Ordinary reordering can conceal or reverse an intervention in a short comparison. [The registered assumptions](evaluation-plan.md#company-design-fixed-before-scoring) give sizes, duration, draw rules, links to the studies and the limits of each analogy.

| Event | As observed on 1731 | Information available to a person |
|---|---|---|
| [Fridge](charts/fridge.png) | N09 ordered 51 chilled cases in 20–26 February, against 191 in the prior 14 days. The backup cabinet remains in service. | Fenn learns on 20 February, expects the problem through the 28th and does not volunteer it. |
| [Renovation](charts/renovation.png) | E08 ordered 560 cases in the prior 14 days and none in 2–18 June. | Torin learns on 23 May, Sela on 29 May. Both initially expect orders back on 12 June. The dates change on 13 and 14 June respectively. |
| [Hotel](charts/hotel.png) | W08, W09, W12 and W13 requested 3,536 juice cases in 20 June–21 August. | On 29 June Fenn puts the start three days late, omits W13 and expects disruption through 28 August. |
| [Kiosks](charts/kiosks.png) | W12–W15 averaged 22.12 cases per day in 16 July–1 August vs 22.07 before. The diversion overlaps the hotel on two kiosks. | Fenn sees the work on 17 July, expects it through 3 August and does not volunteer it. |
| [Offer](charts/promotion.png) | N08 ordered 35.5 cases per day of J01, J02 and J05 in 18–29 August vs 23.8 before. | Fenn hears on 13 August and guesses orders will triple. Sela hears on 16 August. They first expect the deal through the 27th, then learn on the 22nd and 24th that it runs two days longer. |
| [Shelf](charts/shelf.png) | S08's chilled orders total 2,091 from 11 September through year-end observation. | Torin learns on 23 September and places the change on 15 September with no known end. |
| [Cooler](charts/cooler.png) | E11 requests 917 chilled cases after installation on 4 October. That trails the scaled peer comparison even with extra capacity. | Torin hears on 1 October. No end date. |

The hotel, shelf, cooler and [unexplained W07 decline](charts/drift.png) charts use trailing seven-day means. The comparison uses other accounts in the same depot and channels for the same items, scaled to 84 prior days. Some peers are affected too. The change in cooler orders represents the expected response to more space. The simulator does not observe lost shopper purchases or model an individual cabinet's contents. A test removing the change from the same random path checks that it really did add orders.

[Daily case totals](../samples/store.csv) and [original tickets](../samples/orders.json) show the fridge problem. Use the [item packs](../samples/items.csv) to convert units to cases. The weekly workbook [has one tab per depot](../samples/weekly.xlsx). It rolls four completed weeks forward with a holiday allowance. These Monday allocations are unavailable at the Sunday decision. [Messages](messages-tour.md) come from a separate build.

### What changed under the same noise?

`python -m evaluator.realism` rebuilds the tour and removes one intervention at a time, keeping ordinary shocks and the other interventions in place. These are **requested cases on the affected lines during the true window**. This answer-key comparison is available only in the simulator. The peer comparison above measures something different. For example, the paired South change is 21.0% of the 17,845 cases without the shortage.

| Intervention | Observed | Without it | Difference |
|---|---:|---:|---:|
| Fridge | 51 | 102 | −51 |
| South | 21,601 | 17,845 | +3,756 |
| Refit | 0 | 830 | −830 |
| Hotel block | 3,536 | 4,178 | −642 |
| Pedestrian diversion | 376 | 440 | −64 |
| Independent offer | 426 | 323 | +103 |
| Fewer facings | 2,091 | 2,252 | −161 |
| Second cabinet | 917 | 875 | +42 |
| E09 dip | 33 | 36 | −3 |
| N10 spike | 49 | 40 | +9 |
| W07 drift | 7,917 | 9,386 | −1,469 |

The fridge adds four cases after repair. In the answer key, `normal_from` is the first day without the restriction, even when some delayed purchases arrive. A “spike” here is a change imposed on that day's draw. N10's 49 cases were close to its prior fortnight's daily average of 49.36. W07 deserves a listing, credit and service check. Without evidence of a cause it gets no explanation.

A rep may hear a plan sooner without buying a useful extra decision. For the Sunday just before the **week containing the start**, the rep knew the offer in 13 of 16 draws and Planner in four. For the refit those counts are 16 and eight. The difference is nine and eight opportunities respectively. In the tour both already knew at the relevant close. Count initial knowledge separately from later revisions and from actual message delivery.

## One warehouse sale has no customer

On 8 September, [East's loads](../samples/loads.csv) report 157 cases of S02 sold. [Invoices posted the next day](../samples/invoices.csv) cover 115. The last load sends 840 DR-28 units to West. At 20 per case that is exactly 42 cases. The [same billing difference](../samples/billing.csv) runs through 28 September, 882 cases over 21 days. Warehouse totals tie internally. The [cross-system check](../samples/exceptions.csv) catches the classification. [Chart](charts/transfers.png)

A destination check can flag the classification at pick, before invoicing. On a given close, inspect the following records and match the receiving depot's documents.

```python
from sources import load_tables

tables = load_tables()
loads = tables["dispatches"]
sales = loads[loads.kind.eq("sale") & loads.date.le("2025-09-08")]
internal = sales[sales.destination.isin(tables["customers"].depot)]
print(internal[["date", "origin", "destination", "sku", "cases"]])
```

In [the chain](../chain.yaml), `dispatches.sales` means cases filtered to sale-coded rows. The supplier link names a material, but the exports lack a bill of materials to join it to finished items. The grain order P05282 for 1,507 kits was placed 9 June and received 14 June. The 12 June due date uses the three-day assumption. A real open-order book should show promises and revisions. The receipt join here cannot audit outstanding commitments or partial deliveries. Native totals catch a dropped order line, but customer swaps can tie on total cases. Reconcile before fitting. History alone cannot distinguish every missing line from zero.

The [moving holiday](charts/holiday.png) starts on 22 May 2024 and 11 May 2025. Tickets total 42,032 and 45,121 cases respectively over the two seven-day windows. North J03 [opens 13 October](charts/stockout.png) with 296 cases and records 135 and 117 unmet cases on the 16th and 17th. The other planted shortages lose 90 East S01, 232 West J06 and 140 South S04 cases. A transport team may know an inbound block before the first short pick. The replay has no such feed and does not impose these historical lane restrictions or inter-depot transfers on the hypothetical plan. Another six cases go unfilled at West J04 on 2 June 2024 through ordinary inventory pressure. The ledger records all losses. Routine downtime is drawn per line before its minutes are split over work orders. The 34-minute setting applies before rounding and the displayed rows can sum to 35.

The [mistaken promotion](charts/false_claim.png) at S05 covers 10–16 November. Tickets total 656 cases vs 1,434 over the preceding fortnight. The absence of a planted offer is known only in evaluation. A flat chart alone cannot verify a speaker.

## Does this look like retail?

The earlier tour had median within-series CV 0.231 and no empty kiosk weeks. In this version a persistent lognormal store-item shock and independent gamma weekly batches vary the daily Poisson intensity. Kiosks order more slowly, store mix is less uniform and ordinary demand shocks carry over. These were design choices before scoring. One store × item is one series. The comparator is retail unit sales, while the simulator produces **wholesale case requests**.

| 104 weeks | Series | Weekly median / mean / SD | Median CV | Zero weeks | Small-store zeros | Median lag 1 | Annual naive MASE | WAPE |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| Company 1731 | 600 | 27 / 46.43 / 59.57 | 0.505 | 2.29% | 9.49% | 0.318 | 1.126 | 48.64% |
| M5 FOODS | 13,868 | 5 / 12.64 / 29.22 | 0.765 | 20.38% | 20.78% | 0.420 | 1.090 | 64.42% |
| M5 FOODS averaging ≥10 weekly units in year one | 4,173 | 19 / 31.11 / 47.65 | 0.551 | 9.94% | 10.09% | 0.527 | 1.039 | 58.06% |

[Van de Looij and Ariannezhad, table 1](https://project.inria.fr/aaltd21/files/2021/09/AALTD_21_paper_6.pdf#page=7) report a weekly median of 2 units and median zero-week fraction of 19.42% on a broader M5 panel with their own filters. The table above is a separate calculation on [M5](https://github.com/Mcompetitions/M5-methods), FOODS d_1214–1941, 26 May 2014–22 May 2016, positive first-year total. Small means the lowest fifth of stores by first-year panel volume. CV divides each series' population SD by its mean. Lag one is Pearson correlation over adjacent weeks. Annual naive repeats week −52. MASE uses at least eight prior annual differences with positive mean absolute scale, averages eligible series per week then 44 weeks. WAPE divides total absolute error by volume over all 52 targets.

Run `python -m evaluator.realism` after `python build.py`. Add `--m5 /path/to/m5.zip` for the [pinned archive](https://github.com/Nixtla/m5-forecasts/blob/72b8e7fd3b565b3c538adcb1d1a05117d8562d7e/datasets/m5.zip). The faster subset is a descriptive sensitivity. The company still has fewer zeros, less dispersion, less persistence and lower WAPE. Near-one MASE measures stability relative to past errors. It cannot certify similar difficulty.

A second reference, [Dingdong's FreshRetailNet-50K](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K/tree/c374e85975c82816c495acfa904cc55ab14a47d3) (CC BY 4.0), has just 875 empty weeks out of 600,000 in the final 12 complete Wednesday–Tuesday training weeks. Across 50,000 series the median lag-one correlation is 0.371. The 10th, 50th and 90th percentiles of normalized weekly sales are 2.5, 4.7 and 13.4. The [public retail evaluation](../public/retail.md) measures lag-seven **daily** seasonal naive MASE of 1.123 on 26 June–2 July 2024. The 90-day history cannot support annual scaling. These selected, availability-censored grocery series and the broad M5 assortment illustrate how much the result depends on the panel.

The fixture keeps a stable assortment, daily ordering opportunities and complete master data. It does not model store openings, assortment churn, order cutoffs or missing exports. Do not extrapolate the coverage of the eight selected stories to a real distributor.
