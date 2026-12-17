# How much does supplied evidence help?

**Design result only.** On 100 labelled [Dr-CiK](https://huggingface.co/datasets/ServiceNow/Dr-CiK) tasks, TimesFM 2.5 with one reading of the supporting evidence scored **0.26630** mean scaled CRPS. The same base without evidence scored **0.33425**. That is a 20.33% reduction. Against TiRex at 0.32704 the reduction was 18.57%. Each comparison uses all 100 tasks, including abstentions. Two sensor repairs and one repeated electricity history account for over half the gain against TimesFM.

**The [joint evaluation](loop-core.md#pwd2-the-original-99-task-evaluation) subsequently passed the local criteria for claim 1 (defined under "Claim 1" below).** See the [five-fold acquisition study](loop-core.md#pwd3-the-listener-before-the-write-tool) for what happened when the listener had to find the evidence, and the [write-tool study](loop-core.md) for the loop that followed it, scored once on tasks held back from that study's tuning. The claim concerns local implementations of published approaches on the same inputs and scorer. We cannot reproduce the official Dr-CiK comparison. The public evidence is a privileged input that can contain hindsight. It tells us what one forecaster could use if retrieval succeeded. It does not show whether anyone could obtain that evidence at issue time. The separate stockout experiment below found **higher** error with the true records.

## Replay

From the repository root with Python 3.13, the normal company dependencies and the [pinned archive](../public/data.py) are sufficient. Only the download uses the network. The model responses and local numerical predictions are [recorded separately](../public/recordings/v2/). No credentials, optional models or external datasets are needed for the company demo.

```sh
python -m pip install -r requirements.txt
python -m public.data
python -m public.baselines.study --example task_108
python -m public.baselines.study
python -m unittest tests.test_effects tests.test_public_stack
```

The example shows the source quote, selected steps, path means and targets. The full command refits both matched-input design grids, checks the [frozen choices](../public/baselines/frozen.json), prints the comparisons and writes `build/stack/design.json` plus per-task `design.jsonl`. Inspect the latter for scores, source links, exact requests by hash, rejected effects, programs and fallbacks. [The earlier study](../public/benchmarks.md) and `python -m public.evaluate` concern PWD v1. Its GIFT non-use statement refers to that run.

### Why task 108 still loses

Traffic history ends at noon on 24 April 2024. The supporting text (evidence item E3) says 40% of usual from 17:00 for six hours. The first protocol (V1) used a noisy last value as usual. Its 17:00 path mean went from 0.5610 to 0.2244. The second protocol (V2, used on this page) uses a different base and multiplies each marginal distribution by 0.4 at its own clock time.

| Clock | Usual | Adjusted | Target |
|---|---:|---:|---:|
| 17:00 | 1.1562 | 0.4625 | 0.5600 |
| 18:00 | 0.6844 | 0.2738 | 0.5600 |
| 19:00 | 0.4068 | 0.1627 | 0.5600 |
| 20:00 | 0.3277 | 0.1311 | 0.5600 |
| 21:00 | 0.2845 | 0.1138 | 0.5600 |
| 22:00 | 0.2269 | 0.0907 | 0.5600 |

The first adjusted mean is closer. The target stays flat while the predicted traffic declines. V2 task scaled CRPS (sCRPS) worsens from **0.23754 to 0.28596**. V1 went from 0.38001 to 0.44849. Correct arithmetic alone cannot resolve what the author meant by usual.

## Protocol and comparison

[Protocol v2](../public/protocol-v2.md) and [the assignment](../public/split-v2.json) were committed before v2 scores. **PWD, the first study, saw all 199 labelled tasks**, including this new held-out half. Only the 80 human cases have withheld outcomes. At the time they remained a one-time external test subject to explicit approval. Nothing has been submitted, and no submission is now planned.

We split 100/99 by history, with 43/42 blocks. Identical histories stay together, along with clock-linked ATM histories and hourly histories named `traffic` or `occupancy rate`. The distinct `road occupancy rates` variable shares a clock across eight design and four held-out tasks. Among 99 held-out tasks, 45 share an entity with design, 40 share both entity and variable, and 16 share an exact description. This is a history split. It cannot test transfer to unseen entities. The data lack per-task source names. The predeclared date proxy splits CiK-like and GIFT-CTX-like sources 57/43 on design and 57/42 on held-out, balancing variable and frequency within each. This cannot certify the original source or remove all template dependence. We deliberately put the earlier worked example 108 on design.

We follow [Tang et al., Appendix H.2](https://arxiv.org/html/2605.27904v2#A8.SS2). Compute empirical CRPS with the full squared sample count in the denominator of the dispersion term. Point errors use sample means. Divide each task metric by that task's mean absolute target and cap at 5. Average tasks equally. Lower is better. "Gold" means the released supporting evidence is supplied. Positive gain means control minus treatment. Paired 95% percentile intervals use 10,000 resamples of whole blocks with task weights preserved. They ignore design selection and do not account for training overlap.

| Design, n = 100 | sCRPS | sMAE | sRMSE |
|---|---:|---:|---:|
| Seasonal resampling | 0.51477 | 0.65168 | 0.85091 |
| Chronos-Bolt Base | 0.43514 | 0.61207 | 0.83080 |
| Chronos-2 | 0.38026 | 0.51992 | 0.73622 |
| TimesFM 2.5 | 0.33425 | 0.45612 | 0.68470 |
| TiRex | 0.32704 | 0.46054 | 0.69048 |
| Direct, compact clock | 0.34615 | 0.42735 | 0.62098 |
| Direct, compact + gold | 0.34029 | 0.46660 | 0.62426 |
| Direct, full timestamps | 0.36175 | 0.42174 | 0.64099 |
| Direct, full timestamps + gold | 0.28927 | 0.38356 | 0.54437 |
| Tool agent | 0.33403 | 0.45576 | 0.68456 |
| Tool agent + gold | 0.47264 | 0.55564 | 0.76108 |
| Tool agent after review | 0.33403 | 0.45576 | 0.68456 |
| Tool agent after review + gold | 0.32122 | 0.43861 | 0.63462 |
| **TimesFM + gold effects** | **0.26630** | **0.36346** | **0.51908** |

TimesFM was the strongest eligible base. TiRex has additional commercial terms and remains the strongest no-context comparison. The cap affected only seasonal and the initial gold agent in sCRPS. Uncapped, they scored 0.82972 and 0.48991.

### Claim 1

| Cohort | Strongest no context | Strongest gold comparator | Stack | Result |
|---|---:|---:|---:|---|
| Design, 100 | TiRex 0.32704 | Dated direct 0.28927 | 0.26630 | Both design bars cleared |
| Held-out, 99 | Pending | Pending | Pending | Awaiting joint run |

The [frozen rule](../public/baselines/frozen.json) requires at least 5% relative improvement over no context with a strictly positive lower endpoint on the paired interval. Allow an excess of at most 5% of the comparator's design score, capped at 0.015. That fixes **0.01446359 sCRPS** as the margin. Check against the frozen leaders and against any stronger observed leaders on the second half. The point tolerance does not establish statistical equivalence.

| Control minus stack | Mean reduction [95% block interval] | Equal block weights | Wins / losses / ties |
|---|---:|---:|---:|
| TimesFM | 0.06796 [0.02675, 0.11503] | 0.04008 | 33 / 4 / 63 |
| TiRex | 0.06074 [0.00328, 0.11958] | 0.03387 | 54 / 46 / 0 |
| Dated direct + gold | 0.02298 [−0.03743, 0.08585] | 0.02193 | 57 / 43 / 0 |

**The evidence for a clear gain is fragile.** A post hoc check dropped each block in turn. Seven of the 43 resulting TiRex intervals include zero. Without the five electricity variants grouped with task 123, the advantage over TiRex falls to 0.04386 [−0.00775, 0.09690] and the advantage over dated direct to 0.00165 [−0.04771, 0.04831]. The primary table keeps every task.

### Headroom and reference methods

| Method | No context | Gold | Relative gain | Paired reduction [95% block interval] |
|---|---:|---:|---:|---:|
| Direct, compact | 0.34615 | 0.34029 | +1.69% | 0.00586 [−0.02157, 0.03636] |
| Direct, full timestamps | 0.36175 | 0.28927 | +20.03% | 0.07248 [0.02174, 0.13715] |
| Tool agent | 0.33403 | 0.47264 | −41.50% | −0.13862 [−0.26047, −0.03756] |
| Tool agent after review | 0.33403 | 0.32122 | +3.83% | 0.01281 [−0.00972, 0.03280] |
| TimesFM + reader | 0.33425 | 0.26630 | +20.33% | 0.06796 [0.02675, 0.11503] |

Every gold arm gets the released evidence including background. None gets a separate target description in the final comparison. Models, prompt wording, timestamp detail, number of calls and compute differ. The tool agent edits an existing forecast and cannot rebuild the base on cleaned history. These are method comparisons at different costs. Only the within-method differences answer how much that method benefited from context.

* The compact [CiK direct prompt](https://github.com/ServiceNow/context-is-key-forecasting/blob/main/cik_benchmark/baselines/direct_prompt.py) adaptation gained **1.69%** with gold, 0.00586 [−0.02157, 0.03636]. Both point errors worsened. DeepSeek V4 Flash through OpenRouter generated up to 25 valid continuations at temperature 1, with distinct seed requests and at most 32 attempts per input. The first five attempts alone gave 0.37298 → 0.38670, including seasonal fallback on two and three tasks. The full run averaged 23.78 and 23.45 valid draws. Ten and fourteen tasks fell short of 25, including two complete failures per arm kept with seasonal forecasts. Length failures can bias the accepted draws. Seeds may be ignored. Identical requests share receipts.
* [The direct implementation](../public/baselines/direct.py) preserves chronological inputs at six significant digits, background and scenario conditioning, exact horizon checks and repeated sampling. It substitutes DeepSeek for the paper's models, returns ordered JSON values instead of tagged pairs and supplies the released evidence strings as context. The compact version supplies endpoints and frequency. The second version expands every timestamp and rewords the instructions. It averaged 23.46 valid paths per arm, with eight and twelve shortfalls. Both prompts in both arms fell back on the same two 240-step tasks, 215 and 239. The large difference between prompts cautions against treating one result as a ceiling.
* [The tool agent](../public/baselines/agent.py) follows the forecast, inspect and modify sequence in [Liu et al., Appendix D.1](https://arxiv.org/html/2610.17794v2#A4.SS1). Flash asks for the TimesFM distribution mean and a choice of historical phase, recent values or tails. DeepSeek V4 Pro writes at most 32 instructions in a bounded numerical language. The interpreter can change levels, slopes and dispersion, impose limits or replay lags. It cannot run arbitrary Python, open files or query labels. The reviewed variant receives timestamped before/after means and can replace the program once. Invalid calls or programs retain the base. Both arms use model numbers freely as comparator predictions. The stack below has stricter provenance requirements.
* This is a smaller agent than [Salesforce's MoiraiAgent](https://www.salesforce.com/blog/moiraiagent/). It substitutes the selected local model, a restricted interpreter and one optional review for a longer tool loop. The initial agent sometimes applied one short shock to the entire horizon. The initial programs all parsed. Strict JSON review rejected 28 revisions per arm. In a separate design check, unwrapping exactly one JSON Markdown block recovered 28 and 26 respectively. Scores became 0.33403 → 0.32079, close to the primary review result. We keep the original strict comparison.
* [Dr-CiK Tables 12–13](https://arxiv.org/html/2605.27904v2#A11.T12) give literature context only. On 225 common valid tasks, DP-Gemini went from 0.327 to 0.240 with original context and MoiraiAgent from 0.347 to 0.212. Their models, context, cohort and private scorer differ. Our gold includes E1 and all released supporting items. The [earlier point check](../public/benchmarks.md#reproduction-check) can verify only 175 matches to the project site. Do not rank local results against published scores.

**Sampling matters.** Interpolating 100 common ranks down to 25 gives TimesFM 0.33443, TiRex 0.32731, stack 0.26643 and reviewed gold agent 0.32140. These ranks are deterministic. Direct samples incur a finite-sample penalty in empirical CRPS. As a diagnostic, using the pairwise dispersion denominator n(n−1) for direct draws with n > 1, retaining fallback and singleton scores, gives compact 0.33914 → 0.33009 and dated 0.35524 → 0.28204. The independence assumption is unverified. Neither sensitivity changes the decision rule.

## From quotes to forecasts

[One DeepSeek V4 Pro call](../public/baselines/extract.py) sees the clock, history and keyed supporting evidence. The extractor has no target vector or task ID. It attaches literal source text to its selections. Different sources can supply a window and its effect. [The shared schema](../effects.py) starts from [GIFT-Eval-CTX Appendix B](https://arxiv.org/html/2610.17794v2#A2) and adds stops, corrections and qualitative directions. [The public worker](../public/forecast.py) executes in this order.

1. Check quotes, units, clock tokens, order, valid historical donors and overlap. Mask dated distortions, drop a masked prefix and interpolate interior gaps. A trailing gap uses the last available donor. For quoted additive sensor drift subtract the cumulative rate before forecasting, rejecting incomplete or overlapping intervals. Earlier ordinary masks keep shared steps. A zero-only correction requires observed zeros. The zero-only proposal on task 91 found no matching zeros. Task 93 lacked a linked clock. On task 100 the reader chose a general maintenance mask and removed 55 nonzero signed readings. These choices can be inconsistent.
2. Run the fixed base on the cleaned history. A factor or percent share acts on that time's entire distribution. Percent change by an amount uses one plus or minus the rate. A level translates the mean, a bound clips, a stop forces zero. Trends ramp, recurrent windows filter the clock and seasonal amplitude changes scale deviations from the forecast average. Exact ends are inclusive. Durations are half-open. A clock time alone means the next occurrence after issue. Weekday morning defaults to 06:00–12:00 when selected. The clock is local and naive. It cannot resolve arbitrary calendars, time zones or conditional scenarios.
3. Apply stated sizes, then means computed from quoted past intervals, then calibrated guesses. First accepted future scope wins, including against a later partially overlapping claim. A dated ongoing regime without a size uses its observed mean. A direction alone proposes one history standard deviation. Shrink the proposed displacement by type. Uncertain changes and guesses add rank-based spread up to half the absolute applied mean displacement on either side. That width is a heuristic. Exact wording does not certify truth, event scope, sign, relevance or the correct denominator. Open intervals, date-count conflicts, unsupported bands and language ambiguity remain risks.

The [company mapping](../facts.py) retains company eligibility, dates, scope and conflict checks. Company magnitudes come from observed orders, calendar or capacity rules and remain independent of Dr-CiK calibration. The company forecast uses the same limit and change primitives on scoped tensors. A speaker's estimated size does not override them.

```python
from public.baselines.extract import extract
from public.baselines.study import frozen, transform
from public.baselines.tape import Tape
from public.model import StackClient

def forecast_with_context(task, sources):
    proposals, errors = extract(task, sources, StackClient())
    paths, trace = transform(task, sources, proposals, frozen()["trust"], method=Tape("timesfm"))
    return paths, trace, errors
```

Only recorded requests and numerical inputs replay. For new evidence use the local predictor for new masks and explicitly record missing reader requests. The acquisition policy should receive a detached task and permitted sources only. Keep the labelled record and scorer outside it.

### What actually changed the forecasts

| Design ablation | sCRPS |
|---|---:|
| None, history only, guesses only, history + guesses | 0.33425 |
| Stated only, stated + history, stated + guesses, all three | 0.26630 |

The reader produced nine extraction errors. Of 126 parsed effects, 45 were applied on 37 tasks and 81 rejected, including 54 unsupported clock tokens. This linked 56 of 320 non-background evidence items. **All 45 applied operations came from stated evidence**. There were 27 history corrections, 15 excursions and three stops. A history correction counts as stated when the evidence names the distortion. It is separate from estimating an effect size from an analog. No such analog survived in the matched run. No applied effect was flagged uncertain, even in descriptions with approximate peaks. The widening code passed synthetic tests. This run gives no evidence that it improves calibration.

We tried guess trust of 0, 0.25, 0.5 and 0.75 by kind in a single pass. Nonzero trust needed three blocks and at least 0.0001 improvement beyond the simpler option. Only one block supported an excursion guess, the three-block mean shift missed the minimum improvement, and direction guesses hurt. Stop guesses were invalid. **Every fitted weight is zero.** There is little power to judge the unused tiers.

**Development choices matter.** After a weak five-draw check and misaligned tool programs we added full timestamps and agent revision. After seeing two slowing ships distorted by phase-median imputation we added linear interpolation. The original reader had a separate description that could add information, including a renovation on task 230. We removed it after independent review and tightened checks for truncated evidence and drift. Each amendment is recorded in the protocol, including the decision to use matched inputs whatever their score.

| Design reader and checks | Phase fill | Linear fill |
|---|---:|---:|
| Extra description, original checks | 0.29064 | 0.26351 |
| Extra description, tighter checks with original weights | 0.29444 | 0.26730 |
| Matched inputs, tighter checks, refitted weights | 0.29363 | 0.26630 |

The [original design ledger](../public/recordings/v2/description.jsonl) and [fit grid](../public/recordings/v2/description-grid.jsonl) preserve the earlier validation at `a3e2390e`. It retained 0.25 direction trust for phase and zero for linear. The score change reflects multiple changes. The final linear advantage over phase is 0.02733 [−0.00292, 0.07750]. We select by mean. These are exploratory intervals.

Tasks 190 and 191 alone contribute 2.07 of 6.80 summed score units saved versus TimesFM. Five variants of one electricity history contribute another 1.91. Cases 195, 197 and 198 describe realized heatwave peaks. Applying a peak for the event duration assumes more than the text guarantees. On 209 and 215 the clock windows cover 11 and 10 samples despite text claiming 141 and 55. Code follows timestamps. The four sales-volume tasks average 0.40909 → 0.36895, behind TiRex at 0.24799. The five sales tasks are unchanged. Solar forecasts also do not improve. See the family, variable and block diagnostics in the JSON before generalizing the average.

## Structured context without extraction

[Salesforce/GiftEvalCTX](https://huggingface.co/datasets/Salesforce/GiftEvalCTX/blob/9eff5f83f83f7861310579662b11f14a8ff0331c/README.md) has Apache-2.0 metadata and research-only wording. Its authors invite benchmark evaluation. We limit use to local research and publish the [implementation](../public/gift.py), synthetic tests and aggregate results. No source windows, annotations, forecast files or submission. The authors selected difficult windows and derived the context from realized outcomes. This evaluates execution with privileged facts.

Following [Liu et al., Appendix D.3](https://arxiv.org/html/2610.17794v2#A4.SS3), average per-window MASE in each dataset × frequency × term stratum, divide by the stratum's mean seasonal-naive MASE and take the unweighted geometric mean of those ratios. Seasonal naive equals 1. The [metric implementation](https://github.com/SalesforceAIResearch/gift-eval-ctx/blob/1d929916eb3217fcbcbafd33154d1a86dff61ac8/src/gift_eval_ctx/metrics.py) removes history gaps before differencing, uses lag one for daily series, falls back to one if a cycle is too long and floors the scale at 1e−8. All 40,000 per-window reference MASEs matched exactly. The reference columns rescore the authors' predictions, including [Table 1](https://arxiv.org/html/2610.17794v2#S4.T1)'s GPT-5.6 Sol macro + micro MoiraiAgent configuration. We did not independently run that agent.

| Population | Windows / strata | Base | Relative MASE | + effects | Moirai-2 + Rules | MoiraiAgent |
|---|---:|---|---:|---:|---:|---:|
| Full | 10,000 / 78 | Released Chronos-2 | 0.79451 | 0.61665 | 0.60839 | 0.49678 |
| Short | 6,559 / 38 | Released Chronos-2 | 0.76362 | 0.53724 | 0.51864 | 0.39822 |
| Medium | 2,135 / 20 | Released Chronos-2 | 0.80301 | 0.68838 | 0.69183 | 0.62333 |
| Long | 1,306 / 20 | Released Chronos-2 | 0.84761 | 0.71779 | 0.72457 | 0.60269 |
| Fixed sample | 589 / 78 | Released Chronos-2 | 0.77697 | 0.60117 | 0.60112 | 0.47291 |
| Fixed sample | 589 / 78 | Local TimesFM | 0.78615 | 0.61063 | 0.60112 | 0.47291 |
| Sales + restaurant | 227 / 2 | Released Chronos-2 | 0.69771 | 0.58711 | 0.59025 | 0.61175 |
| Sales + restaurant | 227 / 2 | Local TimesFM | 0.69165 | 0.58171 | 0.59025 | 0.61175 |

The executor reduced Chronos-2 relative MASE by 22.39% across all windows, leaving error 24.13% higher than the released agent. The local base gained 22.33% on the fixed sample but trailed its matched agent by 29.12%. The prespecified sample takes all 97 hierarchical sales and 130 restaurant cases and up to five smallest key hashes per remaining stratum. The two sales strata proxy retail. They do not cover every demand domain. Tiny strata can carry disproportionate weight.

Following [Appendix D.1](https://arxiv.org/html/2610.17794v2#A4.SS1), decode levels on the finite history range. Clip to the supplied range, ramp to each settled mean shift and hold, then apply triangular excursions targeting the supplied extremum. Endpoints are inclusive. Shape and ordering are local choices. Of 23,476 micro annotations, 18,600 were used, comprising 10,625 impulses, 6,750 sustained events and 1,225 shifts. We skip 1,759 recurrent events without individual timing, 3,117 seasonal changes with different units and unsized macro trend and seasonality. Of 10,000 windows, 2,392 receive only the range. Later effects may overwrite earlier ones in 1,354 overlap windows. The 155 two-step excursions have no interior point and clip only. This is a point-forecast test using medians.

## Real retail and stockouts

[FreshRetailNet-50K v1.0, Dingdong-Inc](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K/tree/c374e85975c82816c495acfa904cc55ab14a47d3) is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Our adapter](../public/retail.py) verifies the files, dates, keys, hourly sales totals and operating-hour flags. The release has 50,000 normalized series at 898 stores with 865 product IDs, versus 863 in the paper. A status of one marks a stockout in these files. No raw panel is republished.

[Wang et al., §§4–5](https://arxiv.org/html/2505.16319v6#S5.SS3) rebuild hourly demand and forecast daily totals. Their Table 3 reports TFT weighted absolute percentage error (WAPE) falling from 31.75% to 29.02% with TimesNet reconstruction. [Their TFT](https://github.com/Dingdong-Inc/frn-50k-baseline/blob/8af694a09a5a427d1d50648d348c022565a781f2/demand_forecasting/TFT/configs/tft_config.py#L45-L60) also receives future discounts, activity and weather. We use only a known calendar going forward and the same pooled regression with lagged sales and past activity for every arm. Refitting on each training prefix changes both lag features and training targets. Our simpler reconstruction and model cannot reproduce that paper's comparison.

* Raw uses measured sales. Inferred flags terminal zero-sales runs during 06:00–22:00 if the product of those hours' preceding no-sale rates is at most 0.10. This assumes independence, uses seven to 28 preceding days and makes no detections in the first week. Across 72 million hours it detected 7,006,217, compared with 14,311,536 annotations and 5,153,671 overlaps. Precision was 73.56% and recall 36.01%.
* Annotated uses historical flags. Both repair arms replace marked hours with the larger of recorded sales and the preceding 28-day unflagged mean at that store, product and hour. Keep sales if there is no donor. Never reuse fills or later days as donors. Leave sales outside operating hours unchanged.
* Forecast seven days after each Tuesday. The evaluator selects operating-hour in-stock days after forecasting, following [the publisher's scoring code](https://github.com/Dingdong-Inc/frn-50k-baseline/blob/8af694a09a5a427d1d50648d348c022565a781f2/demand_forecasting/TFT/predictTFT.py#L67-L85). Daily WAPE is total absolute error divided by total sales. WPE replaces absolute error by forecast minus sales. Positive means overprediction. Each cell below gives WAPE / WPE in percent. Gain compares annotated to inferred, the only incremental information comparison.

| Issue in 2024 | Pair-days | Raw | Inferred | Annotated | Relative gain |
|---|---:|---:|---:|---:|---:|
| **25 Jun, in stock** | **206,562** | **31.006 / −0.253** | **31.469 / +7.741** | **31.806 / +11.771** | **−1.070%** |
| 25 Jun, all | 350,000 | 34.312 / +1.609 | 35.554 / +10.984 | 36.882 / +16.643 | −3.737% |
| 28 May, in stock | 221,099 | 33.192 / +4.105 | 34.243 / +11.409 | 35.239 / +14.827 | −2.909% |
| 4 Jun, in stock | 206,229 | 35.495 / +3.587 | 36.729 / +12.044 | 37.375 / +14.559 | −1.760% |
| 11 Jun, in stock | 196,407 | 33.192 / −1.028 | 33.798 / +7.102 | 34.317 / +9.700 | −1.535% |
| 18 Jun, in stock | 198,987 | 33.193 / −10.524 | 32.509 / −2.837 | 31.819 / +1.045 | +2.124% |

**The true annotations made this forecast worse on the published week.** Inference raised historical volume by 8.81% and annotations by 17.43%. Raw sales already had little net bias. Only the week with a large raw underestimate benefited from the extra information. A post hoc average of date-specific WAPEs gives 31.046%, 31.517% and 31.850%, the same ordering. Scoring recorded sales after fitting reconstructed demand creates an outcome mismatch. In-stock selection can miss high-demand sellouts and all-day sales are censored. Neither reveals unconstrained demand. These five weeks share much of their training data. PWD previously used the published week for the [secondary promotion result](../public/retail.md), weekly WAPE of 19.682% with past activity and 19.113% with future activity known.

### Historical questions

Each tap (one question to one store) asks one store about one product and past day. A failed lookup spends a tap. Every valid answer replaces the inferred mask for that pair-day, including an empty list of hours. Zero taps reproduces inference. Supplying every historical pair-day amounts to 4.5 million potential questions. This in-process simulation assumes cooperative policies. Keep the keeper, scoring inputs and low-level replay API on the evaluator side.

```python
from public.retail import stock_history, stock_acquire, score_stock_forecast

def policy(history, answer):
    store, product = history.train.pairs[0]
    at = history.issue.isoformat()
    answer(store, {"kind": "stockout", "product": product, "on": at}, [], at)

history, keeper = stock_history()
predicted, replies = stock_acquire(history, keeper, policy, budget=1)
metrics = score_stock_forecast(history, predicted)
```

## Local models and licences

**Built with technology from NXAI** for the TiRex comparison. [TiRex's NXAI Community License](https://huggingface.co/NX-AI/TiRex/blob/43ebaaff068c1390785c387b3e5178df3f4c92ca/LICENSE) permits research and includes commercial conditions. Incorporation in a commercial product or service above a revenue threshold requires separate licensing. We conservatively excluded it from base selection. [TimesFM 2.5 200M](https://huggingface.co/google/timesfm-2.5-200m-pytorch/tree/1d952420fba87f3c6dee4f240de0f1a0fbc790e3), [Chronos-2](https://huggingface.co/amazon/chronos-2/tree/29ec3766d36d6f73f0696f85560a422f50e8498c) and [Chronos-Bolt Base](https://huggingface.co/amazon/chronos-bolt-base/tree/5d9f166d69f47aef3401367a7b842e78fe97b121) are Apache-2.0. No model weights or vendor code are redistributed. Pretraining overlap with the original series cannot be excluded.

[Dr-CiK](https://huggingface.co/datasets/ServiceNow/Dr-CiK/tree/00fbe820ff7a221e4aca71883219ef27f8223050) © 2026 ServiceNow, Inc., [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [full attribution, authors and underlying sources](../public/benchmarks.md#attribution-and-contamination). Adaptations include the history split, reformatted inputs, linked claims, model responses, adjustments and rescored predictions. Public synthetic evidence may have been written with the outcome in view. No hosted model's training exclusions can be verified here.

[Local adapters](../public/pretrained.py) pin checkpoint revisions and SHA-256 digests. The measured setup used Apple silicon CPU and Python 3.12. Hide CUDA when reproducing on another host. Each model saw each series independently, with 55 distinct original inputs. Chronos-2 supports optional aligned future covariates, unused here. Bolt extends 40 horizons beyond 64 steps by unrolling deciles. Sort crossed quantiles, interpolate 100 equal-probability midpoint ranks and hold tails flat. These approximate marginals, with no calibrated cross-time dependence. Seasonal resampling instead draws aligned complete historical cycles with replacement, using periods of 24 hourly, 7 daily, 60 minutely, 12 five-minute or 60 secondly steps, capped by history length.

```sh
uv venv --python 3.12 build/models/env
uv pip install --python build/models/env/bin/python -r requirements-public.txt -r requirements-dev.txt \
  torch==2.11.0 chronos-forecasting==2.3.2 transformers==4.57.6 timesfm==2.0.2 tirex-ts==1.4.2
export CUDA_VISIBLE_DEVICES=''
for model in timesfm chronos2 bolt tirex
do
  build/models/env/bin/python -m public.pretrained --model "$model" --download
done
build/models/env/bin/python -m public.gift --download
build/models/env/bin/python -m public.gift --local timesfm --download
build/models/env/bin/python -m public.retail --stockouts --download
build/models/env/bin/python -m public.retail --stockouts --rolling
python -m pip install -r requirements-dev.txt -r requirements-public.txt
PUBLIC_MODEL_PYTHON=build/models/env/bin/python python -m unittest discover -s tests
```

Use the earlier archive command first. Omit download switches on repeat runs. The last command leaves company tests in the normal Python environment and runs the four model checks in the isolated one. On the original Mac the company environment was x86_64 Python 3.13 and the model environment was arm64 Python 3.12. The pre-existing alternate message fixture for seed 12001 has an architecture-sensitive input digest. Running the entire suite in the latter environment changes the last bit of one simulated gain and fails that digest comparison, even though the messages match. It also occurs at the revision this study started from. No company fixtures were changed. GIFT and retail without local models require only the public requirements. Optional tests skip missing data or package-specific weights. To include the earlier website alignment test, check out [this pinned revision](https://github.com/ServiceNow/Dr-CiK/tree/d9ef0455c2ea01ee79a044d559169ccacdc8f0d2) in `build/official`.

## Cost, replay and release

There are **9,129 priced v2 responses totalling $1.87644**. Compact direct cost $0.38739 for 4,164, dated $0.75107 for 4,143, both readers $0.20793 for 200, and tool selection, programming and review $0.48141 for 465. Superseded pilots cost $0.04862 for 157. The first Flash reader confused units and a longer reasoning pilot failed to return complete answers. The pilots did not determine the final scores. Identical request bodies reuse receipts. Failed or retried requests without usable receipts may add charges. These totals cover saved provider usage records. The account invoice was unavailable. The recording command checks a $12 receipt threshold between batches, with no hard billing guarantee. Local inference and replay incur no provider charge.

Verify the design files with `(cd public/recordings/v2 && shasum -a 256 -c SHA256SUMS)`. The numerical keys include model revision, float32 history and horizon. Keep the adapter version and environment fixed when regenerating. Hosted model names, seeds and prices do not guarantee identical new responses. [Record mode](../public/baselines/record.py) can incur costs on missing requests. The normal study command is replay only.

**The single joint release is complete.** Use the [published results](../public/acquisition/release/heldout.md) and verify them offline with `python -m public.acquisition.replay`. Leave the original release files unchanged. All 199 labelled cases are development data.

The [v1 protocol and reproduction checks](../public/benchmarks.md) remain historical. Across all 199 tasks, v1 gold improved a noisy last-value baseline from 0.68621 to 0.65300, far behind seasonal 0.50881 and Bolt Tiny 0.37887. Its narrow reader linked 71 of 636 items and the listener used distractors on 29 of 35 changed tasks. Its local 80-task submission draft uses that earlier pipeline. No test submission has been sent.
