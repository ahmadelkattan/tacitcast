# How TacitCast gets a fact into a decision

[Overview](../../README.md) · [Results](findings.md) · [Limitations](limitations.md) · [Run and verify](running.md) · [Claim sources](claims.md)

A sales rep writes, “S01 may add a breakfast run. I’m checking who gets the juice.” A buyer has until 16:00 to order another batch. Who spots that those words could change Thursday's demand forecast?

TacitCast takes on part of the work of preparing context for businesses without a data team. **Listening comes first.** An assistant files what the rep has already written. The loop checks the source, dates and quantity, then decides whether the record is enough to act on. A question can fill a specific gap while there is still time to act.

[Measure the loop](findings.md#listening) by the share of the forecast improvement it recovers when it has to find the evidence itself, compared with being handed the relevant evidence. The [purchase demonstration](loop-demo.md#follow-one-order-across-two-mondays) also puts a price on a missed sale, an unnecessary purchase and an interruption.

<picture>
  <source media="(max-width: 720px) and (prefers-color-scheme: dark)" srcset="../site/figures/architecture-narrow-dark.svg">
  <source media="(max-width: 720px)" srcset="../site/figures/architecture-narrow.svg">
  <source media="(prefers-color-scheme: dark)" srcset="architecture-dark.svg">
  <img src="architecture.svg" width="1040" alt="TacitCast architecture across studies. Scored past windows and a review of the misses guide searches. A claim record connects document reading and assistant filings to corrections and dated effects. The buyer prices a question, asks the owner when worthwhile, then checks the report against a booking. Separate planning studies replay with and without a fact.">
</picture>


**(a) Forecasting and diagnosis.** A miss on completed history can send the listener back to the documents. A supported historical correction changes the input to TimesFM 2.5. A forward effect changes only the relevant forecast steps. The [no-context comparisons](public-data.md#protocol-and-comparison) also included Chronos-2, Chronos-Bolt Base and TiRex. The study [ruled out TiRex as the base](public-data.md#local-models-and-licences) because its licence adds commercial conditions. The full GIFT-Eval-CTX comparison applied supplied changes to released Chronos-2 forecasts.

**Asking on Dr-CiK.** Separate experiments let a [simulated document holder, series owner or colleague](../public/pwd6/contact.py#L39-L79) answer a question. They ran apart from listening alone and used different question policies from the buyer in (b).

**(b) Asking and deciding.** A single order has its own forecast. The field owner is a simulated person: a script fixed what they knew, and a language model worded their replies. The rep can write without being asked. If a question is worth its cost, the same assistant can file the reply. The buyer checks the last standing report against the order book and updates trust by a fixed rule.

**(c) Planning and replay.** The [weekly forecast](../replay.py#L62-L66) used supplied reports. Code drafted the plan. A [planner can accept, edit or ignore it](../plan.py#L105-L164). [Paired replay](../replay.py#L119-L164) recomputed the forecast and plan with and without a fact and its revisions, holding the other facts fixed.

The drawing connects designs measured in different runs. **No study ran the whole diagram.** The central record represents a role shared by several implementations. The [component map](#the-diagram-element-by-element) names them.

## Which tests exercised which parts

The demonstration runs the purchase loop end to end on a supplied bid. Warehouse reconciliation and the use of documents to adjust a time series ran separately.

| --- | --- | --- |
| [Dr-CiK studies](archive.md#public-forecasting-studies) | Past readings and a forecast window. Depending on the study, it searches a shared corpus or receives the task's own documents mixed with plausible alternatives. Models stand in for assistants and respondents. | Future readings, the labels that mark supporting documents and the forecasts under other conditions. In some controls a privileged respondent gets a file selected using the labels. |
| [GIFT-Eval-CTX](findings.md#supplied-context) | Annotations computed from actual outcomes, with released Chronos-2 forecasts for the full comparison. The executor receives the effects directly. | The target used to calculate the error. This measures application of prepared changes. |
| [Simulated company](headroom.md) | A dated snapshot of generated tables. Weekly and annual policies can receive supplied reports. | Later realised orders, costs and the counterfactuals under other plans. |
| [Purchase demonstration](loop-demo.md) | The terms of an order, the possible shortfall, the owner directory, and messages and the order book as they arrive. One rep can answer. | Which bid was won, the rep's private sheet, the reply scripts, counterfactual choices and final bills. |

In the benchmark the output is a forecast. In the purchase demonstration the [driver](../evaluator/pw4/run.py) sends dated observations to a [separate decision process](../company/pw4/worker.py), which calculates demand for a single order. A third, earlier test was the annual simulation of the same fictional company's plant and depots. Its [policy comparison](headroom.md) supplied the reports directly, and no loop ran.

In the purchase demonstration the [driver](../evaluator/pw4/run.py) sends dated observations to a [separate decision process](../company/pw4/worker.py), which calculates demand for a single order. The earlier annual simulation of the same fictional company [supplied the reports directly](headroom.md), and no loop ran.

## The diagram, element by element

The [cover](overview.svg) numbers the loop's steps, and the detailed figure is its close-up. A robot head marks a language model acting, a person icon a person, and the chart icon the forecast model. A plain box is code. The arrows trace the role of each module, not data passed between studies. The diagram and these tables share [one list of components](../figures/architecture.py).

<!-- loop mapping: start -->
### From the cover to the detailed figure

The cover numbers the designed loop. Each study ran part of it in its own order, and no study ran the whole loop. Each row lists the detailed components a step covers, so the detailed figure reads as its close-up. Listen or ask includes document search, the language model's reading of what it finds, and choosing whether to interrupt someone. Needs come from reviewed misses and from what the record leaves unresolved. Dr-CiK also adds a forward question for every task. The dashed return from Score past forecasts stands for the detailed figure's own returns, which skip the review: actuals withdraw a contradicted report, past errors of the forecast without facts set the plan's buffers, and the order book sets trust and retry memory for the next bid. Nothing on this return retrains a model. The evaluator's scores and paired replay sit outside the loop and never feed back within a run. Earlier listeners were tuned offline on development folds. The benchmark comparisons that hand documents or effects to the forecast are not drawn on the cover.

| On the cover | Step | Detailed components |
| --- | --- | --- |
| 1 | Work request | Work request, Purchase request |
| 2 | Read and check | Company systems, Read and check |
| 3 | Forecast | Forecast model, Forecast, Bid forecast, Weekly forecast |
| 4 | Decide | Decide, Release, Draft the plan, Dispatch plan |
| 5 | Score past forecasts | Score past forecasts, Verify report, Order book |
| 6 | Review misses | Review misses |
| 7 | Name the need and who knows it | Need card, Owner lookup, Select a gap |
| 8 | Listen or ask | Search documents, Read evidence, Price a question, Ask the owner, Field owner, AI assistant |
| 9 | Read and keep | Field readers |
| 10 | Apply to the forecast | Effect executor |
| Centre | Claim record | Claim record |
| Dashed, from 5 | Straight back from the results | Trust and memory |
| Outside | Evaluator | Score forecasts, Paired replay, Score outcomes |
| Not drawn | Evidence handed over, a comparison | Given documents, Prepare effects, GIFT-Eval-CTX |

### Detailed components

| Component | Where tested | Actor or artifact | Role and limits | Implementation |
| --- | --- | --- | --- | --- |
| Work request | Dr-CiK | Data | Project the task onto the history, subject and dates to predict. Keep future values out. | [inputs.py project](../public/acquisition/inputs.py#L15-L16)<br>[types.py Series](../loop/types.py#L9-L54) |
| Forecast model | Dr-CiK | Forecast model | Run TimesFM 2.5 on history. Interpolate its quantiles at each forecast step. Some studies replay saved predictions. | [pretrained.py _Predictor.__call__](../public/pretrained.py#L131-L182)<br>[pretrained.py paths](../public/pretrained.py#L98-L113)<br>[inputs.py numbers](../public/pwd6/inputs.py#L94-L106) |
| Effect executor | Dr-CiK, GIFT-Eval-CTX | Code | Repair past inputs before forecasting again. Apply forward effects only to the dates and paths they cover. The supplied stack and earlier listener use the shared executor. The later records implement their own event arithmetic. | [effects.py adjust](../effects.py#L143-L211)<br>[forecast.py forecast_effects](../public/forecast.py#L184-L233)<br>[record.py forecast](../public/pwd3/record.py#L92-L99)<br>[ledger.py Ledger.forecast](../loop/ledger.py#L1390-L1419)<br>[__init__.py Ledger.mend](../loop/pwd5/__init__.py#L633-L655)<br>[__init__.py Ledger.forecast](../loop/pwd5/__init__.py#L657-L691)<br>[__init__.py StudyRecord.forecast](../loop/pwd6/__init__.py#L300-L304) |
| Forecast | Dr-CiK, GIFT-Eval-CTX | Data | Return a forecast distribution on Dr-CiK or an adjusted point forecast on GIFT-Eval-CTX. | [forecast.py forecast_effects](../public/forecast.py#L184-L233)<br>[gift.py correct](../public/gift.py#L198-L207) |
| Score forecasts | Dr-CiK, GIFT-Eval-CTX | Code | The evaluator scores scaled CRPS or relative MASE. These outcomes never drive an earlier search. | [metrics.py score](../public/metrics.py#L6-L28)<br>[gift.py mase](../public/gift.py#L222-L234)<br>[gift.py aggregate](../public/gift.py#L237-L245) |
| Score past forecasts | Dr-CiK | Code | Rerun the model from rolling origins on completed history and score each window against what was observed. Only data available at issue is used. | [detect.py origins](../loop/detect.py#L27-L30)<br>[detect.py backtests](../loop/detect.py#L33-L88)<br>[detect.py crps](../loop/detect.py#L20-L24) |
| Review misses | Dr-CiK | Language model and code | A language model judges, from completed history alone, which missed windows need a person to explain a distortion, event or fault. Code weighs that judgement with seasonal, weekday, quality and peer checks. An earlier study fitted detection, routing and trust weights offline on development blocks. | [detect.py diagnose](../loop/detect.py#L94-L118)<br>[detect.py probability](../loop/detect.py#L121-L123)<br>[fit.py detectors](../public/acquisition/fit.py#L115-L158)<br>[fit.py fit](../public/acquisition/fit.py#L177-L227)<br>[policy.py execute](../loop/policy.py#L72-L278) |
| Need card | Dr-CiK | Data | Request upcoming changes and flag qualifying past misses. A later card also points to recent jumps. | [detect.py cards](../loop/detect.py#L126-L164)<br>[needs.py misses](../loop/pwd5/needs.py#L14-L19)<br>[form.py card](../loop/form.py#L210-L220) |
| Given documents | Dr-CiK | Data | An alternative input. Hand the reader the supporting documents directly. | [study.py predict_row](../public/baselines/study.py#L84-L108) |
| Prepare effects | Dr-CiK | Language model and code | A model proposes effects and code checks the cited evidence. | [extract.py extract](../public/baselines/extract.py#L77-L100)<br>[effects.py check](../effects.py#L385-L457)<br>[forecast.py _prepare](../public/forecast.py#L133-L181) |
| GIFT-Eval-CTX | GIFT-Eval-CTX | Data | The full comparison uses released Chronos-2 point forecasts. Code translates numerical annotations computed from outcomes. No document reader or search is involved. | [gift.py evaluate](../public/gift.py#L248-L316)<br>[gift.py translate](../public/gift.py#L129-L195)<br>[gift.py correct](../public/gift.py#L198-L207) |
| Search documents | Dr-CiK | Code | PWD3 searches a shared collection. Missing fields or conflicting claims steer another pass. Asking variants route the query to a simulated document holder. A returned text enters the same reader. | [policy.py missing](../public/pwd3/policy.py#L41-L73)<br>[policy.py choose](../public/pwd3/policy.py#L76-L93)<br>[policy.py listen](../public/pwd3/policy.py#L132-L230)<br>[search.py Index.search](../loop/search.py#L130-L131)<br>[people.py Directory.answer](../public/pwd3/people.py#L141-L181) |
| Read evidence | Dr-CiK | Language model and code | A language model reads candidate texts. MiniLM scores query and text pairs. Check the quotes and replay proposed repairs on completed history to retain, replace or reject them. | [evidence.py get_card](../public/pwd3/evidence.py#L96-L97)<br>[evidence.py check_card](../public/pwd3/evidence.py#L54-L93)<br>[ranker.py Ranker](../public/pwd3/ranker.py#L73-L128)<br>[evidence.py validate](../public/pwd3/evidence.py#L152-L173)<br>[close.py replay](../loop/close.py#L79-L101)<br>[record.py update](../public/pwd3/record.py#L110-L205)<br>[record.py stop_at](../public/pwd3/record.py#L102-L107) |
| Claim record | Dr-CiK, Purchase | Data | Keep quotes, provenance, issue and receipt times, and superseded versions. The strict record groups shared origins and tests support field by field. Authority is supplied. The earlier listener has its own fact record. The purchase desk presents each version as verified first-hand. | [record.py Fact](../public/pwd3/record.py#L14-L53)<br>[ledger.py Ledger.add](../loop/ledger.py#L676-L682)<br>[evidence.py voices](../loop/pwd6/evidence.py#L135-L158)<br>[__init__.py StudyRecord._support](../loop/pwd6/__init__.py#L199-L213)<br>[__init__.py StudyRecord._state](../loop/pwd6/__init__.py#L275-L295)<br>[desk.py submit](../loop/pw4/desk.py#L51-L117)<br>[desk.py Desk.current](../loop/pw4/desk.py#L188-L209) |
| Field readers | Dr-CiK, Purchase | Code | Read quoted intervals, levels and changes in code. The purchase form checks a quote and quantity for an order whose scope is already known. | [when.py read](../loop/when.py#L496-L502)<br>[periods.py periods](../loop/pwd5/periods.py#L174-L183)<br>[amount.py read](../loop/amount.py#L119-L154)<br>[__init__.py Reader.claim](../loop/pwd5/__init__.py#L177-L225)<br>[desk.py submit](../loop/pw4/desk.py#L51-L117) |
| AI assistant | Dr-CiK, Purchase | Language model | On Dr-CiK a model files quotes from supplied text or passes on a simulated reply. In the purchase study the rep’s assistant belongs to the simulation. The buyer calls no language model. | [form.py tool](../loop/form.py#L199-L207)<br>[assistant.py fill](../public/pwd4/assistant.py#L39-L47)<br>[collect.py file](../public/pwd5/collect.py#L29-L48)<br>[assistant.py relay](../public/pwd4/assistant.py#L50-L62)<br>[contact.py People.exchange](../public/pwd6/contact.py#L45-L78)<br>[channel.py file_text](../company/pw4/channel.py#L61-L71) |
| Purchase request | Purchase | Data | Start from a supplied order, a fixed allowance of spare cases and a supplier deadline. | [worlds.py monday](../evaluator/pw4/worlds.py#L48-L105)<br>[desk.py Desk.begin](../loop/pw4/desk.py#L133-L153) |
| Owner lookup | Purchase | Code | Trace the exposed quantity through the supplied directory to the stage and its one named owner. | [chain.yaml retail](../chain.yaml#L20)<br>[prices.py Quote.locate](../loop/pw4/prices.py#L38-L47) |
| Select a gap | Dr-CiK, Purchase | Code | The buyer checks for a lead, an unresolved allocation and its owner. On Dr-CiK the strict selector estimates forecast impact and time left. Its study required a question with a broad fallback. | [desk.py Desk.propose](../loop/pw4/desk.py#L221-L257)<br>[__init__.py StudyRecord._worth](../loop/pwd6/__init__.py#L367-L387)<br>[__init__.py StudyRecord.questions](../loop/pwd6/__init__.py#L428-L500)<br>[run.py run](../public/pwd6/run.py#L42-L119) |
| Ask the owner | Dr-CiK, Purchase | Code | The buyer sends one fixed question. The rep sees a tentative plan. Dr-CiK tested questions about individual fields. PWD4 simulated a series owner with supporting documents. PWD6 tested targeted and broad questions with each respondent. It selected fresh accounts, one size and broad fallbacks, with no named disputes. | [prices.py Quote.question](../loop/pw4/prices.py#L52-L59)<br>[run.py conversation](../evaluator/pw4/run.py#L72-L118)<br>[ledger.py Ledger.questions](../loop/ledger.py#L1212-L1293)<br>[listen.py run](../public/pwd4/listen.py#L43-L156)<br>[__init__.py StudyRecord.reply](../loop/pwd6/__init__.py#L506-L622)<br>[public/pwd6/README.md](../public/pwd6/README.md) |
| Field owner | Dr-CiK, Purchase | Simulated person, replies worded by a language model | A script fixes what the simulated rep knows and may disclose. A model words the replies. Ordinary messages can arrive without a question. On Dr-CiK, PWD4's simulated series owner and PWD6's respondents also answered in model-worded replies. | [channel.py content](../company/pw4/channel.py#L32-L45)<br>[channel.py say](../company/pw4/channel.py#L48-L58)<br>[person.py Desk.answer](../public/pwd4/person.py#L39-L44)<br>[contact.py People.exchange](../public/pwd6/contact.py#L45-L78) |
| Order book | Purchase | Data | A booking seen by the cutoff takes priority over a report. A posting also permits a check after close. | [desk.py Desk.observe](../loop/pw4/desk.py#L155-L186)<br>[desk.py Desk.state](../loop/pw4/desk.py#L211-L219) |
| Bid forecast | Purchase | Code | Update the bid probability from the standing report and assumed reliability, or use the booking. The buyer uses this calculation instead of a time-series model. | [desk.py Desk.state](../loop/pw4/desk.py#L211-L219)<br>[prices.py update](../loop/pw4/prices.py#L62-L67) |
| Price a question | Purchase | Code | Compare possible replies, including a stale answer or silence, with keeping, buying, waiting or reserving. Charge both the fee and the interruption. | [prices.py prices](../loop/pw4/prices.py#L70-L101)<br>[prices.py choose](../loop/pw4/prices.py#L104-L111)<br>[desk.py Desk.propose](../loop/pw4/desk.py#L221-L257) |
| Decide | Purchase | Code | Use the slot, deadline and latest eligible state. The earlier move may have reserved capacity or locked the decision already. | [desk.py Desk.propose](../loop/pw4/desk.py#L221-L257)<br>[desk.py Desk.close](../loop/pw4/desk.py#L259-L275) |
| Release | Purchase | Data | Return the quantity to the simulated company. No external order is placed. | [desk.py Desk.close](../loop/pw4/desk.py#L259-L275)<br>[run.py monday](../evaluator/pw4/run.py#L121-L173) |
| Verify report | Purchase | Code | Check the last standing report against the posting, even when the posting came first. | [desk.py Desk.feedback](../loop/pw4/desk.py#L277-L308) |
| Trust and memory | Purchase | Data | Set reliability by a fixed, uncalibrated rule for the next bid. A failed request can block a retry for the same gap. A new date creates a different gap. | [desk.py Desk.feedback](../loop/pw4/desk.py#L277-L308)<br>[needs.py Memory](../loop/pwd5/needs.py#L53-L73)<br>[desk.py Desk.begin](../loop/pw4/desk.py#L133-L153)<br>[desk.py Desk.propose](../loop/pw4/desk.py#L221-L257) |
| Company systems | Simulated company | Data | Translate the generated exports to common tables and build a dated snapshot. | [exports.py publish](../company/exports.py#L189-L226)<br>[sources.py load_tables](../sources.py#L111-L120)<br>[history.py history](../history.py#L78-L189) |
| Read and check | Simulated company | Code | Check each system and compare warehouse sales with posted invoices. The audit produces a status report. Weekly forecasting reads the dated tables independently. | [trust.py reconcile](../trust.py#L38-L123)<br>[trust.py _billing](../trust.py#L11-L35) |
| Weekly forecast | Simulated company | Code | Apply supplied reports to demand or capacity. Carry withdrawals forward after contradictions. The separate annual simulation also received reports directly. | [facts.py as_of](../facts.py#L163-L169)<br>[forecast.py predict](../forecast.py#L280-L314)<br>[replay.py _issue](../replay.py#L62-L66)<br>[outlook.py outlook](../outlook.py#L307-L329)<br>[value.py simulate](../evaluator/value.py#L240-L320) |
| Draft the plan | Simulated company | Code | Use earlier errors for planning allowances. The planner can accept, edit or ignore the proposal. Replay defaults to acceptance when no reviewer is supplied. The separate annual simulation plans at plant and depot level. | [plan.py quantities](../plan.py#L51-L71)<br>[plan.py plan](../plan.py#L74-L98)<br>[plan.py record_action](../plan.py#L105-L164)<br>[replay.py origins](../replay.py#L23-L44)<br>[replay.py settle](../replay.py#L47-L59)<br>[supply.py Company.plan](../supply.py#L240-L290) |
| Dispatch plan | Simulated company | Data | Return the chosen plan for simulated fulfilment and cost accounting. | [plan.py record_action](../plan.py#L105-L164)<br>[scoring.py score](../scoring.py#L30-L101) |
| Paired replay | Simulated company, Purchase | Code | Recompute each forecast and decision. In weekly replay omit an assertion and its revisions while holding other facts fixed. Purchase replay removes the reply thread while keeping the call and its cost. | [replay.py replay_difference](../replay.py#L119-L165)<br>[reference.py matched](../evaluator/pw4/reference.py#L72-L83) |
| Score outcomes | Simulated company, Purchase | Code | Compare weekly costs and absolute errors. The purchase evaluator settles missed sales, write-offs and contact costs. Neither result feeds the buyer. | [scoring.py score](../scoring.py#L30-L101)<br>[replay.py replay_difference](../replay.py#L119-L165)<br>[score.py settle](../evaluator/pw4/score.py#L35-L45)<br>[score.py score_one](../evaluator/pw4/score.py#L115-L157) |

### The purchase demonstration step by step

| Element | Role | Implementation |
| --- | --- | --- |
| Find the gap | Subtracts the spare cases already scheduled, a fixed number in the code, from the possible extra cases in the bid terms. The planner's message is stored, not read. | [desk.py Desk.begin](../loop/pw4/desk.py#L133-L153) |
| Find who knows | Looks up the one stage of the owner directory that reports the missing figure, and that stage's owner for the region. | [prices.py Quote.locate](../loop/pw4/prices.py#L38-L47)<br>[chain.yaml retail](../chain.yaml#L20) |
| Listen | The owner writes as usual. Their assistant files a claim with the quoted words. Code keeps it only if the quote is in the message. | [channel.py file_text](../company/pw4/channel.py#L61-L71)<br>[desk.py Desk.observe](../loop/pw4/desk.py#L155-L186)<br>[desk.py submit](../loop/pw4/desk.py#L51-L117) |
| Weigh a question | Prices asking against keeping, waiting, reserving and buying, after the fee and the interruption. | [desk.py Desk.propose](../loop/pw4/desk.py#L221-L257)<br>[prices.py prices](../loop/pw4/prices.py#L70-L101)<br>[prices.py choose](../loop/pw4/prices.py#L104-L111) |
| Ask the owner | Sends one fixed question about the gap. If the owner replies, the assistant files the answer. | [prices.py Quote.question](../loop/pw4/prices.py#L52-L59)<br>[run.py conversation](../evaluator/pw4/run.py#L72-L118)<br>[channel.py content](../company/pw4/channel.py#L32-L45)<br>[channel.py say](../company/pw4/channel.py#L48-L58) |
| Decide by the deadline | Sets the chance of the extra order from the latest standing report and the owner's assumed reliability, then keeps the scheduled cases or buys the spare batch. | [desk.py Desk.state](../loop/pw4/desk.py#L211-L219)<br>[prices.py update](../loop/pw4/prices.py#L62-L67)<br>[desk.py Desk.close](../loop/pw4/desk.py#L259-L275) |
| Check the order book | Compares the last standing report, if any, with the posting. Agreement sets the owner's assumed reliability by a fixed rule. A correct, timely reply permits a retry. Otherwise a failed call can block one for the same gap. The next bid has a new date. | [desk.py Desk.feedback](../loop/pw4/desk.py#L277-L308)<br>[needs.py Memory](../loop/pwd5/needs.py#L53-L73) |
| The record | Keeps each claim with its quote, sender, sending and receiving times, and the version it replaces. | [desk.py submit](../loop/pw4/desk.py#L51-L117)<br>[desk.py Desk.current](../loop/pw4/desk.py#L188-L209)<br>[__init__.py StudyRecord](../loop/pwd6/__init__.py#L37-L636)<br>[ledger.py Ledger](../loop/ledger.py#L204-L1429) |
| Bid terms | The order, the possible extra cases, the deadline and the owner are inputs. | [worlds.py monday](../evaluator/pw4/worlds.py#L48-L105) |
| Owner directory | Each supply-chain stage lists the figures it reports and an owner per region. | [chain.yaml](../chain.yaml) |
| Sales rep | Simulated: a script decides what the rep knows and may say, and a language model words each reply. | [commitment.py scenario](../company/commitment.py#L92-L193)<br>[channel.py content](../company/pw4/channel.py#L32-L45) |
| The rep's AI assistant | A language model reads one message and files a lead, yes, no or unknown with the exact words. | [channel.py file_text](../company/pw4/channel.py#L61-L71) |
| Supplier slot | Says whether the spare slot is still open. | [desk.py Desk.observe](../loop/pw4/desk.py#L155-L186) |
| Order book | The check reads the next posting, usually the next day. A posting received before the deadline outranks any report and sets the chance. | [desk.py Desk.observe](../loop/pw4/desk.py#L155-L186)<br>[desk.py Desk.state](../loop/pw4/desk.py#L211-L219) |
| Replay without the reply | Prices the decision again with an independent reference planner, on the same messages minus the reply thread, keeping the call and its cost. | [reference.py matched](../evaluator/pw4/reference.py#L72-L83) |
| Settle the costs | Joins the outcome, prices missed sales, write-offs and contact, and compares with records alone. | [score.py settle](../evaluator/pw4/score.py#L35-L45)<br>[score.py score_one](../evaluator/pw4/score.py#L115-L157) |
<!-- loop mapping: end -->

## Systems

**What it does.** A discrepancy between systems can explain a forecast miss before anyone has to read a message. [Adapters](../sources.py) translate the fictional company's exports into common tables. [Reconciliation](../trust.py) checks daily figures against each system's control totals, then compares sold loads with posted invoices by dispatch day.

**What testing showed.** In the [East warehouse example](data-tour.md#one-warehouse-sale-has-no-customer), 157 cases left as sales and only 115 appeared on invoices. The other 42 went to another depot. These are checks on generated files. The purchase demonstration starts from a prepared order and does not run reconciliation.

## Gap

**What it does.** On a time series, [backtests](../loop/detect.py) score earlier forecast errors. A need card names the series and window, asks for upcoming changes or an explanation of an earlier miss, and supplies search terms. In the simulated company, an [owner directory](../chain.yaml) links each figure to a supply-chain stage and a regional owner.

**What testing showed.** In the purchase demonstration, 100 cases are firm for Thursday, 110 are scheduled and another 40 are possible, which leaves 30 exposed. The [lookup](../loop/pw4/prices.py#L38-L59) maps `orders.cases` for the South region to the rep `rep_se`. The directory supplies that relationship. Finding an unknown cause, or choosing among several colleagues, would be a harder test.

## Filing

**What it does.** The earlier [document listener](loop-core.md#how-the-listener-decides) turns a gap into a search across a shared collection. It shortlists up to 18 texts, reads them in batches and looks for claims that agree across sources. This is the version behind the 31.4% recovery in development.

In the later design the loop publishes a [write tool and need card](../loop/form.py#L169-L253). A person's assistant files one claim at a time with the original words, subject, timing, quantity and status. The application running the assistant supplies the sender's identity. [Time](../loop/when.py), [period](../loop/pwd5/periods.py) and [amount](../loop/amount.py) readers convert the quoted words to intervals and quantities, and an ambiguous date can stay unresolved.

**What testing showed.** [Recorded model calls](../public/pwd4/assistant.py) simulated the assistant. In the purchase demonstration a [narrower form](../company/pw4/channel.py) asks for a lead, yes, no or unknown, plus a quote and any positive amount, because the thread already identifies the product, customer and date. A later reader still [mistook a pause in measurement for zero traffic](../public/pwd6/README.md#audit-one-harm): checking that words occur in a source cannot establish what they mean.

## Record

**What it does.** The [strict record](../loop/pwd6/__init__.py#L37-L314) makes three decisions.

1. **Retain.** Log the attempt, quote, document, claimed observer, publication and receipt times, fields and reason. A lead, a hint that is not yet supported, can stay useful even if the forecast does not change.
2. **Support.** Group compatible versions and keep the sources behind each material field. [Count sources that share an observer, copies and repeated quotes as one source](../loop/pwd6/evidence.py#L135-L159). An unresolved rival can block the change. The host supplies identity and authority, and the studies do not establish that sources really are independent.
3. **Act.** Require two qualifying origins, or a first-hand source with authority over that field. Whether a source is first-hand and verified is a flag the host supplies, and the record cannot check it. A [reply](../loop/pwd6/__init__.py#L506-L637) can fill a field or settle a named dispute.

**What testing showed.** In [development](findings.md#source-checks), requiring two independent sources stopped every change. The single dated first-hand route let through one change, and it was wrong. The purchase demonstration ran once with the strict record and once with the earlier, permissive one. Its [adapter](../loop/pw4/desk.py#L51-L119) marks every message as first-hand and verified, so the two records made the same purchases, which says little about how they settle competing accounts.

## Question

**What it does.** A decision has a deadline and a price for being wrong. The loop estimates the best action after each reply it could observe, averages those returns, including silence, and subtracts the best return without asking and the full cost of contact. True and stale confirmations count together if they look alike. [The price calculation](../loop/pw4/prices.py#L70-L111) also considers waiting or reserving capacity.

**What testing showed.** On the [first Monday](../evaluator/pw4/results/trace/on-time.jsonl), Torin's lead raises the assumed probability of getting the order from 10% to 50%. At 10:15 the expected benefit of calling just covers the fee and interruption, with 0.0236 of one case's sale price to spare. In the [primary demonstration](findings.md#purchase-demonstration), the loop proposed 79 calls, held back 41 and made 38. The ordinary buyer always asked a broad question and made 96 calls. The loop cost 23.30 more. The policies differed in eligibility, wording and how they used earlier answers.

On the [Dr-CiK development test](findings.md#asking), with the filings held fixed and a colleague limited to the listener's documents, targeting lost once and tied 132 times against a broad question. Asking an owner for a [private explanation of a past miss](limitations.md#asking-the-owner-of-a-gap) remains untested.

## Decision

**What it does.** On Dr-CiK, the [supplied-context forecast](public-data.md#from-quotes-to-forecasts) starts with TimesFM, a pretrained forecasting model. A reader proposes an effect linked to evidence, and [code checks the references and applies the change](../effects.py) to the affected parts of the forecast. [GIFT-Eval-CTX](../public/gift.py) supplies numerical effects directly.

The buyer in the purchase demonstration uses a [different forecast](../loop/pw4/desk.py#L211-L275). A booking in the routine order book takes precedence over any lead or report. Otherwise a lead sets a prior probability and an accepted report can update it. The buyer assumes that Torin is right 78% of the time whether the shop awards the order or cancels it, so after the lead's even odds a yes raises the [estimated chance of an award](../loop/pw4/prices.py#L62-L67) to 78%. With 40 extra cases or none, buying one more lot adds 7.80 on an award and loses 22.20 on a cancellation, so the buyer buys above 74%. It compares keeping, buying, asking, waiting and reserving, including combinations.

**What testing showed.** Applying supplied context [cut forecast error](findings.md#supplied-context) in both development tests. In the purchase demonstration all three buyers reserved the same [six contested slots](loop-demo.md#how-to-reproduce-the-choices), so the cases cannot establish the value of reservation.

## Feedback

**What the evaluator checks.** Three replays answer different questions.

* **Did the filing matter?** [Without the routine filings](../evaluator/pw4/results/summary.json#L973) on the on-time branch, the buyer's estimate stays at 10%, it never calls and keeps 110 cases on both Mondays.
* **Did the reply matter?** The [paired replay](../evaluator/pw4/reference.py#L72-L83) keeps the contact cost and removes only the reply thread. In the [primary demonstration](loop-demo.md#what-changed-the-bill) the loop's calls changed 15 purchases, nine for the better and six for the worse.
* **Did last week matter?** On the [second Monday](../evaluator/pw4/results/trace/on-time.jsonl#L16-L30) the buyer who remembers Torin's confirmation calls and orders 140. Starting fresh, it keeps 110. Across all the chosen second Mondays, carrying trust forward cost 22.45 more than resetting it in a [follow-up comparison](loop-demo.md#what-each-desk-actually-receives).

**What the buyer uses next time.** The buyer [checks the last accepted report](../loop/pw4/desk.py#L277-L307) against the order book, even if the posting came first. That check alone sets assumed reliability to 86% on agreement or 68% on disagreement. The buyer has no access to the evaluator's comparisons. A failed request [can block a retry](../loop/pwd5/needs.py#L45-L73) for the same gap.

## On top of a company's systems

TacitCast is designed to sit beside the systems a company already runs. It reads from them and leaves the decision with the planner. The table says where each attachment point lives in this repository and how far it was tested.

| Where it attaches | What the loop needs from the company | What exists here | How far it was tested |
| --- | --- | --- | --- |
| Systems of record, such as orders, invoices, dispatch and stock | Read-only exports and each system's own control totals | [Adapters](../sources.py) and [reconciliation](../trust.py) over the simulated company's exports | Generated files only |
| The forecast and the decision it feeds | A base forecast, the deadline, and the cost of each kind of mistake | [TimesFM](public-data.md#from-quotes-to-forecasts) for Dr-CiK, [Chronos-2](public-data.md#structured-context-without-extraction) for the full GIFT comparison and [the buyer's terms](../loop/pw4/prices.py) in the purchase | Benchmarks and chosen purchase cases |
| People, through their own AI assistants | An assistant that can call a tool, and a sender identity the host can vouch for | The [write tool and need card](../loop/form.py#L169-L253) and the [purchase form](../company/pw4/channel.py) | Models stood in for assistants and people |
| The shared record | A store that keeps versions, and a rule for who may read it | [StudyRecord](../loop/pwd6/__init__.py#L37-L314) and a [read-only Model Context Protocol server](../company/pw4/record.py) over standard input | [Read two fixed snapshots](running.md#read-the-record) without access control. [Tests](../tests/test_pw4.py) cover reads, unknown resources and denied writes. |
| Outcomes | The next routine posting, to compare with the last report | The [feedback rule](../loop/pw4/desk.py#L277-L307) | Two consecutive decisions in the demonstration |

Three boundaries are part of the design.

* **Assistants choose what to file.** From the write-tool design onward, [the loop's own code calls no language model](loop-core.md#how-the-pwd4-loop-works). The permissive record receives only the filed claim with its quoted words. The strict record is also handed the text of the message a claim was filed from, so that it can check the quote. In the message tests the simulated assistant [filed 10 of 85 planted personal remarks](limitations.md#people-and-the-purchase-demonstration).
* **Text changes an input, and code makes the decision.** A report can move a probability or add an effect to a forecast. The buying arithmetic stays explicit, with [no direct model override](loop-demo.md#design-sources-and-limits).
* **The decision runs apart from the evidence about outcomes.** The purchase [worker](../company/pw4/worker.py) receives dated messages, their filings and public terms, and rejects file and network access after its imports. This is a tested process boundary for this code, not a general sandbox.

[Deployment limits](limitations.md#people-and-the-purchase-demonstration) cover consent, privacy, sender identity and the cost of contact.

## Related work

| Prior work | What it tests | A question it leaves open for the buyer in the purchase demonstration |
| --- | --- | --- |
| [CastClaw](https://arxiv.org/html/2608.30976v2) | Interactive forecasting with user input, constraints and a record of revisions | Which unsolicited observation merits interrupting its author? |
| [AdaCast](https://arxiv.org/abs/2612.01737) | Choosing, verifying and stopping over features, rules and past reasoning | Will another person's answer arrive before the order binds? |
| [CastWorld](https://arxiv.org/html/2611.15262v3) | Gathering evidence with tools, revising and selecting forecast versions | How much does an extra question add after routine disclosures? |
| [CastFSR](https://arxiv.org/abs/2608.03031) | A numerical starting forecast, retrieved context and consistency checks | Who can correct a disputed field and what if their report is stale? |
| [Ask2Decide](https://arxiv.org/html/2611.13015v2) | Missing facts that change a plan, including human responses | How much can a buyer infer from an objection without a quantity? |
| [DIVA](https://arxiv.org/html/2610.32181v2#S3.SS3) | The expected decision value of a check and when to stop | How often would a stale confirmation turn a worthwhile call into a loss? |

These are comparisons of designs, not of results. TacitCast poses the questions in the last column and does not settle them. The supplied-context tests here apply effects with code. Other work lets a model use supplied context by [forecasting directly from a prompt](https://github.com/ServiceNow/context-is-key-forecasting/blob/main/cik_benchmark/baselines/direct_prompt.py), by [revising a forecast](https://arxiv.org/abs/2612.09949) or by [calling tools, as MoiraiAgent does](https://github.com/SalesforceAIResearch/uni2ts/tree/main/project/moirai-agent).

**Where next.** The [study archive](archive.md) records how retrieval trials led to quoted filings, how stricter checks reduced coverage and why the annual simulation gave way to a single purchase. The [corrections](errata.md) say which versions of each reader were measured and which were repaired afterwards.
