# Should we ask Torin before buying another batch?

[Overview](../../README.md) · [Results](findings.md#purchase-demonstration) · [Architecture](architecture.md) · [Limitations](limitations.md) · [Claim sources](claims.md)

**Demonstration on 48 chosen cases, two Mondays each.** A buyer decides whether to ask Torin, the South sales rep, before ordering one more batch. When every call was answered on time with the customer's actual allocation, always asking gained **310.20** over records alone and the loop gained **199.85** with 43 calls instead of 96. In the primary setting the rep answers from what he has heard and can withhold a correction. There records alone spent least: the ordinary buyer, who always asks, lost **49.20** and the loop lost **72.50** with either version of its record, despite 58 fewer calls. The loop asked about a future allocation. Explaining an earlier miss is [untested](limitations.md#asking-the-owner-of-a-gap). These totals describe the scripts here. They estimate neither an annual saving nor how often people should be interrupted.

Below, desk A is records alone, B is the ordinary buyer and C is the loop. One unit is one case's sale price.

[Follow a confirmation](../evaluator/pw4/results/trace/on-time.jsonl) ·
[See the same words turn out wrong](../evaluator/pw4/results/trace/stale.jsonl) ·
[Inspect every primary decision](../evaluator/pw4/results/decisions.csv) ·
[Check the four conditions](../evaluator/pw4/results/summary.json)

## Follow one order across two Mondays

In this case, chosen from the [earlier purchase study](headroom-pw2e.md), the South depot has 100 firm orders for J01, a chilled orange juice, and 110 cases scheduled for Thursday. S01, a retail customer, may take another 40. Only one extra lot of 30 is possible. Its dedicated kits take three days to arrive. There is no transfer, smaller lot, resale or later outlet. Anyone applying the same rule to the same messages and prices gets the same purchase and cost.

| Chosen on-time branch, UTC | What happened |
|---|---|
| Mon 3 Nov, 08:00 | Up to 30 cases fall outside cover. The loop looks up who owns South's orders in the [directory](../chain.yaml). There is one eligible rep, Torin. |
| 10:00 | Torin mentions a possible breakfast run. The assistant files the phrase “breakfast run”. The dated record admits a lead, opening a question. The assumed award probability moves from 10% to 50%. |
| 10:15 | The call is worth 0.0236 after costs. The loop asks “Has S01 confirmed the extra J01 for 6 November? How many cases are ours alone, still firm?” |
| 11:15 | Torin reports all 40 are firm and exclusive. With a 78% reliable sheet, a yes lifts the probability above the 74% buying threshold. |
| 16:00 | The buyer releases 30 additional pairs of kits. The decision points to the exact report used. |
| Tue 4 Nov, 09:00 | The seller's order feed confirms 40. The desk raises assumed accuracy to 86%. This feedback cannot change the purchase. |
| Thu 6 Nov | Demand reaches 140. The extra 30 all sell. Avoided lost margin of 7.80 less 0.25 for contact gives **+7.55** over records. The ordinary question ties. |
| Mon 10 Nov | A different bid starts at 40% after a lead. The more trusted source now merits a question. Its yes implies 80.37%, so buy 140. A fresh desk facing that same Monday keeps 110 without asking. |

Removing the routine filing on both Mondays of this branch leaves both at 110 without a call. In the [stale fork](../evaluator/pw4/results/trace/stale.jsonl) the same yes loses **22.45**, the source falls to 68% and the next question is skipped. A [correction](../evaluator/pw4/results/trace/corrected.jsonl) retires the first yes before close. A [late yes](../evaluator/pw4/results/trace/late.jsonl), [mistaken no](../evaluator/pw4/results/trace/wrong.jsonl) and [silence](../evaluator/pw4/results/trace/silent.jsonl) each leave 110 and cost the contact.

## What changed the bill?

These are totals across the **96 decisions in the chosen demonstration**. Positive net means lower cost than records alone. The ceiling is the free, correct answer at 10:15 with an immediate choice. Regret includes all charges, even for an otherwise right purchase. Protection is the 0.60 paid to hold a lot. C is the loop, run with each of two records: the strict one and an earlier, permissive one.

| Desk | Missed margin | Write-offs | Protection | Call fees | Interruptions | Total | Net | Regret |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A · Records alone | 351.00 | 303.40 | 3.60 | 0 | 0 | 658.00 | 0 | 369.00 |
| B · Ordinary | 265.20 | 414.40 | 3.60 | 19.20 | 4.80 | 707.20 | −49.20 | 418.20 |
| C · Strict record | 280.80 | 436.60 | 3.60 | 7.60 | 1.90 | 730.50 | −72.50 | 441.50 |
| C · Permissive record | 280.80 | 436.60 | 3.60 | 7.60 | 1.90 | 730.50 | −72.50 | 441.50 |

On these chosen Mondays, B changed 16 purchases through contact. Eleven good changes earned 7.80 each and five bad ones lost 22.20 each. Both versions of C made nine good and six bad changes. Even with free calls B and C would trail A by 25.20 and 63.00. Each desk protected the same six contested slots and could wait for the same six free updates.

**C against B on these 96 decisions.** They bought the same quantity with the same protection 87 times. C won 53 of those by skipping a 0.25 call and tied on 34. On the other nine, C sold the extra batch twice and avoided one bad purchase. It missed four sales opportunities and bought twice on bad reports. Overall, 56 wins, 6 losses and 34 ties. The 14.50 saved on contact fell short of the 37.80 extra operating cost. The largest single win, 22.45, came where B had learned to trust the rep from a redundant first call, then bought on a stale sheet. Pricing looks only one decision ahead.

| Chosen pairs, sum both Mondays before taking signs | Pays | Harms | Ties |
|---|---:|---:|---:|
| B against A | 10 | 38 | 0 |
| Either C against A | 8 | 22 | 18 |
| Either C against B | 37 | 6 | 5 |

The comparison turns on a design choice. On the six chosen pairs with four order lines, the broad question gets a request for specifics. Across both weeks of those six pairs C trails B by **36.10**. Across the other 42 it leads by **12.80**. If the rep understands which product B means from their shared work, C leads by **13.30** overall. This cannot establish better routing or wording. The supply of costly false confirmations matters more.

## Where each desk lost information

Every count below uses **96 chosen decisions per desk**. Read across as diagnostics. An unchanged choice can be right, and an expertly read message can be false. Later columns are not conditional on passing earlier columns.

| Desk | Discovered | Read | Sound | In time | Changed lot | Better net | Right, unchanged and free | Right lot |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 22 | 22 | 20 | 22 | 6 | 6 | 42 | 51 |
| B | 74 | 74 | 54 | 72 | 22 | 17 | 0 | 57 |
| C · Strict record | 53 | 53 | 40 | 51 | 21 | 15 | 26 | 54 |
| C · Permissive record | 53 | 53 | 40 | 51 | 21 | 15 | 26 | 54 |

* Discovery counts an explicit allocation by 16:05 Monday, from the book if posted, otherwise the final report not withdrawn. A lead, objection or request for clarification supplies no allocation. Read means matching the intended polarity and positive amount.
* Sound requires a faithful reading, admission, agreement with the actual allocation and correct application of the rule, including excluding a late report. The final probability rested on wrong information 2 times for A, 20 for B and 13 for each C.
* Changed and better compare with freezing the 10:15 choice before contact at no extra cost. Right lot ignores the option and attention charges. B always pays.
* These simple messages give little scope for a reading test. One of eight distinct reply texts wrongly called the scheduled 110 firm. It recurs on eight primary decisions per C, and the stage measures miss it. The [raw receipt](../company/recordings/pw4/word/archive.jsonl) is retained.

### Burden on the South rep

Each row aggregates **96 chosen rep-weeks**, with one opportunity per week. The [decision table](../evaluator/pw4/results/decisions.csv) gives individual weeks.

| Desk | Perceived | Proposed | Held | Sent | Answered | Resolved | Consequential | Sent per rep-week |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 89 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| B | 96 | 96 | 0 | 96 | 95 | 67 | 16 | 1.000 |
| C · Strict record | 89 | 79 | 41 | 38 | 37 | 29 | 15 | 0.396 |
| C · Permissive record | 89 | 79 | 41 | 38 | 37 | 29 | 15 | 0.396 |

Held counts proposed but unsent. Answered includes eventual objections, clarifications and late replies. Consequential removes just the reply thread from the matched choice and checks whether the purchase flips. No inbox workload or attention price was measured.

## How to reproduce the choices

The [terms](../loop/pw4/prices.py) of Sela, the planner, and Oren, the buyer, use the original 0.26 margin and 0.74 write-off. For an extra 40 or none, immediate purchase adds 30p − 22.20 relative to keeping 110. Buy only above 74%. With an extra 20 even a win loses 12.20. Before a hint p is 10%. A normal hint gives 50%. A weaker second-week hint gives 40%. The common, assumed sheet accuracy is initially 78%, symmetric. A timely answer has probability 80%, a late answer 8%, silence 12%. These assumptions price the question independently of the scripts.

At the half prior only a yes changes the lot. With full disclosure the call's gross value is 0.80 × (0.50 × 0.78 × 7.80 − 0.50 × 0.22 × 22.20) = 0.48. With 43% omission after a contradicted proposal the fixed rule realizes 0.48 × 0.57 = 0.2736 before the 0.20 fee and 0.05 interruption charge. The rule uses only explicit allocations. Here an objection itself could signal disagreement. Ignoring that clue is a real restriction on every planner.

There are two purchase windows in this fictional contract. At 10:15 bind the lot now, keep, wait for the 16:00 spot window, ask, or pay 0.60 to hold the lot. An unprotected quote is usually safe. In a contested window its survival probability is one half, announced at 15:30. Of the 96 chosen decisions, seven already have a result at 09:45, twelve more post at 15:00 after the protection deadline, and the remaining 77 post on Tuesday. Pricing assumes independent slot risk. In the six chosen stress cases all three awards coincide with loss of the unprotected slot and all three refusals with its survival. This makes protection look especially useful in hindsight. Every desk buys it.

| Hand prices on selected half-prior terms, relative to keep | Buy | Keep | Ask | Reserve | Wait | Ask and reserve |
|---|---:|---:|---:|---:|---:|---:|
| Standard | −7.20 | 0 | 0.0236 | −0.60 | 0 | −0.5764 |
| Early, safe | −7.20 | 0 | 3.65 | 3.30 | 3.90 | 3.05 |
| Early, contested | −7.20 | 0 | 1.70 | 3.30 | 1.95 | 3.05 |
| Extra 20 | −17.20 | 0 | −0.25 | −0.60 | 0 | −0.85 |

### What each desk actually receives

All desks have the same plan, chain, message arrivals, order book, supplier calendar and prices. Only the order system (ERP) carries a structured allocation. An isolated [worker](../company/pw4/worker.py) receives the dated messages, their text filings and public terms. It has no case label, script, result, raw tape, scorer or model credentials. After its imports it rejects file and network access. This is a tested process boundary for this code, not a general sandbox.

A makes no contact. B asks the named account owner “Anything I should know about S01's orders for Thursday?” every time, including after a booking. C uses the record's candidate, the public field-to-owner lookup and a fixed question about volume and firmness, subject to value and memory. This is a one-owner routing exercise. The desk computes possible uncovered cases from the public bid and fixed spare ten, so it does not have to infer a shortage from free text. Both records decide admission for one version at a time through a shared [adapter](../loop/pw4/desk.py), so their equal actions here do not compare how they handle conflicting sources.

The next morning the last accepted report is checked against the seller's posting, even if the posting preceded it or the report arrived late. Agreement sets the next accuracy to 86%, disagreement to 68%. No report leaves it alone. Comparing week two with a fresh desk in these 48 chosen pairs, this changed seven C contact decisions and five C purchases. B always asked and changed six purchases. A changed none. A request that failed is remembered by its gap, so rewording does not reopen it. These trust jumps are chosen, uncalibrated and sensitive to single errors.

**Post hoc arithmetic on the preplanned reset, 48 selected second Mondays.** Keeping history cost each C 22.45 and saved B 1.20 compared with forgetting week one. A was unchanged. With all desks reset, C would finish just 0.35 ahead of B across both weeks. This is a check on the primary result's fragility.

The [matched planner](../evaluator/pw4/reference.py) redoes the calculation with the earlier study's rational arithmetic, on the same admitted observations, contact, credibility and deadline. It matched every quoted value, probability, option and purchase across the four conditions. It checks the arithmetic, not the original interpretation.

### Case construction and sensitivities

The [generator](../evaluator/pw4/worlds.py) keeps the earlier study's ten cases and adds two volunteered errors. It crosses six scripts (timely, stale, wrong, declined, late, corrected) with six conditions. The 18 added look-alikes have an already posted result, a +20 bid or a clue after lock. The other groups have early free information, early information with contested capacity, or four order lines. Second Mondays rotate the scripts and alternate priors. History and future are deliberately paired, and neither prior is estimated from those frequencies.

[Ask2Decide §4 and Table 4](https://arxiv.org/html/2611.13015v2#S4) report 43% human and 7% default-simulator omission **after a wrong plan**. In both contacts the simulated rep is shown the provisional quantity, 110 or 140. The [rep](../company/pw4/channel.py) judges disagreement from the sheet available at that time and can be mistaken. A fixed disclosure draw below the threshold withholds the correction. Among eligible replies in the chosen primary condition, B omitted 19 of 52 and C omitted 6 of 25. This adapts the paper's [specificity and twin design](https://arxiv.org/html/2611.13015v2#S2), without using its simulator or claiming that people would behave this way.

| Sensitivity on the same 48 pairs, net vs A | B | Either C | C calls |
|---|---:|---:|---:|
| 43% threshold | −49.20 | −72.50 | 38 |
| 7% threshold | −24.60 | −41.30 | 38 |
| Shared product understood, 43% | −85.80 | −72.50 | 38 |
| Correct, timely allocation | +310.20 | +199.85 | 43 |

The last row supplies the customer's allocation on every actual call. Wording and reading still pass through the models, and the unsupported sentence about 110 firm cases recurs ten times per C. The 7% and correct-reply variants keep the desk's 43% pricing rule. In the correct-reply sensitivity B still misses four profitable purchases after a 10% prior, because even a yes then lifts its probability only to 28.26%. Fewer questions can miss valuable replies when the information is good.

### Design sources and limits

* [DIVA §3.3](https://arxiv.org/html/2610.32181v2#S3.SS3) motivates pricing observable answers and stopping at nonpositive gain. [Calibrate-Then-Act §4](https://arxiv.org/html/2602.16699v3#S4) motivates explicit priors. [Dong et al. §4.1](https://arxiv.org/html/2601.06407v1#S4.SS1) motivate charging for human effort separately.
* [STOCKTAKE §4](https://arxiv.org/html/2607.13618v1#S4) motivates the observation-matched reference. [InventoryBench §4](https://arxiv.org/html/2602.12631v2#S4) studies both model overrides and model inputs to an operations rule. Text here is an input, and the buying arithmetic stays explicit, with no direct model override.
* [Option contracts](https://doi.org/10.1504/IJOR.2006.009299), [postponement](https://doi.org/10.1287/mnsc.43.1.40) and [quick response](https://doi.org/10.1287/opre.44.1.87) motivate paying to preserve a choice and waiting for routine information. No supplier pricing model or estimate of real slot risk is assumed.

The final protocol digest before contact was `a80b91f3a3839b117ba4feb65ac3d58e26cd956b14e33752e09ebc121b30280d`. The original private plan and an amendment were logged locally before collection. This is no independent registration. No case or arm changed after collection. This example cannot validate a deployment.

## Replay offline

From the `tacitcast` folder with the usual dependencies, run the following commands.

```sh
python -m evaluator.pw4 --out build/pw4/result
python -m unittest -v tests.test_pw4
```

Replay verifies the saved table digest, summary and all six JSON Lines branches. The export directory also gets `decisions.jsonl` with the full 1,536 evaluator rows. JSON and CSV prices are in hundredths. The [receipts](../company/recordings/pw4/) cover five routine filing requests, 18 wording requests and 16 reply readings from `deepseek/deepseek-v4-pro-0813`, at a reported total of $0.00634793. A replay miss fails offline. No key is required for verification.

For a separate local reader run `python -m company.pw4.record` over standard input and output. This small [MCP resources server](https://modelcontextprotocol.io/specification/2025-11-25/server/resources) lists and reads two fixed snapshots at Monday close, `record://south/2025-11-03/confirmation` and `record://south/2025-11-03/replacement`, which show alternative histories. No outcome, network listener, write tool or live account is available.
