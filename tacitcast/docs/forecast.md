# What goes out tomorrow?

Sela asks her AI every Sunday for seven daily stock targets by depot and item. Each morning dispatch subtracts usable on-hand stock, checks available production and releases whole cases. After service it records missed requests, writes off lots past their commercial life and carries the rest. The [standing message](messages-tour.md) still requests a weekly dispatch draft. The daily worksheet is the new interpretation of that job. The first cutoff predates the message. The development replay assumes standing approval from the first close.

## Daily worksheet

After `python build.py`, use the same visible ledger for the weekly forecast and the dated split. The following offline example accepts one week without edits. For another week retain the same inventory, pass a fresh Sunday forecast, and update the ledger for revisions and contradictions as in [replay](../replay.py). Use the simulated balances for dispatch. The order and production histories used to fit the forecast remain exogenous.

```python
from sources import load_tables
from forecast import predict
from replay import origins
from plan import Inventory, Outlets, daily_plan

h, pool, outcomes = next(origins(load_tables()))
reports = ()
prediction = predict(h, reports, residuals=pool)
sheet = daily_plan(prediction, reports)
levels = sheet.target.to_numpy().reshape(7, 1, len(h.depots), len(h.skus))
stock = Inventory(h, Outlets(h))
stock.approve(prediction.output[None])
for t, target in enumerate(levels, h.n):
    sent, available = stock.issue(outcomes.made[t], target)
    # Only now open the day's order tickets.
    flow = stock.close(h.by_depot(outcomes.orders[t]))
    print(outcomes.days[t], sent.sum(), flow.lost.sum(), flow.expired.sum())
```

[Inventory](../plan.py) takes one starting snapshot. The leading axis keeps paths independent. Location zero in `kept` and `expired` is Central. Local shipments, usable loads, returns and lost cases have only the local pools. The primary simulation assumes a physical count of cleared output before picking. The ERP posts it only at close. For the [alternative timing](headroom-pw2c.md#is-todays-production-available), pass zero production to `issue` and the completed cases as `receipt=` to `close`. No stock is borrowed from later days. The weekly cap is the path's own Central stock plus projected production. Shares use largest remainders. Rotate the first destination in master order daily when assigning older lots. Sell the oldest local cases first. [Commercial life and charges](evaluation-plan.md#economics-and-execution-fixed-for-all-four) are scenario assumptions.

The weekday split uses the same exposure and dated effects as the weekly fit. An explained closure zeros only the specified days. Normalize the resulting weights to the issued store-item total. Apply the original item service probabilities to 16 past weeks of standardized daily Calendar errors at the job's pooling level, using one pooled distribution. Multiply the positive part of the resulting quantile by the square root of the daily forecast. Round the sum to a whole target. A zero mean yields a zero target. The pooled fit can miss high-volume or intermittent accounts. Exported item penalties set the service policy only. The new economic ledger uses separate rates. It is not a cost optimum.

Use immutable, unique identifiers per report vintage. Persist the complete visible ledger and worksheet together. The evaluator derives IDs from content and strips future information before the split. The worksheet checks active IDs and reproduces the forecast totals. This cannot authenticate caller-supplied IDs. A caller reusing one ID for a different date range with the same weekly total can change the daily profile. Treat this API as a simulator with trusted inputs. The stock object enforces the sequence and quantities, without signing an approval or authenticating the physical count.

The weekly reviewer below still edits one quantity per item. It cannot authorize seven stock levels or reconstruct a path's age distribution. For this comparison all decisions are accepted. Keep daily edits and rejected sheets distinct when extending the reviewer. No daily review behavior has been measured.

## A plant and a buyer on the same forecast (PW2d)

The daily worksheet above takes the plant's output as given. The third annual-test study (PW2d) gives every policy its own plant and its own purchasing. One forecast feeds three decisions at each Sunday close: seven depot targets, the plant's schedule for Monday to Sunday, and one purchase order per material.

```python
from evaluator.value import BASE, NONE, RULES, TUNED, Path, case, company, forecast, simulate

c = company(1731)                                  # one open company: tables, reports, records
arms = forecast(c, RULES[BASE], {NONE: (), "said": c.said})
k = case(c)                                        # stock on record ten weeks before the year, the plant, yields
year = simulate(k, arms, [Path.all(NONE, TUNED[BASE])])
print(year["cost"].sum(), year["lost"].sum(), year["waste"].sum())
```

**Forecast.** [outlook.py](../outlook.py) forecasts each day, shop and product several weeks ahead under a plain rule. The base is a blend: the 26-week calendar-adjusted level moved 40% of the way to the mean of the last two weeks. The 26-week level is a trimmed mean, which reads about 5% low on skewed orders, so each shop's level is scaled until its depot's total for each product equals the plain mean (`level=True`). Without that correction, the first week of `Rule("calendar")`, `Rule("adaptive")` and `Rule("short", 4)` equals the earlier Calendar, Adaptive and Adjusted 4 forecasts (comparison arms of the PW2b/PW2c studies) to rounding.

**What a report changes.** A report names shops, products and dates. Its size is read off the orders inside them. There is one exception, kept from the released worker: an offer known before it starts is given the company's own public-holiday lift until its orders can be read.

- A report is used only once the orders inside its scope have moved more than 5% its way against the 28 days before it. Orders that move 5% the other way withdraw it. A shop reported shut is forecast at zero from the start, and the report is withdrawn if the shop then orders.
- While a temporary event runs, the forecast inside its scope is multiplied by the size of its latest seven days, through the stated end.
- In the history the rule learns from, each reported week is divided by its own size, so the rule keeps each shop's level and forgets the event. `recover=False` leaves those days out instead, as `forecast.predict` does.
- For a lasting change, the days before it are multiplied by the size of its latest 28 days. The days after it are used as they are.
- A shut shop's days are left out of the history.
- A weekly size under a quarter or over four is too thin to rescale. Those days are left out.

**Depots.** A target is the day's forecast plus a buffer times the square root of the forecast. The buffer is a tuned multiple of the root-mean-square of that depot and product's scaled daily forecast errors over the sixteen weeks just closed. The errors are those of the ledger the depots read, so a ledger that forecasts better holds less.

**Plant.** `supply.schedule` sets each day's quantity to what the forecast says would run short over the next `cover` days if nothing more were made. Chilled stock that would expire before it sells is left out of the stock position. A line asked for more than its weekday capacity shares it between its products in proportion. Nothing is owed the next day: the next quantity is worked out afresh from the stock the plan expects. Output is the schedule times that day's historical ratio of cases made to cases planned, limited by capacity and by materials on hand. A policy never sees the quantities the historical plant made, apart from the first year's, which set each line's capacity.

**Buyer.** Each Sunday one order per material raises stock on hand and on order to the forecast use of the next `lead + 1` weeks plus `materials` weeks of cover. It arrives on the Monday `lead` weeks after the coming one. The plant makes a product some days before the orders it is for, so the use is read from the forecast that many days further on: the plant's cover in days, rounded up, and a week at most.

**Start.** Every policy starts ten weeks before the charged year, from the stock on record that day, and runs its own plant, buyer and depots from then on. Those ten weeks are not charged. Stock that the historical plant left behind expires in them.

**Charges.** 0.26 per missed case, 0.74 per chilled case that passes seven selling days, 0.74 × 7.37% / 365 per case-night, and 41.3% of that per material kit-night. `Company.settle` checks every week that every case is accounted for.

`python -m evaluator.value` rebuilds every table of the [third study](headroom.md). Its choices, sources and limits are in [Amendments D to G](evaluation-plan.md#amendment-d--14-december-2026--notice-time-a-stronger-base-and-a-plant-that-responds). `evaluator.value.trace()` follows one product at one depot through one week, with and without the reports. `evaluator.value.weeks(seed)` gives one year week by week for both companies.

## Original weekly release (PW2b)

The planner needs a weekly release quantity by depot and product, approved for Monday and shipped in daily batches. Start with `python build.py`, then `python replay.py`. The latter writes all 52 accepted proposals and outcomes to `build/replay/depots.csv` with separate store and supply files. CSVs are rounded exhibits. Keep the original frames in memory for exact scoring and persist corrections, issue dates and review records in the calling application. The [development comparison](headroom-pw2c.md) has its own evaluator. Neither path calls a language model.

## One week

```python
from sources import load_tables
from facts import Fact
from forecast import forecast
from plan import plan, record_action
from scoring import score
from replay import replay_difference

tables = load_tables()
report = Fact(
    id="rival", fact_type="borrowed_demand", stage="retail",
    depot="South", customers=tuple(f"S{i:02}" for i in range(1, 11)),
    products=tuple(f"J{i:02}" for i in range(1, 7)),
    start="2025-03-12", end="2025-04-01", learned="2025-03-15",
    source="rep_se", kind="answered", confidence=1.0,
)
prediction = forecast(tables, "2025-03-16", [report])
proposal = plan(prediction)
print(proposal.query("depot == 'South'").to_string(index=False))
review = {"accepted": True, "edits": []}
used = record_action(proposal, review)

# Run only once all seven operating days have closed.
result = score(prediction, used, tables)
print(result.cost, result.stores.error.mean(), result.depots.error.mean())
print(replay_difference(tables, [report], fact_id=report.id))
```

The example supplies the South rep's first estimate. It shows what happens without the later update. The worker sees only operational records and caller-supplied facts. It cannot look up other people's knowledge. The [evaluator](../evaluator/perfect.py) separately picks the earliest true source for each positive event, assumes an immediate answer, and translates it to the same contract. The default `perfect_facts(root)` translates stated dates, partial scopes and subsequent corrections. With `source="planner"` it uses only the planner's beliefs. With `oracle=True` the evaluator substitutes true dates and scopes at first knowledge. Neither ceiling receives true magnitudes. See the [audit](data-tour.md) and [registered comparison](evaluation-plan.md).

## Fact contract

[Fact](../facts.py) takes an ID, fact type, stage, inclusive start, inclusive stated or expected end, learned day, source person, kind and confidence from zero to one. Dates are ISO days. Optional filters intersect a depot, customer codes, products, storage group and weekdays (Monday zero). Omitted product filters cover all lines. A retail assertion needs named customers, a depot or an explicit `all_customers=True`. A depot alone covers every customer it serves. Verify the intended breadth before admission. A plant change also needs a qualitative direction. Unknown labels and inconsistent filters are flagged in `prediction.conflicts`.

| Type | Numeric treatment |
| --- | --- |
| temporary_drop | Hold the observed reduction through the stated end. |
| blocked_demand | Cap by the observed fraction of normal volume during the restriction. No automatic catch-up. |
| borrowed_demand | Hold the observed excess only until the outside cause ends. |
| closure | Set orders to zero on closed days. |
| promotion | Use the previously observed holiday lift as an advance proxy, then the store's observed ratio. |
| capacity_change | Use observed performance against plan, easing back to plan over the last seven days. |
| planned_decision | An optional plant-only capability for testing. Ordinary shift schedules belong in the plan. |
| lasting_change | Hold the observed ratio with an open end if needed. No such explanation is supplied for W07. |
| none | Leave the numbers alone. |

Only `answered` and `conversation` reports with positive confidence can move numbers. The worker ignores `inference`, `hypothetical`, `rejected`, future knowledge and reserved speaker labels `assistant`, `ai` and `model`. An upstream caller must authenticate identities and distinguish an assistant quotation from human confirmation. Confirm an inference with a new human report dated on confirmation. A contradicted report is excluded and returned in `prediction.withdrawn` with that Sunday as its withdrawal date. Replay retains withdrawals even if the requested scoring interval starts later. Direct callers must retain these revisions across calls. To withdraw a report manually, use `fact.withdraw(on)` and retain that end-dated record. The original remains usable before the withdrawal. A scheduled end stops the direct effect but still allows an explained week to be masked. Do not withdraw a valid fact simply because an incident ended.

The checks compare the scope against the record visible at each close. Only a full closure requires zero requested cases. A recorded stockout with unfilled orders belongs to the ledger. Other observed events must move in the stated direction by more than 5% against the previous 28 days adjusted for calendar exposure, or against the issued production plan. This screening rule can miss small real changes and accept coincidences. Advance information cannot yet be verified. An observed move of more than 5% in the opposite direction withdraws the report. Weak evidence defers it. Competing adjustments on the same future cells are resolved by higher confidence, then earlier learned date, then ID. For retail reports only the free future cells of the lower-ranked assertion can change. If every claimed future cell is taken the whole lower-ranked report is deferred. Historical masks are unions. Plant overlaps defer the lower-ranked report. Even a low positive confidence can move numbers fully. Check authority and source identity upstream. A source string alone proves neither. Facts about new event classes should enter an operational run only after a paired replay supports them. The experiment explicitly tests every eligible type together.

## Belief revisions and single-series routes

Use a distinct ID for each vintage. Set `revision_of` to the original ID, and end-date the previous vintage on the new learned day. Grouping alone does not withdraw it. The evaluator's `belief_at(record, on)` returns only a report already known on that ISO day, without future revisions. The offline ledger contains later end dates for replay. `facts.as_of` removes unavailable reports and strips future withdrawal metadata before issue. The evaluator assigns opaque IDs from report content and retains its separate scoring index. Live clients must protect the full ledger from other readers. Knowledge time here is end-of-day. A Sunday statement after the business cutoff must be dated to the next close upstream.

[The same three functions](../routes.py) work on a series, sample × horizon paths or company tensors. They return new floating arrays, broadcast boolean masks to the input shape and accept signed quantities. Align timestamps, verify source, units, chronology and scope before supplying a mask. These array functions have no knowledge clock of their own.

```python
from facts import StatedChange
from routes import apply_change, apply_limit, apply_stated, mask_history

values = [10, 12, 14]
affected = [False, True, True]
clean = mask_history(values, affected)                  # 10, NaN, NaN
capped = apply_limit(values, affected, upper=11)          # 10, 11, 11
changed = apply_change(values, affected, factor=1.5)      # 10, 18, 21
quote = StatedChange(2, "factor", "up", "Expected to double")
stated = apply_stated(values, affected, quote)            # 10, 24, 28
```

`Fact.stated_change` optionally stores a nonnegative literal value, unit (`percent`, `factor` or `absolute`), direction and quote. Twenty percent uses 20. A downward factor of 2 or 0.5 halves the level. Direction on signed data describes the multiplier, so multiplying a negative value by two makes it more negative. The constructor checks a literal number with a matching percent or factor marker, or a supported expression such as “double”. An absolute change checks a bare magnitude, excluding common date and multiplier patterns. It cannot verify the physical unit. It cannot validate authorship, negation, semantic attribution or applicability. Match the quote to an accessible source and check its meaning independently. Public applications may call `apply_stated`, which uses `apply_change`. The company uses its own observed ratios or proxy through `apply_change`, caps multipliers through `apply_limit`, and masks rates with `mask_history`. It never uses a speaker's guessed magnitude.

## How the numbers are computed

1. **Time boundary.** Sunday is inclusive. [History](../history.py) supplies only complete weeks, the next calendar week and its Sunday-issued plan. The replay indexes full exports once and passes detached, read-only prefixes to each fit. Direct calibrated forecasts need 42 completed weeks. Replay starts after 52. This adapter requires one production row per product per day, complete daily ledgers and the preceding Sunday schedule. Actual production, stock and orders end at the cutoff. The worker ignores future allocations, invoices, receipts, conversations and dispatch classifications. The [data contract](schema.md) assumes complete sales days and stable, known master data. Check source totals before treating absent lines as zero.
2. **Calendar and level.** Requested cases already include recorded losses. Adding unfilled quantities to tickets would count them twice. Fit weekday weights on total orders. Estimate holiday lift from observed holidays against nearby ordinary matching weekdays. Fit an intercept, slope and annual sine and cosine to the last 52 or fewer normalized weekly rates per product, taking the median across depots and shrinking the trend and seasonal terms. Use the resulting daily exposure to normalize the last 26 weeks of each store and product. Trim 15% from each tail, rounded to whole weeks, and average. This long window adapts slowly to a lasting change.
3. **Context.** Remove explained weeks from the affected local level. Common calendar coefficients stay identical across arms and can still absorb broad shocks. Apply the type-specific adjustment day by day, then sum into the week. A partial block has no measured capacity until orders arrive. It does not imply a known backlog. A temporary drop or borrowed spike without observations has no estimated size yet.
4. **Supply.** Start with Central's closing balance. Forecast production from the issued schedule and the last 14 days' ratio of actual to planned cases by product. Remove explained capacity days from that ratio and default to plan if none remain. An advance capacity change with no observations uses the lower or upper decile of recent performance. Apply overrides on scheduled days only.
5. **Uncertainty.** Reforecast the previous 16 completed weeks at their original cutoffs using Calendar. Pool depot-item residuals (orders minus forecast) divided by the square root of forecast cases, floored at one case before taking the root. Rescale at current volume. Use the 10th and 90th percentiles for the interval. Use the nonnegative part of the quantile at shortage cost divided by the sum of shortage and leftover costs for the buffer. This shared calibration isolates the changes in the means. Conditional coverage is not guaranteed.
6. **Dispatch.** Round forecast plus buffer less Sunday depot stock to whole nonnegative cases. Cap total releases at projected Central availability by item. Share shortages pro rata, assigning the remaining cases by largest fractional remainder with ties in depot master order. For settlement, each day add realized output to Central, ration outstanding releases against available inventory, then pick the day’s orders. A later receipt cannot undo an earlier lost sale. Excess stock and missed requests are charged at their separate item rates. Forecast errors always compare the original forecast with all orders.

## Reviews and replay

`plan(prediction)` returns one row per depot and product. `cases` is the proposed release, `requested` is the uncapped need, and `covered` lists applicable direct fact types. `direct_ids` and `history_ids` identify direct application and historical masking respectively. These identify scope. Use paired replay to quantify the change. To edit, pass `{"accepted": False, "edits": [{"depot": ..., "sku": ..., "before": ..., "cases": ..., "why": ...}]}` with a one-line reason per edit. `record_action(proposal, review)` checks the prior value and retains the proposal, requested change, reason and rationed result. Pass `None` to record an ignored plan. Supply an alternative request frame as `fallback=` with matching Monday dates, depot and item keys and whole cases to score it. Settlement matches the complete as-issued snapshot to the outcome archive, including costs and inventory. Regenerate consistently if an extract is restated. It is re-rationed under the same projected limit. It represents an alternative request, which can differ from actual dispatches. Missing releases have no defensible cost.

`replay(tables, facts=(), start=..., end=..., reviewer=...)` yields weekly predictions and scores. Bounds are inclusive target Mondays, defaulting to the loop year. A reviewer receives proposal records and a Sunday ISO day. Without a reviewer every proposal is accepted. A callback returning `None` records an ignored proposal in `week.dispatch` with no score. Return `{"ignored": True, "fallback": frame}` to evaluate an alternative. After an offline inbox build the simulated planner can be passed as `reviewer=People().review` from `people.py`. A standalone optional `model(snapshot)` can return a nonnegative store × product matrix via `forecast(..., model=...)` or `replay(..., model=...)`. The adapter must supply its own pretrained weights and respect the cutoff. The challenger inherits Calendar calibration. No weights or inference dependencies ship here.

`replay_difference(tables, facts, fact_id=...)` removes an assertion and every linked vintage. Use `fact_type=...` instead to remove every assertion of a kind. Inspect the paired weekly cost and error columns. Positive savings favor inclusion. The operational diagnostic uses the union of supplied scopes and dates across vintages, so it can include a later correction for scoring. The registered comparison uses true cells from the evaluator. Default windows include intersecting weeks and the next four full weeks, counting overlapping cells once. Use `event_windows=False` for the whole specified span. Four weeks can miss effects of masking for up to 26 weeks. Scoped costs can also miss rationing spillovers at other depots. Pay attention to contemporaneous knowledge, sample size, bias and cost. A single positive difference is weak evidence about the person who supplied the information.
