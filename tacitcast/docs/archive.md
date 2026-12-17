# Study archive

[Overview](../../README.md) · [Results](findings.md) · [Limitations](limitations.md) · [Corrections](errata.md) · [Run and verify](running.md)

This page lists every study behind the [findings](findings.md), in three series: one purchase, the simulated company and the public forecasting benchmarks. Each row gives the question the study asked, its recorded outcome, the command that replays it and the corrections that apply.

Each study has a code. PW studies use the simulated company, and PWD studies use public data. Start with [PW4](#one-purchase) to follow a decision, or with [PWD6](../public/pwd6/README.md) to compare questions. The series use different inputs and outcomes, and even within a series the tests changed, so the percentages below do not form a learning curve.

Each study's plan and frozen code were fixed before its results, and the later studies are pinned by the hashes in this repository. The dated development history is kept privately, so the order of work cannot be checked from this repository alone. Since 17 December 2026 the project lives in the `tacitcast` folder, with every frozen file's bytes unchanged. The same day, the PWD5 recording client began reading the words it strips from requests from a local setting; every receipt records zero such edits, so no request or result changed. Three phrases about the working process in the evaluation plan and the study history were made neutral; no number, date or decision changed. Where a study guide says “repository root”, run its commands from that folder, in the [appropriate environment](running.md). Use a disposable copy for historical replays, because some scripts rebuild tracked exhibits.

## One purchase

Both studies are **demonstrations on chosen cases**. One unit is the sale price of a case. Positive values mean lower cost than the named alternative.

| Study | Question and recorded outcome | Offline replay | Corrections |
|---|---|---|---|
| PW2e | [When can a reply change a purchase?](headroom-pw2e.md#all-ten-variants) A timely true yes was worth +7.60 against no call. A stale yes cost 22.40. A late reply lost just the fee. The decisions used explicit arithmetic. | `python -m evaluator.commitment` and `python -m evaluator.commitment --map` | [Unsolicited reports](errata.md#purchase-demonstrations) |
| PW4 | [When did calling about a future allocation pay?](loop-demo.md#what-changed-the-bill) On 48 pairs of Mondays with a correct allocation on time for every call, the ordinary buyer, who always asks, gained 310.20 over records alone and the loop gained 199.85 with 43 calls. In the primary setting, where the rep answers from what he has heard and can withhold a correction, the ordinary buyer cost 49.20 more than records alone. The loop, with either record, cost 72.50 more despite asking 38 times against 96. [All settings](../evaluator/pw4/results/summary.json) | `python -m evaluator.pw4 --out build/pw4/result` | [Disclosure and timing](errata.md#purchase-demonstrations) |

## Company and conversations

All results here come from **development** on a fictional company. PW1, PW2 and PW3 ran on earlier versions of the company, which are kept in the private development history and cannot be replayed from this repository.

| Study | Question and recorded outcome | Offline replay | Corrections |
|---|---|---|---|
| PW1 | [Can inconsistent records be caught?](data-tour.md#one-warehouse-sale-has-no-customer) East's transfers looked like sales on 21 days. | Earlier company version | [Company versions](errata.md#company-versions) |
| PW2 | Did early, correct reports improve weekly dispatch? The full test failed. Forecast error after a fridge repair fell in only three of six runs. Stock reset weekly. | Earlier company version | [Pilot design](errata.md#company-versions) |
| PW2b | [Would every report as spoken help a planner who already knows some events?](headroom-pw2c.md#pw2b-and-shared-forecast-checks) With weekly resets the mean cost was [0.33% lower](headroom.md#three-attempts-side-by-side). It missed the 1% target saving and the post-event forecast test. | `python -m evaluator.headroom` | [Cost definitions](errata.md#company-versions) |
| PW2c | [Does carrying stock help?](headroom-pw2c.md#how-much-could-the-reports-save) With daily replenishment and fixed historical production the policy using all reports cost 0.24% more than the planner’s. All candidate decisions missed the 1% target saving. | `python -m evaluator.headroom` | [Daily fallback](errata.md#company-versions) |
| PW2d | [What if the plant and buyer respond too?](headroom.md#three-attempts-side-by-side) The forecast tests passed. Against the planner with tuned buffers, reports cost 0.11% more over 16 development years. No annual saving was established. | `python -m evaluator.value` | [Power, capacity and timing](errata.md#annual-test) |
| PW3 | Can a simulated inbox be replayed? The edited year had 1,892 turns. | Earlier company version | [Edited fixture](errata.md#company-versions) |
| PW3b | [Can it be generated without hand editing?](people.md#evaluation-sets) The 17 builds produced 28,972 turns. The edited weeks were preferred in [blinded comparisons of model-generated messages](messages-tour.md#could-a-reader-tell-the-difference). | `python build_messages.py` for the tour. See [the full panel](#automatic-inbox). | [Matched examples](errata.md#company-versions) |

### Automatic inbox

The [builds that can be inspected](people.md#evaluation-sets) are the tour's sample year (seed 1731) and the sixteen [development years](evaluation-plan.md#commitments) (seeds 12001 to 12016). Use a fresh output directory. The audit reads the [committed alternate years and pairs](../evaluator/message_sets.py) separately.

```sh
(
  set -e
  for seed in 1731 $(seq 12001 12016)
  do
    python build_messages.py --seed "$seed" --root "build/dev/$seed"
  done
  python -m evaluator.message_audit build/dev
)
```

## Public forecasting studies

All labelled Dr-CiK tasks now count as **development**. Where a study held tasks out or locked them, that protected its own comparison only. Scaled CRPS (continuous ranked probability score) measures a whole forecast distribution against the outcome, and lower is better. [Recovery](loop-core.md#pwd4-the-locked-check-set-scored-once) is the drop in error from the history-only TimesFM forecast to the listener's, divided by the drop from that same forecast to the stack given the evidence, on the same tasks. [Split and reference corrections](errata.md#benchmark-comparisons)

**For inspection without the benchmark**, follow the result links or check a committed manifest. For example, from the root run `(cd public/acquisition/release && shasum -a 256 -c SHA256SUMS)`. This checks bytes only.

**The replay column identifies historical programs**, separate from the quick start. They require the pinned archive and the prerequisites in the linked study guides. The original programs can score labelled tasks, read the shared corpus and generate local drafts. In particular PWD2 loop, PWD3 and PWD5 by default include steps that generate draft forecasts for the 80 tasks whose outcomes are withheld. Keep those workflows separate from a fixture check or a prediction-only verification. [Inputs and boundaries](running.md)

| Study | Question and recorded outcome | Historical replay after preparation | Corrections |
|---|---|---|---|
| PWD | [Does supplying evidence help a last-value forecast?](public-data.md#cost-replay-and-release) Loss fell from 0.68621 to 0.65300 on 199 tasks. Seasonal history alone did better. A distractor supplied a fact on 29 of the 35 tasks where the listener applied one. | [Version 1](public-data.md#replay) with `python -m public.evaluate` | [Local scoring](errata.md#benchmark-comparisons) |
| PWD2 stack | [Can a stronger base use supplied effects?](public-data.md#protocol-and-comparison) On 100 design tasks TimesFM fell from 0.33425 to 0.26630. On the [99 held out for PWD2](loop-core.md#forecasting-controls) the stack scored 0.21394 versus 0.26945 for the best observed history control. | [Design](public-data.md#replay) with `python -m public.baselines.study`. Held-out release in the next row. | [Joint release](errata.md#benchmark-comparisons) |
| PWD2 loop | [Can search recover the gain over TimesFM?](loop-core.md#pwd2-the-original-99-task-evaluation) On the same held-out split pooled listening recovered 15.8%. One task contributed 77% of the gain. [All arms](../public/acquisition/release/heldout.md) | [Joint sequence](../public/acquisition/README.md) with `python -m public.acquisition.replay` | [Search and routing](errata.md#benchmark-comparisons) |
| PWD3 | [What carries across history blocks?](../public/pwd3/results/tables.md#with-the-shared-history-stop) The listener recovered [31.4% across five development folds](loop-core.md#pwd3-the-listener-before-the-write-tool). The first round scored 0.289648, better than the stopped result of 0.291312. | [After PWD2](../public/pwd3/README.md) use `python -m public.pwd3.replay` | [Round and route](errata.md#benchmark-comparisons) |
| PWD4 | [Would a write tool work on a locked split?](loop-core.md#pwd4-the-locked-check-set-scored-once) On 66 previously studied tasks the filtered, task-local stream recovered 41.6% with no question (95% interval −52% to 84%). Listening **plus a model holding the labelled supporting papers** recovered 87.1% (48% to 108%). No equally informed ordinary-question control ran. [Frozen table](../public/pwd4/results/final/locked.json) | For paths only, use `python replay_locked.py` after the [archived prerequisites through final prepare](../public/pwd4/README.md#offline-check). | [Dates, proposals and drafts](errata.md#write-tool-study) |
| PWD5 | [Does stricter checking help?](loop-core.md#listening-and-asking-on-development-tasks) Listening changed no forecast on 133 reused tasks. With a privileged respondent, targeting plus listening recovered 5.8% versus 14.1% for a general question alone. [Release](../public/pwd5/results/summary.json) | [Prepared development and draft inputs](../public/pwd5/README.md) then `python -m public.pwd5.replay` | [Record versions](errata.md#record-versions) |
| PWD6 | [What did one required question per task add?](../public/pwd6/README.md#development-results) On 133 Dr-CiK development tasks the colleague had only the listener's documents. With the strict record, targeting with filed claims lost to the ordinary question alone on two tasks and tied on the other 131. Holding the filings fixed left one loss and 132 ties. [Release](../public/pwd6/results/summary.json) | [Independent development workflow](../public/pwd6/README.md#reproduce-from-the-repository-root) with `python -m public.pwd6.replay` | [Readers and controls](errata.md#record-versions) |

### Other public data

These are **development comparisons** on released data. They require the [separate pinned files and packages](public-data.md#local-models-and-licences). Commands assume those files are already available. See [data terms](attribution.md) and [metric corrections](errata.md#other-public-data).

| Study | Question and recorded outcome | Offline replay |
|---|---|---|
| PWD · FreshRetailNet-50K | [Would knowing next week's activity help?](../public/retail.md#protocol-and-results) Weekly weighted absolute percentage error (WAPE) fell from 19.68% with past activity to 19.11% with future flags. One week, hypothetical foresight. | `python -m public.retail` |
| PWD2 stack · FreshRetailNet-50K | [Does replacing inferred stockouts with real flags help?](public-data.md#real-retail-and-stockouts) In-stock daily WAPE rose from 31.469% to 31.806% on that week. | `python -m public.retail --stockouts` |
| PWD2 stack · GIFT-Eval-CTX | [Can code apply supplied annotations?](public-data.md#structured-context-without-extraction) On the full set, relative MASE fell from 0.79451 to 0.61665 with released Chronos-2 forecasts. The authors’ MoiraiAgent forecasts scored 0.49678. | `python -m public.gift` for released forecasts. `python -m public.gift --local timesfm` for the fixed sample with local weights. |
| PWD2 loop · FreshRetailNet-50K | [Can targeted requests about past stockouts change orders?](loop-core.md#can-a-store-answer-improve-an-order) In-stock WAPE improved by 0.0154 percentage points. The ordering-cost interval included zero. | `python -m public.acquisition.stock_eval` |
| PWD4 · FreshRetailNet-50K | [What if past outages are left out?](../public/pwd4/results/stockout.json#L133-L230) With at least ten stockout days in 90, selective removal cut in-stock WAPE by 2.0% relative to the raw history. Scaled CRPS across all days rose 1.0%. | In a disposable export, `python -m public.pwd4.stockout` rewrites the result. [Other checks](loop-core.md#second-tests) |
