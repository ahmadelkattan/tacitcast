# Should we order 30 more cases?

**Fictional teaching case, selected by hand.** A customer can know who won a
one-off order before the seller receives the paperwork. We chose that gap so
a call can change one binding purchase. [Amendment H](evaluation-plan.md#amendment-h--15-december-2026--one-fictional-decision-pw2e)
fixed the choice before this replay. The round numbers come from a worked
example. The variants deliberately include mistakes, no change and a correction.
We also switch the answer on the same actual order and on the same cancellation.
There are no sampled years, frequencies or annual estimates here.

This shows what a person could do with a reply. Neither a model nor the loop
read these messages. Validation belongs to the [public comparisons](loop-core.md).
The [annual attempts](headroom.md#three-attempts-side-by-side) remain misses at
+0.33%, −0.24% and −0.11% savings against their respective planners.

## The choice on Monday

Sela (planner) and Oren (buyer) have until **16:00 UTC on Monday 3 November 2025**. The South depot
has 100 firm cases of chilled orange juice (J01) due Thursday and a run of 110
already scheduled. S01, a retail customer, is considering 40 more. The bid is all or nothing.
Keep 110, or release one extra batch of 30. The supplier freezes both the
concentrate and closure (packaging kit) order at the cutoff. The reserved filling slot takes
one kit of each per case. Today's release arrives Thursday morning, 6 November,
in time to fill and ship. Tuesday's would arrive Friday.

This is a separate, deliberately constrained slice of the company. Assume a
dedicated label, no other free kits, transfer, smaller batch or later outlet,
one spare slot, full yield and on-time delivery. These constraints make a bad
order expensive. The base lot is already binding. The normal company's pooled
stocks, adjustable schedules and replenishment do **not** establish such a
shortage. We give both planners the complete schedule, free stock, pipeline,
orders and routine disclosures for this slice. Both can call the same person
with the same attention budget.

The daily clock matches all 728 receipts for each of concentrate and closures
in the open tour, including the 3 November orders received on 6 November.
The invented batch adds no rows to those historical records.

| UTC | Who knows what |
|---|---|
| Mon 08:00 | Sela (planner) and Oren (buyer) share the plan and all routine records. Before any lead they put the chance of an award at 10%. |
| 09:00 | The customer knows the actual allocation or cancellation internally. |
| 09:30 | Torin, the South rep, writes “S01 may add a breakfast run. I’m checking who gets the juice.” Both desks see the hint at 10:00, except in the late-hint variant at 16:05. The hint moves their assumed probability to 50%. |
| 09:45 if booked | The order is already in the system. Both desks take it as firm, even if they later hear a vague hint. |
| 10:10 if volunteered | Torin read the sheet early at 10:05 and forwards the full answer to both desks. Calling him again about that same sheet adds no information. |
| 10:15 | One chance to ask. Both desks can read the hint and do the same arithmetic. Only a sent question opens the reply thread. |
| 11:00 | Otherwise Torin reads the customer's sheet. It may be outdated or misread. He can also know and stay silent. A reply is sent at 11:10 and usually received at 11:15. |
| 14:00 if corrected | Torin sees the cancellation and sends a replacement at 14:05, received at 14:10. The first suggestion is still reversible. |
| 16:00 | Freeze using receipt times through this instant. A late reply arrives at 16:05. |
| Tue 09:00 | In every unbooked variant the system now records the award or closure of the bid. Neither desk can reopen Monday's purchase. |

> Has S01 confirmed the extra J01 for 6 November? How many cases are ours alone, still firm?

We assume Torin normally leaves allocation updates for the next morning’s
order feed unless someone flags the deadline by asking. This creates room
for the call. A routine alert can remove it. Both planners give a volunteered
answer exactly the same weight as a requested one. The first comparison
keeps the normal disclosures and skips the call. The other can spend 0.20
units on one attempt, including silence, with no second fee for a correction.
**A planner making that call gets exactly the same result.** The contact,
question, structured interpretation and delivery times are supplied. This
cannot establish that targeting, listening or automation beats an ordinary call.

## What is the question worth before asking?

One unit is one case's sale price. Use the archived [margin and write-off](headroom.md#how-to-read-this-page)
without financing. Selling an extra case saves 0.26 in lost margin. Each
unsold case costs 0.74 after seven selling days. The spare ten cases go first.

* Win 40 and all 30 extras sell. Ordering earns 30 × 0.26 = **7.80**.
* Lose the bid and all 30 extras expire. Ordering costs 30 × 0.74 = **22.20**.
  The original ten leftovers cost 7.40 in both plans and cancel out.
* At probability p of winning, ordering adds 30p − 22.20. Order only above
  **74%**. Hold on a tie. At 50%, the best current action adds zero.
  Perfect information would add **3.90**. At 80% ordering already adds 1.80,
  so perfect information adds 6.24 − 1.80 = **4.44**.

For each observable response, choose the better action given that response.
Average those returns, then subtract the best return available now.
The [South rep's settings](../settings.yaml) supply 78% reliability and 88%
willingness. We interpret these as symmetric accuracy of the final timely
answer and eventual response. Assume 80% timely, 8% late and 12% silent,
independently of demand. These assumptions, the priors and fee are illustrative.

At the half prior a timely yes raises the probability to 78%, a no lowers
it to 22%. A missing reply leaves it at 50%. A yes can be wrong. The
chance of a timely true positive is 0.80 × 0.50 × 0.78 = 0.312 and that
of a timely false positive is 0.088. Only yes buys. The expected gain is
**0.312 × 7.80 − 0.088 × 22.20 = 0.48** before the fee, **0.28** after.
A replacement counts once as the final report. We assume no additional
information in the history of the reply. A charge of 0.48 or more would
stop the call. These prices do not come from averaging the scenarios.

## All ten variants

The two stock columns show cases available on Thursday. Gross and net
are changes versus skipping the call, in case prices. The last column
holds the actual award and the question fee fixed and substitutes a timely,
accurate reply where a question was sent.

| Variant | Actual demand | Without call | With option | Expected before cost | Realised gross | Net after fee | Loss vs correct reply |
|---|---:|---:|---:|---:|---:|---:|---:|
| timely · true yes | 140 | 110 | 140 | 0.48 | +7.80 | **+7.60** | 0 |
| stale · old sheet says yes | 100 | 110 | 140 | 0.48 | −22.20 | **−22.40** | 22.20 |
| booked · system already knows | 140 | 140 | 140 | 0 | 0 | 0 | — |
| late-hint · first clue after lock | 140 | 110 | 110 | 0 | 0 | 0 | — |
| silent · owner does not respond | 140 | 110 | 110 | 0.48 | 0 | −0.20 | 7.80 |
| late · true yes after lock | 140 | 110 | 110 | 0.48 | 0 | −0.20 | 7.80 |
| correction · yes withdrawn at 14:10 | 100 | 110 | 110 | 0.48 | 0 | −0.20 | 0 |
| wrong · mistaken no | 140 | 110 | 110 | 0.48 | 0 | −0.20 | 7.80 |
| declined · accurate no | 100 | 110 | 110 | 0.48 | 0 | −0.20 | 0 |
| volunteered · rep shares the answer first | 140 | 140 | 140 | 0 | 0 | 0 | — |

The initial hint and answer look identical in the first two rows. A stale
sheet is costly precisely because it looks credible. The correction avoids
22.20 compared with leaving the stale answer in force. Compared with never
calling, it costs the fee. The booked, volunteered and late-hint rows skip the call.
The volunteered control was added later. An early version ignored
a complete unsolicited allocation. The same disclosure now buys the lot
without a call. If it arrives unexpectedly at 11:15 after the paid question,
both planners buy and the redundant call loses 0.20.

In the late-hint case the desk at 10:15 still has a 10% prior. Even
a proactive call would leave its plan unchanged on either answer. Perfect
information at that point would be worth 0.78. By 16:05 even that is worth zero.
In the late-answer case, the call has positive value **in advance** but zero
effect at lock. No one can buy back lost sales on Friday.

**Review probes outside the ten scripts.** A delayed original arriving at
15:00 after the 14:10 correction still leaves 110 at close, net −0.20.
If both desks also receive a free copy of the stale yes, only the paid
thread receives its correction. That saves 22.20 against the mistaken
purchase, or 22.00 after the fee. The first implementation missed these
corrections. The replay now filters by receipt, resolves named replacements
in issue order and treats identical claims by this rep at one issue time as
copies. This is a single bid with one contact. General conflict resolution
is outside this example.

## Small decision map

Every contrast starts from the reference terms. The two payoffs assume the
batch is bought. Best now is the gain from the better action before asking.
Perfect and call are **incremental** expected gains before fees. For the late
hint the action is already fixed. For the resale example a secondary buyer
collects on the eighth day, after seven selling days have elapsed.

| Contrast | If awarded | Otherwise | Best now | Perfect | Call | Ask? |
|---|---:|---:|---:|---:|---:|---|
| Reference | 7.80 | −22.20 | 0 | 3.90 | 0.48 | Yes |
| Extra 5 | −22.20 | −22.20 | 0 | 0 | 0 | No |
| Extra 20 | −12.20 | −22.20 | 0 | 0 | 0 | No |
| Cover 130 | −12.20 | −22.20 | 0 | 0 | 0 | No |
| Lot 40 | 0.40 | −29.60 | 0 | 0.20 | 0 | No |
| Credit .55 on day 8, life 7 | 7.80 | −22.20 | 0 | 3.90 | 0.48 | Yes |
| Credit .55 on day 8, life 14 | 7.80 | −5.70 | 1.05 | 2.85 | 1.092 | Yes |
| Miss costs .78 | 23.40 | −22.20 | 0.60 | 11.10 | 4.8672 | Yes |
| Write-off .90 | 7.80 | −27.00 | 0 | 3.90 | 0.0576 | No |
| Prior .74 | 7.80 | −22.20 | 0 | 5.772 | 2.585856 | Yes |
| Prior .80 | 7.80 | −22.20 | 1.80 | 4.44 | 1.67232 | Yes |
| Known award | 7.80 | −22.20 | 7.80 | 0 | 0 | No |
| Hint after lock | 7.80 | −22.20 | 0 | 0 | 0 | No |
| No timely answer possible | 7.80 | −22.20 | 0 | 3.90 | 0 | No |
| Uninformative reply | 7.80 | −22.20 | 0 | 3.90 | 0 | No |
| Perfect timely reply | 7.80 | −22.20 | 0 | 3.90 | 3.90 | Yes |

At 20 extra cases, ten sell and twenty expire. Even certainty cannot justify
the lot. With a lot of 40 the right decision can change, but this rep's
answer is too uncertain. At the higher prior or with resale the buyer already
orders, and the helpful answer is **no**. At a 0.90 write-off the call has
positive expected value before cost and loses value after cost.

## Replay and PW4 handoff

From the repository root with the usual dependencies installed, run offline.

```sh
python -m evaluator.commitment
python -m evaluator.commitment --map
python -m evaluator.commitment --case late
python -m evaluator.commitment --case wrong
python -m evaluator.commitment --json > /tmp/pw2e.json
python -m evaluator.commitment --page /tmp/pw2e.html
```

Open the HTML locally. Switch between On time, Late and Wrong to keep the
won order fixed. Switch between Stale yes, Corrected and No on the cancellation.
The page embeds the same computed cases as JSON. No server or model is needed.

* **Evaluator only.** The full export contains the scripts, future records and
  scores. Join by `(case, event_id)`. The alternative worlds share event,
  decision, deadline, question and outcome IDs so the variant cannot be read
  from an ID. The person keys are the existing [ownership roles](../chain.yaml)
  plus the customer. The `terms` costs use hundredths of a case price. The
  estimates and results use case prices.
* **At the desk.** Keep the [world](../company/commitment.py) in the harness.
  Pass only `world.view(ASK_AT)` and the public decision terms to the worker.
  At close use `world.view(DEADLINE)` or, for a sent question,
  `world.view(DEADLINE, asked=(person_id, ASK_AT))`. The latter releases only
  that person's delivered reply thread. Never pass the variant name, private
  beliefs, outcome, expected question, answer key or correct routing label.
  The hint itself identifies its author. The single opportunity is fixed at
  10:15. The script does not grade wording.
* **Audit.** `routine` identifies shared disclosures by issue and receipt,
  `private` records who knew or believed what, and `replies` preserves late
  replies and replacements. `versions` are reversible proposals. Only the two
  final purchase calendars settle. [Arithmetic](../company/lot.py) and
  [paired replay](../evaluator/commitment.py) are separate from the annual study.

## Method and limits

The [value of information equations](https://eprints.whiterose.ac.uk/id/eprint/158254/1/ISPOR_TF_Report2_Final.pdf#page=10)
motivate the comparison with the best existing action. We use a two-action
version of the [newsvendor with extra demand information](https://ideas.repec.org/a/eee/proeco/v112y2008i1p391-402.html)
and the [advance notice principle](https://ideas.repec.org/a/inm/ormnsc/v41y1995i10p1599-1607.html)
from [PW2d](evaluation-plan.md#what-others-have-already-found). Following the
[HBS case method](https://www.hbs.edu/case-method-project/about/Pages/case-method-teaching.aspx)
and [INSEAD's fictional beverage simulation](https://publishing.insead.edu/simulation/livecase-alpha-circular-economy),
we introduce the decision, role and reasons for selection before revealing
outcomes. None of these sources estimates the parameters of this bid.
