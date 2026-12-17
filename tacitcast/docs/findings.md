# How much of the forecast gain can the loop recover on its own?

[Overview](../../README.md) · [Architecture](architecture.md) · [Limitations](limitations.md) · [Claim sources](claims.md) · [Study archive](archive.md)

Published forecasting methods can use evidence that someone has already picked out. TacitCast tries to find that evidence for businesses without a data team. The loop first listens to what people write. It can ask the owner of a specific gap for a detail the record still lacks.

**Listening recovered 31.4% of the gain from being handed the evidence, with no questions.** In [five-fold cross-validation](#listening) on 199 Dr-CiK development tasks, the listener improved 45 forecasts and made 15 worse compared with history alone. A later listener read only the documents attached to each task. Its gain on 66 locked tasks was not confirmed.

In the [purchase demonstration](#purchase-demonstration), a rep's message prompted a call. Compared with reading the same messages without calling, a correct answer in time earned 7.55 and a stale one cost 22.45, in units of one case's sale price. In the primary setting, records alone cost least. The [annual simulation](#annual-cost) found no saving from supplying reports free.

**Reading the labels.** *Development* means the data also shaped the method, so the result is not a clean test. All 199 Dr-CiK tasks with public outcomes count as development. *Held out* means the 99 tasks that study PWD2 set aside before its design work. *Locked* means the 66 tasks that study PWD4 set aside before any of its rules were written. Earlier studies had scored the tasks in both sets, so neither is an unseen test. The purchase results are a *demonstration on chosen cases*: the cases, and how often each occurs, are design choices. Lower forecast error is better. A positive decision value means a lower cost than the stated comparison. A code such as PWD4 or PW4 names one study in the [study archive](archive.md).

## Listening

*Listening* means finding evidence in documents without asking anyone. Start from TimesFM's history-only forecast. **Recovery** divides the drop in mean error from listening by the drop when the forecast gets the supporting evidence directly, the *supplied stack*, on the same tasks. It can exceed 100% or go negative. The [scaled CRPS](../public/metrics.py) measures error across a forecast distribution. No one was asked in any row below.

| Dr-CiK study and search conditions | Tasks | History only | Listening | Supplied stack | Gain recovered | Better / worse / tied |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [PWD3, five-fold cross-validation, development](../public/pwd3/results/tables.md#with-the-shared-history-stop), one shared collection | 199 | 0.315 | 0.291 | 0.240 | **31.4%** | 45 / 15 / 139 |
| [PWD4, development](../public/pwd4/results/development.json), each task's own documents, filtered by header date | 133 | 0.327 | 0.269 | 0.256 | 80.4% | 35 / 17 / 81 |
| [PWD4, locked](../public/pwd4/results/final/locked.json), same access as the row above | 66 | 0.290 | 0.257 | 0.210 | 41.6% | 15 / 13 / 38 |

<picture>
  <source media="(max-width: 720px) and (prefers-color-scheme: dark)" srcset="../site/figures/recovery-narrow-dark.svg">
  <source media="(max-width: 720px)" srcset="../site/figures/recovery-narrow.svg">
  <source media="(prefers-color-scheme: dark)" srcset="recovery-dark.svg">
  <img src="recovery.svg" width="1040" alt="Error with history alone, with listening and with the right evidence handed over, for the development result and the locked result on Dr-CiK tasks. Lower is better. The share of the gain that listening recovered is shaded; the locked share is marked as not confirmed.">
</picture>

*Error with history alone, with listening and with the right evidence handed over. Lower is better. The shaded share is what listening recovered; the locked share is not confirmed. The figure draws the PWD3 development row and the locked row. Verify it with `python plot_recovery.py --check`.*

**Shared search beat both history alone and the earlier listener.** In PWD3 nobody selected the relevant documents. The listener searched among look-alikes for clues that applied to this series and these dates. The absolute drop in error was 0.0234 (paired 95% interval 0.0055 to 0.0420). Against the previous listener refitted on the same folds, error fell by 0.0158 (0.0004 to 0.0319). The five folds shared some subjects and one searchable collection. The same method reading [simulated chat](../public/pwd3/results/tables.md#paired-comparisons) did no better than history alone.

**The later listener's gain on locked tasks was not confirmed.** In PWD4 a simulated assistant read each task's own documents and filed quoted claims, an easier search. The 80.4% comes from the tasks used to write the rules. On the locked tasks the absolute gain was 0.034 (95% interval −0.017 to 0.084), and the share recovered ran from −52% to +84%. Two tasks whose answers earlier reports had described carry 27 of the 41.6 points. In a [check after scoring](../public/pwd4/results/final/review.json), leaving out a different pair, from one template, left 12.4%. The earlier listener, refitted on the other 133 tasks, recovered 41.4% on the same 66.

All 66 tasks had previous scores. [32 had helped shape an earlier comparator](../public/pwd6/errata.md), and 44 share at least nine tenths of their evidence wording with a development task. The intervals resample blocks of tasks with the model replies fixed, so they leave out design choices and variation between model runs.

**Why finding the evidence matters.** In the [Dr-CiK paper, Table 2](https://arxiv.org/html/2605.27904v2#S5.SS2), MoiraiAgent scored 0.357 without context and 0.228 when handed the original context. Evidence gathered by four of five research agents made its forecasts worse than no context (0.421 to 0.548), and the fifth improved them (0.322). The models, evidence, tasks and scorers differ from the local studies, so these results cannot rank TacitCast against those agents.

## Supplied context

**Applying evidence once it was found cut error by at least a fifth on both benchmarks in development.** The supplied stack combines a base forecaster with code that applies supported changes. Its gain is the reference against which listening is measured.

**GIFT-Eval-CTX · development.** This benchmark supplies each change as an annotation calculated from the realised future, so it tests only whether code can place a known change. The table shows relative mean absolute scaled error (MASE): each group of windows contributes one ratio to a geometric mean, and a seasonal-naive forecast scores 1.

| Forecast windows | Count | History only | With supplied changes | Moirai-2 + rules (published) | MoiraiAgent (released forecasts) |
| --- | ---: | ---: | ---: | ---: | ---: |
| All | 10,000 | 0.795 | 0.617 | 0.608 | 0.497 |
| Short horizon | 6,559 | 0.764 | 0.537 | 0.519 | 0.398 |
| Medium horizon | 2,135 | 0.803 | 0.688 | 0.692 | 0.623 |
| Long horizon | 1,306 | 0.848 | 0.718 | 0.725 | 0.603 |
| Fixed sample | 589 | 0.777 | 0.601 | 0.601 | 0.473 |
| Sales and restaurant | 227 | 0.698 | 0.587 | 0.590 | 0.612 |
| Fixed sample, local TimesFM | 589 | 0.786 | 0.611 | 0.601 | 0.473 |
| Sales and restaurant, local TimesFM | 227 | 0.692 | 0.582 | 0.590 | 0.612 |

**The paper's own rules, applied to Chronos-2, came close to their published score on Moirai-2.** The executor follows the three rules of the paper's [Appendix D.1](https://arxiv.org/html/2610.17794v2#A4.SS1). Applied to released Chronos-2 predictions they reduced error by 22.4%, to 0.617 against 0.608 for Moirai-2 + rules, so the comparison is between bases. The error was 24.1% above the released MoiraiAgent forecasts (0.497), and the paper's best configuration scored 0.472. The benchmark chose its windows and annotated regions from [Chronos-2 and Toto-2 errors](https://arxiv.org/html/2610.17794v2#S3), which favours applying them to Chronos-2. These are point forecasts with no uncertainty interval, and sales and restaurant cover only two groups. [Source table and skipped annotations](public-data.md#structured-context-without-extraction) · [Aggregation code](../public/gift.py)

**Dr-CiK · development, on the 99 tasks held out in study PWD2.** Here the stack reads the supporting evidence directly, with TimesFM as the base, and applies checked changes to its forecast paths. That evidence can itself describe what later happened. Each task's [scaled CRPS](../public/metrics.py) is divided by its mean absolute target and capped at 5, and tasks have equal weight.

| Input | Mean scaled CRPS |
| --- | ---: |
| TimesFM, history only | 0.295 |
| Best no-context method we ran (a direct prompt to a language model, compact format) | 0.269 |
| The same direct prompt given the supplied context | 0.265 |
| TimesFM with supplied changes (the supplied stack) | 0.214 |

**With supplied evidence, the stack beat both its own base and the best no-context method tested here.** Error fell by 27.5% against TimesFM, an absolute gain of 0.081 (95% interval from resampling blocks, 0.040 to 0.122). Against the direct prompt without context the gain was 20.6%, or 0.056 (0.010 to 0.098), a comparison that changes both method and input. Against the same prompt given the same context the gain was 0.051 (−0.003 to 0.099). That passed a [margin fixed in advance](public-data.md#claim-1), but the interval includes zero, so an advantage over that prompt was not confirmed.

[Joint result](../public/acquisition/release/heldout.md#all-forecast-arms) · [Paired comparisons](../public/acquisition/release/heldout.md?plain=1#L217-L222) · [History split and prior exposure](public-data.md#protocol-and-comparison)

<picture>
  <source media="(max-width: 720px) and (prefers-color-scheme: dark)" srcset="../site/figures/supplied-narrow-dark.svg">
  <source media="(max-width: 720px)" srcset="../site/figures/supplied-narrow.svg">
  <source media="(prefers-color-scheme: dark)" srcset="supplied-dark.svg">
  <img src="supplied.svg" width="1040" alt="Development comparisons with supplied context. GIFT-Eval-CTX relative MASE for the base, the base with supplied changes, published rules and MoiraiAgent. Dr-CiK scaled CRPS for TimesFM and a direct prompt, each with and without context. Lower is better on each scale.">
</picture>

*Both development comparisons use prepared context, and the axes measure different kinds of error. [Figure code](../plot_comparisons.py)*

## Source checks

**Strict checks need dates, a source for each claim and grounds for trusting it.** The record is the loop's store of filed claims. Its *strict* version acts on a claim only with two independent sources, or with one first-hand source that has authority over the fact. The *permissive* version, from PWD4, settles claims by a count across texts.

**PWD5 and PWD6 · development, 133 tasks.** Of 4,428 document arrivals, 3,047 had no recognised header date, and a header cannot prove that a document arrived in time. In [PWD6](../public/pwd6/results/summary.json), requiring a second, independent source changed **0 of 133** forecasts. Also accepting a single dated source that was, in simulation, the issuer of the fact changed **one** forecast and made it worse, by treating a typical dip as a scheduled event. The permissive record changed 52 forecasts, helping 35 and hurting 17. [Development coverage](../public/pwd6/README.md#development-coverage-and-harm)

<picture>
  <source media="(max-width: 720px) and (prefers-color-scheme: dark)" srcset="../site/figures/changes-narrow-dark.svg">
  <source media="(max-width: 720px)" srcset="../site/figures/changes-narrow.svg">
  <source media="(prefers-color-scheme: dark)" srcset="changes-dark.svg">
  <img src="changes.svg" width="1040" alt="Listening on the same Dr-CiK development tasks, against history alone. The earlier record helped some forecasts and harmed others. Requiring two sources changed none. Allowing one authorised source harmed one and helped none.">
</picture>

*Listening only. Two records received the same filings on the same Dr-CiK development tasks, and the strict record ran under two source rules. Each row groups forecasts by whether scaled CRPS fell, rose or stayed the same against history alone. The supplied authority is a simulation assumption. [Counts](../public/pwd6/results/summary.json)*

**PW4 · demonstration on chosen cases.** In the purchase demonstration the strict record acted and made the same purchases as the permissive one. There every message carries a date and a named sender, and the test harness grants the rep authority. The [first true report](../evaluator/pw4/results/trace/on-time.jsonl) and the [stale one](../evaluator/pw4/results/trace/stale.jsonl) passed the same checks, so a dated, attributed source can still be wrong.

## Asking

**A required question added little when the colleague had no new information.** An *ordinary* question is a broad, general one. A *targeted* question asks for a specific missing detail. The simulated *colleague* held up to five dated documents, all of which the listener could already read. The *privileged respondent* held supporting documents chosen with the benchmark's labels.

**PWD6 · development, 133 tasks.** Each asking policy had to spend one question on every task. Only 39 tasks had colleague documents that could support a change, and only 2 a size. The targeted policy asked a specific question on 38 tasks and fell back to the ordinary question on the other 95. [Who saw what](../public/pwd6/README.md#development-design)

| Record used (simulated colleague; mean scaled CRPS, lower is better) | No contact, no listening | Ordinary question only | Listening only | Listening + ordinary question | Listening + targeted question |
| --- | ---: | ---: | ---: | ---: | ---: |
| Strict record | 0.3268381 | 0.3268381 | 0.3268413 | 0.3268413 | 0.3274118 |
| Permissive record on the same inputs | 0.3268381 | 0.3268381 | 0.2694717 | 0.2694717 | 0.2760141 |

**Adding both listening and targeting.** With the colleague, an ordinary question alone changed no forecast under either record. The comparison fixed in advance tested listening plus the targeted policy against that question alone on the strict record: **0 wins, 2 losses and 131 ties**, a difference of −0.0006 (95% interval −0.0019 to 0).

**Changing only the question policy.** With the same filed claims, switching from the ordinary to the targeted policy lost once and tied 132 times under either record. With the privileged respondent, the targeted policy gained 0.0052 (−0.00003 to 0.0114), an interval that includes zero. These are single collections of model replies. [All arms](../public/pwd6/README.md#development-results)

An empty shelf can hide demand, and a delivery manager may know whether a delay will recur. Asking for that explanation [remains untested](limitations.md#asking-the-owner-of-a-gap).

## Purchase demonstration

**PW2e and PW4 · demonstration on chosen cases.** A buyer has 110 cases scheduled for Thursday and 100 already sold. A customer may order 40 more, leaving the buyer 30 short. A new lot of 30 earns 7.80 if the order comes and loses 22.20 if it does not, in units of one case's sale price, so the buyer buys above a 74% chance of winning the order. The missing fact is the *allocation*, the number of cases the customer has committed to this supplier.

In PW4 three buyers see the same order book and routine messages. *Records alone* makes no calls. The *ordinary* buyer always asks, “Anything I should know about S01's orders for Thursday?” *The loop* can ask specifically about the allocation if the expected benefit exceeds the cost. Every buyer can also wait for the book to update or pay 0.60 to reserve capacity.

[Ask2Decide, Table 4](https://arxiv.org/html/2611.13015v2#S4) reports how often people (43%) and a default simulator (7%) withheld a correction after a wrong plan. PW4 uses these rates as thresholds. When the rep thinks the plan is wrong, he withholds the correction if the case's fixed draw falls below the threshold, and objects without giving a figure. The rep judges the plan from a sheet that can itself be out of date.

<picture>
  <source media="(max-width: 720px) and (prefers-color-scheme: dark)" srcset="../site/figures/asking-narrow-dark.svg">
  <source media="(max-width: 720px)" srcset="../site/figures/asking-narrow.svg">
  <source media="(prefers-color-scheme: dark)" srcset="asking-dark.svg">
  <img src="asking.svg" width="1040" alt="Net against records alone, and calls made, for the buyer who always asks and for the loop, in all four purchase settings. Both trail records alone wherever the rep may withhold a correction, and both lead when every call brings the correct allocation on time.">
</picture>

**What one call is worth before the answer arrives.** [PW4](loop-demo.md#how-to-reproduce-the-choices) prices the call at `0.48 × 0.57 − 0.20 − 0.05 = 0.0236`, allowing for an 80% chance of a timely reply, an assumed accuracy of 78%, a withheld correction and a charge for the interruption. At an assumed accuracy of 77.65% the call would no longer pay.

The figure shows all four settings, each on the same **48 chosen pairs of Mondays**, 96 decisions. Positive numbers mean lower cost than records alone. The loop ran once with each record, and the totals were identical.

| How replies arrive | Ordinary (always asks) | Loop | Loop calls, of 96 |
| --- | ---: | ---: | ---: |
| Every call answered on time with the customer's actual allocation | +310.20 | +199.85 | 43 |
| Rep answers from what he has heard and may withhold a correction, 7% threshold | −24.60 | −41.30 | 38 |
| The same, 43% threshold (primary) | −49.20 | −72.50 | 38 |
| The same at 43%, and the rep understands a broad question | −85.80 | −72.50 | 38 |

**When every call supplied the correct allocation on time, asking paid.** The ordinary buyer gained 310.20 over records alone and the loop gained 199.85 with 43 calls instead of 96. Only the allocation is guaranteed, and the [generated wording](loop-demo.md?plain=1#L123) can still contain errors. In this setting and the 7% one, both asking buyers still priced each call as if the threshold were 43%.

**When the rep relied on his own information, records alone did best.** In the primary setting replies can be late or missing, and the rep may withhold a correction. A wrong yes costs about three times what a right yes earns, so calls must change purchases for the better about three times as often as for the worse. The ordinary buyer's calls changed 16 purchases, 11 for the better and 5 for the worse. The loop's changed 15, 9 for the better and 6 for the worse. Even with free calls, the two would have trailed records alone by 25.20 and 63.00. The rep withheld a correction in 19 of 52 eligible replies to the ordinary buyer and 6 of 25 to the loop.

**The loop against always asking.** In the primary setting the loop made **58 fewer calls**, about 60% fewer, which saved 14.50 in contact cost. It lost 37.80 in missed sales and write-offs, and finished **23.30 behind the ordinary buyer**. In six of the 48 pairs the rep asks the ordinary buyer to be more specific; the loop trails by 36.10 on those six and leads by 12.80 on the other 42. When the rep understood the broad question, the loop beat the ordinary buyer by 13.30. The loop sent 0.40 questions per rep-week against 1.00, and no real workload or cost of attention was measured.

**Carrying trust forward increased cost on these cases.** On the first Monday of the traced order, buying on a true yes earned 7.55 after contact, and acting on the same words after a cancellation lost 22.45. After one correct report the loop raised the rep's assumed accuracy from 78% to 86%, and after one wrong report it lowered it to 68%. Compared afterwards with a loop that forgot the first week, carrying that history cost 22.45 over the chosen cases. The two 22.45 figures are separate results of the same size.

**All three buyers reserved the same slots.** Where the order book was due to update at 15:00, all three waited for it. In the six cases with contested capacity the scripts pair losing the slot with winning the order, which makes reserving look good in hindsight. The demonstration gives no estimate of what reserving is worth.

[Every primary decision](../evaluator/pw4/results/decisions.csv) · [All totals](../evaluator/pw4/results/summary.json) · [Reply assumptions and exceptions](loop-demo.md#case-construction-and-sensitivities) · Verify the figure with `python plot_asking.py --check`.

## Annual cost

**Supplying every report showed no annual saving, in a test too small to show a 1% saving reliably (simulated development years).**

**PW2d · 16 simulated development years.** No loop ran in this test. A planner with the two reports that planners usually get was compared with the same policy given every report free, at the moment its owner knew it. Both used the same forecasting rule and tuned buffers of spare stock. During events, [scaled store error](headroom.md#where-the-forecast-is-better-and-where-it-is-not) fell from 0.8413 to 0.8346, under 1%.

The [annual cost](headroom.md#year-by-year) rose from 1,603.9 to 1,605.7 in case prices. The estimated saving was **−0.11%** (paired 95% interval about −1.8% to +1.6%). The 1% target was a choice made for this project, not an estimated break-even, and at the observed variability the test had [22% power to detect it](headroom.md#every-candidate). The result neither shows nor rules out that saving.

During the largest surge, in the South, the report saved nothing. Spare stock is one possible explanation. With no reports at all, the tuned company lost 0.04% of the cases ordered. With a four-week mean as the base rule the same reports saved 1.4%, so the sign depended on the forecast rule, and the same years informed the choice of buffers. [Three designs and their comparators](headroom.md#three-attempts-side-by-side) · [Corrections](errata.md#annual-test)

## What didn't work

* **Learned routing did not beat a random policy (development).** A learned [routing policy](../public/pwd3/results/tables.md#simulated-questions) reached fewer wrong people, yet a random policy had lower error at both question budgets tested.
* **Gains on the tasks a rule was written on did not carry over.** In PWD4, the [vote among texts](loop-core.md#what-held-and-what-did-not) was worth 44 points of recovered gain on development tasks and 47 on locked ones. Six other parts of the record, each written to fix named development tasks, measured 3 to 38 points there and −1 to +4 on the locked tasks.
* **Stricter review cost all coverage (development).** A [stricter review](loop-core.md#cards-and-the-second-pass-on-development-tasks) of filed claims kept none of 14,555.
* **Real retail data gave no consistent answer (development).** On one public retail dataset, the effect of true stockout records [changed sign across five forecast weeks](public-data.md#real-retail-and-stockouts).

## What this suggests for a buyer

These are simulations and benchmark results, so what follows is a reading and not advice tested in trade. A buyer should look first at the cutoff, the spare stock and the cost of a false confirmation. If the action is already fixed, or the buffer covers the forecast error, a better answer can leave the cost unchanged. All three buyers [reserved the same six slots](loop-demo.md#how-to-reproduce-the-choices), so the results cannot say how much reserving helped.

## Limitations

There is no score on unseen human-written tasks, no live respondent and no real company trial. Dr-CiK's 80 human-written tasks withhold their outcomes, and a public sales series cannot tell us when someone knew an order was firm. [Limitations and next work](limitations.md) lists the limits that bound these results, and [the corrections](errata.md) cover earlier exposure of tasks, repeated sources, missing dates, simulated authority and changes after measurement.
