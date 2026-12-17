# Evaluation plan · 13 December 2026

Frozen before the first replay of the redesigned company. This is a mechanism test on a fictional business. Development informed the design, including earlier results on seeds 1731 and 12001–12006 with a different generator. Real-world evidence has its own [public protocol](public-data.md). Never pool those results with this company.

## Commitments

- Build the default tour (1731) at central settings and report it separately. The inferential development panel uses **all 16** independent draws, 12001–12016. Never search for or drop a difficult calendar. A two-sided paired t test at 5% has about 80% power at a standardized mean difference of 0.75 with 16 draws (noncentral t, 15 df, noncentrality 3). Power is worse for smaller effects. The unit is a simulated year, not a shopper, a week, or an independent business.
- Sealed panel SHA-256 `6e252bfbdec7055ef39208472429467bce8466320058eeeb9c21f6335cfd5e0c`. Hash the exact ASCII bytes of one line `salt=` plus 64 lowercase hex characters, then 20 distinct decimal integers drawn uniformly without replacement from [10,000,000, 1,000,000,000), one per line in draw order. Every line ends in LF. The private file stays outside Git. Reveal and verify once in PW5 after freezing both versions. Run every draw once under the same rules. Report failures, corrections and broken seals. Do not select or refit on this panel.
- Message pipeline version (PW3b) — `007e6afa10d120b27c60a072f636b32650d44e62cc969dc06bd931e0d174274e`.
- Loop version (PW4) — pending freeze.
- Record every variant, including failures, in the [development record](headroom.md). State any amendment, its timing and its effect on comparability. Do not resize a scenario after seeing costs. Prefer the simpler method on a tie. Preserve all frozen comparisons even if another baseline wins.

## Company design fixed before scoring

[Settings](../settings.yaml) and [draw code](../company/design.py) are the specification. Continuous peaks are uniform, day offsets and durations are discrete uniform, scopes and slip choices are equiprobable. The tour uses midpoints, first scopes and a seven-day slip. Daily ramps, store/product dispersion bounded by the stated range and random case counts mean realized changes can differ from the peaks. The intervals below are **scenario assumptions anchored in evidence**, not confidence intervals. Dates, duration, conversation delays and scope choices are invented. The [system audit](data-tour.md#the-strong-erp-test) explains who has information.

| Mechanism | Peak on exposed lines | Start in 2025, jitter, duration | Evidence and mapping |
|---|---|---|---|
| Borrowed juice orders | +12–34% | Mar 12 ±12 days, 16–32 days | [Gruen & Corsten, fig 4](https://www.nacds.org/pdfs/membership/out_of_stock.pdf#page=22) report 26% cross-brand substitution on unavailability. Assume affected rival volume 1.5 times ours and 30–87% capture of switchers. 31% switching store is a different outcome. Four-day ramps. |
| Display fridge | −40–80% | Feb 20 ±10, 4–10 days | [Huse et al., fig 2](https://doi.org/10.1017/S1368980016002482) report 61 to 25 weekly units on one drink when hidden but available. A café display intervention is a rough analogue. Two-day onset. Half the draws have no catch-up. Otherwise 0–15% of missed cases in expectation over 1–3 days, front loaded. The 15% delayed purchases in fig 4 above bound the assumption, not measured repair recoveries. |
| Independent refit | −100% | Jun 2 ±9, 6–14 planned days plus 0/3/7/10 | A shop taking no orders imposes a physical zero. No automatic reopening bonus. |
| Apartment hotel block | −10–25% | Jun 20 ±10, 49–77 days | [Newing et al., fig 5](https://eprints.whiterose.ac.uk/id/eprint/84049/1/IdentifyingSeasonalVariations.pdf#page=21) find outside-catchment spending near half at peak at one resort grocer. Assume losing 20–50% of that trade. Ten-day ramps. Neither the lost share nor this hotel's impact was measured. |
| Pedestrian diversion | −10–25% | Jul 16 ±7, 10–24 days | [Wisconsin survey summarized on pp 58–59](https://rosap.ntl.bts.gov/view/dot/54114/dot_54114_DS1.pdf#page=63) reports 13% declines for gas/convenience and 17% for retail. Sales during much longer works proxy for kiosk orders. Three-day ramps. |
| Independent offer | +20–60% | Aug 18 ±11, 8–16 days | [ACCC, figs 4.9–4.10](https://www.accc.gov.au/system/files/supermarkets-inquiry_1.pdf#page=189) reports a mode near 20%. [Nakamura et al.](https://pubmed.ncbi.nlm.nih.gov/24632050/) find 51.7% higher carbonated drink sales with an end display at one store. Different treatments. Two-day onset with a fade toward 70% of peak. |
| Fewer facings | −3.4–10.2% | Sep 11 ±20, ongoing | [Eisend's meta-analysis](https://doi.org/10.1016/j.jretai.2013.03.003) averages 0.17 space elasticity across 1,268 estimates. First-order proxy for losing 20–60% of facings. |
| Second cabinet | +4–18% | Oct 4 ±21, ongoing | Same elasticity, about 25–100% extra effective space, strongest Fri–Sun and 35% as strong otherwise. Both lasting changes ramp for eight days. No identified latent POS demand or direct estimate of customer capacity. |

The W07 unexplained decline is an intentional 10–20% persistence challenge. Background one-day perturbations, the calendar, bookkeeping and replenishment blocks are fixed fixtures. Ordinary variability is checked against retail series before dispatch scoring. Coinciding events can share customers and products. Only the refit forces orders to zero. A sampled zero elsewhere is possible.

## Scoring and decision

At each of 52 Sunday closes, issue one Monday–Sunday plan from records available by close. Charge realized shortages and end-week leftovers in fictional units after daily replenishment. Start each week from the same historical stock. Sum each year's costs, including quiet weeks. No policy feedback. No reviewer edits in these comparisons. Never give the worker a latent effect, evaluator tag or future revision.

1. **Calendar** uses the calendar, robust recent demand and recent production performance. **Issued** keeps Calendar demand and takes the schedule literally. **Planner** uses Calendar and the planner's own reported beliefs and corrections from their knowledge dates. **Perfect as said** takes all eligible reports at first knowledge and dated revisions, including imprecise dates and scopes. **Perfect oracle** substitutes actual scope and dates at the same first knowledge time. Both have perfect access and selection of genuine events. Neither knows the simulated magnitude. Controls, background and the false claim generate no eligible report. A more informed policy can still lose.
2. **Cost gate** requires positive Planner minus as-said annual costs on average, two-sided paired t p < .05 across seeds and at least **1%** of mean Planner cost saved. One percent is a project materiality choice for recurring attention and implementation effort, not an estimated break-even point. Report the 95% paired interval, seed wins and weekly dependence checks.
3. **Accuracy gate** requires lower as-said mean absolute scaled error than Calendar **separately during and after**. Score the true affected store × SKU cells in every intersecting week, even before discovery, and the next four complete weeks. Ongoing changes have no after window. Count the union once per phase and seed, average cells within seed, then weight seeds equally. Scale by each series' mean absolute lag-52 training difference at that origin, requiring eight pairs and positive scale. Also report raw MAE for all origins. Directional gate only. No small-window significance claim.
4. **Specificity gate** requires zero admitted control/background facts and zero direct numerical effect from them. Compare outputs on their windows too. Count and disclose even indirect forecast or release movement from other events. Overlap, historical masks and shared depot stock can change rows. Indirect movement alone does not fail this attribution check. No per-event gain requirement.
5. The synthetic bar requires **all three gates**. For each event and each fact type, omit all its vintages from each ceiling, replay independently, and compare the affected depot × SKU cost on the union of event and after windows. Use true scopes for scoring only. Report wins and losses. Do not add rows. A type is low priority if as-said omission savings average under 0.1% of Planner annual cost or are positive on at most half the seeds. Always exclude the single-fridge example from proactive questions. Show the tour even if it breaks the intended story.
6. Compare seasonal naive, 4/13-week means, holiday-adjusted 4, calendar-adjusted 4, Adaptive and Calendar across store and depot series. Show the strongest simple alternative including cost. Use [corrected one-step DM](https://pkg.robjhyndman.com/forecast/reference/dm.test.html) on aligned weekly losses pooled over series and seeds (lag zero, Bartlett lag three sensitivity) and [90% model confidence sets](https://doi.org/10.3982/ECTA5771) on rolling MASE with 4,999 joint circular block samples, block four, seed 1729. Rank simple methods by MASE, prefer the earliest listed survivor in an unresolved set, with Calendar ahead of Adaptive. These diagnostics are exploratory. Use the paired annual test for the cost gate.
7. Sensitivities include seven-day knowledge delay, omitting South, loss from imperfect reports relative to oracle, concentration by week, split by drawn South peak at 23%, and Monday-only shipment. Use the full panel, no selection on measured savings.

## Loop gates for PW4 and PW5

Repeat the annual test and 1% threshold for Planner versus the loop. Capture at least **70%** of the incremental opportunity, defined as (mean Planner cost − mean loop cost) / (mean Planner cost − mean as-said cost). Nonpositive opportunity is inconclusive, never a pass. Report unclipped values, individual seeds and accepted, edited and ignored plans separately. An ignored plan with no actual replacement is unscorable. Report missingness and do not claim a pass from incomplete paired years.

Limit questions to two per person per ISO week. Count every ask, including skips. Two skips mute the issue. Zero questions on controls, background or low-priority gaps identified on development and frozen before PW4. Zero numerical changes from false, rejected, hypothetical or unconfirmed AI input in paired injection tests, including historical masks. A sincerely held estimate that later changes remains a dated belief. A wrong-store claim or a fabricated campaign must be quarantined or corrected. The ceilings assume eligibility is solved. The live loop must demonstrate this independently.

Counterfactual design received before this freeze. At least 20 pairs per transformation (end, store, tentative, withdrawal, wrong-store correction, paraphrase, shorthand, typo, clause order). Grade **joint exact pair accuracy**. Both members must yield the expected active fact type, scope and dates or absence, including expected correction or withdrawal. Require ≥90% macro across transformations, ≥80% within each, and zero active unsupported claims. Report source clusters and counts. Variants of one conversation are dependent. The replayed wording cases are development diagnostics, separate from the sealed company panel.

## Amendment A · 13 December 2026 · diagnose the existing decision

PW2b missed both materiality and post-event accuracy. Before any new comparison, freeze a diagnostic on the same 16 development years, under the same shocks and Sunday information. Leave the generator, workers, gates, sealed commitment and conversation pipeline intact. Keep the released study (`7f213ec`) reproducible. These switches cannot select a winner.

Measure Planner minus Perfect as said over the year and in each incident's original depot-item windows. In turn, (1) replace the weekly target by daily order-up-to targets using the worker's day profile and a square-root scaled buffer, keeping Sunday resets and week-end penalties, (2) reserve stock and releases by account using trailing four-week shares for opening stock and proportional forecast shares for the weekly buffer, (3) zero the safety buffer, (4) carry Central and local balances instead of resetting either, (5) price the risk of expiry by treating remaining chilled cases as a write-off at week end in place of their leftover penalty, at the same gross cost to margin ratio as the candidate study. This last probe is an extreme terminal valuation, without physical ages. Keep the original policy for that valuation. (6) Remove Planner's two briefings by substituting Calendar. (7) Compare Adaptive minus said with its short response switched off, which recovers Calendar. Keep all other inputs fixed where possible. Scoped gaps can overlap and include unrelated changes. Show separate all-vintage omissions for attribution. Do not treat these probes as operating policies or additive causal effects.

After diagnosis, commit a second dated amendment fixing the candidate order, economics, rules, sensitivities and choice before comparing candidates. Use no loop scores. Report even a universal failure. No sealed evaluation in this study.

## Amendment B · 13 December 2026 · selection before candidate replay

The single switches in [Amendment A](#amendment-a--13-december-2026--diagnose-the-existing-decision) gave annual gaps of 2,705 originally, 2,702 carrying balances, 722 with daily targets, −1,060 without pooling, −987 without buffers and 18,630 with a punitive chilled close. That last number prices even fresh leftovers as total losses. Measure actual age instead. Planner knowledge off gave 2,873 against 211 with a fast statistical response. A larger opportunity at finer resolution is **not** the prior implied by these checks.

**Choice rule.** Rank by fit to the existing records, job and decision clock, preferring fewer invented operations. Choose the first candidate in this order passing all three original gates. Otherwise retain the first as a failure. Never optimize the percentage or select on the tour, oracle, stresses or loop scores. Secondary comparisons against Adaptive use its own denominator. The calendar and reports stay on the original weekly clock, including for daily replenishment. The published PW2b post-event forecast miss is therefore already a reason to expect *no pass*. This tests the economic consequence of changing the job alone. A new forecaster would require separate registration.

1. **Daily depot top-up.** The supply planner approves seven daily order-up-to levels by depot and SKU on Sunday. Each morning dispatch subtracts actual carried stock and replenishes before orders. All ten items stay in scope, with commercial life for chilled juices. The exports already have daily stock, output and tickets. The [Oracle Retail DC interface, table 2-11](https://docs.oracle.com/cd/E15185_01/apcro/pdf/140/apcro-140-impg.pdf#page=34) specifies review weekdays, pack, cost and shelf life. A [fresh distribution example](https://www.relexsolutions.com/news/kronan-improves-product-availability-and-inventory-efficiency-with-relex/) illustrates the waste and availability trade-off.
2. **Weekly release with carry.** Same planner, one Sunday quantity against stock and expected output, shipped as output arrives. This is the closest match to the [existing weekly approval](forecast.md) and a single review day in the DC model. It ranks second because it cannot re-order after large early losses even on short-life lines.
3. **Van load.** Daily speculative sales on one independent route per depot (08–15), with a separate pooled chain desk (01–07). A route supervisor uses history and the approved profile before departure. Unserved stops lose sales. Unsold product returns to that route's stock. [SAP's visit list](https://help.sap.com/docs/SAP_S4HANA_ON-PREMISE/e322becd165844e5868e590bc8efafaf/8a45a7a22a6f40eb9ed9bb1ff586d3f1.html) explicitly allows forecast loads and driver information. [Utz, Item 1](https://www.sec.gov/Archives/edgar/data/1739566/000162828026007757/utz-20251228.htm) documents direct delivery. The speculative channel, vehicle space and routes are assumptions. Direct delivery alone does not establish van sales.
4. **Account replenishment proxy.** A supplier account planner sets daily stocks for each supermarket (01–07), pooling the remaining accounts by depot. Assume dedicated consignment buffers with simulated on-hand and wholesale tickets as withdrawals. Lost withdrawals and stock at risk are the costs. [Real VMI](https://help.sap.com/docs/SAP_ERP/65b1545de4cf409db91e81c6da53db5a/c09dc7536e8e2a4be10000000a174cb4.html) needs customer stocks and sales. Neither is in this company. This proxy measures segregation and top-up at account level only. No independent is silently converted to VMI.

### Economics and execution fixed for all four

Normalize a case sale to one unit for all SKUs. Use 0.26 lost gross contribution, 0.74 per unsaleable case at zero salvage and 0.74 × 7.37% / 365 per case-night, including Central. [Utz Item 7 and shipping policy](https://www.sec.gov/Archives/edgar/data/1739566/000162828026007757/utz-20251228.htm) gives 24.9–26.2% gross margin and shipping and handling of 50.1/1,409.2 to 52.8/1,438.8 million in FY24–25. [Lifeway Item 7](https://www.sec.gov/Archives/edgar/data/814586/000168316826001886/lifeway_i10k-123125.htm) gives 26.0–27.4% on a chilled drinks analogue. The [2025 US prime rate](https://fred.stlouisfed.org/series/RIFSPBLPNA) proxies financing only. Scheduled trips have fixed mileage, no extra truck, normal outbound handling embedded in margin. For speculative returns charge one additional handling equivalent of 0.036 per returned case and show zero as a sensitivity. These are mappings from accounts, not measured marginal rates or comparable money to PW2b.

[ASHRAE §1.5](https://handbook.ashrae.org/handbooks/R18/IP/R18_Ch38/r18_ch38_ip.aspx) gives 3–4 weeks for chilled juice. Apply [Coles §7, p. 86](https://updates.existco.com.au/GS1/Coles%20Supply%20Standards_Updated%2017%20June%202021.pdf#page=86)'s 75% life on receipt analogue to 28 days. Permit seven selling days from production inclusive, then write off. This is a conservative commercial cutoff across channels. Ambient stock carries without expiry. Stress five days and fourteen days (shorter shelf life and a relaxed reserve). Start once from observed opening stock as fresh because dates are absent. Split local stock by preceding 28-day ticket share. Issue earliest-expiring cases first, retaining age in transit. Apply dated output before picks. Ration projected weekly and physical daily supply by product, pro rata with largest remainders. No backfill of earlier losses. Close with remaining usable stock carried at book value, no end charge beyond holding. Report closing inventory. Historical production stays exogenous. No change to people, shocks, dates, magnitudes, or messages.

Keep PW2b's weekly buffer. For daily targets use the same item service quantiles as PW2b on pooled standardized daily errors from Calendar's preceding 16 completed weeks at the relevant aggregation. These fixed service choices need not minimize the new expense. Recover the dated profile behind each Sunday forecast, with no midweek forecast revision. Recalculate replenishment from physical balances each day. Van capacity in cases is the ceiling of the route's 95th percentile of first-year daily tickets, rationed proportionally across SKUs. Assume enough line-haul and chain capacity. Keep all days and all products in annual costs in every candidate.

### Unchanged gates and additional reporting

Use the original 52 weeks, all 16 draws, separate tour, same policies and paired tests, MASE windows, direct rejection and indirect movement checks. Report both ceilings against both comparators for every candidate. Show individual costs, wins, intervals, weekly dependence and omissions. For scoped omissions include local charges aggregated to the affected depot, excluding joint Central expenses. Also report whole-system annual differences. Preserve both event and type screens, the explicit fridge exclusion and all loop requirements. Stress seven days of delay, omission of South, the 23% split, report errors versus oracle, a reopening believed seven days later than stated on each refit vintage, and Monday-only shipping (hold subsequent releases until the next week’s review). Report all stresses separately. The original PW2b checks remain available. No confirmatory interpretation after development on the same panel.

## Amendment C · 13 December 2026 · post-review timing diagnostic

After the four registered comparisons, review identified a difference between the assumed physical cutoff and [ERP posting at daily close](schema.md#files-and-time). The primary comparison assumes a separate physical count of cleared finished cases before loading. The exports alone cannot support that assumption. Before running this extra check, specify a second clock for all four jobs and all 17 open years. Admit each day's output to Central only after service that day, before aging. Production day still counts toward commercial life. Keep the approved forecast, projected cap and all costs fixed. Compare Planner and as said, reporting development means and the tour separately. Also break down Weekly Planner's existing life stresses by physical losses and write-offs to explain the non-monotone costs. These checks cannot change the choice, gates or main scores.

Review also prompted stricter as-of filtering on entry to the day splitter (previously filtered inside), excluding the tour from the specificity summary as well as inference, and additional coverage and worksheet parity checks. Keep the exact rejection invariant on the separate tour. Report any change to the original results.

## Amendment D · 14 December 2026 · notice time, a stronger base and a plant that responds

PW2c missed on all four jobs, and its review showed four faults a reader would raise whether or not reports pay.

1. **The comparator was weak.** A calendar-adjusted four-week mean with no reports cost 29% less than Planner on the daily job. The worker's buffers came from the weekly job.
2. **Supply could not respond.** Production followed its historical path, which had already reacted to the real orders. A report could only move a fixed supply between depots.
3. **The worker did not recover.** After an event it forecast worse than the same worker with no reports, in every job.
4. **No ranking looked at lead time.** A daily depot target follows the orders almost as fast as anyone could warn about them.

This is the last attempt on this company. It fixes those four faults first. If reports still miss the bar, the company stays as a demonstration of the mechanism with that finding, and no further attempt is made.

This amendment was committed before any forecast, plan or cost was computed for the attempt. Only the notice table below had been computed, from the orders and the knowledge records. Events, sizes, people, messages, seeds, the sealed commitment, the three gates and the 1% bar do not change. PW2b (`7f213ec`) and PW2c (`3fd625c`) stay reproducible at their commits. No loop runs on the company here. A second amendment fixes the candidate ranking and the choice rule, after a cold review of the setup and before the first comparison of reports.

### What others have already found

A bounded search came before the design. A claim is used below only if it was read on an opened page. The search could not open most publisher pages, so several well-known papers are cited for their existence and abstract only.

| Source | What it says | What is taken from it |
|---|---|---|
| [Hariharan and Zipkin (1995)](https://doi.org/10.1287/mnsc.41.10.1599), Management Science 41(10) | Notice from customers ahead of need improves performance in the way a supply lead time worsens it. | Set each event's notice beside each decision's time to react. |
| [Gallego and Özer (2001)](https://ideas.repec.org/a/inm/ormnsc/v47y2001i10p1344-1360.html), Management Science 47(10) | Base-stock policies that depend on the advance information are optimal. The paper gives conditions under which that information has no operational value. | A report can pay only where it arrives before the decision's own reaction time has passed. |
| [Özer and Wei (2004)](https://doi.org/10.1287/opre.1040.0126), Operations Research 52(6) | With limited capacity, advance information can partly stand in for capacity and for stock. | Expect value where stock is a poor substitute, which is the chilled lines. Test tighter and looser capacity. |
| [Cachon and Fisher (2000)](https://ideas.repec.org/a/inm/ormnsc/v46y2000i8p1032-1048.html), Management Science 46(8) | In their numerical study, sharing demand information cut cost by 2.2% on average and 12.1% at most. Shorter lead times and smaller batches cut it by about 21% and 22%. | A prior. Information alone is worth low single digits in a stylised chain, and fixing the operation is worth more. PW2c's 29% from a better plain rule fits that. |
| [Lee, So and Tang (2000)](https://ideas.repec.org/a/inm/ormnsc/v46y2000i5p626-643.html), Management Science 46(5) | Sharing demand information is worth most when demand is strongly correlated over time. | Store and item orders here carry persistent shocks, so recent orders already tell a plain rule a lot. The base must use them. |
| [Fildes, Goodwin, Lawrence and Nikolopoulos (2009)](https://eprints.lancs.ac.uk/id/eprint/45487/), International Journal of Forecasting 25(1) | Over 60,000 forecasts at four companies. Larger judgmental adjustments tended to improve accuracy, smaller ones often reduced it, and upward ones helped less than downward ones. | A report moves a number only after the orders move more than 5% its way. A speaker's size is never used. An answer worth under 0.1% stays off the question screen. All three rules were already frozen. |
| [Oracle Retail Demand Forecasting, data cleansing](https://docs.oracle.com/cd/E75759_01/pdf/cloud/190/html/user_guide/output/datacleansing_pe.htm) | Before forecasting, history is corrected for stockouts, promotions, outliers and one-time events. Promotional demand is removed to leave a baseline. | Rescale a reported window back to normal in the history. PW2b and PW2c deleted whole weeks instead. |
| [King and King (2013)](https://opexsociety.org/bookstore/the-product-wheel-handbook-creating-balanced-flow-in-high-mix-process-operations/), The Product Wheel Handbook | Process plants run products through shared equipment in a fixed repeating order. | Every product runs on each production day, as the production records show. |
| [Federal Reserve G.17](https://www.federalreserve.gov/Releases/g17/20261016/table2_sup.htm), 16 October 2026 | Capacity utilisation, 1972–2025 average: beverage and tobacco 74.8%, food 82.2%. Beverage and tobacco reached 85.2% in 1994–95 and its [annual average](https://fred.stlouisfed.org/data/CAPUTLG312A) was 63.3% in 2025. | Line capacity. |
| [Tetra Pak, Orange Book chapter 9](https://orangebook.tetrapak.com/chapter/packaging-and-storage-orange-juice) | Chilled juice in plain bottles has a short shelf life of about three weeks. | Supports the 3–4 weeks already used. The seven selling days stay as in Amendment B. |
| [Krones (2026)](https://www.krones.com/en/company/press/magazine/trend/when-every-changeover-minute-counts.php) | On its fillers a product change with a flush takes 10 to 15 minutes. | Changeovers are small beside a day's run. They are left inside the capacity figure. |

Read as citation and abstract only, and used as background: [Bakker, Riezebos and Teunter (2012)](https://econpapers.repec.org/RePEc:eee:ejores:v:221:y:2012:i:2:p:275-284) and [Nahmias (1982)](https://ideas.repec.org/a/inm/oropre/v30y1982i4p680-708.html) on perishable inventory, [Davydenko and Fildes (2013)](https://eprints.lancs.ac.uk/id/eprint/67185/) on measuring adjustments, and Broekmeulen and van Donselaar (2009, [doi](https://doi.org/10.1016/j.cor.2009.01.017)), whose rule corrects the stock position for what is expected to expire. The plant rule below does the same thing in a plainer way. Its full text was not read.

**Not adopted.** Optimal policies under advance information and optimal ordering of perishables would lower every arm's cost. The planner here uses rules a person can check, and a better policy is left open. Lot sizing with changeovers that depend on the sequence is not modelled. Daily demand sensing is not modelled: every decision stays on the weekly Sunday clock that the knowledge records use, which is slower than some real systems and so favours a report. Vendor claims with no documentation were left out.

**Not found.** No published range could be confirmed for how far ahead food plants freeze a schedule, or for supplier lead times on juice concentrate and packaging. The schedule clock comes from the company's own records. The purchasing lead time is a scenario, tested over a wide range. The only figures seen were a six-week wait for a fruit ingredient in a [trade article](https://newhope.com/business-management/how-ingredient-lead-times-can-sink-your-business) and 40 to 60 weeks for closures at the peak of a [resin shortage](https://tricorbraun.com/blog/closures-and-liners-shortage-what-s-happening-and-what-to-expect.html).

### Notice time

`python -m evaluator.notice` rebuilds this table from the orders and the knowledge records. It computes no forecast, plan or cost. Each cell is the median over the 16 development years, with the lowest and highest in brackets. Days count from the true start unless the heading says otherwise.

<!-- notice -->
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
<!-- /notice -->

- **Cases** is the year's orders with the event minus the same year without it, under the same noise. **Of the year** divides by the loop year's orders.
- **First to know** is the earliest person in the knowledge records and the chance they say it unprompted. **Planner knows** is when Sela herself hears.
- **Orders show onset** uses a rule written to favour the data. It is told the true stores, products and direction, which no working monitor knows. For a trailing window of 1, 3 or 7 days, take the event's own stores' cases over the same products' cases at every other store. Onset is shown at the first close where that ratio sits three standard deviations from its mean over the 182 days before the start. The count is the number of years in which that ever happens while the event lasts.
- **Orders show end** is the first close after the true end where the ratio has moved three of those standard deviations back from its own mean during the event. It counts only in years whose onset was shown.
- **Onset gap** and **End gap** are the days from first knowledge to the orders showing onset and end. A positive gap means the person is ahead of the data. The end gap assumes the person's first report carries an expected end, which **Stated end error** scores against the true end.

**How long each decision needs.** Every decision is fixed at a Sunday close, so a fact waits up to six days for the next one.

| Decision | Fixed | First stock that can differ | Time to react |
|---|---|---|---|
| Daily depot targets | Seven targets at the Sunday close | Monday's load | 1 to 7 days |
| Plant schedule | Monday to Sunday output at the Sunday close, as in the production plan records | Monday's output | 1 to 7 days for the first cases, up to 14 for the whole week's volume |
| Purchasing | One order per material at the Sunday close | The Monday four weeks later | 29 to 35 days. 15 to 21 at two weeks, 57 to 63 at eight |

**Predictions, made before any run.**

1. **No onset can pay beyond what Sela already hears.** South's rep is one day ahead of the orders at the median. The refit and the offer are known 10 and 5 days ahead, but Sela hears them herself 4 and 2 days ahead, so the rep adds 6 and 3 days, less than a week. The other onsets are learned after the start, and the orders rarely show them at all because they are small.
2. **Ends can pay under the depot targets and the plant schedule.** A person states the end a median of 22 days before the orders show it for South, 27 for the refit and 11 to 69 for the rest. That is longer than both decisions need. It is shorter than purchasing needs, except for the hotel.
3. **Only South moves enough cases to matter.** It is 0.20% of the year's orders. Every other event is under 0.05%. A rule with four weeks of memory misreads about a week and a half of South's lift on the way up and again on the way down, 2,500 to 3,000 cases in all, two thirds of them chilled. If about half the shortfall is lost at 0.26 and about a quarter of the chilled surplus is written off at 0.74, South is worth 100 to 450 a year. Each other event is worth under 20.
4. **Purchasing shows nothing at two, four or eight weeks.** Materials do not expire and holding them is cheap, so stock stands in for the report.
5. **The fridge does not pay.** It moves 54 cases.
6. **By decision:** the plant's chilled schedule and the depot targets carry South's value, and they need each other. A plant that makes more juice gains little if the South depot's target does not rise.
7. Whether the total clears 1% depends on the comparator's annual cost, which is not measured yet. With PW2c's daily job the strongest plain rule cost 31,044, where 1% is 310. A tuned base with a plant that stops overproducing should cost much less.

### What is built before any comparison of reports

**Forecast.** A new module, `outlook.py`, forecasts each day, store and product several weeks ahead. Four plain rules compete: the worker's 26-week trimmed level (Calendar), Adaptive, the calendar-adjusted four-week mean, and a blend that moves the 26-week level part of the way to a short mean. The blend is added because store orders carry persistent shocks and a forecaster would ask for it. Its two settings are the short mean's length (2, 4, 6 or 8 weeks) and the share of the way moved (0.2 to 0.8 in steps of 0.1). They are chosen by one-week store error on the development years, with no cost in view.

**Recovery.** A report still never sets a size. For a temporary event the orders of each reported week are divided by that week's own observed ratio to normal, so the rule keeps learning each store's level but not the event. The size carried forward is the ratio over the latest seven reported days. For a lasting change the weeks before it are multiplied by the observed ratio, and the weeks after it are used as they are. A shut shop's days are left out. A weekly ratio under a quarter or over four is too thin to rescale, and those days are left out too. The earlier treatment, which left every reported week out, is kept as a switch. The new one is adopted only if Perfect as said then has lower error than before in the four weeks after events and no higher error during them, on the development years, with no cost in view.

**Supply.** A new module, `supply.py`, replaces the historical production path for every policy.

- *Plant.* Each Sunday the schedule for Monday to Sunday is fixed, as in the production plan records. Each line makes every one of its products each day. For each product and day the plan is the cover target minus the stock position, never negative. The cover target is the forecast for the next few days, the number of days being one tuned setting for chilled lines and one for ambient. For chilled products the position leaves out stock that the forecast says will expire before it sells. A line's daily capacity is its mean output on that weekday in the first year of records, divided by the cited long-run utilisation: 74.8% for the two juice lines and 82.2% for the snack line. Work beyond capacity is shared pro rata and the shortfall rolls to the next day. Changeovers are inside the capacity figure.
- *Output.* A day's output is the policy's own plan times that day's historical ratio of cases made to cases planned, capped at capacity and by materials on hand. No policy sees the historical quantities. A day's output can be sent and sold the same day, as in Amendment B.
- *Purchasing.* Each Sunday one order per material arrives on the Monday four weeks later. It raises stock on hand and on order to the forecast use over the next five weeks plus a tuned cover. A kit is charged the financing rate on half a case's cost each night, which overstates what a kit is worth.
- *Dispatch.* PW2c's daily job: seven order-up-to targets per depot and product at the Sunday close, replenished each morning before orders. The target is the day's forecast plus a service quantile of the base rule's own past daily errors, one tuned quantile for chilled and one for ambient. Those errors are computed without reports in every arm, so a report moves only the cells it names.
- *Start.* Finished stock, depot stock and materials on hand come from the last close of 2024. Opening cases count as fresh, as in Amendment B. Material orders already in flight equal the forecast use of their weeks. The opening stock was built by a plant that ran without shelf life, so some of it may expire in the first week under any policy. The bar uses the full year's cost. The first four weeks are also shown apart.
- *Charges.* As in Amendment B: 0.26 per missed case, 0.74 per case written off after seven selling days, 0.74 × 7.37% / 365 per case-night. Ambient stock does not expire.

**Base.** For each of the four rules, with no reports, the five settings are tuned to the lowest mean annual cost over the 16 development years. The search is coordinate descent over fixed grids, from a fixed start, until a full pass changes nothing. A tie goes to the smaller buffer. A best value at the edge of a grid extends the grid by one step. The base is the rule with the lowest tuned cost. Buffers are therefore tuned on the same years the comparison uses, and the sealed years in PW5 are the check on that.

| Setting | Grid | Start |
|---|---|---|
| Depot service quantile, chilled and ambient | 0.50, 0.60, 0.70, 0.80, 0.85, 0.90, 0.95, 0.975, 0.99, 0.995, 0.999 | 0.90 |
| Plant cover in days, chilled | 1 to 5 in steps of 0.5 | 2 |
| Plant cover in days, ambient | 2, 3, 4, 5, 7, 10, 14, 21, 28 | 7 |
| Material cover in weeks | 0, 0.5, 1, 1.5, 2, 3, 4 | 1 |

**Comparison, once the setup has been reviewed.** The comparator is the base with the two reports Sela already gets. Perfect as said and Perfect oracle are the same base with every report. The settings stay at the base's values in every arm. The test is the frozen one: paired over the 16 development years, two-sided p < .05, at least 1% of the comparator's mean annual cost, with seed 1731 shown separately. The accuracy gate keeps its wording: Perfect as said must have lower error than Calendar during and after events. It must now also beat the base without reports in both phases. The specificity gate is unchanged, and it is checked on forecasts, targets, schedule, orders and cost.

## Amendment E · 14 December 2026 · the reviewed setup, the base, the candidates and the one line that decides

Amendment D fixed the notice table, its predictions and a setup. The setup was built and measured with no reports. Before any policy that reads a report was costed, a reviewer who had not seen the reasoning read it and ran it. They raised 19 defects and 6 concerns. Three of them would have made the comparison meaningless. The setup was reworked. This amendment records every change from Amendment D and the reason for each, what the reworked setup shows by itself, and then the base, the candidates, the choice rule and the single line that decides.

The order of work is in the history: Amendment D (`c128464c`), the first setup (`1792a590`), the reworked setup and its tests (`127a53c0` and `ae609c3f`), this amendment, then the first run that costs a report. When this was committed, no cost had been computed for any policy that reads a report. Arms called "every order known" replace a forecast with the orders that came. They read no report.

### What the review found and what changed

| Finding | What was done |
|---|---|
| The base forecast read 3 to 5% under orders all year. A 15% trimmed mean reads low on skewed orders, and the one-week store error that chose the rules rewards a low reading. | Each shop's 26-week level is scaled so that its depot's total for each product equals the plain mean. Signed company error by weeks ahead is in the rule table. The released rules are unchanged. |
| At the tuned buffers a better forecast cost more. Material cover had been tuned in steps of half a week around the low forecast, so knowing every order cost 230 more a year and a lower buyer's forecast was rewarded whether or not it was right. | The level correction. Material cover is tuned in steps of 0.02 week. The buyer now buys for the production the forecast implies, which runs a few days ahead of sales. A check must pass before any report is costed: at the base's buffers, knowing every order must save on average across all three decisions, and no single decision may be reliably dearer for it. It passes (below). |
| 46.5% of every arm's cost was stock inherited from the historical plant expiring in week one. The bar, 1% of that cost, was larger than every case a report could reach. | Every policy starts ten weeks before the year, from the stock on record that day. Those weeks are not charged. The charged year is the same 52 weeks. This roughly halves the bar in units, which favours a pass. It is the standard remedy for a start-up transient, and the year under Amendment D's start is still run and shown. |
| The base was not the one Amendment D's rule picks. A fifth rule, a blend whose move fades with weeks ahead, was added after the first tuning showed costs. | The base is the cheapest of Amendment D's four rules. The damped blend is run as a check and cannot be the base. |
| The depot buffer sat at the largest error of sixteen weeks, three steps past the one step Amendment D allowed. Its scale did not fit: scaled errors spread more at busy depots. | The buffer is a tuned multiple of the root-mean-square of each depot and product's own scaled daily errors over the sixteen weeks just closed. The multiple is tuned from 0 to 8 in steps of 0.25. |
| No arm could lower a buffer, because every arm's buffer came from the no-report errors. | Each arm's buffer comes from the errors of the ledger its depots read. Inert items still move nothing, because they change no forecast. Amendment D's rule is run as a check. Plant cover and material cover stay tuned constants, the same in every arm (see limits). |
| A kit was financed at half a case's cost, with no source. | A kit is financed at 41.3% of a case's cost. The US Census Bureau's Annual Survey of Manufactures for 2021 puts cost of materials at $552.7 billion of $904.1 billion shipped for food manufacturing, 61.1%, and a case has two kits. No figure for beverages alone could be read. Amendment D's half is run as a check. |
| "Cases over capacity" counted only yield above plan. | The model records the days the schedule fills each line, and each line's output over capacity in its busiest quarter. |
| The build-ahead option dropped work it could not move earlier. | Rewritten. Each day first makes what it needs from the stock the plan expects, then builds ahead only where the line has room. A test checks that it never plans to lose more than the default. It stays a check. |
| The accuracy gate left out the test Amendment D added. | Both comparisons are inside the gate: lower error than the released Calendar rule and than the base without reports, during and after events. |
| South's report does not show in one-week store error. | The week's miss by depot and product in each event's scope is reported beside it. The gate is unchanged. |
| The report code offered many verdicts. | One line decides (below). No other table carries a verdict. |
| The tuned base lets the plant run short of materials, and shelf life never binds once inherited stock is gone. | Stated below with the numbers. A check holds material cover at a week or more. |
| The detection rule in the notice table fires without the event. | A column counts the years in which it does. |
| The frozen 5% rule withdraws some genuine reports and accepts some reports of nothing. | Counted below. The rule is not changed. |
| An offer known ahead is sized at the company's holiday lift. | Stated in the worker guide. Kept from the released worker. |
| Amendment D said a shortfall "rolls to the next day". | The code keeps no backlog, and that is the rule. A sale the plan expects to miss is lost, and each day's quantity is worked out afresh. |
| Sources and scenarios were mixed, and some terms were not in Amendment D. | The table of terms below. |
| Production, transfer and sale share a day. | Stated. A check makes output saleable only from the next day. |
| How optimistic the tuned base is was not measured. | Measured on split halves below. |

### The setup as it now stands

**Forecast.** The four rules of Amendment D, each with the level correction. The blend's two settings were chosen again on Amendment D's grid by one-week store error: two weeks and 0.4 (0.7788). One and three weeks, beside the grid, are worse (0.7828 and 0.7821 at best), so the grid's edge is a true low. Company forecast over orders, one and five weeks ahead: Calendar −0.19% and −0.31%, Adaptive +0.33% and +0.25%, the four-week mean −0.01% and −0.06%, the blend −0.12% and −0.21%. The released Calendar rule reads −4.86% and −4.98%.

**Recovery.** Rescaling is adopted under Amendment D's rule. With every report as said, one-week store error inside event scopes is lower than leaving reported weeks out, during events and after them, under every rule. For the blend: 0.8346 during and 0.8362 after, against 0.8697 and 0.8490 when left out, and 0.8770 and 0.8509 with no reports. The rule was chosen because it scores better on these 16 years, and the accuracy gate is scored on the same years. Only the sealed years can test it.

**Start.** Every policy starts at the close of 20 October 2024, ten weeks before the charged year, from the finished stock, depot stock and materials on record that day. Ten weeks is the longest lead-in the records allow, because a rule needs 26 weeks of orders and a buffer needs 16 weeks of the rule's own errors. Material orders in flight on the first day equal the forecast use of their weeks. Line capacity is the plant's and is fixed from the first year of records, whenever a policy starts.

**Depots.** Seven order-up-to targets at the Sunday close: the day's forecast plus the buffer times the square root of the forecast. PW2c capped a week's releases at Central stock plus planned output. That cap is off. Each morning's release is limited only by the cases Central holds.

**Plant.** As in Amendment D, without a backlog. A line asked for more than its capacity shares it between its products in proportion.

**Buyer.** As in Amendment D, with one change. The plant makes a product some days before the orders it is for, so the buyer adds up the forecast that many days further on: the plant's cover in days, rounded up, and a week at most.

| Term | Value | Status |
|---|---|---|
| Line capacity | First-year mean output by weekday ÷ 74.8% (juice) or 82.2% (snacks) | Output from the company's records. Utilisation from the Federal Reserve's G.17, a national yearly average for the industry, which says little about one plant's weekday headroom. Tested at 85.2% and 63.3%. |
| Schedule | Fixed at the Sunday close for Monday to Sunday | The company's own production plan records. No published range was found. One more frozen week is tested. |
| Every product is made every day | | The company's own records. Changeovers sit inside capacity. |
| Output saleable the same day | | Amendment B. Tested with output saleable from the next day. |
| Purchasing lead | Four weeks | A scenario. No published range was found. Two and eight weeks are tested. |
| Chilled life | Seven selling days, counting the day made | Amendment B. Five and fourteen are tested. |
| Lost sale, write-off | 0.26 and 0.74 a case | Amendment B. |
| Financing | 7.37% a year of a case's cost | Amendment B: a bank prime rate, below the 15 to 30% often quoted for full carrying cost. 25% is tested. |
| Material kit | 41.3% of a case's cost | Census Bureau figure for all food manufacturing. Half a case is tested. |
| Lead-in | Ten weeks, uncharged | A choice. No lead-in is tested. |
| A lasting change is sized from its latest 28 days; a temporary event from its latest 7 | | Choices made with the forecaster, before any cost. |

**Tuning.** Amendment D's rule, on finer grids: coordinate descent from a fixed start until a full pass changes nothing, a tie to the smaller buffer, one step allowed past each edge, the lowest tuned cost of the four rules is the base. The grids are finer because one step of Amendment D's material grid was worth about 770 a year, twenty times the bar. One buffer at a time can stop short where two buffers trade off, so the search now ends only where no setting within one step of it, in any combination of the five, is cheaper.

| Setting | Grid | Start |
|---|---|---|
| Depot buffer in spreads of own error, chilled and ambient | 0 to 8 in steps of 0.25 | 2 |
| Plant cover in days, chilled | 1 to 6 in steps of 0.25 | 2 |
| Plant cover in days, ambient | 1 to 8 in steps of 0.5, then 10, 14, 21, 28 | 7 |
| Material cover in weeks | 0 to 1 in steps of 0.02, then to 4 in steps of 0.1 | 1 |

| Rule | Depot buffer (chilled, ambient) | Plant cover days (chilled, ambient) | Material cover weeks | Mean annual cost, no reports |
|---|---|---|---:|---:|
| Calendar | 4.75, 6 | 4, 5 | 0.24 | 1,669.2 |
| Adaptive | 4.75, 5.75 | 4, 5 | 0.2 | 1,626.7 |
| Four-week mean | 4.75, 6 | 4, 5 | 0.22 | 1,631.2 |
| **Blend** | 5, 5.75 | 4, 4.5 | 0.24 | **1,604.5** |
| Damped blend, decay 0.8 (a check, not a candidate) | 5, 6 | 4, 4.5 | 0.26 | 1,616.0 |
| Calendar as released, reading 5% low (not a candidate) | 4.5, 6 | 4.5, 5 | 0.52 | 1,683.7 |

**The base is the blend.** Adaptive and the four-week mean cost 1.4% and 1.7% more, and Calendar 4.0% more. Differences that small may not hold on other years, so each of the other three is run as a check on the result. Every tuned value lies inside its grid. The decay of the damped blend was chosen again by store error two to five weeks ahead, and is now 0.8.

### What the setup shows before any report is costed

**The base's year, with no reports**, as the mean of the 16 development years.

| Part | A year | Of the year |
|---|---:|---:|
| Lost sales | 158.7 | 9.9% |
| Write-offs | 6.9 | 0.4% |
| Financing finished stock | 661.3 | 41.2% |
| Financing materials | 777.6 | 48.5% |
| Total | 1,604.5 | |

- Of 1,473,882 cases ordered, 611 are lost (0.041%). 258 of them are chilled. 163 are lost in the week of 12 May, which has six public holidays.
- 9 cases are written off in the year. 2,912 are written off in the ten weeks before it, uncharged. Chilled stock is 2.8 days of orders against seven days of life, so shelf life does not bind once inherited stock has gone. Ambient stock is 3.2 days.
- Materials are 0.61 weeks of use, of which half a week is the cycle between weekly deliveries. The plant cannot make 15,308 cases a year for want of materials, in 11.2 weeks a year. That is about 1% of output, made up when the next delivery arrives. The model charges nothing for a stopped line beyond the sales it loses, so the cheapest plan runs materials this thin.
- The schedule fills the line on 34% of days for Fill A, 40% for Fill B and 50% for Pack. In its busiest quarter each line's output is 96% of its capacity.
- Scaling the forecast that one decision reads, with nothing else changed: 1% low costs the buyer 24 a year and 1% high costs 32. 3% low costs 544 and 3% high 153. For the plant the same four cost 1, 2, 15 and 12. For the depots every one is under 2. No decision is rewarded for a forecast that is merely lower.

**What a report could reach.** Cases the base loses in each event's own depots and products, from its first week to four weeks after its end, or to the end of the year for a lasting change:

| fridge | south | renovation | hotel | kiosks | promotion | shelf | cooler | any event |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.8 | 11.6 | 29.2 | 38.6 | 25.6 | 5.6 | 0.1 | 0.0 | 87.6 |

At the lost margin those 87.6 cases are 22.8 a year. The bar, 1% of the base's year, is 16.0. Most of those cases are ordinary misses that would be lost with or without the event.

**Every order known in advance**, at the base's buffers. This is the check that must pass, and the most that perfect information is worth here without retuning.

| Every order known to | Saving a year | Of the base's cost | 95% interval | Years won–lost |
|---|---:|---:|---:|---:|
| All three decisions | +105.1 | +6.55% | +37.2 to +173.0 | 13–3 |
| Depot targets alone | +49.3 | +3.07% | +31.0 to +67.5 | 14–1 |
| Plant schedule alone | +106.3 | +6.63% | +43.4 to +169.2 | 13–3 |
| Purchasing alone | +30.0 | +1.87% | −20.1 to +80.1 | 8–8 |

With every order known and the buffers tuned for that (no depot buffer, 3 and 3.5 days of plant cover, 0.02 weeks of materials), the year costs 1,091.6. That is 512.9 (32.0%) under the base. So information is worth up to 6.6% of cost while the buffers stay where a noisy forecast needs them, and five times that if stock could come down with it. The comparison keeps the base's buffers in every arm.

**How optimistic the tuned base is.** Buffers tuned on years 12001 to 12008 cost 0.04% more on the other eight than buffers tuned on all sixteen. Tuned on 12009 to 12016, they cost 0.33% more on the first eight. That is the size of the optimism to expect on sealed years. It is the same in every arm.

**Reports under the frozen 5% rule**, by the base rule on the 16 development years, forecasts only. The last column redraws each year with the event removed and the same noise, then feeds the forecaster that event's genuine reports.

| Event | Years its reports moved a forecast | Years a report was withdrawn as contradicted | Years its reports moved a forecast with the event removed |
|---|---:|---:|---:|
| fridge | 15 | 1 | 4 |
| south | 16 | 0 | 3 |
| renovation | 16 | 0 | 16 |
| hotel | 14 | 3 | 5 |
| kiosks | 13 | 3 | 7 |
| promotion | 15 | 4 | 15 |
| shelf | 13 | 5 | 11 |
| cooler | 6 | 12 | 5 |

A closure and an offer are known ahead and move the forecast before any order can confirm them, so they always count in the last column. The other events show the rule's weakness: a report of nothing passes the 5% check in 3 to 11 years of 16, and the cooler's genuine report is withdrawn in 12.

**The Sunday clock.** Every decision is fixed at a Sunday close, so what matters is which close a fact reaches. In years of the 16:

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

The last column shows the detection rule of Amendment D firing with no event in the data: in 10 years of 16 for the cooler, 4 for South and 3 for the offer. The cooler's row in the notice table is mostly noise.

### Amendment D's predictions against the setup

The predictions stay as written. This is what the setup shows about each, before any report is costed.

| Prediction in Amendment D | What the setup shows |
|---|---|
| 1. No onset can pay beyond what Sela already hears. | The argument, "less than a week", does not follow. A few days can move a fact to an earlier Sunday close. The rep's report reaches a close before Sela's in 16 years of 16 for the refit and 9 for the offer. It is in time for the start week's plan in 16 years against her 8, and in 13 against her 4. For South the reasoning holds: the rep reaches the same close as the orders in 11 years, an earlier one in 4 and a later one in 1. |
| 2. Ends can pay under the depot targets and the plant schedule. | It leans on the first stated end, which is within three days of the true end in 5 years of 16 for South, 7 for the refit and 5 for the hotel. |
| 3. Only South moves enough cases to matter, and is worth 100 to 450 a year. | Out of reach. The tuned base loses 11.6 cases a year in South's depot, products and weeks, worth 3.0, and writes off 9 cases a year in the whole company. The prediction assumed that half the shortfall is lost and a quarter of the surplus written off. With these buffers neither happens. |
| 4. Purchasing shows nothing, because holding materials is cheap. | Half right. Materials are 48.5% of the base's cost, and purchasing is the decision most sensitive to the forecast. But knowing every order is worth 30 a year to the buyer alone, with an interval from −20 to +80, and its reaction time is longer than nearly every notice gap. |
| 5. The fridge does not pay. | The base loses 0.8 cases a year in the fridge's scope. |
| 6. The plant and the depots carry South's value and need each other. | Cannot be seen without reports. With every order known the plant alone saves 106, the depots alone 49 and all three together 105. |
| 7. Whether the total clears 1% depends on the comparator's cost. | The tuned base costs 1,604.5 a year, so 1% is 16.0. PW2c's daily comparator cost 42,795 under the same charges: it missed 46,443 cases a year and wrote off 39,094. This base misses 611 and writes off 9. |

### Candidates, ranking and the choice rule

Ranked on realism first and on lead time against notice time second.

1. **Company-wide.** One forecast feeds the depots, the plant and the buyer, and a company that hears something tells all three. Reaction times are 1 to 7 days for the depots, 1 to 14 for the plant and 29 to 35 for the buyer.
2. **The plant's weekly schedule alone**, with shelf life. Reports reach the plant only. A realistic single decision, but a plant that makes more juice gains little if the depot that needs it does not ask for more.
3. **Daily depot targets alone**, now with a plant that responds. PW2c's decision. A target that rises without the plant making more only moves stock between depots.
4. **Purchasing alone.** Its reaction time is longer than every notice gap in the table except the hotel's end.

**Choice rule.** The decision is the most realistic candidate, company-wide. It alone carries the verdict. The other three are measured and reported, as readings of where any value sits. If a narrower candidate clears 1% and the company does not, that is reported as a finding and not as a pass.

### The one line that decides

- **Cost.** Company-wide, Perfect as said against the comparator, over the 52 charged weeks, on the 16 development years. The comparator is the base with the two reports Sela already gets. The test is the frozen one: a two-sided paired test with p < .05 and a mean saving of at least 1% of the comparator's mean annual cost. Seed 1731 is shown apart. The buffers are the base's in every arm.
- **Accuracy.** Perfect as said must have lower one-week store error in event scopes than the released Calendar rule and than the base without reports, during events and in the four weeks after.
- **Specificity.** Inert items admit no fact and move no forecast, target, schedule, purchase order or cost.

Everything else carries no verdict: the three narrower candidates, Perfect oracle, the single answers, the changed ledgers and the robustness rows. Every saving is shown in units, as a share of the comparator's cost, and as a share of what knowing every order saves at the same buffers.

**Single answers.** One answer is removed from Perfect as said (whether, when it ends, when it started, which shops) or added to it (the size, as an upper bound read from the orders). Its value is the paired difference in company cost, split between the three decisions by Shapley value so that nothing is counted twice. An answer reaches the question screen if it is worth at least 0.1% of the comparator's cost and its paired 95% interval stays above zero.

**Robustness rows**, each with the buffers retuned by the same rule unless it says otherwise: each of the other three rules and the damped blend as the base; juice lines at 85.2% and 63.3% utilisation; purchasing lead of two and eight weeks; a second frozen week; building ahead; output saleable from the next day; chilled life of five and fourteen days; holding cost at 25% a year; material cover held at a week or more; a kit at half a case; every arm's buffer from the no-report errors; no lead-in; and the buffers left where the search started. Changed ledgers: every report a week late, first word only, ends said a week early and a week late, the reopening said a week late, and an unverified false claim.

The buffers under each changed term were tuned with no reports before the run. The base as registered costs 1,604.5.

| Changed term | Retuned buffers (depot · cover days · material weeks) | Base's annual cost, no reports |
|---|---|---:|
| Juice lines tighter, 85.2% used | 3.5, 6.25 · 5, 14 · 0.24 | 6,140.7 |
| Juice lines looser, 63.3% used | 5.25, 5.75 · 3.5, 4 · 0.26 | 1,523.5 |
| Purchasing lead two weeks | 5, 5.5 · 4, 4.5 · 0.1 | 1,420.0 |
| Purchasing lead eight weeks | 5, 6.25 · 4, 5 · 0.58 | 2,173.8 |
| Schedule fixed a week further ahead | 4, 5.5 · 3.75, 5 · 0.26 | 2,090.4 |
| Plant builds ahead of a peak | 5.5, 6 · 3.5, 4 · 0.26 | 1,557.6 |
| Output can be sold only from the next day | 4.5, 6.25 · 3.5, 4.5 · 0.26 | 1,897.4 |
| Chilled life five selling days | 3.75, 6 · 3, 4.5 · 0.26 | 2,021.2 |
| Chilled life fourteen selling days | 5.75, 6 · 4.5, 5 · 0.2 | 1,589.9 |
| Holding costs 25% a year, not 7.37% | 4.75, 5 · 3.75, 4 · 0.16 | 4,754.5 |
| Material cover held at a week or more | 5, 5.75 · 4, 4 · 1 | 2,505.9 |
| A kit carried at half a case, as Amendment D had it | 5, 6 · 4, 5 · 0.2 | 1,756.0 |
| Every arm's buffer from the no-report errors, as Amendment D had it | 5, 5.75 · 4, 4.5 · 0.24 | 1,604.5 |
| No lead-in: the year starts from inherited stock, as Amendment D had it | 5, 6 · 4, 5 · 0.2 | 3,587.7 |

Building ahead of a peak lowers the base's cost by 2.9% with no reports. It is still not the default. Amendment D committed the plain schedule before anything ran, and the build-ahead schedule treats shelf life crudely: it can make chilled stock early enough to expire. The comparison under it is in the robustness table.

### What is expected

A miss on cost is expected, and it is said here before the run. The bar is 16.0 a year. Knowing every order saves 105 at these buffers, and the eight events together move 0.32% of the year's orders. The base loses 88 cases a year in every event's scope and weeks put together, and most of those would be lost anyway. South's whole report is expected to be worth under 5 a year, where Amendment D said 100 to 450. The company-wide saving as said is expected to lie between −10 and +15 a year, under 1% either way. The accuracy gate is expected to pass, because the recovery study above has already scored those forecasts. No single answer is expected to reach the question screen. Whatever the run shows is reported as it falls.

### Limits stated before the run

- The blend, the recovery rule, the level correction, the buffers and the choice of base were all made on the 16 development years that the comparison uses. The sealed years are the only check.
- This is the third company attempt, and the setup changed after two misses and again after a review. Every change is in an amendment committed before the runs it governs.
- Stock is cheap. Holding a case costs financing alone, and a lost sale costs its margin and nothing more. At those prices the cheapest plan holds enough stock to serve nearly every case, which leaves little for information to save.
- Only the depot buffer follows each arm's own errors. Plant cover and material cover are tuned constants in every arm, as days of cover are in practice. A better forecast therefore moves stock to the right place more than it removes stock.
- The tuned base lets the plant run short of materials in some weeks, because the model charges nothing for a stopped line beyond the sales it loses.
- The plant is easy to run: every product every day, saleable the same day, changeovers inside capacity, no minimum run. Depots are topped up every morning with no transport time and no truck limit. Suppliers deliver in full and on time.
- These are ceilings. Everyone reports the moment they know, nothing is misheard and asking is free. No loop runs and no message is read.

### Unchanged

The events, their sizes, the people and the messages. The sealed panel and its hash. The bar and the frozen paired test. The 5% rule and the rule that a contradicted report is withdrawn. Amendment B's charges and shelf life. PW2b's and PW2c's released results, which reproduce at `7f213ec` and `3fd625c` and are now kept in [headroom-pw2c.md](headroom-pw2c.md).

## Amendment F · 15 December 2026 · after the first run: the verdict stands, two rows are corrected, three readings are added

The first run that costs a report was made at `e0c5ef66`. Its tables are committed exactly as produced in `d7248d28`. This amendment records what that run showed and what changes before the tables are written up. It is committed before the second run.

### The verdict, which nothing below can change

**Not met.** On the 16 development years, with every report as people would say it, the company cost 1,605.7 a year against the comparator's 1,603.9. The mean paired saving was −1.8 (−0.11%), with a 95% interval of −28.8 to +25.2 and a two-sided p of 0.890. The bar was +16.0. Perfect dates and scopes saved +1.1 (+0.07%). Accuracy passes during events and after them, and specificity passes.

The base, its buffers, the bar, the test, the candidates, the ledgers and the robustness rows stay as Amendment E fixed them. The second run must give the same deciding line.

### Amendment E's expectations against the first run

| Expected in Amendment E | First run |
|---|---|
| A miss on cost. | A miss. |
| The saving as said lies between −10 and +15 a year. | −1.8. |
| South's whole report is worth under 5 a year. | −2.8, with an interval of −29.9 to +24.2. |
| The accuracy gate passes. | It passes. One-week store error in event scopes is 0.8346 during and 0.8362 after, against 0.8770 and 0.8509 for the same rule with no reports, and 0.9221 and 0.8697 for the released Calendar rule. |
| No single answer reaches the question screen. | Wrong. South's end date does: +18.3 a year (+1.14%), with an interval of +11.6 to +25.0. That is its worth to a forecaster that already uses South's report. It is not a saving against the comparator. |

### What the first run showed that Amendment E did not foresee

- **One year carries the mean.** With every report, year 12011 costs 185.4 more (11.0%). Year 12001 costs 21.9 more. The other fourteen years each cost less, by 1.8 to 38.8.
- **The cause in 12011, traced.** South's lift ends in early April. The comparator does not know it was temporary, so South's four weeks stay in its 26-week level and its chilled-juice forecast runs about 1% high until late September. With South's report those weeks are rescaled, so the forecast is lower and the company holds less. That saves about 1.4 a week from late April to mid-August. In late August orders run 9 to 11% over both forecasts, materials run out, and the leaner company loses 860 more cases.
- **The cause in 12001.** When South's lift ends, the company that was told of it holds more chilled juice, because it had forecast the lift in full. In the week the lift ends 89 cases expire, against the comparator's 25 that week and 25 the next. Perfect dates do not avoid it (83 cases). An end said a week early does (5 cases), because the stock runs down while the lift is still there.
- **The result depends on the base rule.** Under the four-week mean as the base, every report saves 23.5 a year (+1.44%, interval +9.8 to +37.2). Under Calendar it costs 19.2 (−1.15%, interval −86.9 to +48.5). The base was fixed by Amendment E's rule before any report was costed, and these rows carry no verdict.

### Two single-answer rows were built wrongly

Both faults were found by reading the first run's rows. Both rows' first-run values stay on record here and in `d7248d28`.

1. **"Which shops?" for the refit.** As registered, removing the list of shops left a closure that named only a depot, and the forecaster closed every shop in that depot until the orders contradicted it. The first run priced the answer at +29,889 a year (+1,863%) and put it on the question screen. That measures the forecaster's closure rule and not the worth of knowing the shop. **Now:** a closure without its shops cannot be applied ahead. It is treated as a temporary drop somewhere in the depot, which the forecaster sizes from the orders under the 5% rule like any other drop.
2. **"How big?"** As registered, the orders were written into the forecast at every close, including closes before anyone had reported the event. The row therefore mixed a perfect size with up to ten weeks' warning. For South the first run gave −6.7 a year, with purchasing at −13.8: the buyer bought for South's lift five weeks before it began and financed the materials. **Now:** the orders are written in only at closes where the event's report is in the ledger. The row is still an upper bound on what a size could add.

### Three readings are added, none with a verdict

1. **Where in the year South's report pays and where it costs.** The saving from South's report is split by phase: before South, during it, the four weeks after, the weeks until South's days have left the 26-week level, and the rest of the year. Each phase shows the forecast with the report over the forecast without it, and the saving split into lost sales and stock. It tests the cause traced in 12011 on all 16 years.
2. **Each ledger with buffers tuned for it.** Amendment E held the base's buffers in every arm. The first run shows that reports mostly move the level of the forecast, and a buffer tuned to one forecast need not suit another. Inventory research prices information as the best policy with it against the best policy without it. So the tuning rule is run on the comparator's forecast and on each report ledger's forecast, and the costs at each one's own buffers are compared with the same paired test. Both are tuned on the same 16 years.
3. **The year-by-year table gains three sentences:** the mean without its most extreme year, the median year, and a sign test on years won and lost, as PW2c's write-up gave.

Formatting only: minus signs in the released rows of the three-attempt table.

### What is expected of the second run

The deciding line is unchanged to the last digit, because nothing it reads has changed. The two corrected rows are each expected to be worth under 3 a year either way. With its own buffers, every report is expected to save more than with the base's, and still under 1%: the search moves a buffer by a grid step or two at most. South's report is expected to save during South and in the four weeks after, and to cost in the months while the comparator's level is still high.

## Amendment G · 15 December 2026 · after the final cold review: the verdict stands, the recommendation is narrowed, checks are added

The second run was made at `393b471b` and written up at `6146fe53`. A reviewer who had not seen the reasoning then read the whole branch as four readers: a supply-chain researcher, a planner at a maker that distributes, a forecaster, and a sceptic who knows this is the third attempt. The reviewer rebuilt the tables from the code and ran checks of their own on the same 16 years. This amendment records what the review found, corrects statements in Amendments D to F that do not hold, and registers the checks that are added to the one command. It is committed before the third run. The page with every table's markers is committed before that run too.

### The verdict, which nothing below can change

**Not met.** The deciding line is the one Amendment E registered: −1.8 a year (−0.11%), 95% interval −28.8 to +25.2, p = 0.890, against a bar of +16.0. Two runs gave it, and the reviewer rebuilt it from the code. The reviewer then tried to move it and nothing reached the bar: each arm at its own buffers, the forecast with reports used only around South, reported weeks left out as PW2c left them, a purchasing lead of two weeks and of one, and a lost sale charged at three and ten times its margin. The third run must give the same deciding line.

### Statements in earlier amendments that do not hold

Earlier amendments are not edited. Each correction is made here.

| Where | What it said | What is true |
|---|---|---|
| F, the cause in 12011 | The comparator's chilled-juice forecast "runs about 1% high until late September". | It ran about 1% above the forecast with reports. Against orders, from 7 April to 22 September, the comparator ran 0.3% over on average and the forecast with reports 0.8% under. Both ran over orders in most weeks from April to June and under them in most weeks from mid-July. In late August both were 9 to 11% under, and the lower one ran out of materials first. The extra cases lost were 858, where F says 860. |
| F, the cause in 12001 | "In the week the lift ends 89 cases expire." | South's last day is Saturday 19 April. The cases expire in the week of 21 April, the week after. The simulator fades South over its last four days and the forecaster holds its size flat to the stated end, so part of that write-off is a gap between the two. |
| F, the heading "Two single-answer rows were built wrongly" | Two rows. | Nine rows of two kinds differ between the first run and the second: the refit's "Which shops?" and all eight "How big?" rows. |
| F, what is expected of the second run | Never scored. | "Each corrected row is worth under 3": held for the refit's shops (−2.0) and for seven sizes, wrong for South's size (+4.9). "Own buffers save more, and still under 1%": held (−1.2 against −1.8). "South's report saves during South": wrong, it costs 0.3 a year and is dearer in all 16 years. "It costs in the months after": held (−4.3). |
| E, the question screen | "At least 0.1% of the comparator's cost and its paired 95% interval stays above zero." | That was a change, and E did not say so. The original plan screened by fact type: low priority if the saving averaged under 0.1% of cost "or are positive on at most half the seeds". With "positive in more than half the years" in place of the interval, four answers pass and not one: South's end (+1.14%, 15 years of 16), South's start (+0.10%, 14), South's size (+0.31%, 9) and the hotel's size (+0.13%, 11). Both rules are now shown. |
| E, "Every saving is shown … as a share of what knowing every order saves" | Every table. | The answers, events and robustness tables do not show it. The promise is withdrawn for those three. At the registered terms the divisor is 104.5 a year. |
| D and E, the purchasing lead | "A scenario. No published range was found." | True, and incomplete. The generated company's own records show kits reordered the day they are used and delivered three days later (`material_lead_days: 3`). The four-week lead came from the attempt's brief, which asked for materials bought weeks ahead, as the case in which early knowledge should matter most. The model orders once a week and cannot run a lead under one week. |
| E, "How big?" as "an upper bound" | A bound. | It is not one. A bound needs the best policy, and this policy is not the best: three of the eight rows are negative. The row is relabelled "the true size". |
| E, the accuracy gate | Listed as a gate to be run. | E also said it would pass, because the recovery study had already scored those forecasts on these years. So "during" and "after" were known before the cost run. The page now says so beside the result. |

### What the record does not show

- The first run wrote its tables into a page skeleton that was not committed before the run. At `e0c5ef66` the page has no marker for a PW2d table, so the one command cannot write there. The tables as produced are in `d7248d28`, whose message says no text had been written. That commit also holds the method text, the sources table and the section on how the attempt was built.
- Amendment F was committed nine minutes after the first run ended, and the write-up three and a half minutes after the second. The order of commits holds. The prose was drafted while the runs were going.
- "A forecast 3% low costs the buyer 544 a year" had no command in the repository. It is now one of the tables the one command builds.
- Git shows the order of commits and nothing more. That no report was costed before Amendment E rests on the notes kept outside the repository.

### What the review found

One blocker and nineteen other issues. The blocker concerns the recommendation and not the verdict.

1. **South's end date is not shown to be worth asking for.** Its +18.3 a year comes through purchasing, and purchasing is four weeks ahead only by assumption. It is also priced against a forecaster that, given a report with no end, assumes the lift lasts a year, which no speaker would say.
2. **"A better forecast" holds only inside the events' shops and weeks.** Against the comparator the gain there is under 1%, and those cells are 5% of all cells scored. In the 22 weeks after South the company forecast with reports sits further under orders than the comparator's.
3. **The test could not have shown a 1% saving.** The paired differences have a standard deviation of 50.7. The smallest mean saving the test could call significant is 27.0, or 1.68% of cost, and its power at a true saving of 1% is 0.22. So "the bill did not move" claims more than the test shows.
4. **The page priced one fixed use of the reports.** It is a ceiling on reporting and not on what the reports could be worth. With its own tuned buffers the arm with every report costs more than the comparator, which a best policy could not.
5. **The count of 7 years better and 9 worse came from the buffers.** With the same buffers in both companies, either set, the count is 14 to 2.
6. **The one robustness row with an interval above zero** (material cover held at a week) is what any lower forecast gives under that term.
7. **The cheapest plan is one no plant would run**, with the line waiting for materials in 11 weeks of the year, and the price of a lost sale was never varied.
8. **The base on which the verdict turns** was picked by a difference of 26.7 a year against the four-week mean, with a paired interval of −10.2 to +63.6.
9. **The page never said how small the bill is**: 0.11% of a year's sales, with a bar equal to the margin on 62 cases.
10. Eleven smaller issues: six "When did it start?" rows mostly remove the whole report; "notice time ranks the events correctly" is not supported; rescaling does not beat leaving out in every cell, and its cost was not shown; "it is cheaper to stop early" rests on two years; this amendment's corrections to F; the provenance gaps above; loose statistics (a ratio of medians, Shapley shares without intervals); details of the accuracy and specificity gates; two sources cited loosely; two departures from the plan; and terms a first-time reader is not given.

Each item is fixed on the page or stated there.

### Checks added to the one command, none with a verdict

1. **Robustness rows:** reported weeks left out of the level, as PW2c did; a lost sale charged at three times its margin and at ten times, with buffers retuned by the same rule; a purchasing lead of one week, the shortest the model can run, retuned.
2. **South's end date under every changed term.** The robustness table gains a column for it. Two other assumptions for a report with no end are costed at the registered terms: the lift is taken to run through the coming week, and through the coming two weeks, moved on at every close.
3. **Where the loss sits.** The forecast with every report is used only at the closes from South's first week to four weeks after its last day, with the comparator's forecast at every other close, and the other way round.
4. **Forecasts that are merely lower or higher.** The no-report forecast is scaled by −3% to +3% for each decision and for all three, at the registered terms and with material cover held at a week. This is the table behind "3% low costs the buyer 544".
5. **The two buffer sets crossed with the two forecasts**, so that a difference from buffers is not read as one from reports.
6. **The company forecast against orders by phase of the year**, one week and five weeks ahead, for no reports, the comparator and every report. And one-week store error over every shop and product, beside the error inside event scopes.
7. **What the test could detect:** the spread of the paired differences, the smallest mean saving it could call significant, its power at the bar, the 90% interval, a signed-rank test, and each part of the cost by how many years it fell.
8. **Each plain rule's no-report cost paired against the base's**, year by year.
9. **Each decision's Shapley share with an interval**, for every report against the comparator.
10. **The question screen under both rules**, and the years in which "When did it start?" removes the whole report.

The median year is now the median of the yearly percentages. "How big?" is relabelled.

### Figures already seen

These checks were first run by the reviewer, with scripts kept outside the repository, and their figures were read before this amendment was written. Nothing below is a prediction. Where the registered command gives a different figure, the page reports the command's.

| Check | The reviewer's figure |
|---|---|
| Purchasing lead one week, every report against the comparator | −14.8 a year (−1.10%), interval −40.9 to +11.4 |
| South's end date at a two-week lead | +13.0, interval −7.8 to +33.8 |
| South's end date at a one-week lead | −3.4, interval −18.6 to +11.8 |
| South's end date against "runs through the coming two weeks" | +18.2, interval −26.1 to +62.6 |
| South's end date against "runs through the coming week" | +34.8, interval −45.5 to +115.2 |
| A lost sale at three times its margin | −14.4 (−0.81%), interval −65.4 to +36.5 |
| A lost sale at ten times its margin | −52.9 (−2.56%), interval −145.9 to +40.0 |
| Reported weeks left out | +5.0 (+0.31%), interval −18.8 to +28.8 |
| Every report used only around South | +3.9, interval −1.6 to +9.4 |
| Every report used only at the other closes | −5.7, interval −33.0 to +21.6 |
| Both companies at the buffers tuned for every report | +0.1, interval −25.5 to +25.8, 14 years to 2 |
| The comparator alone moved to those buffers | −1.3, dearer in 12 years of 16 |
| No reports, forecast scaled down 0.5%, material cover held at a week | +40.4 (1.61%), cheaper in all 16 years |
| Company forecast over orders in the 22 weeks after South, one week ahead | −0.32% for the comparator, −0.58% with every report |
| The same, five weeks ahead | −0.51% and −0.82% |

### What is not done, and why

- **The forecaster's use of a report is not changed.** The review shows a use that avoids the loss in 12011 (reports only around the event). A rule chosen now, after three runs, would be fitted to these 16 years, and it reaches a quarter of the bar. This was the last attempt.
- **The recorded three-day lead is not run.** It needs daily reordering, which this buyer does not do. The one-week row is the nearest the model can go.
- **"When did it start?" keeps its construction.** Without a start, a report takes effect when the orders show the event, and where they never do it takes no effect at all. The page says in how many years that happens for each event.
- **The buyer still buys to the sales forecast and not to the plant's own schedule.** The size of that is not measured.
- **Whether the 5% rule biases the sizes of small events upward** is not measured. Their volumes are under 0.05% of orders.

### What changes in the recommendation

South's end date stays the only answer on the registered screen, and the page says under which terms: a buyer four weeks ahead, and a forecaster that takes a report with no end to run on. At a one-week lead it is worth nothing. The page no longer calls it the answer worth asking for without those terms, and it no longer says the bill did not move. It says no saving was shown, and that the test could not have shown one of 1%.

### Unchanged

The events, their sizes, the people and the messages. The sealed panel and its commitment. The bar and the frozen paired test. The base, its buffers, the candidates, the ledgers and Amendment E's 19 robustness rows, to which rows are added. No loop runs on the company and no model is called.

## Amendment H · 15 December 2026 · one fictional decision (PW2e)

**The company is now a labelled demonstration.** Validation belongs to the public
benchmarks. The 1% annual cost gate and the 70% opportunity ratio are retired as
demo verdicts, including for a future loop demonstration. Every earlier miss
stays published under its original rules. PW2b, PW2c and PW2d saved +0.33%,
−0.24% and −0.11% against their respective planners. Neither the old panel nor
its commitment is part of this exercise.

**Selection before running.** Choose a customer allocation for a one-off chilled
order because the customer can know the award before it reaches the seller's
order book. Use the review's deliberately simple example of 100 usual cases,
110 covered and one optional lot of 30 against an extra 40 or zero. Commit at
the last daily order cutoff for materials due three days later, or keep the
existing plan. Keep PW2d's four-week buyer and full-year capacity calibration
only for historical replay. Forward simulation must calibrate before warm-up.

Show both planners the same records, routine disclosures and initial hint.
Compare the best action without an inquiry with the same rule after one
fallible inquiry. Anyone may make it. Price the question before cost over
possible replies, then show realised differences after charging for the ask.
Publish the timely success, stale report, existing record, late hint, silence,
late reply and correction. Vary cover, lot economics, prior and timing by hand
to explain the boundaries. No seed search, frequency estimate, annual
extrapolation or claim about the loop follows from these selected cases.

## Amendment I · 15 December 2026 · annual panel retired unopened

This supersedes the instruction in [Commitments](#commitments) to reveal,
verify and run the sealed company seeds in PW5. The annual test is retired.
The panel stays sealed and outside the repository. No seeds were opened,
verified, drawn from that panel or used for selection. The published commitment
remains a historical record.

[Amendment H](#amendment-h--15-december-2026--one-fictional-decision-pw2e)
changed the question to one fictional purchase. [PW4](loop-demo.md) uses
deliberately chosen cases to demonstrate that decision. Its comparisons cannot
pass an annual gate. The three earlier development verdicts stand. Any future
annual evaluation would need its own prospective design and fresh evidence.

## Loop version note · 16 December 2026

[PW4](loop-demo.md) landed at `777f2ca6` as a purchase demonstration.
Amendments H and I retired the annual gates. The version line in the original
plan records what was pending at the freeze. Earlier commit identifiers
refer to the private development history.
