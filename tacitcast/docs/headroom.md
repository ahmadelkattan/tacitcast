# A better forecast where the events are, and no saving shown

> **Archive · PW2d.** The [selected one-order demonstration](headroom-pw2e.md)
> now uses the recorded three-day lead at a daily cutoff. The four-week buyer
> below remains an archived sensitivity. Its original capacity calculation
> included ten weeks of warm-up in the first 364 days. The replay preserves
> it explicitly. New plant cases use completed records through the starting
> close, 294 days at the normal warm-up. No annual result has been rescored
> under the new calibration.

This is the third and last attempt to show that what people know lowers a company's costs. The company is fictional: a juice and snack maker with one plant, four depots and sixty shops. **By the registered test (fixed in this repository before the run, with no outside registration), no saving is shown.** The test was **underpowered for a 1% effect**.

Two companies were compared over 16 development years. One hears every report, as its people would say it. The other is run by a planner, Sela, who hears only the two reports she already gets. Both use the same plain forecasting rule and the same tuned buffers of stock. The first cost 0.11% more. The bar was a saving of 1%. Three gates were set in advance: cost (a saving of at least 1%), accuracy (lower forecast error during and in the four weeks after events) and specificity (inert items move nothing).

<!-- pw2d-decision -->
**NOT MET** · Cost fail · During pass · After pass · Specificity pass.

With every report as people would say it, the company cost **1,606** a year against the comparator's **1,604**. The mean paired saving was **-1.8 (-0.11%)** over 16 development years, with 14 years won and 2 lost. The 95% paired interval was -28.8 to +25.2 (two-sided p = 0.890). The bar was +16.0 (1%). Perfect dates and scopes saved +1.1 (+0.07%, p = 0.924). Knowing every order in advance saved +104.5 (+6.52%) at the same buffers, so every report together reached -2% of that.

One-week store error inside event scopes, during events: 0.8346 with every report, 0.8770 for the same rule with none and 0.9221 for the released Calendar rule. In the four weeks after: 0.8362, 0.8509 and 0.8697. Both comparisons must hold in a phase for it to pass. The comparator, with Sela's two reports, scored 0.8413 and 0.8439.

The week's miss for each depot and product an event touches, as a share of its cases: during events 12.23% with every report, 12.37% for the comparator and 12.40% with none. After: 12.29%, 12.42% and 12.45%.
<!-- /pw2d-decision -->

**How small the bill is.** One unit is the price of one case. The comparator's whole charged cost, 1,604 units a year, is 0.11% of the 1.47 million cases the shops order. The bar is 16 units, which is the margin on 62 cases. Two thirds of the cost stays even when every order is known in advance and the buffers are tuned for that.

What the numbers show:

- **The test was underpowered for a 1% effect.** The interval runs from 1.8% dearer to 1.6% cheaper. At the observed standard error, the threshold for significance was 1.7% of cost. At a true saving of 1% it would pass about one time in five.
- **Forecast gains concentrated around affected stores and products.** Inside the events' own shops, products and weeks, one-week error is 0.835 during events and 0.836 in the four weeks after, against the comparator's 0.841 and 0.844. Those cells are 5% of all that are scored. Over every shop and product the error is 0.7771 against 0.7777. The after-event check failed in both earlier attempts and passes here. That was known before the cost run, because the rule that passes it was chosen on these years.
- **After South the forecast with reports sits further under orders.** South is the largest event: a rival runs out and shoppers buy this company's juice for a month. For 22 weeks afterwards its lift stays in the comparator's level. Taking it out is right about South. But the plain rule reads under orders through those months, and the left-over lift had been offsetting part of that. Five weeks ahead the forecast with reports is 0.8% under orders, and the comparator's 0.5%.
- **Reports cut stock a little in every year and lost many sales in one.** Financing falls by 15.6 a year, in all 16 years. Lost sales rise by 16.4 a year: 223 in year 12011 and 2.6 a year in the other fifteen. Fourteen years were cheaper and two dearer, and the median year saves 0.5%. How often a year like 12011 comes cannot be learned from sixteen.
- **Stock already does the job.** With no reports at all the tuned company loses 0.04% of the cases ordered. South's report saves nothing while South lasts, in any of the 16 years. Knowing every order in advance would save 6.5% at the same buffers. The eight events together move 0.3% of the year's orders.
- **The sign depends on the plain rule underneath, and that rule was picked by a margin these years cannot resolve.** With a four-week mean as the base, reports save 1.4% and the interval stays above zero. With the blend they save nothing. Before any report the blend costs 26.7 a year less than the four-week mean, with a paired interval of −10 to +64. A rule committed first made the blend the base.
- **One answer matters, and only on one set of terms: when South ends.** To a company that already uses South's report and buys materials four weeks ahead, the end date is worth 18 a year, 1.1% of cost. At a two-week lead it is worth 13, with an interval from −8 to +34. At one week it is worth nothing. The simulated company's own records show materials arriving three days after they are ordered. And the whole report, end date included, is worth nothing against a planner who never heard of South.
- **This is a ceiling on reporting, and not on what the reports could be worth.** Everyone reports the moment they know, nothing is misheard and asking is free. But the forecaster uses a report in one fixed way. Used only around South, the same reports are worth +3.9 a year, with an interval of −1.6 to +9.4. That is a quarter of the bar.

No loop ran and no message was read. The record is in four amendments to [the evaluation plan](evaluation-plan.md), each committed before the run it governs:

- [D](evaluation-plan.md#amendment-d--14-december-2026--notice-time-a-stronger-base-and-a-plant-that-responds) fixed the notice-time table and its predictions before anything ran.
- [E](evaluation-plan.md#amendment-e--14-december-2026--the-reviewed-setup-the-base-the-candidates-and-the-one-line-that-decides) fixed the setup, the base and the one line that decides before any report was costed. It said a miss was expected, and why.
- [F](evaluation-plan.md#amendment-f--15-december-2026--after-the-first-run-the-verdict-stands-two-rows-are-corrected-three-readings-are-added) records the first run, the single-answer rows corrected after it and three readings added.
- [G](evaluation-plan.md?plain=1#L461) narrows the recommendation on South's end date and records the additional checks in the replay command.

All three runs gave the same deciding line: −1.8 a year (−0.11%).

[Three attempts](#three-attempts-side-by-side) · [Notice time](#who-knows-what-and-when-the-orders-show-it) · [The base](#the-base) · [Recovery](#recovery-after-events) · [Candidates](#every-candidate) · [The forecast](#where-the-forecast-is-better-and-where-it-is-not) · [Year by year](#year-by-year) · [Single answers](#one-answer-at-a-time) · [Robustness](#robustness) · [How it was built](#design-of-the-third-annual-comparison) · [Phone moment](#the-phone-moment-and-the-opening-line) · [Limits](#limits) · [Reproduce](#reproduce)

## How to read this page

- **Perfect as said** is "every report as people would say it". The forecaster gets each report on the day its speaker knows, with the dates and shops the speaker would state.
- **Perfect oracle** is "perfect dates and scopes". The forecaster gets the true ones on the same day.
- **Neither gives a size.** The forecaster reads every size from the orders, and uses a report only once the orders have moved more than 5% its way. The refit and the offer are the exceptions: they are dated ahead, and are applied before any order can confirm them.
- **The comparator** is the same rule with the two reports the planner, Sela, already hears: the refit and the offer.
- **A ledger** is the set of reports one forecaster holds.
- **The buffers** are the five amounts of spare stock a planner chooses: a depot buffer for chilled products and one for ambient, days of cover at the plant for each, and weeks of cover for materials.
- **A kit** is one case's worth of one material. Every case takes two: an ingredient kit and a packaging kit.
- **The plant has three lines:** Fill A makes chilled juice, Fill B ambient juice, and Pack snacks.
- **Cost** is lost sales at 0.26 a case, write-offs at 0.74, and the financing of finished stock and materials at 7.37% a year, over the 52 weeks from 30 December 2024.
- **Seed 1731** is the tour year that the [data tour](data-tour.md) walks through. It is shown apart and is not one of the 16. The 16 development years are labelled by their seeds, 12001 to 12016.
- **The sealed years** are a second panel set aside before any scoring and committed by its hash. Nothing here has opened them, and Amendment I retired them unopened.
- **The question screen** is the list of answers worth asking a person for.
- **One line decides.** The cost test on Perfect as said against the comparator, at the base's buffers, is the only verdict; every other table is a reading of the same runs.

The eight events, all in 2025. Each year draws its own dates, shops and sizes inside these ranges, which were fixed with their sources before any scoring.

| Event | What happens | When | Peak change where it applies |
|---|---|---|---|
| South | A rival supplier's juice is out of stock in 10 to 15 South shops, and shoppers buy this company's instead. | From about 12 March, for 16 to 32 days | +12 to +34% |
| Refit | One East shop closes for a planned refit and takes no orders. It can reopen up to ten days late. | From about 2 June, for 6 to 14 planned days | −100% |
| Hotel | A block of holiday flats takes no guests for the summer, and three or four West shops lose their visitors. | From about 20 June, for 7 to 11 weeks | −10 to −25% |
| Shelf | One South shop gives chilled juice fewer facings, for good. | From about 11 September | −3 to −10% |
| Cooler | One East shop puts in a second chilled cabinet, for good. | From about 4 October | +4 to +18% |
| Fridge | One North shop's display fridge is out of service, with a small cabinet left. | From about 20 February, for 4 to 10 days | −40 to −80% |
| Offer | One North shop runs its own display offer on two or three juices. | From about 18 August, for 8 to 16 days | +20 to +60% |
| Kiosks | Road works fence off the footpath by two to four West kiosks. | From about 16 July, for 10 to 24 days | −10 to −25% |

The tables call the refit "renovation" and the offer "promotion".

## Three attempts, side by side

All three use the same fictional company, the same eight events, the same people and messages, and the same 16 development years. The bar never moved: a mean paired saving of at least 1% of the comparator's annual cost, with a two-sided p under .05.

<!-- pw2d-attempts -->
| Attempt and decision | Comparator | Comparator cost a year | Perfect as said saves | 95% interval | p | Years won, of 16 | Perfect oracle | Cost · during · after · specificity |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| PW2b · weekly depot dispatch, stock reset each week | Planner (the worker with her two reports) | 819,908 | +2,705 (+0.33%) | +486 to +4,923 | 0.020 | 11 | +0.40% | fail · pass · fail · pass |
| PW2c · daily depot targets, stock carried, plant on its historical path | Planner (the worker with her two reports) | 42,795 | -101 (-0.24%) | -246 to +44 | 0.159 | 4 | -0.24% | fail · pass · fail · pass |
| PW2d · depots, plant schedule and purchasing on one forecast | Blend rule, buffers tuned, with her two reports | 1,603.9 | -1.8 (-0.11%) | -28.8 to +25.2 | 0.890 | 14 | +0.07% | fail · pass · pass · pass |
<!-- /pw2d-attempts -->

PW2b priced a missed case and a leftover case in its own units, so its costs cannot be set against the other two. PW2c and PW2d share one set of prices. The record of the first two attempts is in [headroom-pw2c.md](headroom-pw2c.md).

What changed from PW2c, and what each change did:

| Change | Effect |
|---|---|
| Every policy runs its own plant and buys its own materials. PW2c's production followed the historical path. | PW2c's daily comparator missed 46,443 cases a year and wrote off 39,094. This base, with no reports, misses 611 and writes off 9. |
| Every policy starts ten weeks before the charged year. | Without the lead-in the year with no reports costs 3,587.7, because every policy pays for stock the historical plant left behind. With it the year costs 1,604.5. |
| Four plain rules compete, each corrected for reading low, each with tuned buffers. The cheapest is the base. | With no reports the blend costs 1,604.5. Calendar costs 4.0% more. The released Calendar rule, which reads 5% low, costs 4.9% more. With the buffers left where the search started the year costs 5,334.5. |
| A reported week is rescaled to normal, where PW2c left it out. | With every report, error in the four weeks after an event is 0.8362. Leaving reported weeks out gives 0.8490, and no reports 0.8509. The after-event gate passes for the first time. On cost the two rules cannot be told apart: every report saves 5.0 a year with reported weeks left out and −1.8 with them rescaled. |

The comparator's annual cost fell from 42,795 to 1,604. In PW2c every policy ran on the historical production path, and on that path they cost between 31,044 and 59,177 a year. That is why 1% is now 16 units and not 428.

## Who knows what, and when the orders show it

A report can pay only if it reaches a decision before the orders would have told it the same thing. This table was committed in [Amendment D](evaluation-plan.md#notice-time) before anything ran. It uses the orders and the knowledge records, and no forecast, plan or cost. Each cell is the median over the 16 development years, with the lowest and highest in brackets. Days count from the true start. rep_se is the South and East rep (Torin), rep_nw the North and West rep; the percentage is the chance they say it unprompted.

<!-- pw2d-notice -->
| Event | Cases | Of the year | First to know, volunteers | Knows (days from start) | Planner knows | Orders show onset, years shown | Onset gap | Stated end error | Orders show end (days after), years shown | End gap | Known before true end |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fridge | -54 | -0.004% | rep_nw, 0% | +0 (+0 to +0) | never | +3 (+2 to +4), 7/16 | +3 (+2 to +4) | +0 (-2 to +3) | +4 (+2 to +7), 7/16 | +11 (+8 to +15) | +6 (+3 to +9) |
| south | +3,003 | +0.204% | rep_se, 0% | +2 (+1 to +5) | never | +3 (+1 to +16), 16/16 | +1 (-3 to +14) | +2 (-5 to +7) | +2 (+1 to +27), 16/16 | +22 (+17 to +54) | +20 (+14 to +27) |
| renovation | -720 | -0.049% | rep_se, 68% | -10 (-10 to -10) | -4 (-4 to -4) | +0 (+0 to +0), 16/16 | +10 (+10 to +10) | -7 (-10 to +0) | +1 (+1 to +4), 16/16 | +27 (+18 to +33) | +26 (+15 to +32) |
| hotel | -597 | -0.040% | rep_nw, 62% | +10 (+4 to +12) | never | +25 (+16 to +37), 3/16 | +16 (+4 to +27) | -4 (-7 to +7) | +15 (+8 to +28), 3/16 | +69 (+59 to +81) | +45 (+38 to +66) |
| kiosks | -50 | -0.003% | rep_nw, 0% | +1 (+1 to +1) | never | +10 (+2 to +19), 5/16 | +9 (+1 to +18) | +0 (-2 to +1) | +10 (+3 to +16), 5/16 | +23 (+21 to +38) | +18 (+8 to +22) |
| promotion | +54 | +0.004% | rep_nw, 52% | -5 (-5 to -5) | -2 (-2 to -2) | +4 (+0 to +11), 7/16 | +9 (+5 to +16) | -2 (-2 to -2) | +7 (+1 to +15), 6/16 | +22 (+13 to +29) | +16 (+12 to +19) |
| shelf | -165 | -0.011% | rep_se, 57% | +14 (+10 to +18) | never | +92 (+92 to +92), 1/16 | +77 (+77 to +77) | never | never, 0/16 | never | never |
| cooler | +71 | +0.005% | rep_se, 64% | -3 (-3 to -3) | never | +44 (+2 to +87), 12/16 | +46 (+5 to +90) | never | never, 0/16 | never | never |
<!-- /pw2d-notice -->

The detection rule is written to favour the data. It is told the true shops, products and direction of every event, which no working monitor knows.

Every decision is fixed at a Sunday close (the Sunday-evening cut-off for the week ahead, set out under "The company's week"), so what matters is which close a fact reaches. The next table counts years of the 16. Its last column runs the same detection rule on the same year with the event removed.

<!-- pw2d-clock -->
| Event | First to know is in time for the start week's plan | Planner is in time | First to know reaches a close before the planner | First to know reaches a close before the orders show it | The same close | A later close | Orders never show it | First stated end within three days of the true end | Orders 'show' it with the event removed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fridge | 0 | not told | not told | 3 | 4 | 0 | 9 | 16 | 0 |
| south | 0 | not told | not told | 4 | 11 | 1 | 0 | 5 | 4 |
| renovation | 16 | 8 | 16 | 16 | 0 | 0 | 0 | 7 | 0 |
| hotel | 0 | not told | not told | 3 | 0 | 0 | 13 | 5 | 0 |
| kiosks | 0 | not told | not told | 4 | 1 | 0 | 11 | 16 | 0 |
| promotion | 13 | 4 | 9 | 7 | 0 | 0 | 9 | 16 | 3 |
| shelf | 0 | not told | not told | 1 | 0 | 0 | 15 | lasting | 1 |
| cooler | 9 | not told | not told | 11 | 1 | 0 | 4 | lasting | 10 |
<!-- /pw2d-clock -->

- **On South's start, people are rarely ahead of the orders.** The rep's word reaches the same close as the orders in 11 years, an earlier one in 4 and a later one in 1.
- **People are ahead on ends, and often wrong about them.** South's end is stated a median of 22 days before the orders show it. The first stated end is within three days of the true one in 5 years of 16.
- **The detection rule fires without the event:** in 10 years of 16 for the cooler, 4 for South and 3 for the offer. The cooler's row in the notice table is mostly noise.

| Decision | Fixed | First stock that can differ | Time to react |
|---|---|---|---|
| Daily depot targets | Seven targets at the Sunday close | Monday's load | 1 to 7 days |
| Plant schedule | Monday to Sunday output at the Sunday close | Monday's output | 1 to 7 days for the first cases, up to 14 for the whole week's volume |
| Purchasing | One order per material at the Sunday close | The Monday four weeks later | 29 to 35 days |

### Predictions beside results

The seven predictions were committed in Amendment D before anything ran. They are set here against the single-answer table further down.

| Prediction | Result |
|---|---|
| 1. No start date can pay beyond what Sela already hears. | Held for South and the refit, whose starts the orders always show. South's start is worth +1.7 a year, with an interval of −1.5 to +4.8, and the refit's +0.1. The other six rows cannot test it: where the orders never show an event, taking away the start takes away the whole report. |
| 2. End dates can pay under the depot targets and the plant schedule. | Half right. South's end date is the one answer that matters, but it pays through purchasing, where prediction 4 said nothing would show, and only at a purchasing lead of four weeks or more. There it is worth +18.3 a year: +18.9 through purchasing, +0.5 through the depots and −1.1 through the plant. No other end date is worth as much as 1 a year. |
| 3. Only South moves enough cases to matter, and it is worth 100 to 450 a year. | Wrong by two orders of magnitude. South's whole report is worth −2.8 a year, with an interval of −29.9 to +24.2. The estimate assumed that half of a shortfall is lost and a quarter of a surplus written off. With tuned buffers the base loses 11.6 cases a year in South's depot, products and weeks. |
| 4. Purchasing shows nothing. | Wrong. Purchasing is where a forecast that is too low or too high costs most. Materials are 48.5% of the base's cost, and a forecast 3% low costs the buyer 544 a year. South's end date pays there, and two thirds of the loss in year 12011 is the buyer's. |
| 5. The fridge does not pay. | Held. Its report is worth −0.1 a year, with an interval of −0.4 to +0.3. |
| 6. The plant and the depots carry South's value, and need each other. | Not seen. South's report is worth +2.1 to the depots, −6.9 to the plant and +1.9 to purchasing, and the total's interval spans zero. |
| 7. Whether the total clears 1% depends on the comparator's cost. | The comparator costs 1,604, so 1% is 16. The total was −1.8. |

Amendment F made its own predictions for the second run, and nobody had scored them:

| Expected in Amendment F | Result |
|---|---|
| Each corrected single-answer row is worth under 3 a year either way. | Held for the refit's shops (−2.0) and for seven of the eight sizes. Wrong for South's size: +4.9, with an interval of −4.1 to +13.9. |
| With its own buffers every report saves more than with the base's, and still under 1%. | Held: −1.2 against −1.8. |
| South's report saves while South lasts and in the four weeks after. | Wrong. While South lasts it costs 0.3 a year, and it is dearer in all 16 years. In the four weeks after it is level (+0.1). |
| It costs in the months while the comparator's level is still high. | Held: −4.3 a year over those 22 weeks. |

<!-- pw2d-events -->
| Event | Cases a year | Years the first to know is in time for the start week's plan | Years they are a close ahead of the orders, or the orders never show it | The whole report was worth | Of comparator cost | 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| fridge | -54 | 0 | 12 | -0.1 | -0.004% | -0.4 to +0.3 |
| south | +3,003 | 0 | 4 | -2.8 | -0.176% | -29.9 to +24.2 |
| renovation | -720 | 16 | 16 | +1.1 | +0.071% | -0.9 to +3.1 |
| hotel | -597 | 0 | 16 | -0.3 | -0.018% | -1.0 to +0.4 |
| kiosks | -50 | 0 | 15 | +0.1 | +0.008% | -0.2 to +0.5 |
| promotion | +54 | 13 | 16 | +0.0 | +0.003% | -0.2 to +0.3 |
| shelf | -165 | 0 | 16 | +0.5 | +0.033% | +0.3 to +0.8 |
| cooler | +71 | 9 | 15 | -0.2 | -0.009% | -0.3 to -0.0 |
<!-- /pw2d-events -->

Notice time predicts none of the sizes. With six of the eight worths inside their own noise, it cannot be said to rank the events either. The refit and the offer are known in time in 16 and 13 years of 16. Their reports are worth +1.1 and 0.0 a year, because each moves under 0.05% of the year's orders and Sela hears both herself. South is the only event large enough to matter, and the rep's word on it reaches an earlier close than the orders in 4 years of 16.

## The base

Reports are added to the strongest plain rule that could be found, with its buffers tuned. Everything in this section was measured with no reports, before any report was costed.

**Forecast rules.** The first table is the blend's two settings, chosen by one-week store error on Amendment D's grid of 2, 4, 6 and 8 weeks; the 1 and 3 week rows are an edge check beside the grid. The second gives every rule's error by weeks ahead, and its company forecast over orders, which shows whether it reads high or low.

<!-- pw2d-rules -->
| Blend (weeks / share) | One-week store error |
| --- | ---: |
| 2/0.4 | 0.7788 |
| 2/0.5 | 0.7797 |
| 3/0.5 | 0.7821 |
| 2/0.3 | 0.7825 |
| 1/0.3 | 0.7828 |
| 3/0.4 | 0.7829 |

| Rule | Store error, week 1 | Store error, week 2 | Store error, week 3 | Store error, week 4 | Store error, week 5 | Company forecast over orders, week 1 | Week 5 | Company miss, week 1 | Week 5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Adaptive | 0.8169 | 0.8398 | 0.8567 | 0.8703 | 0.8819 | +0.33% | +0.25% | 6.78% | 8.39% |
| Adjusted 4 | 0.8229 | 0.8724 | 0.9075 | 0.9332 | 0.9538 | -0.01% | -0.06% | 6.80% | 8.63% |
| Blend | 0.7788 | 0.8169 | 0.8439 | 0.8640 | 0.8803 | -0.12% | -0.21% | 6.51% | 8.28% |
| Blend, decay 0.5 | 0.7788 | 0.8185 | 0.8431 | 0.8590 | 0.8712 | -0.12% | -0.30% | 6.51% | 8.30% |
| Blend, decay 0.6 | 0.7788 | 0.8167 | 0.8407 | 0.8569 | 0.8697 | -0.12% | -0.30% | 6.51% | 8.29% |
| Blend, decay 0.7 | 0.7788 | 0.8156 | 0.8390 | 0.8550 | 0.8680 | -0.12% | -0.29% | 6.51% | 8.27% |
| Blend, decay 0.8 | 0.7788 | 0.8153 | 0.8385 | 0.8544 | 0.8672 | -0.12% | -0.27% | 6.51% | 8.25% |
| Blend, decay 0.9 | 0.7788 | 0.8157 | 0.8399 | 0.8566 | 0.8697 | -0.12% | -0.24% | 6.51% | 8.25% |
| Blend, decay 1 | 0.7788 | 0.8169 | 0.8439 | 0.8640 | 0.8803 | -0.12% | -0.21% | 6.51% | 8.28% |
| Calendar | 0.8209 | 0.8384 | 0.8519 | 0.8628 | 0.8729 | -0.19% | -0.31% | 6.86% | 8.31% |
| Calendar as released | 0.8116 | 0.8289 | 0.8423 | 0.8530 | 0.8629 | -4.86% | -4.98% | 7.78% | 9.02% |
| Damped blend | 0.7788 | 0.8153 | 0.8385 | 0.8544 | 0.8672 | -0.12% | -0.27% | 6.51% | 8.25% |
<!-- /pw2d-rules -->

The blend moves 40% of the way from a 26-week level to the level of the last two weeks. It has the lowest one-week store error and reads 0.1 to 0.2% under orders over the year. The released Calendar rule reads 5% under, because a trimmed mean sits low on skewed orders. Every rule here is corrected for that. The decay rows are a check that was not adopted. Adjusted 4 is the calendar-adjusted four-week mean; Adaptive and Calendar are the other plain rules (defined in evaluation-plan.md, Amendment D).

Store error is scaled: each miss is divided by that shop and product's own mean absolute change from the same week a year before. The measure rewards a low reading. The released Calendar rule reads 4.9% under orders and scores 0.8116, and the same rule corrected reads 0.2% under and scores 0.8209. So this table chose the blend's settings and nothing else, and cost chose the base.

**Buffers.** Each rule's five buffers were tuned to the lowest mean annual cost over the 16 development years. The cheapest of Amendment D's four rules is the base.

<!-- pw2d-base -->
| Rule | Depot buffer in error spreads (chilled, ambient) | Plant cover days (chilled, ambient) | Material cover weeks | Mean annual cost, no reports |  |
| --- | ---: | ---: | ---: | ---: | ---: |
| Calendar | 4.75, 6 | 4, 5 | 0.24 | 1,669.2 |  |
| Adaptive | 4.75, 5.75 | 4, 5 | 0.2 | 1,626.7 |  |
| Adjusted 4 | 4.75, 6 | 4, 5 | 0.22 | 1,631.2 |  |
| Blend | 5, 5.75 | 4, 4.5 | 0.24 | 1,604.5 | base |
| Damped blend | 5, 6 | 4, 4.5 | 0.26 | 1,616.0 | not a candidate |
| Calendar as released | 4.5, 6 | 4.5, 5 | 0.52 | 1,683.7 | not a candidate |
<!-- /pw2d-base -->

The next table pairs each rule's years against the blend's. It was added under Amendment G.

<!-- pw2d-basepairs -->
| Rule | Cost a year with no reports, at its own buffers | Dearer than the blend by | 95% interval | p | Years of 16 the blend is cheaper | Under this rule every report saves |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Blend (the base) | 1,604.5 |  |  |  |  | -1.8 (-28.8 to +25.2) |
| Adjusted 4 | 1,631.2 | +26.7 | -10.2 to +63.6 | 0.144 | 12 | +23.5 (+9.8 to +37.2) |
| Adaptive | 1,626.7 | +22.2 | -16.7 to +61.2 | 0.242 | 12 | +4.4 (-17.5 to +26.4) |
| Damped blend | 1,616.0 | +11.5 | +0.9 to +22.0 | 0.035 | 12 | -6.5 (-42.0 to +28.9) |
| Calendar | 1,669.2 | +64.7 | +19.5 to +109.9 | 0.008 | 13 | -19.2 (-86.9 to +48.5) |
<!-- /pw2d-basepairs -->

The rule for choosing the base was committed first and was followed. But only Calendar and the damped blend are dearer than the blend by more than these years' noise. The four-week mean is dearer by 26.7 a year, with an interval of −10.2 to +63.6. Under it every report passes the cost test, and under the blend it does not. So the base on which the verdict turns was picked by a difference that 16 years cannot resolve. The buffers were also tuned on the same 16 years that the comparison uses, and the split-half check below measures how much that flatters the base.

**Where the base's year goes.**

<!-- pw2d-parts -->
| Part of the base's year, no reports | A year | Of the year |
| --- | ---: | ---: |
| Lost sales | 158.7 | 9.9% |
| Write-offs | 6.9 | 0.4% |
| Financing finished stock | 661.3 | 41.2% |
| Financing materials | 777.6 | 48.5% |
| Total | 1,604.5 | 100.0% |

| The base's year in cases |  |
| --- | ---: |
| Cases ordered | 1,473,882 |
| Cases lost | 611 (0.041%) |
| of them chilled | 258 |
| of them in the week of 12 May, which has six public holidays | 163 |
| Cases written off in the year | 9 |
| Cases written off in the ten weeks before it, not charged | 2,912 |
| Chilled stock, days of orders | 2.8 |
| Ambient stock, days of orders | 3.2 |
| Materials, weeks of use | 0.61 |
| Cases the plant could not make for want of materials | 15,308 |
| Weeks in which that happened | 11.2 |
| Fill A: days the schedule fills the line | 34% |
| Fill B: days the schedule fills the line | 40% |
| Pack: days the schedule fills the line | 50% |
| Fill A: output over capacity in its busiest quarter | 96% |
| Fill B: output over capacity in its busiest quarter | 96% |
| Pack: output over capacity in its busiest quarter | 96% |

| Cases the base loses in an event's depots and products, from its first week to four weeks after its end | A year | At the lost margin |
| --- | ---: | ---: |
| cooler | 0.0 | 0.0 |
| fridge | 0.8 | 0.2 |
| hotel | 38.6 | 10.0 |
| kiosks | 25.6 | 6.7 |
| of any event | 87.6 | 22.8 |
| promotion | 5.6 | 1.4 |
| renovation | 29.2 | 7.6 |
| shelf | 0.1 | 0.0 |
| south | 11.6 | 3.0 |

The bar, 1% of the base's year, is 16.0. One unit is the price of one case, so the base's whole charged year is 0.11% of the cases ordered, and the bar is the margin on 62 cases.
<!-- /pw2d-parts -->

Two things in these tables matter for everything after them.

- **Almost nothing is lost.** The base loses 611 cases of 1.47 million, a quarter of them in one week with six public holidays. It writes off 9. A report can save only what is lost, written off or held, and the first two are 10% of cost.
- **Materials run thin, thinner than a plant would accept.** The cheapest plan keeps 0.61 weeks of materials and lets the line wait for a delivery in 11 weeks of the year, because the model charges a stopped line nothing beyond the sales it loses. Half of all cost is the financing of materials, so the buyer's forecast is where an error is dearest. Reports are therefore judged partly by whether they tip such a plan over its edge. The [robustness table](#robustness) holds material cover at a week or more, and charges a lost sale three and ten times its margin.

**What a forecast that is merely lower or higher costs.** No report is read here. The base's forecast is scaled, for one decision or for all three, at the base's buffers.

<!-- pw2d-lean -->
| Scaled forecast read by | -3.0% | -1.0% | -0.5% | +0.5% | +1.0% | +3.0% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Every decision | -753.0 (2) | -35.8 (10) | -7.3 (10) | -11.3 (4) | -38.8 (3) | -189.2 (1) |
| Depot targets | -3.2 (4) | -0.9 (4) | -0.3 (5) | +0.3 (7) | +0.7 (9) | +2.1 (9) |
| Plant schedule | -15.3 (9) | -1.0 (10) | -0.0 (9) | +0.0 (6) | -1.5 (6) | -12.2 (6) |
| Purchasing | -544.4 (3) | -23.7 (10) | -4.8 (10) | -9.6 (5) | -32.2 (3) | -153.4 (1) |

Each cell is the saving a year against the forecast as it is, with no report in either, and in brackets the years of 16 in which the scaled forecast is cheaper. As it is, the year costs 1,604.5.
<!-- /pw2d-lean -->

- **Purchasing is where the level of the forecast matters.** A forecast 3% low costs the buyer 544 a year, and 3% high costs 153. The plant and the depots barely notice either.
- **A slightly lower forecast is cheaper in most years and dearer on average.** Scaled down half a percent for every decision, it costs 7.3 a year and is cheaper in 10 years of 16. It saves stock in most years and runs out in a few. Every report shows the same pattern, as the sections below find.

**What all the information there is would be worth.** These arms replace a forecast with the orders that came. They read no report.

<!-- pw2d-foresight -->
| Every order known to | Saving a year | Of the base's cost | 95% interval | Years won–lost |
| --- | ---: | ---: | ---: | ---: |
| All three decisions | +105.1 | +6.55% | +37.2 to +173.0 | 13–3 |
| Depot targets alone | +49.3 | +3.07% | +31.0 to +67.5 | 14–1 |
| Plant schedule alone | +106.3 | +6.63% | +43.4 to +169.2 | 13–3 |
| Purchasing alone | +30.0 | +1.87% | -20.1 to +80.1 | 8–8 |

With every order known and the buffers tuned for that (0, 0 · 3, 3.5 · 0.02), the year costs 1,091.6, which is 512.9 (32.0%) under the base.
<!-- /pw2d-foresight -->

Four fifths of what perfect information could save comes only if the buffers come down with it. A forecast that is better in a few weeks of the year does not allow that. Purchasing alone gains least, and gains in only 8 years of 16. That sits beside the table above without contradiction. The buyer's costly error is in the level of the forecast over the five weeks it buys for. Knowing which week each order falls in changes that little.

**How optimistic the tuning is.**

<!-- pw2d-holdout -->
| Buffers tuned on years | Buffers (depot · cover · materials) | Cost on those years | Cost on the other eight | The other eight under the buffers tuned on all sixteen | Dearer when not tuned on them |
| --- | ---: | ---: | ---: | ---: | ---: |
| 12001 to 12008 | 5, 5.5 · 4, 4.5 · 0.24 | 1,575.5 | 1,633.8 | 1,633.2 | +0.04% |
| 12009 to 12016 | 4.75, 6.5 · 4, 5 · 0.22 | 1,629.0 | 1,580.9 | 1,575.8 | +0.33% |
<!-- /pw2d-holdout -->

Expect about that much optimism in the base on any unseen years (the sealed years were retired unopened under Amendment I). It does not fall on every arm alike. The buffers were tuned on the forecast with no reports, so the comparator sits at its own best buffers and the company with every report does not. The [own-buffers table](#year-by-year) puts that handicap at 0.6 a year.

## Recovery after events

PW2c's worker forecast worse after events with reports than without. Every reported week was left out of what the rule learns from, so the rule lost each shop's level along with the event. Now a reported week is divided by its own observed size and kept.

<!-- pw2d-recovery -->
| Rule | Reports | Store error during | After | Depot miss during | After |
| --- | ---: | ---: | ---: | ---: | ---: |
| Adaptive | leave out | 0.8832 | 0.8787 | 12.79% | 12.72% |
| Adaptive | no reports | 0.9076 | 0.8919 | 12.89% | 12.96% |
| Adaptive | planner | 0.8783 | 0.8783 | 12.86% | 12.94% |
| Adaptive | rescale | 0.8710 | 0.8669 | 12.76% | 12.69% |
| Adjusted 4 | leave out | 0.9442 | 0.9299 | 13.13% | 12.95% |
| Adjusted 4 | no reports | 0.9184 | 0.9396 | 13.13% | 13.59% |
| Adjusted 4 | planner | 0.8848 | 0.9144 | 13.10% | 13.54% |
| Adjusted 4 | rescale | 0.8787 | 0.8848 | 12.97% | 12.91% |
| Blend | leave out | 0.8697 | 0.8490 | 12.30% | 12.27% |
| Blend | no reports | 0.8770 | 0.8509 | 12.40% | 12.45% |
| Blend | planner | 0.8413 | 0.8439 | 12.37% | 12.42% |
| Blend | rescale | 0.8346 | 0.8362 | 12.23% | 12.29% |
| Calendar | leave out | 0.8829 | 0.8812 | 13.00% | 13.12% |
| Calendar | no reports | 0.9311 | 0.8794 | 13.29% | 13.16% |
| Calendar | planner | 0.8861 | 0.8786 | 13.24% | 13.16% |
| Calendar | rescale | 0.8729 | 0.8734 | 12.97% | 13.11% |
<!-- /pw2d-recovery -->

Rescaling scores better than leaving out in 15 of the 16 cells. The exception is the blend's depot miss after events: 12.29% against 12.27%. Rescaling was chosen because it scores better on these 16 years, and the accuracy gate is scored on the same years, so the gate's pass was known before any cost was computed. Only unseen years could test it, and the sealed years were retired unopened (Amendment I). On cost the two rules cannot be told apart: the [robustness table](#robustness) has every report saving 5.0 a year with reported weeks left out, against −1.8 with them rescaled.

The 5% rule itself is frozen and was not changed. This is what it does with each event's own reports on the 16 years. The last column redraws each year with the event removed and the same noise, then gives the forecaster that event's genuine reports.

<!-- pw2d-reports -->
| Event | Years its reports moved a forecast | Years a report was withdrawn as contradicted | Years its reports moved a forecast with the event removed |
| --- | ---: | ---: | ---: |
| fridge | 15 | 1 | 4 |
| south | 16 | 0 | 3 |
| renovation | 16 | 0 | 16 |
| hotel | 14 | 3 | 5 |
| kiosks | 13 | 3 | 7 |
| promotion | 15 | 4 | 15 |
| shelf | 13 | 5 | 11 |
| cooler | 6 | 12 | 5 |
<!-- /pw2d-reports -->

The refit and the offer are known ahead and move the forecast before any order can confirm them, so they always count in the last column. The other rows show the rule's weakness. A report of something that is not happening passes the 5% check in 3 to 11 years of 16, and the cooler's genuine report is withdrawn in 12.

## Every candidate

Amendment E ranked four candidates before measuring and named the first as the one that decides. The other three are readings of where any value sits.

<!-- pw2d-candidates -->
| Reports reach | Saving a year | Of comparator cost | 95% interval | p | Years won–lost | Of what knowing every order saves | Perfect oracle saves | Knowing every order saves |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Company-wide | -1.8 | -0.11% | -28.8 to +25.2 | 0.890 | 14–2 | -2% | +1.1 (+0.07%) | +104.5 |
| Depot targets only | +2.1 | +0.13% | -0.7 to +4.9 | 0.130 | 10–3 | +4% | +2.1 (+0.13%) | +49.4 |
| Plant schedule only | -7.4 | -0.46% | -17.2 to +2.5 | 0.131 | 7–9 | -7% | -5.7 (-0.36%) | +103.4 |
| Purchasing only | +3.9 | +0.24% | -13.8 to +21.5 | 0.647 | 15–1 | +13% | +6.0 (+0.37%) | +30.1 |
<!-- /pw2d-candidates -->

No candidate clears the bar, and no interval excludes zero. The plant alone does worse with reports in 9 years of 16. Purchasing alone does better in 15 and loses the sixteenth badly.

The candidates each give reports to one decision alone. The next table splits the company-wide saving between the three decisions by Shapley value, with a paired interval on each share.

<!-- pw2d-shares -->
| Against the comparator | Decision | Its share of the saving, a year | 95% interval | Years won–lost |
| --- | ---: | ---: | ---: | ---: |
| Every report as said | Depot targets | +2.1 | -0.2 to +4.4 | 9–4 |
| Every report as said | Plant schedule | -7.6 | -17.4 to +2.3 | 7–9 |
| Every report as said | Purchasing | +3.7 | -14.6 to +22.0 | 15–1 |
| Perfect oracle | Depot targets | +1.6 | -0.5 to +3.7 | 10–3 |
| Perfect oracle | Plant schedule | -6.4 | -15.7 to +2.9 | 7–9 |
| Perfect oracle | Purchasing | +5.9 | -10.1 to +21.9 | 15–1 |
| Every order known | Depot targets | +28.8 | +18.4 to +39.1 | 14–1 |
| Every order known | Plant schedule | +69.2 | +17.5 to +120.9 | 13–3 |
| Every order known | Purchasing | +6.5 | -34.4 to +47.5 | 4–12 |
<!-- /pw2d-shares -->

Every share of every report has an interval that spans zero. With every order known, the depots and the plant gain and purchasing does not.

<!-- pw2d-year -->
| Arm | Year | Lost sales | Write-offs | Financing finished stock | Financing materials | Cases lost | Cases written off | Cases held back for materials |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base, no reports | 1,604.5 | 158.7 | 6.9 | 661.3 | 777.6 | 611 | 9 | 15,308 |
| Comparator (Sela's two reports) | 1,603.9 | 155.0 | 6.9 | 661.8 | 780.2 | 596 | 9 | 15,108 |
| Perfect as said | 1,605.7 | 171.4 | 7.9 | 659.4 | 767.1 | 659 | 11 | 16,273 |
| Perfect oracle | 1,602.8 | 170.4 | 7.4 | 659.1 | 766.0 | 655 | 10 | 16,166 |
| Every order known in advance | 1,499.4 | 16.8 | 0.0 | 684.5 | 798.1 | 64 | 0 | 255 |
<!-- /pw2d-year -->

With every report the company holds less and loses more. The next block says how much of each, in how many years, and what a test on 16 years could have seen.

<!-- pw2d-power -->
The 16 paired differences have a standard deviation of 50.7 and a standard error of 12.68. The smallest mean saving the frozen test could call significant is 27.0 a year, 1.68% of the comparator's cost. The bar is 16.0. At a true saving equal to the bar the test's power is 0.22. The 90% interval is -24.0 to +20.4, so neither a saving of 1% nor a loss of 1% is excluded. The differences are far from normal, and a signed-rank test, which the plan did not register, gives a two-sided p of 0.044. None of this carries a verdict.

| Part of the cost | Change with every report, a year | 95% interval | Years it fell, of 16 | In 12011 | In the other 15, a year |
| --- | ---: | ---: | ---: | ---: | ---: |
| Lost sales | +16.4 | -13.1 to +45.9 | 3 | +223.1 | +2.6 |
| Write-offs | +1.0 | -3.5 to +5.5 | 1 | +0.0 | +1.1 |
| Financing finished stock | -2.5 | -3.7 to -1.2 | 15 | -8.0 | -2.1 |
| Financing materials | -13.2 | -16.7 to -9.7 | 16 | -29.7 | -12.1 |
| Financing, both together | -15.6 | -20.3 to -11.0 | 16 | -37.7 | -14.2 |
<!-- /pw2d-power -->

- **The saving is steady and the loss is not.** Financing falls in every one of the 16 years, by 15.6 on average, which is the size of the bar. Lost sales rise by 223 in year 12011 and by 2.6 a year in the other fifteen.
- **On the mean the two cancel, and that is all the mean says.** One year like 12011 in sixteen fits a true rate anywhere from 0.2% to 30% of years. These years cannot say whether reports make this company cheaper with a rare bad year, or dearer.
- **The test was too weak to settle it.** With the observed spread, the significance cutoff was 27.0 a year, above the 16.0 bar. A true effect of that size can still produce a larger sample mean.

## Where the forecast is better, and where it is not

The accuracy gate scores the events' own shops, products and weeks. The cost test charges the whole company for the whole year. These two tables, added under Amendment G, set the forecast against orders everywhere.

<!-- pw2d-where -->
| Ledger | Every shop and product | Inside event scopes, during | In the four weeks after | Years of 16 better than the comparator: everywhere · during · after |
| --- | ---: | ---: | ---: | ---: |
| Base, no reports | 0.7788 | 0.8770 | 0.8509 | 0 · 0 · 1 |
| Comparator (Sela's two reports) | 0.7777 | 0.8413 | 0.8439 |  |
| Perfect as said | 0.7771 | 0.8346 | 0.8362 | 16 · 12 · 16 |
| Perfect oracle | 0.7767 | 0.8187 | 0.8358 | 16 · 16 · 16 |

Event scopes hold 2.9% of the scored cells during events and 2.1% in the four weeks after. An error is scaled by the shop and product's own mean absolute change from the same week a year before. That needs 60 weeks of records, so the first 8 weeks of each charged year are not scored. In 7 of the 16 years an event is running in one of those weeks.
<!-- /pw2d-where -->

Against the comparator, every report lowers the error inside event scopes by 0.007 during events and 0.008 after. That is under 1%, in 12 and 16 years of the 16. Over every shop and product the two are 0.0006 apart.

The specificity control passes by construction. The inert items carry a label that says they were rejected, and the forecaster skips that label. The false claim with no label is outside the gate. It was used at six closes in each of six years.

The plant and the buyer read the company's total, one week and five weeks ahead. The table follows that total through the year, by the phases of South.

<!-- pw2d-level -->
| Phase of the year | Weeks a year | Forecast over orders, one week ahead: no reports | Comparator | Every report | Five weeks ahead: no reports | Comparator | Every report | Weekly miss five weeks ahead: comparator | Every report | Years of 16 every report is further from orders, five weeks ahead |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Before South starts | 9.8 | -0.18% | -0.18% | -0.19% | -0.47% | -0.47% | -0.47% | 3.34% | 3.34% | 0 |
| While South lasts | 4.2 | -1.85% | -1.85% | -0.65% | -3.08% | -3.08% | -3.07% | 4.02% | 4.02% | 1 |
| The four weeks after | 4.0 | +1.13% | +1.13% | +0.53% | +1.31% | +1.31% | +0.38% | 3.61% | 3.36% | 8 |
| Until South's days leave the 26-week level | 22.0 | -0.33% | -0.32% | -0.58% | -0.58% | -0.51% | -0.82% | 3.03% | 3.04% | 13 |
| The rest of the year | 12.0 | +0.56% | +0.61% | +0.61% | +1.05% | +1.10% | +1.06% | 2.94% | 2.95% | 5 |
| The whole year | 52.0 | -0.12% | -0.10% | -0.18% | -0.25% | -0.21% | -0.44% | 3.18% | 3.17% | 13 |
<!-- /pw2d-level -->

- **While South lasts** the forecast with reports is closer one week ahead: 0.7% under orders against 1.9%. Five weeks ahead it is no closer, because nobody knew of South five weeks before.
- **In the four weeks after** it is closer at both distances. The comparator still expects the lift.
- **In the 22 weeks after that** it is further from orders, in 13 years of 16 five weeks ahead. Every forecast here reads under orders in those months, by 0.3% one week ahead with no reports. South's days are still in the comparator's 26-week level, and they lift it. With reports they are taken out, and the forecast falls by a further 0.25%. South's 3,003 cases, spread over a 26-week level that carries 60% of the forecast, come to 0.24%.
- **Over the whole year** the forecast with reports is 0.23% lower than the comparator's five weeks ahead. The scaled-forecast table in [the base](#the-base) says what a forecast that much lower does with no information at all: cheaper in most years and dearer on average.

## Year by year

South's size is drawn afresh in each year, inside its cited range.

<!-- pw2d-seeds -->
| Seed | Comparator | Saved as said | Of comparator | Saved by oracle | Saved knowing every order | South cases | South days |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1731 | 1,427.3 | +1.1 | +0.08% | +3.6 | -66.2 | +3,756 | 24 |
| 12001 | 1,518.1 | -21.9 | -1.44% | -16.2 | +37.0 | +2,124 | 29 |
| 12002 | 1,444.3 | +12.9 | +0.90% | +13.8 | -30.6 | +1,976 | 26 |
| 12003 | 1,889.8 | +2.3 | +0.12% | +5.3 | +360.2 | +3,247 | 29 |
| 12004 | 1,512.5 | +5.1 | +0.34% | +4.7 | +9.7 | +2,913 | 22 |
| 12005 | 1,712.1 | +6.8 | +0.40% | +6.3 | +231.5 | +1,903 | 23 |
| 12006 | 1,407.1 | +13.6 | +0.97% | +14.0 | -37.1 | +3,451 | 29 |
| 12007 | 1,521.4 | +29.0 | +1.90% | +28.6 | +34.7 | +4,808 | 32 |
| 12008 | 1,598.0 | +6.1 | +0.38% | +9.1 | +104.8 | +1,517 | 16 |
| 12009 | 1,546.8 | +2.6 | +0.17% | +9.9 | +98.7 | +2,605 | 25 |
| 12010 | 1,543.9 | +13.2 | +0.86% | +14.5 | +43.5 | +4,316 | 27 |
| 12011 | 1,680.9 | -185.4 | -11.03% | -163.7 | +186.3 | +4,841 | 28 |
| 12012 | 1,516.4 | +16.1 | +1.06% | +13.8 | +27.4 | +3,331 | 21 |
| 12013 | 1,587.2 | +38.8 | +2.44% | +41.3 | +94.8 | +3,295 | 19 |
| 12014 | 1,430.6 | +19.8 | +1.39% | +21.6 | -30.7 | +3,062 | 18 |
| 12015 | 1,807.6 | +10.6 | +0.59% | +10.7 | +305.0 | +2,059 | 21 |
| 12016 | 1,946.4 | +1.8 | +0.09% | +4.1 | +237.4 | +2,594 | 20 |

One year carries the mean. Leaving out 12011 (-185.4), the other 15 development years average +10.5 (+0.65% of their comparator's cost), with a 95% interval of +2.9 to +18.0. That is still under the bar of 1%. The median year saves +8.7, and the median of the yearly percentages is +0.49%. Every report cost less in 14 years and more in 2 (two-sided sign test p = 0.004). The frozen test is on the mean, and these three figures carry no verdict.
<!-- /pw2d-seeds -->

Both years that cost more are South's doing. `evaluator.value.weeks(12011)` and `weeks(12001)` print the weeks behind these two paragraphs.

- **Year 12011** has the largest South of the 16, 4,841 cases. After it ends in early April, South's weeks stay in the comparator's level. With South's report they are rescaled, so the chilled-juice forecast runs about 1% below the comparator's until late September. Against orders, from 7 April to 22 September, the comparator runs 0.3% over on average and the forecast with reports 0.8% under. The lower forecast saves about 1.6 a week from late April to mid-August. In late August both forecasts are 9 to 11% under orders and materials run out. The company with the lower forecast loses 858 more cases.
- **Year 12001.** When South's lift ends, the company that was told of it holds more chilled juice, because it had forecast the lift in full to its last day. South's last day is Saturday 19 April, and 89 cases expire in the week of 21 April, against the comparator's 25 that week and 25 the next. Perfect dates do not avoid it (83 cases). An end said a week early does (5 cases). Part of this is a gap in the model: the simulator fades South over its last four days, and the forecaster holds its size flat to the stated end.

The next table splits what South's report saves by phase of the year, on all 16 years, against the same company without South's report.

<!-- pw2d-phases -->
| Phase of the year | Weeks a year | Company forecast with South's report over without | South's report saves, a year | Of it in lost sales | Of it in stock and write-offs | Years better–worse |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Before South starts | 9.8 | +0.00% | +0.0 | +0.0 | +0.0 | 0–0 |
| While South lasts | 4.2 | +1.21% | -0.3 | -0.1 | -0.2 | 0–16 |
| The four weeks after | 4.0 | -0.60% | +0.1 | -0.0 | +0.1 | 13–3 |
| Until South's days leave the 26-week level | 22.0 | -0.24% | -4.3 | -17.7 | +13.4 | 12–4 |
| The rest of the year | 12.0 | -0.00% | +1.7 | -0.1 | +1.8 | 16–0 |
| The whole year | 52.0 | -0.07% | -2.8 | -17.9 | +15.0 | 13–3 |
<!-- /pw2d-phases -->

- **While South lasts the report saves nothing.** It costs a little in all 16 years, 0.3 a year on average. The base's buffers already cover the lift, so the report only adds stock.
- **Afterwards it makes the company leaner.** Over the 22 weeks the company with the report forecasts 0.24% lower. It saves 13.4 a year in stock and loses 17.7 in sales.
- **Over the year the two nearly cancel.** The report saves 15.0 in stock, loses 17.9 in sales, and is worth −2.8.

**Each arm with its own buffers.** The comparison above holds the base's buffers in every arm. Inventory research prices information as the best policy with it against the best policy without it. So the same tuning rule was run on the comparator's forecast and on each report ledger's forecast, on the same 16 years. The first table was added after the first run and the second under Amendment G. Neither carries a verdict.

<!-- pw2d-own -->
| Ledger | Buffers tuned for it (depot · cover · materials) | Cost a year at those buffers | Cost a year at the base's buffers | Saving against the comparator, each at its own buffers | Of comparator cost | 95% interval | Years won–lost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Comparator (Sela's two reports) | 5, 5.75 · 4, 4.5 · 0.24 | 1,603.9 | 1,603.9 |  |  |  |  |
| Perfect as said | 4.75, 6.25 · 4, 5 · 0.22 | 1,605.1 | 1,605.7 | -1.2 | -0.07% | -40.3 to +37.9 | 7–9 |
| Perfect oracle | 4.75, 6.25 · 4, 5 · 0.22 | 1,602.7 | 1,602.8 | +1.2 | +0.08% | -35.5 to +38.0 | 8–8 |

| Comparison | Saving a year | Of comparator cost | 95% interval | Years won–lost |
| --- | ---: | ---: | ---: | ---: |
| Both at the base's buffers (the deciding line) | -1.8 | -0.11% | -28.8 to +25.2 | 14–2 |
| Both at the buffers tuned for every report | +0.1 | +0.01% | -25.5 to +25.8 | 14–2 |
| The comparator at the base's, every report at its own | -1.2 | -0.07% | -40.3 to +37.9 | 7–9 |
| No change in reports: the comparator at the base's buffers against itself at the other set | -1.3 | -0.08% | -23.7 to +21.1 | 4–12 |
<!-- /pw2d-own -->

- **The miss does not come from holding the base's buffers.** Tuned for its own forecast, the company with every report costs 1,605.1 a year. At the base's buffers it costs 1,605.7, and the comparator costs 1,603.9. The comparator's own tuned buffers turn out to be the base's.
- **This arm is not a best policy.** With more information and its own tuning it still costs more than the comparator, which a best policy could not. So this page prices one fixed use of the reports, and not the best use.
- **The count of years says nothing about reports.** With the same buffers in both companies, either set, every report is cheaper in 14 years and dearer in 2. With different buffers in each the count is 7 to 9. But moving the comparator alone to the other buffers, with no change in reports, already makes it dearer in 12 years of 16.

## One answer at a time

Each row removes one answer from "every report as said", or adds one to it, and prices the difference across all three decisions. The three decision columns split that total by Shapley value, so they add up to it and nothing is counted twice.

- **Is it happening?** removes the event's whole report, keeping whatever Sela hears herself.
- **When does it end?** keeps the report and removes its end date. The forecaster then takes the event to run on, to a year past the records.
- **When did it start?** opens the report on the day the orders first show the event, by the detection rule above. Where the orders never show it, the report never opens.
- **Which shops?** keeps the depot and removes the list of shops. A refit without its shop cannot be applied ahead, so it becomes a drop somewhere in the depot, sized from the orders.
- **How big?** replaces the forecast inside the event's true shops, products and days with the orders that came, from the close at which the event is first reported. No speaker's size is ever used. This is the true size, and it is not an upper bound on a size's worth: the policy it feeds is not the best one, and three of the eight rows are negative.

Every row except the first is a worth among companies that already use the event's report. Only "Is it happening?" is a saving against not being told.

<!-- pw2d-answers -->
| Event | Answer | Worth a year | Of comparator cost | Depot targets | Plant schedule | Purchasing | 95% interval | On the screen |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fridge | Is it happening? (the whole report) | -0.1 | -0.004% | -0.0 | +0.0 | -0.1 | -0.4 to +0.3 | no |
| fridge | When does it end? | -0.5 | -0.031% | +0.0 | +0.1 | -0.6 | -1.2 to +0.2 | no |
| fridge | When did it start? | -0.1 | -0.004% | +0.0 | -0.0 | -0.1 | -0.2 to +0.1 | no |
| fridge | Which shops? | -0.8 | -0.052% | +0.0 | -0.4 | -0.5 | -2.9 to +1.2 | no |
| fridge | How big? (the true size) | -0.0 | -0.002% | -0.0 | +0.0 | +0.0 | -0.1 to +0.1 | no |
| south | Is it happening? (the whole report) | -2.8 | -0.176% | +2.1 | -6.9 | +1.9 | -29.9 to +24.2 | no |
| south | When does it end? | +18.3 | +1.138% | +0.5 | -1.1 | +18.9 | +11.6 to +25.0 | yes |
| south | When did it start? | +1.7 | +0.105% | +0.3 | +0.1 | +1.2 | -1.5 to +4.8 | no |
| south | Which shops? | +0.2 | +0.012% | +0.1 | +0.0 | +0.1 | -0.3 to +0.7 | no |
| south | How big? (the true size) | +4.9 | +0.305% | +3.6 | +2.0 | -0.7 | -4.1 to +13.9 | no |
| renovation | Is it happening? (the whole report) | +1.1 | +0.071% | -0.0 | +0.1 | +1.1 | -0.9 to +3.1 | no |
| renovation | When does it end? | +0.1 | +0.008% | +0.1 | +0.9 | -0.9 | -5.9 to +6.2 | no |
| renovation | When did it start? | +0.1 | +0.009% | -0.3 | +0.2 | +0.2 | -0.7 to +1.0 | no |
| renovation | Which shops? | -2.0 | -0.125% | -0.5 | -2.4 | +0.9 | -5.3 to +1.3 | no |
| renovation | How big? (the true size) | +0.7 | +0.046% | +0.1 | -0.0 | +0.7 | +0.2 to +1.3 | no |
| hotel | Is it happening? (the whole report) | -0.3 | -0.018% | +0.0 | -1.0 | +0.7 | -1.0 to +0.4 | no |
| hotel | When does it end? | +0.3 | +0.020% | -0.0 | -0.2 | +0.5 | -3.9 to +4.6 | no |
| hotel | When did it start? | -0.3 | -0.016% | +0.0 | -0.2 | -0.1 | -1.0 to +0.5 | no |
| hotel | Which shops? | +0.8 | +0.047% | -0.2 | -0.6 | +1.6 | -1.1 to +2.6 | no |
| hotel | How big? (the true size) | +2.0 | +0.128% | +0.1 | +2.0 | -0.1 | -1.0 to +5.1 | no |
| kiosks | Is it happening? (the whole report) | +0.1 | +0.008% | +0.0 | +0.1 | +0.1 | -0.2 to +0.5 | no |
| kiosks | When does it end? | +0.2 | +0.010% | +0.0 | +0.1 | +0.1 | -0.9 to +1.2 | no |
| kiosks | When did it start? | +0.1 | +0.008% | +0.0 | +0.1 | +0.1 | -0.3 to +0.5 | no |
| kiosks | Which shops? | -2.0 | -0.123% | +0.0 | +0.1 | -2.1 | -6.8 to +2.8 | no |
| kiosks | How big? (the true size) | -0.3 | -0.016% | +0.0 | -0.1 | -0.1 | -0.8 to +0.3 | no |
| promotion | Is it happening? (the whole report) | +0.0 | +0.003% | +0.0 | -0.0 | +0.1 | -0.2 to +0.3 | no |
| promotion | When does it end? | +0.4 | +0.025% | +0.0 | +0.0 | +0.4 | -0.8 to +1.6 | no |
| promotion | When did it start? | -0.1 | -0.003% | -0.0 | -0.1 | +0.1 | -0.3 to +0.2 | no |
| promotion | Which shops? | +0.5 | +0.028% | +0.1 | -0.0 | +0.3 | -0.9 to +1.8 | no |
| promotion | How big? (the true size) | +0.1 | +0.004% | +0.0 | +0.1 | -0.0 | -0.2 to +0.4 | no |
| shelf | Is it happening? (the whole report) | +0.5 | +0.033% | +0.0 | +0.1 | +0.4 | +0.3 to +0.8 | no |
| shelf | When did it start? | +0.5 | +0.033% | +0.0 | +0.1 | +0.4 | +0.3 to +0.8 | no |
| shelf | Which shops? | -1.1 | -0.067% | +0.0 | -0.2 | -0.9 | -2.4 to +0.3 | no |
| shelf | How big? (the true size) | -0.1 | -0.005% | +0.0 | -0.0 | -0.1 | -0.4 to +0.2 | no |
| cooler | Is it happening? (the whole report) | -0.2 | -0.009% | +0.0 | -0.0 | -0.1 | -0.3 to -0.0 | no |
| cooler | When did it start? | +0.1 | +0.004% | +0.0 | +0.0 | +0.0 | -0.2 to +0.3 | no |
| cooler | Which shops? | +1.5 | +0.095% | +0.0 | +0.3 | +1.2 | -0.2 to +3.3 | no |
| cooler | How big? (the true size) | +0.1 | +0.005% | +0.0 | +0.0 | +0.1 | -0.1 to +0.3 | no |

On the screen: south, when does it end? (+1.14%). An answer is on the screen if it is worth at least 0.1% of the comparator's cost (1.6 a year) across the three decisions and its paired interval stays above zero. The comparator costs 1,603.9 a year. South moves +3,003 cases a year.

The plan first screened on the same 0.1% and on a saving in more than half the years, with no interval. By that rule the screen would hold: south, when does it end? (+1.14%, 15 years); south, when did it start? (+0.10%, 14 years); south, how big? (the true size) (+0.31%, 9 years); hotel, how big? (the true size) (+0.13%, 11 years).

Without a start, a report takes effect on the day the orders first show the event. Where they never show it, the report takes no effect and the row removes the whole report, Sela's own word included. Years of 16 in which that happens: fridge 9, south 0, renovation 0, hotel 13, kiosks 11, promotion 9, shelf 15, cooler 4.
<!-- /pw2d-answers -->

- **One answer reaches the registered screen: when South ends.** It is worth 18.3 a year, 1.14% of cost, and nearly all of it comes through purchasing. Without an end date the forecast carries South's lift into every week the buyer buys for.
- **It is not a saving against the comparator.** South's whole report is worth −2.8. So a company that hears of South without its end date is 21 a year worse off than one that hears nothing, and the end date brings it back level.
- **The screen's rule changed, and the first rule is looser.** The original plan asked for 0.1% of cost and a saving in more than half the years. Amendment E asked for 0.1% and an interval above zero, and did not say that was a change. By the first rule four answers pass: South's end, South's start, South's size and the hotel's size. Three of those four have intervals that span zero.
- **The true size adds little.** 4.9 a year for South, with an interval of −4.1 to +13.9, and 2.0 or less for any other event.
- **Which shops, and when it started, are each worth 2 a year or less,** in either direction. For the fridge, the hotel, the kiosks, the offer and the shelf, the start row mostly removes the whole report, because the orders show the start in only 1 to 7 years of 16.
- **The fridge is worth nothing on any row.**

**What South's end date rests on.** The registered row prices the end date against a report that has none, which the forecaster takes to run on for a year. No speaker would say that. The next table sets two other readings of a report with no end beside it: the lift is taken to run through the coming week, or the coming two weeks, and is moved on at every close until the orders contradict it.

<!-- pw2d-end -->
| Given South's report with no end, the forecaster assumes the lift | The end date is then worth, a year | Of comparator cost | 95% interval | Years won–lost | Of it through purchasing | The report without its end, against not being told of South |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| lasts a year past the records (the registered row) | +18.3 | +1.14% | +11.6 to +25.0 | 15–1 | +18.9 | -21.1 (-48.2 to +6.0) |
| runs through the coming two weeks, moved on at every close | +18.2 | +1.14% | -26.1 to +62.6 | 10–6 | +18.0 | -21.1 (-91.9 to +49.7) |
| runs through the coming week, moved on at every close | +34.8 | +2.17% | -45.5 to +115.2 | 8–8 | +33.7 | -37.7 (-144.6 to +69.3) |
<!-- /pw2d-end -->

- **The mean holds and the interval does not.** Under both other readings the end date is worth as much or more on average, and in fewer years. Their intervals span zero.
- **The purchasing lead decides it.** The [robustness table](#robustness) prices the end date under every changed term. The further ahead the buyer orders, the more the end date is worth: −3.4 a year at a one-week lead (interval −18.6 to +11.8), +13.0 at two weeks (−7.8 to +33.8), +18.3 at four and +43.9 at eight (+29.2 to +58.6). At the two shorter leads it is off the screen. The company's own records show a three-day lead.
- **One call gets a first word.** The ledger "as said" holds every later correction of an end date. With the first word alone the company costs 3.9 a year more, with an interval of 1.2 to 6.7.

Amendment F corrected nine rows of two kinds after the first run. As first built, "Which shops?" for the refit closed every shop in the depot and was priced at +29,889 a year. All eight "How big?" rows wrote the orders into the forecast before anyone had reported the event, and South's was priced at −6.7. The first-run rows are in commit `c3236e4f`.

The same facts also feed a sales or finance forecast. It is not costed. Its error is shown so that the fourth use of a report is not left out.

<!-- pw2d-finance -->
| Ledger | Four-week company sales forecast, mean absolute error |
| --- | ---: |
| None | 2.100% |
| Planner | 2.095% |
| Perfect as said | 2.071% |
| Perfect oracle | 2.076% |
<!-- /pw2d-finance -->

## Robustness

None of these rows carries a verdict.

**Wrong and late reports, and reports used at some closes only.** The last column sets each ledger against every report as said.

<!-- pw2d-ledgers -->
| Ledger | Saving a year | Of comparator cost | 95% interval | p | Years won–lost | Of what knowing every order saves | Against every report as said: saving, 95% interval, years cheaper–dearer |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Perfect as said | -1.8 | -0.11% | -28.8 to +25.2 | 0.890 | 14–2 | -2% |  |
| Perfect oracle | +1.1 | +0.07% | -23.2 to +25.4 | 0.924 | 14–2 | +1% | +2.9 (-0.1 to +5.9), 12–4 |
| A week late | -1.9 | -0.12% | -28.8 to +25.1 | 0.884 | 14–2 | -2% | -0.1 (-2.8 to +2.6), 10–6 |
| First word only | -5.7 | -0.36% | -33.7 to +22.3 | 0.670 | 11–5 | -5% | -3.9 (-6.7 to -1.2), 5–11 |
| Ends said a week early | +1.3 | +0.08% | -21.2 to +23.8 | 0.902 | 12–4 | +1% | +3.1 (-7.7 to +13.9), 5–11 |
| Ends said a week late | -6.9 | -0.43% | -39.5 to +25.6 | 0.656 | 9–7 | -7% | -5.2 (-11.3 to +1.0), 6–10 |
| Reopening said a week late | -2.4 | -0.15% | -30.9 to +26.1 | 0.861 | 10–6 | -2% | -0.6 (-3.4 to +2.2), 9–7 |
| Unverified | -1.7 | -0.10% | -28.6 to +25.3 | 0.897 | 14–2 | -2% | +0.1 (+0.0 to +0.2), 6–0 |
| Reports used only around South | +3.9 | +0.24% | -1.6 to +9.4 | 0.148 | 14–2 | +4% | +5.7 (-21.6 to +33.1), 2–14 |
| Reports used except around South | -5.7 | -0.36% | -33.0 to +21.6 | 0.663 | 14–2 | -5% | -3.9 (-9.4 to +1.6), 3–13 |
| None | -0.6 | -0.03% | -3.1 to +2.0 | 0.651 | 9–7 | -1% | +1.2 (-25.0 to +27.4), 2–14 |
| Every order known | +104.5 | +6.52% | +38.4 to +170.6 | 0.004 | 13–3 | +100% | +106.3 (+29.5 to +183.1), 13–3 |
<!-- /pw2d-ledgers -->

- **A week's delay changes nothing,** because the plain rule catches up within a week anyway.
- **Ends said a week late cost 5.2 a year more than the ends as said.** Ends said a week early cost 3.1 less on average, and more in 11 years of 16. That mean comes from years 12001 and 12011. It reflects the gap named above: the forecaster holds South's size flat to its last day, and South in fact fades over four.
- **The loss sits in forecasts made outside the event's weeks.** "Reports used only around South" takes the forecast with every report at the closes from South's first week to four weeks after its last day, and the comparator's forecast at every other close. It is worth +3.9 a year, with an interval of −1.6 to +9.4. The reverse is worth −5.7, and carries all of year 12011's loss. This uses South's true dates and is not a policy anyone could run. It is also no better a use in an ordinary year: it is dearer than every report as said in 14 years of 16.
- **Sela's own two reports are worth 0.6 a year** over no reports at all.
- **An unverified false claim** was used at six closes in each of six years and moved the result by 0.1.

**Changed terms.** Each row changes one thing. Unless it says otherwise the buffers are retuned by the same rule, with no reports. The last two columns were added under Amendment G: what South's end date is worth under that term, and how many weeks a year the comparator's plant waits for materials.

<!-- pw2d-robust -->
| Change | Buffers (depot · cover · materials) | Comparator cost | Saving as said | Of comparator | 95% interval | Years won–lost | Perfect oracle | Knowing every order saves | South's end date is worth | Weeks a year the comparator's plant waits for materials |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Calendar as the base | 4.75, 6 · 4, 5 · 0.24 | 1,668.2 | -19.2 | -1.15% | -86.9 to +48.5 | 10–6 | -0.91% | +123.0 (+7.4%) | +18.0 (+2.8 to +33.2) | 14.5 |
| Adaptive as the base | 4.75, 5.75 · 4, 5 · 0.2 | 1,625.9 | +4.4 | +0.27% | -17.5 to +26.4 | 10–6 | +0.39% | +132.0 (+8.1%) | +29.3 (+15.5 to +43.1) | 13.9 |
| Adjusted 4 as the base | 4.75, 6 · 4, 5 · 0.22 | 1,629.5 | +23.5 | +1.44% | +9.8 to +37.2 | 14–2 | +1.62% | +109.9 (+6.7%) | +19.5 (+10.6 to +28.3) | 14.8 |
| Damped blend as the base | 5, 6 · 4, 4.5 · 0.26 | 1,615.6 | -6.5 | -0.40% | -42.0 to +28.9 | 14–2 | -0.20% | +90.6 (+5.6%) | +21.8 (+14.1 to +29.4) | 10.5 |
| Juice lines tighter, 85.2% used | 3.5, 6.25 · 5, 14 · 0.24 | 6,145.4 | -34.8 | -0.57% | -70.5 to +0.8 | 6–10 | -0.35% | +461.7 (+7.5%) | +5.6 (-81.6 to +92.8) | 20.6 |
| Juice lines looser, 63.3% used | 5.25, 5.75 · 3.5, 4 · 0.26 | 1,524.2 | -0.8 | -0.05% | -27.6 to +26.0 | 13–3 | +0.09% | +93.9 (+6.2%) | +21.6 (+16.3 to +26.9) | 9.9 |
| Purchasing lead one week, the shortest the model can run | 5, 5.5 · 4, 4.5 · 0.06 | 1,345.4 | -14.8 | -1.10% | -40.9 to +11.4 | 8–8 | -1.08% | +85.0 (+6.3%) | -3.4 (-18.6 to +11.8) | 28.5 |
| Purchasing lead two weeks | 5, 5.5 · 4, 4.5 · 0.1 | 1,419.3 | -14.4 | -1.01% | -39.1 to +10.3 | 8–8 | -1.00% | +102.8 (+7.2%) | +13.0 (-7.8 to +33.8) | 22.9 |
| Purchasing lead eight weeks | 5, 6.25 · 4, 5 · 0.58 | 2,173.4 | -8.2 | -0.38% | -63.9 to +47.5 | 14–2 | -0.18% | +194.5 (+9.0%) | +43.9 (+29.2 to +58.6) | 6.9 |
| Schedule fixed a week further ahead | 4, 5.5 · 3.75, 5 · 0.26 | 2,088.2 | -18.5 | -0.88% | -44.6 to +7.7 | 8–8 | -0.16% | +544.0 (+26.1%) | +81.8 (+11.9 to +151.6) | 8.1 |
| Plant builds ahead of a peak | 5.5, 6 · 3.5, 4 · 0.26 | 1,557.3 | -3.6 | -0.23% | -30.1 to +22.9 | 12–4 | -0.03% | +81.0 (+5.2%) | +14.5 (+5.6 to +23.5) | 9.6 |
| Output can be sold only from the next day | 4.5, 6.25 · 3.5, 4.5 · 0.26 | 1,895.9 | -11.9 | -0.63% | -39.2 to +15.4 | 7–9 | -0.28% | +212.2 (+11.2%) | +12.3 (-0.1 to +24.7) | 9.8 |
| Chilled life five selling days | 3.75, 6 · 3, 4.5 · 0.26 | 2,020.7 | -4.8 | -0.24% | -30.9 to +21.3 | 7–9 | -0.08% | +561.3 (+27.8%) | +5.9 (-24.0 to +35.7) | 9.3 |
| Chilled life fourteen selling days | 5.75, 6 · 4.5, 5 · 0.2 | 1,589.7 | -3.0 | -0.19% | -37.3 to +31.3 | 14–2 | -0.04% | +46.0 (+2.9%) | +17.7 (+11.8 to +23.7) | 16.2 |
| Holding costs 25% a year, not 7.37% | 4.75, 5 · 3.75, 4 · 0.16 | 4,752.2 | -11.9 | -0.25% | -61.6 to +37.7 | 9–7 | -0.18% | +317.8 (+6.7%) | +56.2 (+7.0 to +105.3) | 21.1 |
| Material cover held at a week or more | 5, 5.75 · 4, 4 · 1 | 2,508.2 | +11.7 | +0.47% | +3.7 to +19.7 | 15–1 | +0.55% | +89.2 (+3.6%) | +24.0 (+15.1 to +32.9) | 0.0 |
| A kit carried at half a case, as Amendment D had it | 5, 6 · 4, 5 · 0.2 | 1,755.8 | -3.3 | -0.19% | -35.1 to +28.6 | 12–4 | -0.04% | +104.7 (+6.0%) | +20.9 (+14.0 to +27.7) | 15.8 |
| Every arm's buffer from the no-report errors, as Amendment D had it | 5, 5.75 · 4, 4.5 · 0.24 | 1,603.9 | -2.8 | -0.17% | -29.6 to +24.1 | 14–2 | +0.04% | +104.5 (+6.5%) | +18.7 (+11.7 to +25.7) | 11.4 |
| No lead-in: the year starts from inherited stock, as Amendment D had it | 5, 6 · 4, 5 · 0.2 | 3,587.0 | -6.1 | -0.17% | -38.3 to +26.1 | 11–5 | -0.11% | +128.9 (+3.6%) | +16.3 (+9.7 to +22.8) | 13.6 |
| Buffers left where the search started | 2, 2 · 2, 7 · 1 | 5,333.7 | -20.8 | -0.39% | -34.6 to -7.0 | 5–11 | -0.44% | +2,284.9 (+42.8%) | -57.8 (-77.3 to -38.4) | 0.0 |
| Reported weeks left out of the level, as PW2c did | 5, 5.75 · 4, 4.5 · 0.24 | 1,604.0 | +5.0 | +0.31% | -18.8 to +28.8 | 14–2 | +0.44% | +104.5 (+6.5%) | +30.4 (-5.1 to +65.8) | 11.4 |
| A lost sale charged at three times its margin | 5.25, 6.5 · 4.25, 5 · 0.26 | 1,791.4 | -14.4 | -0.81% | -65.4 to +36.5 | 12–4 | -0.60% | +179.5 (+10.0%) | +14.5 (+0.3 to +28.8) | 10.4 |
| A lost sale charged at ten times its margin | 5.75, 8 · 4.5, 6 · 0.26 | 2,064.0 | -52.9 | -2.56% | -145.9 to +40.0 | 7–9 | -1.76% | +335.6 (+16.3%) | -14.9 (-69.2 to +39.5) | 10.5 |
<!-- /pw2d-robust -->

- **The base rule decides the sign.** Under the four-week mean, reports save 1.44% with an interval above zero. That row alone would have passed the cost test. Under Calendar they cost 1.15%. Under Adaptive, the damped blend and the blend they are within 0.4% of zero. Before any report the four-week mean costs 1.7% more than the blend. With every report it costs 1,606, level with the blend's 1,604 without them. So reports are worth about what the better plain rule is worth. The better rule was fixed as the base before any report was costed, by a margin inside the noise.
- **Reports cost under 19 of the 23 changed terms.** The rows are not independent: the same 16 years, and the same year 12011, stand behind every one. The four exceptions are two base rules, material cover held at a week, and reported weeks left out. Three rows have an interval that excludes zero: the four-week mean and the material floor above it, and the untuned buffers below it.
- **Material cover held at a week or more** gives +0.47%, with an interval of 0.15% to 0.79%. The table after this list shows that any lower forecast does the same under that term.
- **A dearer lost sale does not help reports.** Charged at three times its margin, reports cost 0.81%. At ten times they cost 2.56%. Both intervals span zero. The retuned plan holds more finished stock and barely more materials, so the plant still waits for materials in 10 weeks of the year.
- **A shorter purchasing lead does not help either.** At one and two weeks reports cost 1.10% and 1.01%, and are dearer in 8 years of 16. The tuned plan then keeps almost no material cover, 0.06 and 0.1 weeks, and the plant waits for materials in 28.5 and 22.9 weeks of the year.
- **Leaving reported weeks out, as PW2c did,** gives +0.31%, with an interval of −18.8 to +28.8. It cannot be told from rescaling.
- **Everything else moves little, and all one way.** Tighter and looser lines, a purchasing lead of eight weeks, a second frozen week, building ahead, next-day output, shelf life of five and fourteen days, holding cost at 25%, a kit at half a case, Amendment D's buffer rule and no lead-in: the saving lies between −0.9% and 0.0%, it is negative in all twelve, and every interval spans zero. With the buffers left untuned, reports cost 0.39% and the interval stays below zero.
- **Where information would be worth most.** Knowing every order saves 26 to 28% when the schedule is fixed a week further ahead or chilled life is five days, against 6.5% in the base. Reports do not reach it there either.

**Material cover held at a week, with a forecast that is merely lower.** The same scaling as in [the base](#the-base), at this row's buffers and with no report read.

<!-- pw2d-floor -->
| Scaled forecast read by | -3.0% | -1.0% | -0.5% | +0.5% | +1.0% | +3.0% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Every decision | +229.7 (16) | +79.7 (16) | +40.4 (16) | -40.8 (0) | -82.6 (0) | -253.6 (0) |
| Depot targets | -2.7 (4) | -0.7 (4) | -0.3 (5) | +0.3 (9) | +0.6 (10) | +1.7 (10) |
| Plant schedule | +4.7 (10) | +4.7 (10) | +2.7 (10) | -3.1 (4) | -7.6 (4) | -27.8 (4) |
| Purchasing | +228.5 (16) | +76.2 (16) | +38.1 (16) | -38.1 (0) | -76.2 (0) | -228.5 (0) |

Each cell is the saving a year against the forecast as it is, with no report in either, and in brackets the years of 16 in which the scaled forecast is cheaper. As it is, the year costs 2,505.9.
<!-- /pw2d-floor -->

With a week of materials, any lower forecast saves. Scaled down half a percent with no information, it saves 40.4 a year, 1.6%, in all 16 years. The forecast with every report is 0.23% lower than the comparator's five weeks ahead, which at 76 a year for each 1% comes to about 17. The row's +11.7 is that effect. It is not a worth of the reports.

**Controls.** Inert items must admit no fact and move nothing.

<!-- pw2d-specific -->
| Seed | Inert items admitted | Forecast cells moved | Plan or cost cells moved | Closes a false claim was used |
| --- | ---: | ---: | ---: | ---: |
| 1731 | 0 | 0 | 0 | 0 |
| 12001 | 0 | 0 | 0 | 0 |
| 12002 | 0 | 0 | 0 | 0 |
| 12003 | 0 | 0 | 0 | 0 |
| 12004 | 0 | 0 | 0 | 6 |
| 12005 | 0 | 0 | 0 | 6 |
| 12006 | 0 | 0 | 0 | 0 |
| 12007 | 0 | 0 | 0 | 6 |
| 12008 | 0 | 0 | 0 | 0 |
| 12009 | 0 | 0 | 0 | 0 |
| 12010 | 0 | 0 | 0 | 0 |
| 12011 | 0 | 0 | 0 | 6 |
| 12012 | 0 | 0 | 0 | 6 |
| 12013 | 0 | 0 | 0 | 0 |
| 12014 | 0 | 0 | 0 | 0 |
| 12015 | 0 | 0 | 0 | 6 |
| 12016 | 0 | 0 | 0 | 0 |
<!-- /pw2d-specific -->

## Design of the third annual comparison

The third comparison addressed four problems with PW2c before any report was costed.

| Fault in PW2c | Fix |
|---|---|
| The comparator was weak. A plain four-week mean beat it by 29%. | Four plain rules compete with no reports. Each rule's five buffers are tuned to its lowest annual cost on the 16 development years. The cheapest is the base, and reports are added to it. |
| Supply could not respond. Production followed the historical path, which had already reacted to the generated orders. | Every policy runs its own plant schedule within line capacity, buys its own materials four weeks ahead and sets its own depot targets. From history a policy takes its starting stock, the plant's rated capacity and each day's yield, and nothing else. A test doubles what the historical plant planned and made, and checks that no policy's forecast, schedule, stock or cost moves. |
| The worker did not recover after events. | A reported week is rescaled to normal in the history the rule learns from, instead of being left out. A lasting change rescales the weeks before it. |
| No ranking looked at lead time. | A notice-time table, committed before any run, sets each event's notice beside each decision's time to react. |

The order of work is in the history.

1. [Amendment D](evaluation-plan.md#amendment-d--14-december-2026--notice-time-a-stronger-base-and-a-plant-that-responds) fixed the notice table, its predictions and the setup before anything ran.
2. The setup was built and measured with no reports.
3. The first setup had nineteen defects. Three threatened the comparison. The base forecast read 3 to 5% low, so a better forecast cost more. Half of every arm's cost was stock inherited from the historical plant, which no policy could change. The base also differed from the one the committed rule selected.
4. The setup was reworked. [Amendment E](evaluation-plan.md#amendment-e--14-december-2026--the-reviewed-setup-the-base-the-candidates-and-the-one-line-that-decides) records every change, what the setup shows by itself, the base, the candidates and the one line that decides. It also says, before the run, that a miss on cost is expected and why.
5. Only then was a policy that reads a report costed. The first run's tables are committed as it produced them (`c3236e4f`).
6. [Amendment F](evaluation-plan.md#amendment-f--15-december-2026--after-the-first-run-the-verdict-stands-two-rows-are-corrected-three-readings-are-added) records that run, corrects the single-answer rows it had built wrongly and adds three readings. It was committed before the second run, which gave the same deciding line.
7. The result held, but the value of South's end date depended on a long purchasing lead. [Amendment G](evaluation-plan.md?plain=1#L461) records that qualification, corrects nineteen other points and adds the checks to the replay command. It was committed before the third run, with this page's table markers, and the third run gave the same deciding line again.

### The company's week

Every Sunday close, for the week ahead:

1. **Forecast.** One rule forecasts each day, shop and product ten weeks ahead. A report says where and when to read a size off the orders. It moves a number only once the orders have moved more than 5% its way.
2. **Depots.** Seven order-up-to targets for each depot and product: the day's forecast plus a buffer. The buffer follows the spread of that depot and product's own recent forecast errors. Central tops each depot up every morning before orders.
3. **Plant.** The schedule for Monday to Sunday. A day's quantity is what the forecast says would run short over the next four or so days if nothing more were made, leaving out chilled stock that would expire first. Each line makes all its products every day, up to its capacity for that weekday.
4. **Buyer.** One order for each material, received on the Monday four weeks later. It brings stock on hand and on order up to the use the forecast implies for the next five weeks, plus a buffer. It buys to the sales forecast and not to the plant's own schedule.

Each day the plant makes its schedule times that day's yield, limited by capacity and materials. Orders are served from depot stock, oldest first. A case the depot does not have is a lost sale. A chilled case expires after seven selling days. Every policy starts ten weeks before the charged year, so the stock it carries into the year is its own.

| Term | Value | Status |
|---|---|---|
| Line capacity | First-year mean output by weekday ÷ 74.8% (juice lines) or 82.2% (snack line) | Output from the simulated company's records. Utilisation from the [Federal Reserve's G.17](https://www.federalreserve.gov/Releases/g17/20261016/table2_sup.htm), a national yearly average, which says little about one plant's weekday headroom. Tested at 85.2% and at [63.3%](https://fred.stlouisfed.org/data/CAPUTLG312A). |
| Schedule | Fixed at the Sunday close for Monday to Sunday | The simulated company's production plan records. No published range was found. One more frozen week is tested. |
| Every product every day | Changeovers sit inside capacity | The simulated company's records. [Krones](https://www.krones.com/en/company/press/magazine/trend/when-every-changeover-minute-counts.php) gives 10 to 15 minutes for a product change with a flush on its own fillers. |
| Output saleable the same day | | [Amendment B](evaluation-plan.md#economics-and-execution-fixed-for-all-four). Tested with output saleable from the next day. |
| Purchasing lead | Four weeks | A scenario from this attempt's brief, and no published range was found. The simulated company's own records show kits reordered the day they are used and delivered three days later. One, two and eight weeks are tested. The buyer orders once a week, so a lead under one week cannot be run. |
| Chilled life | Seven selling days, counting the day made | Amendment B. [Tetra Pak](https://orangebook.tetrapak.com/chapter/packaging-and-storage-orange-juice) gives about three weeks of total shelf life for chilled juice. Five and fourteen days are tested. |
| Lost sale and write-off | 0.26 and 0.74 a case | Amendment B. A lost sale is tested at three and ten times its margin. |
| Financing | 7.37% a year of a case's cost | Amendment B. A bank prime rate, below the 15 to 30% often quoted for full carrying cost. 25% is tested. |
| Material kit | 41.3% of a case's cost | The [Census Bureau's 2021 Annual Survey of Manufactures](https://cdn.www.census.gov/library/publications/2023/econ/e21-asm.html) puts cost of materials at $552.7 billion of $904.1 billion shipped for food manufacturing, and a case has two kits. One kit is therefore 61.1% / (2 x 0.74) = 41.3% of a case's cost, because the case's cost is 0.74 of its sale price. No figure for beverages alone could be read. Half a case is tested. |
| Lead-in | Ten weeks, not charged | A choice. The year without it is tested. |

## The phone moment and the opening line

These were recommendations written from the numbers above, before Amendment H chose the one-order demonstration in headroom-pw2e.md, which asks about a customer's order and not South's end date.

**The phone moment: South, asked as "when is the other supplier back on the shelf?" It shows the mechanism. It is not shown to save money.**

- **Nobody volunteers it.** South's rep says it unprompted in none of the 16 years.
- **The planner does not know it.** Sela hears the refit and the offer herself. She never hears of South.
- **It is the only answer on the registered screen.** For a company that already uses South's report and buys materials four weeks ahead, the end date is worth 18.3 a year, 1.14% of cost. Its interval stays above zero in 15 of the 23 rows of the robustness table, among them all four other plain rules. No other answer to any event is worth as much as 5 a year.
- **It rests on the purchasing lead.** At a two-week lead it is worth 13.0, with an interval of −7.8 to +33.8, and at one week −3.4. At eight weeks it is worth 43.9. The generated company's own records show materials arriving three days after they are ordered, which this model cannot run.
- **It rests on what the forecaster does without an end.** The interval above zero belongs to a forecaster that takes the lift to run on for a year. Under two other readings the mean is as large and the interval spans zero.
- **It is not a saving against a planner who never heard of South.** The whole report, end date included, is worth −2.8 a year, with an interval of −29.9 to +24.2.

So this page supports a phone moment that shows the mechanism: a question nobody volunteers the answer to, put to the one person who knows, with an answer that changes what the buyer orders. It does not support a sentence saying that the answer pays. No answer to any event is shown to be worth asking for on every set of terms tried.

The refit is the event known furthest ahead, ten days in every year. But Sela already hears of it four days ahead, and its report is worth 1.1 a year.

**The opening line.** Blocked demand, the small fridge, does not pay. Its report is worth −0.1 a year, with an interval of −0.4 to +0.3. It moves 54 cases, and the base loses 0.8 cases a year in its shop and weeks. An opening line built on the fridge would not survive this page. Neither would "her costs did not move", which the test cannot show, nor "the most valuable thing anyone knew was a date" without its terms. Two that would:

- "We told a planner everything her colleagues knew. Her forecast got better where the events were. We could not show that her costs fell."
- "The one answer worth having was a date, when the competitor would be back, and only for a buyer ordering a month ahead."

## What others found, and what was used

| Source | Finding | Use here |
|---|---|---|
| [Hariharan and Zipkin (1995)](https://doi.org/10.1287/mnsc.41.10.1599) | Notice from customers ahead of need improves performance in the way a supply lead time worsens it. | The notice-time table. |
| [Gallego and Özer (2001)](https://ideas.repec.org/a/inm/ormnsc/v47y2001i10p1344-1360.html) | Gives conditions under which advance demand information has no operational value. | Their case is notice longer than the decision needs. Ours is the other end: notice shorter than the time to react, which the notice-time table checks directly. The paper is cited for the idea that notice must be set against lead time, and not for a result. |
| [Özer and Wei (2004)](https://doi.org/10.1287/opre.1040.0126) | With limited capacity, advance information partly stands in for capacity and for stock. | Stock is cheap here, so it stands in for the reports. Capacity is varied both ways. |
| [Cachon and Fisher (2000)](https://ideas.repec.org/a/inm/ormnsc/v46y2000i8p1032-1048.html) | Sharing demand information cut cost 2.2% on average in their study. Shorter lead times and smaller batches cut it about 21% and 22%. | The same order appears here: a better plain rule and a plant that responds cut far more than reports do. |
| [Lee, So and Tang (2000)](https://ideas.repec.org/a/inm/ormnsc/v46y2000i5p626-643.html) | Shared demand information is worth most when demand is strongly correlated over time. | The base must use recent orders. The blend does. |
| [Fildes, Goodwin, Lawrence and Nikolopoulos (2009)](https://eprints.lancs.ac.uk/id/eprint/45487/) | In over 60,000 forecasts, large judgmental adjustments tended to help, small ones often hurt, and upward ones helped less than downward ones. | Small adjustments hurting is the reason for a 5% threshold and for the question screen. Large adjustments helping was not tested here: a report says where and when, and its size is always read from the orders. |
| [Oracle Retail Demand Forecasting](https://docs.oracle.com/cd/E75759_01/pdf/cloud/190/html/user_guide/output/datacleansing_pe.htm) | History is corrected for promotions and one-time events before forecasting. | Rescaling a reported week instead of deleting it. |

Not adopted: optimal policies under advance information or for perishables, lot sizing with sequence-dependent changeovers, and daily demand sensing. A better policy would lower every arm's cost. Papers cited for their existence only are listed in [Amendment D](evaluation-plan.md#what-others-have-already-found).

## Limits

- **This is the third attempt, and the setup changed after two earlier misses and the first run.** Every change is in an amendment committed before the run it governs: [D](evaluation-plan.md#amendment-d--14-december-2026--notice-time-a-stronger-base-and-a-plant-that-responds), [E](evaluation-plan.md#amendment-e--14-december-2026--the-reviewed-setup-the-base-the-candidates-and-the-one-line-that-decides), [F](evaluation-plan.md#amendment-f--15-december-2026--after-the-first-run-the-verdict-stands-two-rows-are-corrected-three-readings-are-added) and [G](evaluation-plan.md?plain=1#L461). The first run's tables are in commit `c3236e4f`, as produced.
- **The record has gaps.** Git shows the order of commits and nothing more. That no report was costed before Amendment E rests on notes kept outside the repository. The first run wrote into a page skeleton that was not committed before it. The first write-up was drafted while the runs were going, and several of its explaining sentences did not hold. Amendment G lists them.
- **Not shown is not shown absent.** The interval runs from 1.8% dearer to 1.6% cheaper, and the test's power at a saving of 1% is 0.22. One year in sixteen moves by 11%. Without that year the other fifteen average a saving of 0.65%, with an interval above zero, which is still under the bar. Leaving a year out was not registered and proves nothing.
- **Every choice was made on the same 16 years:** the rule, the blend, the recovery rule, the level correction, the buffers and the base. The sealed years were the only planned check. Amendment I retired them unopened, so no check on these choices remains.
- **The result depends on the base rule, and the base was picked inside the noise.** Three other plain rules give −1.15%, +0.27% and +1.44%. The blend is cheaper than the four-week mean by 26.7 a year, with an interval of −10.2 to +63.6.
- **One fixed use of a report is priced.** A reported week is rescaled, and the forecast follows. With its own tuned buffers that arm costs more than the comparator, so it is not the best use. A use that avoids the loss in year 12011 exists and reaches a quarter of the bar. No rule was chosen after seeing that, because it would be fitted to these years.
- **The purchasing lead is a scenario, and the simulated company's own records disagree with it.** The records show kits reordered the day they are used and delivered three days later. The four-week lead came from this attempt's brief, as the case in which early knowledge should matter most. The buyer orders once a week, so the model cannot run a lead under one week.
- **The cheapest plan is one no plant would run.** The line waits for materials in 11 weeks of the year. A stopped line costs nothing beyond the sales it loses, a lost sale costs its margin and nothing more, and holding a case costs its financing at 7.37% a year. At those prices the cheapest plan holds enough finished stock to serve nearly every case and runs materials thin. Reports are partly judged by whether they tip that plan over. Charging a lost sale more does not help them.
- **The buyer buys to the sales forecast, and not to the plant's own schedule.** After a shortage the plant wants more than the forecast's use, and the buyer has not bought it. The size of this was not measured.
- **The events are small.** Together they move 0.3% of the year's orders. Their sizes sit inside their cited ranges and were not changed. A company with larger or more frequent events could differ.
- **Plant cover and material cover are tuned constants.** Only the depot buffer follows each arm's own errors. The own-buffers table lets all five follow the arm.
- **The plant is easy to run:** every product every day, saleable the same day, changeovers inside capacity, no minimum run. Depots are topped up every morning with no transport time and no truck limit. Suppliers deliver in full and on time.
- **One more term is a proxy:** the kit's share of a case's cost is a figure for all food manufacturing. Half a case is tested.
- **The frozen 5% rule is weak both ways.** It withdraws some genuine reports and accepts some reports of nothing. A size is read only once the orders have moved 5%, which may read small events too large. That was not measured.
- **The accuracy gate scores 5% of the cells.** The rule that passes it was chosen on these years. The first eight weeks of each charged year are not scored, because the scale needs 60 weeks of records, and in 7 of the 16 years an event runs in one of those weeks.
- **Single-answer values are conditional.** All but "Is it happening?" price an answer for a company that already uses the report. Six of the eight "When did it start?" rows remove the whole report in some years, and five of them in most years.
- **These are ceilings on reporting.** Everyone reports the moment they know, nothing is misheard and asking is free. No loop ran and no message was read.

## Reproduce

```sh
python -m evaluator.value            # rebuilds every table on this page and fails if one differs
python -m evaluator.value --write    # refreshes the tables
python -m evaluator.notice           # the notice-time and Sunday-clock tables alone
python -m evaluator.headroom         # PW2b and PW2c, in headroom-pw2c.md
```

The first command takes about 35 minutes on six cores (`--workers 6`). It runs offline, needs no key and reads no message. It first re-derives every choice made before reports were compared, and stops if one is no longer the registered one or if knowing every order costs more than the base. PW2b and PW2c reproduce at commits `e9e412eb` and `d592ddf5`.

Two helpers print what stands behind single sentences. `evaluator.value.trace()` follows one product at one depot through one week, under the comparator and with every report. `evaluator.value.weeks(seed)` gives one year week by week: the company's chilled-juice orders, both forecasts of them, and each company's cost, lost cases and write-offs.
