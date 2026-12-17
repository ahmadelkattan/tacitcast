# TacitCast

**Bringing what people know into business forecasts, when it's worth getting.**

<picture>
  <source media="(max-width: 720px) and (prefers-color-scheme: dark)" srcset="tacitcast/site/figures/overview-narrow-dark.svg">
  <source media="(max-width: 720px)" srcset="tacitcast/site/figures/overview-narrow.svg">
  <source media="(prefers-color-scheme: dark)" srcset="tacitcast/docs/overview-dark.svg">
  <img src="tacitcast/docs/overview.svg" width="1040" alt="The TacitCast loop. 1 A person requests work. 2 The loop reads and checks the systems, 3 forecasts and 4 decides, and the decision goes back to the person. Round the claim record it 5 scores past forecasts, 6 reviews the misses with a language model, 7 names the need and who knows it, 8 listens to that person's assistant or asks, 9 reads and keeps the claim, and 10 applies it to the forecast. What the record leaves unresolved names the next need. Some results go straight back to the forecast and plan without the review. The evaluator stays outside.">
</picture>

*The TacitCast loop.* Steps 1 to 4 turn a request into a decision. Steps 5 to 10 run round the claim record: the loop scores past forecasts, a language model helps judge which misses need context, and the loop looks up who knows, listens or asks, and applies the claim to the next forecast. The people and assistants were simulated. Separate studies tested different parts, and no study ran the whole loop.

**[Watch one recorded purchase](https://ahmadelkattan.github.io/tacitcast/)** · [Findings](tacitcast/docs/findings.md) · [Architecture](tacitcast/docs/architecture.md) · [Limitations](tacitcast/docs/limitations.md)

Tacit knowledge is what people in a company know that its systems don't record.

[Published methods](tacitcast/docs/findings.md#supplied-context) can improve forecasts when someone hands them the right context. A sales rep's message, for example, has to reach the forecast for the right product, shop and week. This research starts from the premise that most businesses have no one whose job is to prepare that context.

TacitCast is an experimental forecasting loop for businesses without a data team. It reads what people already write and checks where each claim came from. When a specific gap remains, it weighs the likely value of asking the person responsible against the cost of interrupting them. Afterwards it replays decisions with and without individual reports to see what each one changed.

**Can a loop get the context a forecast needs from what people already know, without anyone preparing it, and when is each piece worth getting?**

## How the loop works

Listening is the main source of context. The loop turns to a question when a gap remains and the answer could still change a decision. On the Dr-CiK forecasting benchmark, a language model reads documents and proposes quoted changes, and code checks the quotes and applies supported changes to a TimesFM 2.5 forecast. In the purchase demonstration the buyer's own code calls no language model.

### Follow one purchase

In the [purchase demonstration](tacitcast/docs/loop-demo.md#follow-one-order-across-two-mondays), the purchase loop ran end to end over two Mondays at a fictional juice company. The [demo page](https://ahmadelkattan.github.io/tacitcast/) replays it step by step.

1. **[Check the size of the gap.](tacitcast/loop/pw4/desk.py#L133-L153)** The buyer has 110 cases of orange juice coming on Thursday and 100 already sold. A shop may take another 40. That would leave the buyer 30 short. The deadline to buy one more batch of 30 is Monday at 16:00.

2. **[Listen to what people already write.](tacitcast/company/pw4/channel.py#L61-L71)** On Monday at 10:00 a message arrives from Torin, the sales rep. “S01 may add a breakfast run. I’m checking who gets the juice.” His simulated AI assistant files the words “breakfast run” as a lead.

3. **[Keep the source and the dates.](tacitcast/loop/pw4/desk.py#L155-L209)** The record links the quote to Torin and the order. It keeps both the time sent and the time received. The lead raises the assumed chance of winning the order from 10% to 50%. The quantity is still open.

4. **[Ask only about the gap.](tacitcast/loop/pw4/desk.py#L221-L257)** The order book won't update until Tuesday. At 10:15 the loop [weighs a call](tacitcast/loop/pw4/prices.py#L70-L111) against waiting, reserving capacity or deciding now. The expected benefit barely covers the cost. The directory names Torin as the owner. The buyer asks, “How many cases are ours alone, still firm?”

5. **[Decide before the deadline.](tacitcast/loop/pw4/desk.py#L259-L275)** At 11:15 Torin says all 40 are ours. The buyer assumes Torin is right 78% of the time, so a yes takes the chance of winning from 50% to 78%. That clears the 74% buying threshold. At 16:00 the buyer commits to 140 cases.

6. **[Check the outcome and carry it forward.](tacitcast/loop/pw4/desk.py#L277-L307)** Tuesday's order book confirms the 40. All 140 sell on Thursday. The next Monday the buyer gives Torin's word more weight. Across all the chosen second Mondays, carrying trust forward cost 22.45 more than resetting it.

[Without the assistant's notes from routine messages](tacitcast/evaluator/pw4/results/summary.json#L973), the loop makes no call on either Monday. Both orders stay at 110. [The architecture](tacitcast/docs/architecture.md) maps every step to its code.

## What the tests found

**How much of the gain from prepared context can the loop recover on its own?** Start with a forecast based on history alone. Measure how far error falls when someone supplies the right evidence. Then see how much of that drop listening achieves on the same tasks. Count questions and forecasts harmed alongside the gain.

In short: with no questions asked, listening recovered about a third of the gain that prepared context gives, on development tasks; a later check on locked tasks was not conclusive. Asking paid when the answer was timely and right, and a stale yes cost about three times as much.

### Listening without asking

**Listening recovered 31.4% of the gain with zero questions** in [five-fold cross-validation on 199 development tasks](tacitcast/docs/findings.md#listening). Dr-CiK is a forecasting benchmark that mixes useful documents with look-alikes. The listener searched a shared collection without being told which documents to use. Development means the data also shaped the method. Compared with history alone, **45 forecasts improved, 15 got worse and 139 stayed the same**. Average error fell by 0.0234 (95% interval 0.0055 to 0.0420).

A later listener had an easier search within each task's own documents. On 66 **locked** tasks it helped 15 forecasts and harmed 13. Estimated recovery was 41.6% (95% interval −52% to +84%), so a gain was not confirmed. These tasks were set aside before that study wrote its rules, though earlier studies had scored them.

<picture>
  <source media="(max-width: 720px) and (prefers-color-scheme: dark)" srcset="tacitcast/site/figures/recovery-narrow-dark.svg">
  <source media="(max-width: 720px)" srcset="tacitcast/site/figures/recovery-narrow.svg">
  <source media="(prefers-color-scheme: dark)" srcset="tacitcast/docs/recovery-dark.svg">
  <img src="tacitcast/docs/recovery.svg" width="1040" alt="Error with history alone, with listening and with the right evidence handed over, for the development result and the locked result on Dr-CiK tasks. Lower is better. The share of the gain that listening recovered is shaded; the locked share is marked as not confirmed.">
</picture>

*Error with history alone, with listening and with the right evidence handed over. Lower is better. The shaded share is what listening recovered; the locked share is not confirmed.*

[Strict source checks](tacitcast/docs/findings.md#source-checks) need dates and a reason to trust the sender. In a separate development test, requiring two independent sources left all 133 forecasts unchanged. Accepting a single dated report from an authorised source changed one forecast and made it worse.

### Applying context once someone has found it

Prepared context sets the loop's target. On [99 Dr-CiK tasks held out for one study](tacitcast/docs/findings.md#supplied-context), supplied evidence cut TimesFM's error from 0.295 to 0.214 (95% interval for the drop, 0.040 to 0.122).

## Both sides of asking

In the [demonstration on 48 chosen pairs of Mondays](tacitcast/docs/findings.md#purchase-demonstration), three buyers saw the same routine messages and bookings. The buyer using *records alone* never called. The *ordinary* buyer always asked broadly. The loop could skip its specific question. One unit equals a case's sale price; the JSON and CSV files use hundredths.

When every call brought the correct quantity on time, always asking gained **310.20** over records alone. The loop gained **199.85** with 43 calls. In the primary setting Torin's information could be stale, replies could be late or missing and he could withhold a correction. There records alone cost least.

```text
Primary, 96 decisions | ordinary -49.20 (96 calls) | loop -72.50 (38 calls)
```

A wrong yes costs about three times what a right yes earns. The ordinary buyer's calls changed 11 purchases for the better and 5 for the worse, and the loop's 9 and 6. The loop made 60% fewer calls and finished 23.30 behind, about the loss on one wasted batch. When the rep understood a broad question, the ordinary buyer fell to −85.80 and the loop finished 13.30 ahead. It was never the best of the three buyers in the [four settings](tacitcast/docs/loop-demo.md#case-construction-and-sensitivities).

<picture>
  <source media="(max-width: 720px) and (prefers-color-scheme: dark)" srcset="tacitcast/site/figures/asking-narrow-dark.svg">
  <source media="(max-width: 720px)" srcset="tacitcast/site/figures/asking-narrow.svg">
  <source media="(prefers-color-scheme: dark)" srcset="tacitcast/docs/asking-dark.svg">
  <img src="tacitcast/docs/asking.svg" width="1040" alt="Net against records alone, and calls made, for the buyer who always asks and for the loop, in all four purchase settings. Both trail records alone wherever the rep may withhold a correction, and both lead when every call brings the correct allocation on time.">
</picture>

*Net against records alone, and calls made, in all four settings. Positive means lower cost than records alone.*

On the benchmark, a [required question on each of 133 development tasks](tacitcast/docs/findings.md#asking) added little. The simulated colleague had only documents the listener could read. Switching from broad to targeted questions where possible made one forecast worse and tied on 132. Asking the owner [what happened and whether it will repeat](tacitcast/docs/limitations.md#next-work) remains untested.

**The author's reading.** Context is most useful when it can arrive before a decision closes, the source is reliable enough for the cost of a mistake and spare stock cannot cover the miss.

## Try it in five minutes

With [uv](https://docs.astral.sh/uv/) installed, run both versions of the order from a clone. The first run may download Python and two packages. The [replay](tacitcast/docs/running.md#five-minute-replay-follow-one-order) works offline without keys, model weights or benchmark data.

```sh
uv run --python 3.13 demo.py
uv run --python 3.13 demo.py --branch stale
```

Compare the first Thursday in each run. A timely, correct yes earns **7.55** over records alone after contact costs. In the second run, the same words arrive on time but the order has fallen through, and the yes costs **22.45**, a separate result from the total in step 6. [Run and verify](tacitcast/docs/running.md) covers the tests, figures and historical replays.

## Limitations

TacitCast has had no live company trial. People and assistants were simulated. Benchmark documents can describe the outcome itself. No unseen human-written task was scored, because the benchmark withholds their outcomes. The purchase cases, prices and the rep's reliability were chosen by the author, so the totals cannot tell a business how often to call. In the simulated company, supplying every report free showed [no annual saving](tacitcast/docs/findings.md#annual-cost): −0.11% (95% interval about −1.8% to +1.6%), with no loop in that comparison.

[Limitations and next work](tacitcast/docs/limitations.md) · [Study archive](tacitcast/docs/archive.md) · [Claim sources](tacitcast/docs/claims.md) · [Corrections](tacitcast/docs/errata.md)

[Original code and documentation (MIT)](LICENSE) · [Separate terms for data, recordings, models and fonts](tacitcast/docs/attribution.md)

This is Ahmad ElKattan's independent research. It explores questions he also works on at a company he co-founded. The code and results here describe this research alone.
