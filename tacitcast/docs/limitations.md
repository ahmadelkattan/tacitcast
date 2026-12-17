# Limitations and next work

[Overview](../../README.md) · [Results](findings.md) · [Architecture](architecture.md) · [Claim sources](claims.md#limitations) · [Corrections](errata.md)

Each limit below bounds a claim a reader could draw from this repository. The [claim sources](claims.md#limitations) give the evidence for each one.

## The limits that matter most

1. **TacitCast has not been connected to a live organisation.** The studies use public data and a simulated company, and no result has been replicated independently.
2. **People and assistants were simulated.** Scripts and models decide what a person knows, gets wrong or withholds. Consent, privacy, sender authentication and the cost of interruptions remain untested.
3. **There is no test on unseen human-written tasks.** All 199 Dr-CiK tasks with public outcomes are development data, and the 80 human-written tasks withhold theirs. Earlier studies had scored the 66 locked tasks, and on them the interval for listening runs from −52% to +84%.
4. **The purchase result is a demonstration on chosen cases.** The author chose the 48 pairs of Mondays, the prices and the rep's reliability. The totals describe those scripts, not a rate in real trade.
5. **The annual test showed no saving.** The estimate was −0.11% against a 1% target, with about 22% power to detect a true 1% saving, and no loop ran in it.
6. **Comparisons with published methods give no ranking.** The base models, scorers, comparators and evidence differ from the papers'.

## Data and benchmarks

**The benchmark is mostly not business data.** Of Dr-CiK's 199 labelled tasks, 114 are ATM, freeway, electricity and solar series and 85 are synthetic. The [four sales-volume tasks](public-data.md#what-actually-changed-the-forecasts) improved and still trailed a no-context model.

**Benchmark evidence can describe the outcome, and most documents carry no date.** Supplied evidence is [a privileged input that can contain hindsight](public-data.md), and some undated documents [describe the forecast window in the past tense](loop-core.md#what-after-asking-means-here). Of 4,428 documents arriving on the development tasks, [3,047 had no recognised date](findings.md#source-checks).

**The evidence is written as documents that state their facts.** [84 of 85 reference changes](loop-core.md#pwd4-what-is-still-weak) are written out in the supporting texts. Rewritten as chat, the same evidence [did not beat history alone](loop-core.md#pwd3-in-three-settings).

**GIFT-Eval-CTX supplies changes calculated from the realised future.** It tests only the step that applies a known change. Its windows and annotated regions were [chosen from the errors of Chronos-2 and Toto-2](https://arxiv.org/html/2610.17794v2#S3), which favours applying them to Chronos-2. Only 227 of its 10,000 windows are sales or restaurant data, and Dr-CiK adapts some of the same source tasks.

**Real retail data gave no consistent answer.** On [FreshRetailNet-50K](public-data.md#real-retail-and-stockouts) the effect of true stockout records changed sign across forecast weeks, so no retail claim is made.

**Training overlap cannot be excluded.** A language model [can still recognise an earlier series](../public/benchmarks.md#attribution-and-contamination), and no file compares the models' training data with these series.

**The simulated company is the author's own design.** One fictional juice and snack maker, with an [easy plant](headroom.md#limits) and suppliers that deliver in full. Its sealed held-out years were [retired unopened](evaluation-plan.md#amendment-i--15-december-2026--annual-panel-retired-unopened), so every company result is on development years.

## Evaluation

**No unseen benchmark test remains.** All 199 labelled tasks have been scored in development. Of the 66 locked tasks, [44 share at least nine tenths of their evidence wording with a development task](loop-core.md#what-the-check-set-is-and-what-it-is-not), [32 helped shape an earlier comparator](../public/pwd6/errata.md), and earlier reports gave the answers of two tasks that carry 27 of the 41.6 points.

**A few templates can carry a headline.** Leaving out one block moves the locked figure between 20% and 58%, and leaving out two tasks from one template leaves 12.4%. Of twenty frozen comparisons, [none excludes zero after allowing for twenty comparisons](loop-core.md#the-frozen-comparisons).

**Intervals hold the model replies fixed.** They resample tasks or blocks. [Each reply was drawn once](loop-core.md#pwd4-what-is-still-weak), and design selection is left out.

**Access changed between studies.** One listener searched a collection shared by all tasks, and later ones read each task's own documents, so the listening percentages are not a learning curve.

**Listening has no strong no-context comparator.** Recovery is measured against the history-only base. On the 99 held-out tasks a direct prompt with history alone scored 0.269, and it [beat the final pooled listener on average](loop-core.md#forecasting-controls).

**No ranking against published methods.** Dr-CiK's [scorer is private and some targets are withheld](../public/benchmarks.md#reproduction-check). The local direct prompt's gain from context [swings with prompt format, from 1.69% to 20.03%](public-data.md#headroom-and-reference-methods). On GIFT-Eval-CTX the executor follows the paper's own three rules on Chronos-2, so its near tie with Moirai-2 + rules compares bases, and its error was 24.1% higher than the released MoiraiAgent forecasts'. No interval was computed there.

**On public data the score is accuracy, not decision value.** A forecast can improve without changing what anyone orders.

**Forecast paths are not joint samples.** The 100 paths per task are [interpolated from nine deciles](loop-core.md#pwd4-the-locked-check-set-scored-once), so no score that depends on errors across steps, such as a weekly total, is supported.

**The order of work cannot be checked from this repository.** Plans and frozen code are pinned by hashes, and the [dated history is kept privately](archive.md).

## People and the purchase demonstration

**People are simulated.** In the purchase demonstration a script fixes what the rep knows and whether he answers, and a model only words the reply. His 78% accuracy, 80% chance of a timely reply and the 43% and 7% thresholds for withholding a correction are settings. On the benchmark one respondent held the labelled supporting documents and the other [had nothing the listener lacked](../public/pwd6/README.md#development-design).

**The messages are generated, in English, in two channels.** The [edited weeks were preferred](messages-tour.md#could-a-reader-tell-the-difference) in comparisons judged by models.

**Consent, privacy and the cost of interruptions are untested.** The simulated assistant still filed [10 of 85 planted personal remarks](../public/pwd4/results/company-plain-cheap-r7.json). A call is charged 0.20 plus 0.05 for the interruption, by assumption.

**The purchase prices and costs are chosen.** A right yes earns 7.80 and a wrong yes loses 22.20. A lost bid writes off the whole extra batch, although the order book settles every bid by Tuesday and the batch is filled on Thursday, and a shortfall costs only the lost margin. Both choices raise the bar for acting on a yes, and at an assumed accuracy of 77.65% instead of 78% [the question is worth nothing](loop-demo.md#how-to-reproduce-the-choices).

**The totals turn on the false confirmations in the scripts.** A wrong yes costs about three times what a right yes earns, so the result depends on [how many the chosen scripts contain](loop-demo.md#what-changed-the-bill). The order of the two asking buyers [reverses in one sensitivity](loop-demo.md#case-construction-and-sensitivities).

**A withheld correction is an objection without a figure.** The rep objects to the plan without saying why, and every buyer's rule [ignores the objection](loop-demo.md#how-to-reproduce-the-choices).

**Trust moves by fixed, uncalibrated jumps.** One answer sets the rep's assumed accuracy to 86% or 68%, and carrying that forward [cost the loop 22.45](loop-demo.md#what-each-desk-actually-receives) on the chosen cases.

**The value of reserving a slot is unknown.** Every buyer [reserved the same six contested slots](loop-demo.md#how-to-reproduce-the-choices), and the scripts pair losing the slot with winning the order.

**Finding the gap was given in every test.** The benchmark names the series, the buyer [computes the shortfall from a supplied bid](loop-demo.md#what-each-desk-actually-receives), and the demonstration has one owner to ask.

**One required question per task.** On Dr-CiK every asking policy [had to ask once per task](../public/pwd6/README.md#development-design). Asking only when the value beats the cost was tested in the purchase demonstration alone.

**Listening is not priced.** A model read the incoming documents, [34 calls a task](loop-core.md#historical-pwd4-result) in the write-tool study, and no result charges for that reading.

## Method

**Only a stated size reaches the forecast.** [Every fitted weight for a guessed size is zero](public-data.md#what-actually-changed-the-forecasts), and the reader still misses clock times and slow calendars. A calendar reader passes 88 of 88 synthetic cases that it was built on.

**The record that acts also harms, and the record that checks abstains.** The permissive record changed [52 of 133 forecasts and harmed 17](../public/pwd6/README.md#development-coverage-and-harm). The strict records changed 0 or 1.

**The record cannot verify its sources.** It checks that quoted words occur in a message, not that they support the claim, and identity and authority come from the host. The simulated assistant filed [24 of 34 planted false claims](../public/pwd4/results/company-plain-cheap-r7.json).

**Assistants are models, and results depend on which one.** With another model family as the assistant, the loop [lost 38.5% of its gain after asking](loop-core.md#pwd4-what-is-still-weak). The recorded reading and writing used [mostly DeepSeek models](attribution.md#recorded-language-models).

**Gains where rules were written did not carry over.** Six parts of the record, each written for named development tasks, measured [3 to 38 points there and −1 to +4 on the locked tasks](loop-core.md#what-held-and-what-did-not). [Known faults](loop-core.md#the-largest-single-task-losses) remain in the loop as it was frozen and scored.

**No single run exercises every part.** The benchmark studies test finding and applying context. The purchase demonstration follows one gap across two decisions and [does not run reconciliation](architecture.md#systems).

**A report's worth depends on what else is known.** The replays give [conditional values](headroom.md#limits), not one value per fact.

## Annual test

**No saving, and the verdict depends on the base rule.** With every report the year cost [0.11% more](headroom.md). [Without one year the other fifteen average a saving of 0.65%](headroom.md#limits), still under the bar. With a four-week mean as the base, reports [saved 1.44%](headroom.md#robustness), and the same sixteen years informed every other choice. The one answer that paid [assumed a four-week purchasing lead](headroom.md#one-answer-at-a-time), where the company's records show three days.

## Reproducibility

**A replay proves the arithmetic, not the model or the design.** Replays reuse saved model replies, which carry [no provider signature](../public/pwd6/README.md#audit-one-harm), and they leave the choice of cases and comparators fixed.

**Full reproduction needs separate downloads.** The five-minute replay covers the purchase demonstration only. Benchmark studies need [the pinned archive and model weights](running.md#historical-forecast-replays), and the GIFT-Eval-CTX figures need its dataset. Another architecture can change the last digits.

**Leakage guards are tripwires, not a sandbox.** Tests and import guards keep labels away from the forecast side, [on the same disk](loop-core.md#how-to-check-pwd4-and-what-the-evidence-cannot-show).

## Next work

1. **A trial with real people and decisions**, which would replace every simulated quantity at once.
2. <a id="asking-the-owner-of-a-gap"></a>**Ask the owner to explain a specific gap**: what happened, and will it repeat? Compare listening, a broad question and the explanation on the same incidents, with contact optional and charged.
3. **Matched purchase cases**, delivering each correct and stale reply just before and just after the cutoff.
4. **A fresh test on unseen human-written tasks**, with calendar-aware reading and a lock pushed before scoring.
5. **Asking by value against replies calibrated on people.**
6. **Sources that can be checked**, with dated, attributable messages and a record tested where the wrong claim is common.
7. **Decisions closer to the shelf**, with perishable stock and short deadlines.
8. **Other models, languages and channels**, one at a time.
9. **When changing the options beats asking.** Every buyer reserved the same six slots, so the results cannot say when reserving or waiting beats a question.
