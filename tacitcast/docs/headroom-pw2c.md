# A better March, a more expensive year

*This is the record of the first two company attempts, PW2b and PW2c, as released. The third attempt, and all three side by side, are in [headroom.md](headroom.md). `python -m evaluator.headroom` rebuilds every table below.*

**None of four inventory decisions cleared the 1% test.** With daily replenishment the planner spent 42,795 units. Giving the same worker every eligible report at first knowledge cost **101 more** (0.24%). The worker with reports won 4 of 16 years. Perfect dates and scopes cost 102 more. The cheapest simple rule used four calendar-adjusted weeks of orders and no reports. It cost 31,044.

There is one tempting phone call. The South rep knows a rival is coming back. His report saves 226 units in the local window and **costs 31 across the full system and year**. A good story about one delivery can give the wrong answer about a policy.

| Development comparison | As said vs Planner | Oracle vs Planner | As said vs Adaptive | During / after MASE vs Calendar |
|---|---:|---:|---:|---|
| PW2b weekly resets (`e9e412eb`) | +0.330% | +0.400% | +0.026% | better / worse |
| Daily replenishment | −0.236% | −0.238% | −29.228% | better / worse |

Positive means saved. Each percentage divides the mean paired difference by that comparator's mean. The old ledger prices closing stock in fictional item units. The new one prices losses, write-offs, financing and extra handling in case-sale equivalents. Compare directions and thresholds across studies. Do not subtract their cash amounts. Both use the same fictional company, 16 development years and separate tour. No acquisition system was tested. MASE is mean absolute scaled error: the forecast error divided by the series' own typical change from the same week a year earlier. Planner is the plain forecast plus the planner's own two briefings. Perfect as said and Perfect oracle add every report. Adaptive is a plain rule with a short response and no reports. These are defined under [What to approve](#what-to-approve) and [Could a simpler policy do as well?](#could-a-simpler-policy-do-as-well).

[Diagnosis](#where-did-the-value-go) · [Decisions](#what-to-approve) · [Paired tests](#how-much-could-the-reports-save) · [Question values](#which-gaps-deserve-attention) · [Stress tests](#what-if-the-report-is-late) · [Reproduction](#reproduction-and-limits)

## Where did the value go?

We changed one part of the old weekly decision at a time under [Amendment A](evaluation-plan.md#amendment-a--13-december-2026--diagnose-the-existing-decision). These are **diagnostics only**. The first row is mean annual comparator cost. The next two give annual savings and the percentage saved by Perfect as said. The remaining rows compare the two *complete policies* on the true affected depot and product weeks, including four weeks after. They can include other reports and cannot be summed. The omission tables below answer a different question about one report at a time.

<!-- switches -->
| Scope | PW2b | Daily | Separate | No buffer | Carry | Write off | Calendar | Adaptive |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Comparator | 819,907.9 | 240,883.4 | 2,510,989.4 | 1,233,348.8 | 819,898.5 | 2,376,654.6 | 820,076.2 | 817,414.3 |
| Year | 2,704.6 | 721.6 | -1,060.4 | -987.3 | 2,701.5 | 18,630.0 | 2,872.8 | 210.9 |
| Year % | 0.33% | 0.30% | -0.04% | -0.08% | 0.33% | 0.78% | 0.35% | 0.03% |
| cooler | -47.6 | -0.3 | -4.4 | 163.4 | -47.6 | -941.5 | -85.1 | 189.6 |
| fridge | 27.6 | -0.9 | 45.4 | -0.8 | 27.6 | 242.9 | 27.6 | 45.0 |
| hotel | 2.6 | -101.2 | -414.3 | -836.0 | 2.6 | 2,495.8 | 2.6 | -363.3 |
| kiosks | -72.5 | -108.5 | -406.2 | -840.8 | -72.5 | 2,110.3 | -72.5 | -257.1 |
| promotion | 43.2 | 18.3 | 53.6 | 113.4 | 43.2 | -75.6 | 39.6 | -1,618.0 |
| renovation | 5.1 | 21.8 | 75.1 | -248.2 | 5.1 | 497.9 | 141.3 | 3.5 |
| shelf | -71.4 | -135.0 | -520.5 | -1,328.1 | -71.4 | 5,977.5 | -71.4 | 1,277.6 |
| south | 4,280.8 | 1,708.6 | 1,624.2 | 9,447.8 | 4,280.8 | -6,554.9 | 4,280.8 | 584.8 |
<!-- /switches -->

- **Daily** splits the forecast into day targets with a square-root scaled buffer. It retains the historical Sunday reset and closing penalty. A later top-up can correct an early error. The South gap falls by more than half. **Separate** reserves each store's opening stock by 28-day ticket share and spreads safety stock by forecast share. It strands cases and raises both policies' costs. The fridge gains a little, the overall comparison reverses.
- **No buffer** makes the South spike more costly to miss but exposes the shelf and both overlapping West windows to larger losses. **Carry** removes all 51 resets. It changes the annual gap by just three units. Under a weekly order-up-to policy a smaller opening stock usually triggers an offsetting release when supply permits. The reset distorted volumes much more than relative cost.
- **Write off** treats every chilled leftover as worthless even when fresh, replacing its penalty by 74/26 times the shortage charge. The extreme assumption reverses several signs. Even this yields only 0.78%. Real ages matter.
- **Calendar** removes the planner Sela's own advance reports. The refit gap grows from 5 to 141. Her briefings already capture most of that signal. **Adaptive** adds a short response to Calendar without reports. Turning it off recovers the Calendar column. With it, the South gap shrinks to 585. The offer and cooler rows illustrate that this response changes unrelated predictions too.

The [same-noise ticket audit](data-tour.md#what-changed-under-the-same-noise) isolates demand at stores. The fridge removed 51 chilled cases in the tour, the kiosk diversion 64 and the shelf change 161 over a much longer interval. The hotel loss of 642 spans several shops. The cooler added only 42 cases. The owner offer added 103, the refit removed 830 and South added 3,756 across six juices. Those are latent differences from removing a shock. A real dispatcher sees only the tickets. Pooling, a common buffer, timing of the news and deliveries to other stores all intervene before a cost changes.

## What to approve

**Sela's job for the figure** — Every Sunday, ask the AI for next week's daily stock targets by depot and item. Each morning dispatch sends the difference between the target and usable stock, subject to supply. Each evening record missed requests and carry usable stock by age. The [worksheet](forecast.md#daily-worksheet) specifies how. The standing request remains weekly, with the first Sunday preauthorized for the comparison.

We ranked decisions by how directly the records support the job. The [ranking, operating assumptions and sources](evaluation-plan.md#amendment-b--13-december-2026--selection-before-candidate-replay) were committed before any candidate comparison. Select the first passing job, or the first in the order if all fail.

1. **Daily** uses the actual granularity of depot balances and tickets. It replenishes all ten items. The four chilled lines have a seven-day commercial window from production.
2. **Weekly** fixes the quantity on Sunday, releases against daily production and carries remaining stock and age. It cannot change the approved quantity after a rush.
3. **Van** separates the independent stops on one speculative route per depot from the chain orders. It caps the load across products, charges extra handling on returns and keeps them for that route. It needs invented routes and capacity.
4. **Accounts** holds separate supplier stocks for seven supermarkets per depot. Independents stay pooled. Wholesale withdrawals stand in for account demand. Real vendor-managed inventory needs stock and retail sales data that the fixture lacks. This cannot establish what context is worth at the shelf.

<!-- selection -->
| Job | Planner | Adaptive | As said | Oracle | Cost | During | After | Specificity |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Daily | 42,795 | 33,194 | 42,896 | 42,897 | fail | pass | fail | pass |
| Weekly | 112,413 | 62,823 | 115,939 | 115,998 | fail | pass | fail | pass |
| Van | 63,786 | 53,479 | 63,901 | 63,895 | fail | pass | fail | pass |
| Accounts | 113,030 | 100,887 | 113,261 | 113,271 | fail | pass | fail | pass |

**Daily** is the realism fallback. No candidate passes.
<!-- /selection -->

Planner adds Sela's dated offer and refit briefings to Calendar. Perfect as said gets all eight genuine reports as known, including revisions. Oracle substitutes correct dates and scopes at first knowledge. Neither gets true magnitudes. Both have perfect access and eligibility. They use the same fallible estimator and can lose. These information comparisons are **not upper bounds on a better inventory policy**.

The frozen forecast gate was already in trouble. All four decisions use the same Sunday forecasts as PW2b and change what is done with them. Broad shocks such as South contribute more affected cells. The four-week follow-up can miss 22 further weeks of masking and excludes lasting changes. Day targets use the dated shape behind those forecasts and the latest on-hand stock, without fitting to new tickets or reading later reports midweek. Store-item MASE improves from 0.9221 to 0.8737 during events and worsens from 0.8697 to 0.8803 afterward. The post-event failure therefore carries over by construction. The study could still have found a large economic benefit. It did not.

## How much could the reports save?

Each comparison uses all 52 weeks per year. Intervals and two-sided paired t tests use 16 year differences. Wins count strictly lower annual costs. Only the as-said comparison with Planner governs the cost gate. Weekly corrected Diebold-Mariano (DM) p-values use 52 aligned weekly means, with zero and three Bartlett lags. All comparisons are development evidence with a common calendar and reused scenarios. There is no multiplicity correction or inference to independent businesses.

<!-- paired -->
| Job | Against | Report | Saved | % | 95% CI | Wins | Paired p | DM p | DM p(3) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Daily | Planner | Said | -101.12 | -0.236% | [-246.4, 44.1] | 4 | 0.159 | 0.726 | 0.849 |
| Daily | Planner | Oracle | -102.00 | -0.238% | [-250.3, 46.3] | 6 | 0.163 | 0.727 | 0.85 |
| Daily | Adaptive | Said | -9,702.04 | -29.228% | [-10,112.4, -9,291.7] | 0 | 3.74e-18 | 1.02e-20 | 3.96e-12 |
| Daily | Adaptive | Oracle | -9,702.93 | -29.231% | [-10,124.9, -9,281.0] | 0 | 5.67e-18 | 1.88e-20 | 6.45e-12 |
| Weekly | Planner | Said | -3,525.58 | -3.136% | [-4,943.3, -2,107.9] | 2 | 8.89e-05 | 0.0146 | 0.196 |
| Weekly | Planner | Oracle | -3,584.92 | -3.189% | [-4,938.3, -2,231.5] | 1 | 4.65e-05 | 0.0157 | 0.202 |
| Weekly | Adaptive | Said | -53,115.60 | -84.548% | [-57,577.3, -48,653.9] | 0 | 9.79e-14 | 3.01e-14 | 1.29e-06 |
| Weekly | Adaptive | Oracle | -53,174.94 | -84.642% | [-57,485.3, -48,864.6] | 0 | 5.8e-14 | 4.25e-14 | 1.58e-06 |
| Van | Planner | Said | -115.23 | -0.181% | [-271.4, 41.0] | 4 | 0.137 | 0.697 | 0.832 |
| Van | Planner | Oracle | -108.72 | -0.170% | [-260.5, 43.1] | 4 | 0.148 | 0.711 | 0.84 |
| Van | Adaptive | Said | -10,422.05 | -19.488% | [-10,819.2, -10,024.9] | 0 | 7.9e-19 | 8.73e-24 | 1.8e-14 |
| Van | Adaptive | Oracle | -10,415.55 | -19.476% | [-10,814.6, -10,016.5] | 0 | 8.56e-19 | 1.04e-23 | 2.21e-14 |
| Accounts | Planner | Said | -230.89 | -0.204% | [-371.2, -90.6] | 3 | 0.00317 | 0.388 | 0.628 |
| Accounts | Planner | Oracle | -241.38 | -0.214% | [-364.2, -118.6] | 3 | 0.000789 | 0.359 | 0.607 |
| Accounts | Adaptive | Said | -12,374.04 | -12.265% | [-12,850.7, -11,897.4] | 0 | 9.27e-19 | 1.69e-27 | 7.59e-18 |
| Accounts | Adaptive | Oracle | -12,384.53 | -12.276% | [-12,838.9, -11,930.2] | 0 | 4.48e-19 | 2.01e-27 | 1.01e-17 |
<!-- /paired -->

Daily would need **427.95 saved**, a swing of 529.07 from the observed result, plus paired p below .05 and improvement after events. Even the upper endpoint of the paired interval is only 44.15 saved. The small negative mean alone does not establish harm. The opportunity denominator for the later 70% capture test in the plan (retired by Amendment H) is negative, so capture is inconclusive under the registered rule. Weekly loses substantially. The Adaptive contrast changes the forecasting method as well as access to reports. It cannot isolate the cost of listening.

<details>
<summary>Tour 1731, shown separately without a significance test</summary>

<!-- example -->
| Job | Against | Report | Base | Cost | Saved |
| --- | ---: | ---: | ---: | ---: | ---: |
| Daily | Planner | Said | 44,745 | 44,875 | -0.291% |
| Daily | Planner | Oracle | 44,745 | 44,828 | -0.186% |
| Daily | Adaptive | Said | 32,920 | 44,875 | -36.313% |
| Daily | Adaptive | Oracle | 32,920 | 44,828 | -36.170% |
| Weekly | Planner | Said | 120,018 | 129,291 | -7.727% |
| Weekly | Planner | Oracle | 120,018 | 129,079 | -7.550% |
| Weekly | Adaptive | Said | 67,658 | 129,291 | -91.096% |
| Weekly | Adaptive | Oracle | 67,658 | 129,079 | -90.783% |
| Van | Planner | Said | 66,925 | 67,309 | -0.573% |
| Van | Planner | Oracle | 66,925 | 67,292 | -0.548% |
| Van | Adaptive | Said | 54,403 | 67,309 | -23.721% |
| Van | Adaptive | Oracle | 54,403 | 67,292 | -23.690% |
| Accounts | Planner | Said | 115,595 | 116,452 | -0.741% |
| Accounts | Planner | Oracle | 115,595 | 116,406 | -0.701% |
| Accounts | Adaptive | Said | 101,090 | 116,452 | -15.196% |
| Accounts | Adaptive | Oracle | 101,090 | 116,406 | -15.151% |
<!-- /example -->

</details>

<details>
<summary>Planner minus each ceiling in every development year</summary>

<!-- draws -->
| Draw | Daily said | Daily oracle | Weekly said | Weekly oracle | Van said | Van oracle | Accounts said | Accounts oracle |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 12001 | -63.6 | -144.2 | -3,386.2 | -4,306.5 | -182.9 | -334.3 | -218.5 | -340.0 |
| 12002 | -213.0 | -287.1 | -4,749.9 | -4,118.9 | -242.6 | -302.9 | -264.4 | -350.7 |
| 12003 | +169.7 | +190.4 | -558.7 | -950.5 | +358.2 | +393.1 | +192.2 | +236.4 |
| 12004 | -145.7 | -240.2 | -896.9 | -1,400.1 | -126.3 | -158.2 | -79.2 | -167.0 |
| 12005 | -124.4 | +96.0 | -2,836.0 | -1,856.1 | -201.0 | -3.8 | -239.9 | -23.1 |
| 12006 | -526.9 | -513.9 | -4,997.8 | -4,998.8 | -548.7 | -529.0 | -485.1 | -459.0 |
| 12007 | -33.2 | -11.8 | -8,103.5 | -8,164.9 | -331.7 | -330.5 | -532.5 | -510.1 |
| 12008 | -92.7 | -168.9 | +956.5 | +684.8 | -75.4 | -112.4 | -127.1 | -164.1 |
| 12009 | +36.3 | -35.8 | -1,870.8 | -2,391.8 | +147.6 | +127.9 | -95.9 | -153.4 |
| 12010 | -397.0 | -517.7 | -7,381.9 | -7,992.7 | -357.9 | -409.4 | -360.3 | -443.5 |
| 12011 | +548.7 | +476.3 | -5,004.5 | -4,500.5 | +561.4 | +458.3 | +249.3 | +56.0 |
| 12012 | -27.5 | +0.9 | -2,953.5 | -2,950.7 | -70.5 | -30.3 | -212.7 | -163.1 |
| 12013 | -48.1 | +24.6 | -6,375.0 | -6,012.0 | -180.7 | -148.3 | -359.6 | -392.7 |
| 12014 | -372.9 | -126.9 | -4,533.0 | -3,522.6 | -346.2 | -83.3 | -756.4 | -505.5 |
| 12015 | -495.8 | -537.6 | -4,143.9 | -4,610.1 | -401.7 | -421.1 | -436.5 | -498.2 |
| 12016 | +168.1 | +163.9 | +425.9 | -267.1 | +154.9 | +144.4 | +32.3 | +15.9 |
<!-- /draws -->

</details>

<details>
<summary>Annual costs before subtraction, including the tour</summary>

<!-- levels -->
| Job | Year | Planner | Adaptive | Said | Oracle |
| --- | ---: | ---: | ---: | ---: | ---: |
| Daily | 1731 | 44,744.50 | 32,920.28 | 44,874.77 | 44,827.69 |
| Daily | 12001 | 43,322.60 | 34,085.62 | 43,386.23 | 43,466.79 |
| Daily | 12002 | 42,649.85 | 33,219.97 | 42,862.84 | 42,936.93 |
| Daily | 12003 | 48,675.36 | 38,337.99 | 48,505.68 | 48,484.96 |
| Daily | 12004 | 40,736.46 | 31,453.65 | 40,882.14 | 40,976.70 |
| Daily | 12005 | 43,583.65 | 34,735.34 | 43,708.09 | 43,487.62 |
| Daily | 12006 | 40,665.45 | 31,306.62 | 41,192.32 | 41,179.33 |
| Daily | 12007 | 41,880.63 | 31,909.34 | 41,913.83 | 41,892.44 |
| Daily | 12008 | 41,817.49 | 32,880.47 | 41,910.22 | 41,986.43 |
| Daily | 12009 | 43,295.40 | 33,045.54 | 43,259.06 | 43,331.18 |
| Daily | 12010 | 42,641.43 | 32,093.94 | 43,038.42 | 43,159.17 |
| Daily | 12011 | 44,249.90 | 33,226.22 | 43,701.17 | 43,773.60 |
| Daily | 12012 | 43,554.88 | 33,072.53 | 43,582.40 | 43,553.93 |
| Daily | 12013 | 42,063.82 | 33,822.52 | 42,111.92 | 42,039.27 |
| Daily | 12014 | 44,388.19 | 34,365.76 | 44,761.05 | 44,515.06 |
| Daily | 12015 | 42,175.08 | 33,062.49 | 42,670.90 | 42,712.72 |
| Daily | 12016 | 39,016.72 | 30,484.18 | 38,848.58 | 38,852.85 |
| Weekly | 1731 | 120,017.69 | 67,657.58 | 129,291.00 | 129,078.85 |
| Weekly | 12001 | 103,375.49 | 63,522.90 | 106,761.71 | 107,682.04 |
| Weekly | 12002 | 104,754.45 | 54,665.23 | 109,504.38 | 108,873.40 |
| Weekly | 12003 | 128,805.48 | 77,209.76 | 129,364.23 | 129,755.93 |
| Weekly | 12004 | 96,443.17 | 56,778.64 | 97,340.06 | 97,843.25 |
| Weekly | 12005 | 119,419.43 | 74,734.52 | 122,255.47 | 121,275.57 |
| Weekly | 12006 | 113,614.10 | 64,925.91 | 118,611.94 | 118,612.95 |
| Weekly | 12007 | 119,897.38 | 63,714.95 | 128,000.88 | 128,062.31 |
| Weekly | 12008 | 101,387.61 | 51,653.68 | 100,431.10 | 100,702.85 |
| Weekly | 12009 | 114,513.10 | 69,126.10 | 116,383.93 | 116,904.91 |
| Weekly | 12010 | 106,535.63 | 49,462.23 | 113,917.54 | 114,528.34 |
| Weekly | 12011 | 117,358.79 | 64,830.40 | 122,363.28 | 121,859.32 |
| Weekly | 12012 | 107,419.51 | 58,787.23 | 110,373.00 | 110,370.25 |
| Weekly | 12013 | 125,895.68 | 70,000.42 | 132,270.66 | 131,907.72 |
| Weekly | 12014 | 131,083.01 | 66,545.54 | 135,615.99 | 134,605.62 |
| Weekly | 12015 | 104,562.76 | 61,537.30 | 108,706.70 | 109,172.83 |
| Weekly | 12016 | 103,544.19 | 57,674.65 | 103,118.27 | 103,811.26 |
| Van | 1731 | 66,925.10 | 54,403.41 | 67,308.66 | 67,291.69 |
| Van | 12001 | 64,385.22 | 54,822.95 | 64,568.17 | 64,719.49 |
| Van | 12002 | 63,455.03 | 53,486.56 | 63,697.63 | 63,757.90 |
| Van | 12003 | 72,377.21 | 60,940.76 | 72,018.98 | 71,984.12 |
| Van | 12004 | 61,173.57 | 51,400.24 | 61,299.86 | 61,331.73 |
| Van | 12005 | 64,646.93 | 54,791.38 | 64,847.97 | 64,650.70 |
| Van | 12006 | 60,010.95 | 49,779.12 | 60,559.68 | 60,539.91 |
| Van | 12007 | 64,216.62 | 53,772.70 | 64,548.31 | 64,547.14 |
| Van | 12008 | 62,428.90 | 52,323.05 | 62,504.28 | 62,541.28 |
| Van | 12009 | 62,348.49 | 51,633.92 | 62,200.86 | 62,220.56 |
| Van | 12010 | 63,359.54 | 51,816.41 | 63,717.45 | 63,768.92 |
| Van | 12011 | 65,612.68 | 53,561.35 | 65,051.31 | 65,154.38 |
| Van | 12012 | 66,319.70 | 55,605.53 | 66,390.24 | 66,350.01 |
| Van | 12013 | 63,389.58 | 54,301.79 | 63,570.24 | 63,537.89 |
| Van | 12014 | 65,603.19 | 55,045.41 | 65,949.42 | 65,686.47 |
| Van | 12015 | 62,043.56 | 52,632.43 | 62,445.23 | 62,464.64 |
| Van | 12016 | 59,206.49 | 49,754.91 | 59,051.63 | 59,062.09 |
| Accounts | 1731 | 115,595.40 | 101,089.83 | 116,451.85 | 116,405.91 |
| Accounts | 12001 | 113,583.46 | 102,596.05 | 113,801.93 | 113,923.44 |
| Accounts | 12002 | 110,954.85 | 99,111.98 | 111,219.24 | 111,305.55 |
| Accounts | 12003 | 121,568.74 | 107,858.50 | 121,376.52 | 121,332.36 |
| Accounts | 12004 | 110,067.22 | 98,044.95 | 110,146.42 | 110,234.21 |
| Accounts | 12005 | 114,861.76 | 102,943.59 | 115,101.68 | 114,884.91 |
| Accounts | 12006 | 106,516.10 | 95,371.68 | 107,001.23 | 106,975.11 |
| Accounts | 12007 | 112,459.62 | 100,165.18 | 112,992.16 | 112,969.74 |
| Accounts | 12008 | 111,958.10 | 99,050.00 | 112,085.18 | 112,122.19 |
| Accounts | 12009 | 110,559.05 | 98,861.60 | 110,654.92 | 110,712.41 |
| Accounts | 12010 | 114,705.64 | 102,252.41 | 115,065.91 | 115,149.12 |
| Accounts | 12011 | 116,064.35 | 103,155.51 | 115,815.08 | 116,008.39 |
| Accounts | 12012 | 114,543.86 | 101,692.73 | 114,756.53 | 114,706.95 |
| Accounts | 12013 | 112,064.82 | 101,365.96 | 112,424.42 | 112,457.54 |
| Accounts | 12014 | 115,523.66 | 102,048.67 | 116,280.10 | 116,029.13 |
| Accounts | 12015 | 115,200.24 | 102,969.69 | 115,636.69 | 115,698.40 |
| Accounts | 12016 | 107,843.68 | 96,696.28 | 107,811.42 | 107,827.82 |
<!-- /levels -->

</details>

### What did the cases cost?

A case sale is one unit. A missed request costs 0.26, a write-off 0.74 and financing 7.37% a year on cost. Fixed trips do not change mileage. Unsold van loads incur 0.036 extra per returned case. [Sources and assumptions](evaluation-plan.md#economics-and-execution-fixed-for-all-four) distinguish gross margin from incremental economics and a retailer's commercial cutoff from physical spoilage. Cases are equally valued despite packs ranging from eight to twenty-four units. Earliest expiry ships first, with a rotating first destination. All usable opening stock starts fresh once. No markdowns, salvage or terminal liquidation.

Daily as said missed about 97 more cases than Planner and wrote off 108 more. About 586 additional write-offs at Central outweighed a reduction at the depots. Financing fell by about four units. The [historical simulator](../company/simulation.py) adjusts each week’s production schedule toward its own target stocks. Its replenishment policy can see same-day orders. Each alternative faces that same production path but dispatches before seeing requests. Production continues even when a policy ships less. This is a joint allocation and age effect under that fixed schedule. A plant that slows down when stock builds could produce a different result.

<!-- inventory -->
| Job | Policy | Shipped | Missed | Write-offs | Of which Central | Holding cost | Return cost | Year-end cases |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Daily | Planner | 1,446,083 | 46,443 | 39,094 | 11,397 | 1,790 | 0 | 34,655 |
| Daily | Perfect as said | 1,445,508 | 46,540 | 39,201 | 11,983 | 1,787 | 0 | 34,644 |
| Daily | Perfect oracle | 1,445,479 | 46,550 | 39,198 | 11,998 | 1,787 | 0 | 34,658 |
| Daily | Adaptive | 1,454,697 | 33,732 | 30,761 | 7,242 | 1,660 | 0 | 30,276 |
| Daily | Adjusted 4 | 1,456,591 | 30,579 | 29,018 | 6,794 | 1,620 | 0 | 28,867 |
| Weekly | Planner | 1,461,319 | 112,976 | 110,040 | 3,830 | 1,610 | 0 | 30,242 |
| Weekly | Perfect as said | 1,461,085 | 116,495 | 113,571 | 4,078 | 1,607 | 0 | 30,230 |
| Weekly | Perfect oracle | 1,461,060 | 116,563 | 113,627 | 4,092 | 1,608 | 0 | 30,242 |
| Weekly | Adaptive | 1,467,364 | 60,175 | 61,774 | 2,916 | 1,465 | 0 | 25,707 |
| Weekly | Adjusted 4 | 1,469,012 | 53,343 | 56,237 | 2,847 | 1,427 | 0 | 24,411 |
| Van | Planner | 1,431,724 | 71,860 | 54,178 | 15,510 | 2,071 | 2,940 | 44,987 |
| Van | Perfect as said | 1,431,021 | 71,963 | 54,300 | 16,232 | 2,068 | 2,941 | 44,969 |
| Van | Perfect oracle | 1,430,996 | 71,975 | 54,288 | 16,234 | 2,068 | 2,940 | 44,992 |
| Van | Adaptive | 1,442,474 | 57,739 | 45,267 | 10,046 | 1,922 | 3,047 | 39,777 |
| Van | Adjusted 4 | 1,444,509 | 54,724 | 43,715 | 9,513 | 1,881 | 3,117 | 38,315 |
| Accounts | Planner | 1,414,932 | 141,416 | 99,369 | 8,654 | 2,729 | 0 | 69,353 |
| Accounts | Perfect as said | 1,414,385 | 141,672 | 99,592 | 9,169 | 2,728 | 0 | 69,386 |
| Accounts | Perfect oracle | 1,414,338 | 141,697 | 99,596 | 9,197 | 2,729 | 0 | 69,406 |
| Accounts | Adaptive | 1,423,764 | 124,882 | 89,001 | 6,070 | 2,556 | 0 | 63,186 |
| Accounts | Adjusted 4 | 1,427,035 | 119,068 | 86,134 | 5,773 | 2,477 | 0 | 60,239 |
<!-- /inventory -->

Annual averages over 1,473,882 requests. Shipped is Central to local pools. Missed and write-offs are cases. Central is a subset of write-offs. Holding and return columns are costs. The final balance is a single close. In this fixed-output system, one additional lost sale also leaves one more case to expire or carry. Charging lost margin and write-off together then approximates a sale forgone on an already produced case. Ambient stocks can accumulate indefinitely in the model. A cross-check on every unrounded row gives the same 27,305.5 cases for closing stock plus write-offs minus missed requests. It equals opening stock plus output minus demand. With that identity, a cost change equals the change in misses less 0.74 times the change in closing stock, plus financing and return handling. The terminal valuation matters.

### Which forecast would a dispatcher use?

<!-- alternatives -->
| Method | Daily | Weekly | Van | Accounts |
| --- | ---: | ---: | ---: | ---: |
| Seasonal naive | 59,177 | 132,318 | 84,064 | 155,078 |
| Mean 4 | 36,527 | 79,095 | 55,781 | 99,768 |
| Mean 13 | 47,724 | 138,459 | 66,016 | 108,115 |
| Holiday 4 | 33,775 | 74,722 | 53,804 | 98,579 |
| Adjusted 4 | 31,044 | 56,911 | 51,575 | 97,174 |
| Adaptive | 33,194 | 62,823 | 53,479 | 100,887 |
| Calendar | 42,814 | 112,291 | 63,791 | 113,081 |
| Issued | 42,814 | 112,290 | 63,791 | 113,081 |
| Planner | 42,795 | 112,413 | 63,786 | 113,030 |
| Perfect as said | 42,896 | 115,939 | 63,901 | 113,261 |
| Perfect oracle | 42,897 | 115,998 | 63,895 | 113,271 |
<!-- /alternatives -->

Adjusted 4, the four-week mean normalized by the fitted calendar, costs least on every job. On Daily it misses roughly 15,961 fewer requests than as said and writes off 10,183 fewer cases. This advantage dwarfs the report comparison. It has higher weekly depot MASE than Adaptive. Cost and forecast rankings differ. None of the candidates adds reports to Adjusted 4 or Adaptive. Common calibration and inherited service levels need not suit each method. A separate study could pair reports with the strongest plain rule and test whether masking an entire affected week discards useful demand history.

## Which gaps deserve attention?

Remove every vintage of one report or type and replay its own inventory from the first close. **Local** is omission cost minus full cost at affected depots and SKUs over the union of intersecting weeks and the next four complete weeks. Ongoing changes have no after window. **Annual** includes every site, Central and all dates. W/L counts draws saved/hurt. The rest tie. Tour local uses 1731. Rows overlap. Even a clean omission cannot identify the value of just one answer, a specific person or the return date in isolation.

<!-- Daily-event -->
| Event | Said local | W/L | Annual | W/L | Tour local | Oracle local | W/L | Annual | W/L | Tour local |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| cooler | -1.27 | 2/4 | +10.25 | 6/0 | +0.00 | -0.99 | 1/5 | +10.30 | 6/0 | +0.00 |
| fridge | +1.01 | 11/4 | +16.84 | 12/3 | +3.36 | +0.02 | 10/5 | +16.09 | 12/3 | -0.04 |
| hotel | +17.38 | 11/3 | -30.00 | 4/10 | +75.31 | +13.90 | 10/4 | -29.88 | 4/10 | +89.14 |
| kiosks | +0.26 | 7/6 | -0.52 | 6/7 | -1.96 | +0.65 | 8/5 | -0.85 | 6/7 | +0.30 |
| promotion | -2.71 | 6/9 | +9.40 | 11/3 | -9.96 | -2.78 | 7/8 | +11.36 | 12/2 | -12.18 |
| renovation | +24.17 | 14/2 | +5.91 | 9/7 | +26.12 | +32.82 | 13/3 | -13.22 | 7/9 | +11.84 |
| shelf | -5.63 | 6/7 | -62.24 | 0/13 | +13.67 | -3.92 | 6/5 | -38.32 | 1/10 | +11.80 |
| south | +226.43 | 15/1 | -30.88 | 7/9 | +427.95 | +229.44 | 15/1 | -38.27 | 8/8 | +434.32 |
<!-- /Daily-event -->

<!-- Daily-type -->
| Type | Said local | W/L | Annual | W/L | Tour local | Oracle local | W/L | Annual | W/L | Tour local |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| blocked_demand | +1.01 | 11/4 | +16.84 | 12/3 | +3.36 | +0.02 | 10/5 | +16.09 | 12/3 | -0.04 |
| borrowed_demand | +226.43 | 15/1 | -30.88 | 7/9 | +427.95 | +229.44 | 15/1 | -38.27 | 8/8 | +434.32 |
| closure | +24.17 | 14/2 | +5.91 | 9/7 | +26.12 | +32.82 | 13/3 | -13.22 | 7/9 | +11.84 |
| lasting_change | -17.94 | 6/10 | -52.45 | 4/12 | -33.68 | -13.33 | 6/7 | -28.53 | 4/9 | -17.06 |
| promotion | -2.71 | 6/9 | +9.40 | 11/3 | -9.96 | -2.78 | 7/8 | +11.36 | 12/2 | -12.18 |
| temporary_drop | +18.44 | 12/3 | -26.89 | 6/9 | +70.43 | +15.26 | 11/4 | -26.34 | 5/10 | +86.48 |
<!-- /Daily-type -->

**One type clears the local screen** of 42.79 units and more than eight wins. Only borrowed demand warrants a phone example under that rule. The other types stay off the proactive queue. The refit and offer omit news Sela may already have, so even the local omission overstates what a question can claim when the same news is already available. The kiosk diversion and hotel share stores. The shelf and cooler move in opposite directions and their common type performs poorly.

<!-- south-split -->
| South | Local window | Rest of network | System window | Other weeks | Annual |
| --- | ---: | ---: | ---: | ---: | ---: |
| Development | +226.43 | +361.20 | +587.62 | -618.51 | -30.88 |
| Tour | +427.95 | +489.50 | +917.45 | -962.91 | -45.47 |
<!-- /south-split -->

Including South saved 588 across the network inside the scoring window. Effects outside it cost 619. Over the year it missed 15.6 more cases and wrote off 41.8 more, including 505.5 more at Central offset by fewer at depots. A history mask can persist for 26 weeks and stocks carry across cutoffs. The split locates the reversal in time. It does not separate those mechanisms.

**Phone recommendation at the time.** The South rep Torin could be asked whether a rival's delivery gap will end (the later demonstration in headroom-pw2e.md asks about a customer's order instead). He knows something Sela does not and [no one volunteers it](messages-tour.md#events). His initial coverage is unusually good. The missing accounts represent only 1.9% of added demand, and chains account for 82.4% of the increase. Check timely chain and competitor feeds first. South has the largest local value. The annual sign reverses, so show the reversal alongside the first delivery. No event both passes the registered screen and saves money across the year on average. A production recommendation to interrupt someone would need stronger evidence.

**The small fridge.** It saves 1.01 locally and 16.84 across the year on average. Both are below 42.79 and the registered rule excludes it from proactive questions. It is the strongest annual as-said omission among these eight by mean, still far too small. An honest opening is “The shop kept ordering juice after its big fridge failed. Knowing why orders fell barely changed what the depot should send.” The simulator measures wholesale orders. Shopper demand is unobserved.

### Follow one decision

On the tour shop S01 requested 411 cases of chilled orange juice J01 over 12–16 March. On Sunday the 16th Torin names S01–S10, with the rival out through 1 April. The [later correction](data-tour.md#one-sunday-in-south) is unavailable. The week's S01 forecast changes from 293.7 to 331.4. South's J01 forecast rises from 1,273.6 to 1,448.9. Actual depot orders are 1,542.

- **PW2b** opens with 594 cases, releases 795 or 978, and either misses 153 at 9.40 or closes with 30 at 4.20. The local bill falls from 1,438.20 to 126.00.
- **Daily** targets 190 or 215 on Monday against 194 requests. With the report, 21 cases carry into Tuesday. A target of 205 now requires just 184 more. Over the week 138 missed cases fall to 27. The South J01 bill including holding falls from 35.88 to 7.03. Other dates and sites can undo that saving.

<details>
<summary>Reconstruct the store, release, daily intake and omission</summary>

Run from the root with the development dependencies installed. The private event labels below are for scoring only.

```python
from evaluator.development import fixture
from evaluator.measure import SAID
from evaluator.replenishment import compare
from replay import replay

t, said, _, planner, _, _ = fixture(1731)
q = t["orders"]
print(q.query("customer == 'S01' and sku == 'J01' and '2025-03-12' <= date <= '2025-03-16'").cases.sum())
for name, facts in (("Planner", planner), (SAID, said)):
    w = next(replay(t, facts, start="2025-03-17", end="2025-03-17"))
    print(name, w.prediction.store_rows().query("customer=='S01' and sku=='J01'").forecast.item())
    print(w.score.depots.query("depot=='South' and sku=='J01'")[
        ["stock", "forecast", "delivered", "actual", "short", "left", "cost"]
    ].to_string(index=False))
d = compare(1731)
for name, rows in d["trace"].groupby("method"):
    print(name, rows[["day","requested","target","intake","available"]].to_string(index=False))
    print("Missed", (rows.requested - rows.available).clip(lower=0).sum(), "Local cost", rows.local.iloc[0])
o = d["omissions"]
south = o[(o.job == "Daily") & (o.id == "south") & (o.method == SAID)]
print(south.groupby("active")[["saved","system"]].sum())
```

</details>

<details>
<summary>Omissions for the other three decisions</summary>

### Weekly

<!-- Weekly-event -->
| Event | Said local | W/L | Annual | W/L | Tour local | Oracle local | W/L | Annual | W/L | Tour local |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| cooler | +7.93 | 6/0 | +62.73 | 6/0 | +0.00 | +7.92 | 5/1 | +64.05 | 6/0 | +0.00 |
| fridge | -1.95 | 5/10 | +152.74 | 12/3 | -5.59 | -2.68 | 6/9 | +154.29 | 13/2 | -2.04 |
| hotel | -63.81 | 0/14 | -399.23 | 1/13 | -60.79 | -67.24 | 0/14 | -360.08 | 3/11 | -51.33 |
| kiosks | -4.04 | 3/10 | -11.92 | 7/6 | -3.71 | -4.24 | 1/12 | -8.27 | 4/9 | -0.74 |
| promotion | +4.43 | 10/5 | +66.27 | 12/2 | +45.55 | +5.08 | 10/5 | +66.86 | 13/0 | +42.56 |
| renovation | -80.07 | 1/15 | -222.90 | 4/12 | -222.44 | -94.33 | 2/14 | -492.23 | 3/13 | -326.82 |
| shelf | -48.70 | 0/13 | -266.20 | 0/13 | -58.19 | -22.14 | 0/11 | -133.51 | 0/11 | -5.44 |
| south | +448.90 | 16/0 | -2,989.21 | 2/14 | +504.44 | +470.18 | 16/0 | -2,930.50 | 3/13 | +508.92 |
<!-- /Weekly-event -->

<!-- Weekly-type -->
| Type | Said local | W/L | Annual | W/L | Tour local | Oracle local | W/L | Annual | W/L | Tour local |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| blocked_demand | -1.95 | 5/10 | +152.74 | 12/3 | -5.59 | -2.68 | 6/9 | +154.29 | 13/2 | -2.04 |
| borrowed_demand | +448.90 | 16/0 | -2,989.21 | 2/14 | +504.44 | +470.18 | 16/0 | -2,930.50 | 3/13 | +508.92 |
| closure | -80.07 | 1/15 | -222.90 | 4/12 | -222.44 | -94.33 | 2/14 | -492.23 | 3/13 | -326.82 |
| lasting_change | -88.21 | 5/11 | -202.95 | 5/11 | -163.79 | -28.74 | 4/9 | -69.47 | 3/10 | -58.66 |
| promotion | +4.43 | 10/5 | +66.27 | 12/2 | +45.55 | +5.08 | 10/5 | +66.86 | 13/0 | +42.56 |
| temporary_drop | -69.09 | 0/15 | -403.95 | 2/13 | -63.65 | -73.03 | 1/14 | -366.46 | 4/11 | -52.97 |
<!-- /Weekly-type -->

### Van

<!-- Van-event -->
| Event | Said local | W/L | Annual | W/L | Tour local | Oracle local | W/L | Annual | W/L | Tour local |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| cooler | -4.40 | 0/6 | +9.97 | 5/1 | +0.00 | -4.26 | 0/6 | +9.92 | 5/1 | +0.00 |
| fridge | +5.34 | 15/0 | +12.10 | 13/2 | +8.30 | +5.09 | 14/1 | +12.65 | 13/2 | +3.58 |
| hotel | +12.82 | 11/3 | -20.09 | 3/11 | +15.37 | +12.79 | 11/3 | -13.82 | 3/11 | -0.04 |
| kiosks | +0.53 | 8/5 | +0.64 | 8/5 | -0.00 | +0.71 | 7/6 | +1.30 | 8/5 | +0.89 |
| promotion | -2.28 | 9/6 | +0.64 | 6/9 | +1.37 | -1.77 | 9/6 | +1.42 | 5/10 | +1.37 |
| renovation | +72.33 | 16/0 | +2.69 | 8/8 | +115.56 | +85.98 | 16/0 | -0.57 | 7/9 | +134.99 |
| shelf | +12.24 | 11/2 | -43.03 | 0/13 | +24.93 | +10.73 | 9/2 | -23.28 | 1/10 | +20.32 |
| south | +218.09 | 15/1 | -76.76 | 6/10 | +342.83 | +214.04 | 15/1 | -94.66 | 6/10 | +343.44 |
<!-- /Van-event -->

<!-- Van-type -->
| Type | Said local | W/L | Annual | W/L | Tour local | Oracle local | W/L | Annual | W/L | Tour local |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| blocked_demand | +5.34 | 15/0 | +12.10 | 13/2 | +8.30 | +5.09 | 14/1 | +12.65 | 13/2 | +3.58 |
| borrowed_demand | +218.09 | 15/1 | -76.76 | 6/10 | +342.83 | +214.04 | 15/1 | -94.66 | 6/10 | +343.44 |
| closure | +72.33 | 16/0 | +2.69 | 8/8 | +115.56 | +85.98 | 16/0 | -0.57 | 7/9 | +134.99 |
| lasting_change | +2.29 | 7/9 | -33.06 | 3/13 | +11.62 | +4.80 | 6/7 | -13.22 | 4/9 | +14.40 |
| promotion | -2.28 | 9/6 | +0.64 | 6/9 | +1.37 | -1.77 | 9/6 | +1.42 | 5/10 | +1.37 |
| temporary_drop | +14.53 | 11/4 | -16.53 | 4/11 | +14.91 | +14.64 | 11/4 | -9.66 | 5/10 | +0.34 |
<!-- /Van-type -->

### Accounts

<!-- Accounts-event -->
| Event | Said local | W/L | Annual | W/L | Tour local | Oracle local | W/L | Annual | W/L | Tour local |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| cooler | -4.66 | 1/5 | +13.91 | 6/0 | +0.00 | -4.98 | 1/5 | +14.10 | 6/0 | +0.00 |
| fridge | +3.15 | 9/6 | +17.32 | 13/2 | -1.34 | +2.16 | 9/6 | +17.45 | 13/2 | +0.44 |
| hotel | +15.78 | 13/1 | -26.39 | 6/8 | +24.69 | +16.91 | 12/2 | -18.11 | 6/8 | +4.28 |
| kiosks | +1.07 | 11/2 | +1.61 | 8/5 | +0.78 | +1.12 | 9/4 | +1.92 | 7/6 | -2.22 |
| promotion | -2.77 | 9/6 | +6.19 | 12/3 | +0.52 | -1.63 | 10/5 | +8.48 | 14/1 | +4.95 |
| renovation | +74.66 | 16/0 | +42.56 | 15/1 | +146.51 | +95.63 | 16/0 | +26.09 | 13/3 | +187.18 |
| shelf | +7.66 | 8/5 | -67.84 | 0/13 | +24.45 | +7.29 | 8/3 | -40.11 | 0/11 | +1.44 |
| south | +63.04 | 10/6 | -169.64 | 4/12 | +119.16 | +63.17 | 10/6 | -203.39 | 3/13 | +124.76 |
<!-- /Accounts-event -->

<!-- Accounts-type -->
| Type | Said local | W/L | Annual | W/L | Tour local | Oracle local | W/L | Annual | W/L | Tour local |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| blocked_demand | +3.15 | 9/6 | +17.32 | 13/2 | -1.34 | +2.16 | 9/6 | +17.45 | 13/2 | +0.44 |
| borrowed_demand | +63.04 | 10/6 | -169.64 | 4/12 | +119.16 | +63.17 | 10/6 | -203.39 | 3/13 | +124.76 |
| closure | +74.66 | 16/0 | +42.56 | 15/1 | +146.51 | +95.63 | 16/0 | +26.09 | 13/3 | +187.18 |
| lasting_change | -8.69 | 5/11 | -53.88 | 4/12 | -5.15 | -5.50 | 4/9 | -26.20 | 3/10 | -12.61 |
| promotion | -2.77 | 9/6 | +6.19 | 12/3 | +0.52 | -1.63 | 10/5 | +8.48 | 14/1 | +4.95 |
| temporary_drop | +17.75 | 14/1 | -21.14 | 7/8 | +22.73 | +19.37 | 13/2 | -12.27 | 7/8 | +3.80 |
<!-- /Accounts-type -->

</details>

## What if the report is late?

The first two columns split the drawn South peak at 23% (five versus eleven years). They give Planner minus said, as do the next three stresses. Shift all reports and updates seven days, omit South, or push each believed refit end seven days later with the actual reopening unchanged. Said minus oracle includes the downstream effects of date and scope differences on withdrawals, historical masks and inventory. The last three columns show **Planner cost / saving** under a five- or fourteen-day commercial life and under Monday-only replenishment. Monday-only blocks all subsequent shipments that week without expanding Monday's target. It is a severe service stress for daily policies. Any unmet replenishment need is recalculated from stock rather than backlogged. The second table picks the two highest mean weekly savings after seeing the results.

<!-- stress -->
| Job | <23% | ≥23% | Delayed | No South | Late | Said − oracle | Five days | Fourteen days | Monday |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Daily | -65 | -118 | -331 | -70 | -253 | -0.88 | 44,828 / -92.3 | 35,617 / -99.0 | 784,227 / +31.9 |
| Weekly | -2,115 | -4,167 | -4,528 | -536 | -4,659 | -59.34 | 87,168 / -1,716.0 | 86,795 / -3,637.5 | 278,125 / -250.4 |
| Van | -69 | -136 | -368 | -38 | -158 | +6.50 | 65,727 / -117.0 | 56,778 / -116.1 | 785,890 / +30.0 |
| Accounts | -132 | -276 | -406 | -61 | -390 | -10.49 | 114,894 / -230.6 | 106,181 / -231.5 | 782,564 / +1.1 |

Without return handling, Van Planner costs 60,846 and as said 60,960.

| Job | Best Monday | Second | Combined | Other 50 |
| --- | ---: | ---: | ---: | ---: |
| Daily | 2025-03-31 | 2025-03-24 | +268.52 | -369.64 |
| Weekly | 2025-04-07 | 2025-03-31 | +830.63 | -4,356.21 |
| Van | 2025-03-24 | 2025-03-31 | +271.33 | -386.55 |
| Accounts | 2025-03-24 | 2025-03-31 | +262.82 | -493.72 |
<!-- /stress -->

The sign of the daily comparison persists at both sizes and both alternative lives. An on-time report predicting a reopening one week later makes the annual deficit larger. Neither the central tour nor the two best March weeks is a substitute for full-year inference.

**Shorter life can look better here.** Weekly Planner costs 87,168 at five days, 112,413 at seven and 86,795 at fourteen. Life changes the age and quantity on hand when the next fixed release is calculated. Discarding more stock earlier can trigger a larger fresh release or leave less old stock to ship. The seven-day window also coincides with the review cycle. These plausible mechanisms are not isolated by the sensitivity. Do not infer a shelf-life optimum or a benefit from destroying product.

### Is today's production available?

The [ERP export](schema.md#files-and-time) posts output at daily close. The main comparison assumes a separate physical count of finished and cleared product before loading. The [timing check](evaluation-plan.md?plain=1#L81) delayed shipment of today's production until tomorrow, retaining its production age. Daily, Van and Accounts mean costs stayed the same to displayed precision. Weekly levels changed substantially but the comparison still went against the reports.

<!-- clock -->
| Output at close | Planner | Said | Saved | Tour Planner | Tour said | Tour saved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Daily | 42,794.81 | 42,895.93 | -101.12 | 44,744.50 | 44,874.77 | -130.27 |
| Weekly | 96,087.58 | 99,682.52 | -3,594.94 | 104,789.45 | 111,549.04 | -6,759.59 |
| Van | 63,786.10 | 63,901.33 | -115.23 | 66,925.10 | 67,308.66 | -383.56 |
| Accounts | 113,029.70 | 113,260.59 | -230.89 | 115,595.40 | 116,451.85 | -856.45 |

| Weekly Planner life | Shipped | Missed | Write-offs | Of which Central |
| --- | ---: | ---: | ---: | ---: |
| 5 | 1,459,708 | 86,458 | 85,462 | 7,341 |
| 7 | 1,461,319 | 112,976 | 110,040 | 3,830 |
| 14 | 1,454,650 | 94,072 | 81,290 | 437 |
<!-- /clock -->

The second table counts cases under the primary loading clock. Weekly deducts every usable opening case even if it will expire before demand arrives. This is a fixed release policy without an age-aware optimizer. At five days more stock expires centrally, but total write-offs and misses both fall relative to seven days. A [two-week counterexample](../tests/test_replenishment.py) explains how that can happen. Produce ten cases Wednesday with no release, then ten Monday with one weekly release of ten. All ten requests come Thursday. With five days of life the Wednesday lot is gone by Monday. The fresh lot ships and fills every request. With seven days the Wednesday lot ships first and expires Tuesday. The new lot stays at Central because the weekly approval has been exhausted. This illustrates a policy weakness. It does not measure how frequently this sequence occurs.

### Did controls move?

No control or background report is eligible. The evaluator checks the identities, then replays as said with rejected or inert records. All 832 development decisions per candidate retain identical profiles, targets, releases, availability, ending lots and cost. This direct test assumes correct classification. It cannot validate intake. The false-claim admission stress in the PW2b appendix belongs to the old release. No active false statement entered a new candidate.

Each pair below counts as-said/oracle weeks that moved versus Calendar. N counts seed-weeks. Forecast is the original store, depot or supply comparison, common to all jobs. The job columns count any different target, intake or available load during the week in the affected depot and SKU, including shared stock. An affected depot can contain several accounts or routes. These indirect movements are neither admissions nor estimates of harm.

<!-- movement -->
| Window | N | Forecast | Daily | Weekly | Van | Accounts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| dip | 16 | 0/0 | 10/10 | 16/16 | 13/14 | 15/15 |
| drift | 416 | 0/0 | 382/379 | 416/416 | 383/382 | 407/404 |
| false_claim | 16 | 0/0 | 14/11 | 16/16 | 13/10 | 16/14 |
| holiday | 32 | 32/32 | 32/32 | 32/32 | 32/32 | 32/32 |
| late_grain | 16 | 0/0 | 16/16 | 16/16 | 16/16 | 16/16 |
| routine | 832 | 0/0 | 691/692 | 695/695 | 692/692 | 693/694 |
| short_east | 16 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 |
| short_south | 32 | 0/0 | 0/0 | 1/2 | 15/11 | 0/0 |
| short_west | 16 | 0/0 | 0/0 | 4/4 | 0/0 | 0/0 |
| spike | 16 | 3/3 | 14/14 | 16/16 | 16/16 | 16/16 |
| stockout | 16 | 3/3 | 5/6 | 15/16 | 7/6 | 9/9 |
| transfers | 48 | 48/48 | 44/44 | 45/45 | 48/48 | 44/44 |
<!-- /movement -->

## Reproduction and limits

Install [development dependencies](../requirements-dev.txt) and run `python -m evaluator.headroom` at the repository root. This offline command builds the diagnostic and all four comparisons from scratch. It checks every marked table including the older exhibits below. Use `--workers 1` to run serially. `--write` explicitly refreshes displays. No message generation or external weights are needed. [Code](../evaluator/replenishment.py) · [Stock tests](../tests/test_replenishment.py) · [Forecast protocol](evaluation-plan.md) · [Independent public study](public-data.md).

The original panel had already been studied. The diagnostic amendment (`69e8ada0`) preceded the switches. The candidate amendment (`adfd667e`) followed diagnosis and preceded the implementation (`11fc7255`) and company freeze (`8292d713`). These are internal commitments. Git dates the recorded work, not unlogged activity. The first amendment specified a cost ratio by reference. The diagnostic implementation (`f3f6a905`) used 74/26 and Amendment B fixed that rate in text for the candidates. The selection rule came first, the actual fallback announcement after scoring. Amendment C (`45d540a3`) adds a subsequent timing check only. Earlier seven-event experiments (`fb8c1d67`) saved 23.1% versus Calendar and 10.7% versus Planner yet failed their own checks. The generator and gates differed. Today's shared forecast code includes a later effect-routing refactor. The archived PW2b release was separately replayed at its own commit. The shocks, people, size ranges, reporting process, thresholds, sealed commitment and membership of the panel were not changed. No sealed seeds were scored.

This exercise does not simulate demand feedback, actual lane restrictions, inter-depot transfers, cold-chain failures, variable lead times, staffing, route geography, individual stop service or substitution after a short pick. Fixed trips and same-day access to finished production are favorable assumptions. The van cap counts cases without weight, cube, temperature compartments or stop limits. The seven-day calendar has no cutoffs or lead-time risk. Order requests include recorded losses even when a counterfactual route could not observe them. Service levels come from the old policy. The inventory path alone feeds back into releases. Daily errors and shelf availability are outside the registered weekly accuracy test. No staff time is priced. This is a test of the chosen calculations on simulated records. The eight incident designs and [retail comparisons](data-tour.md#does-this-look-like-retail) cannot validate real wholesale frequencies, service levels or unit economics.

## PW2b and shared forecast checks

<details>
<summary>Original weekly release, forecast errors, inference, controls and full development history</summary>


<!-- decision -->
**NOT MET** · Cost fail · During pass · After fail · Specificity pass.

Perfect as said cost **817,203** against Planner's **819,908**. The mean paired saving was **2,705 (0.33%)** across 16 draws, with 11 wins. The 95% paired interval was 486 to 4,923 (t = 2.60, two-sided p = 0.0201). The practical threshold was 8,199 (1%).

Exploratory checks give a two-sided sign-test p of 0.210 against Planner. Against Adaptive the paired saving was 211 (95% interval -5,700 to 6,122, p = 0.940).
<!-- /decision -->

**Perfect access to people's reports falls short of the [registered bar](evaluation-plan.md).** The worker forecasts better during incidents, worse in the four weeks after. The specificity check passes for direct effects. Other events move some control weeks. The saving is concentrated in South, where a rep knows a rival's likely restock date. Adaptive, which gets no reports, has a similar mean cost and lower depot error. The wide paired interval does not establish equivalence.

![Annual paired cost differences across the 16 draws, with threshold and mean](charts/headroom.png)

These are fictional currency units. Each week resets to the stock left by the historical replenishment policy. This is the sum of 52 one-week decisions. It cannot establish an annual cash saving or the effectiveness of an actual conversation. The [public evaluation](public-data.md) stands separately.

### Who knows what on Sunday?

[Calendar](forecast.md) uses requested orders, calendar effects, recent production performance and the issued schedule. Issued takes scheduled output literally. Planner adds two independent owners' plans, a closure and an offer, on the planner's scripted knowledge dates. It assumes delivery of each vintage. The separate message simulation must establish actual delivery before a reviewer may act. The first evaluated cutoff is 29 December 2024, even if a standing request is logged the following morning. It is a proxy for those reports under exactly the same numerical policy. It does not measure a human planner's judgment.

**Perfect as said** gets every eligible positive report from first knowledge, even if nobody volunteers it. A later correction replaces the report only from the date it arrives. The first South report names too few stores. The planner and rep learn of a renovation slip after the expected reopening. An exaggerated promotion estimate has no weight. **Perfect oracle** keeps the earliest knowledge dates but substitutes true dates and scopes. Neither gets true magnitudes. Both assume perfect source access and screening, then run ordinary direction checks. A true event can be screened out and an inaccurate belief can win by chance. These are information ceilings, with no mathematical guarantee on performance.

<!-- annual -->
| Policy | Short | Left | Total | Monday only | 80% cover | Event cover | Binding | Recapped | Withdrawals |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Calendar | 354,944 | 465,132 | 820,076 | 1,154,672 | 79.4% | 75.7% | 9 | 20 | 0 |
| Issued | 354,937 | 465,135 | 820,071 | 1,154,672 | 79.4% | 75.7% | 9 | 27 | 0 |
| Planner | 354,639 | 465,269 | 819,908 | 1,154,354 | 79.4% | 75.9% | 9 | 20 | 5 |
| Perfect as said | 355,339 | 461,864 | 817,203 | 1,153,189 | 79.5% | 77.5% | 9 | 20 | 29 |
| Perfect oracle | 355,401 | 461,225 | 816,626 | 1,152,991 | 79.5% | 77.6% | 9 | 20 | 30 |
| Delayed | 358,145 | 461,513 | 819,658 | 1,155,020 | 79.4% | 76.7% | 9 | 20 | 25 |
| Without South | 355,392 | 464,844 | 820,236 | 1,154,740 | 79.4% | 76.2% | 9 | 20 | 29 |
<!-- /annual -->

Annual costs average the 16 random draws. Short charges lost requests and Left charges closing inventory. Daily dispatch can continue as production arrives. Monday only constrains the same proposal to opening Central stock plus Monday output. Coverage measures depot-item orders inside the central 80% interval overall and in incident weeks on affected lines. Binding counts SKU-weeks where projected supply capped requests, out of 8,320. Recapped counts depot-item-weeks with realized deliveries below the accepted quantity, out of 33,280. Withdrawals count rejected report vintages across all draws.

As said saves mainly on leftovers while **shortage cost rises** relative to Planner. Even knowing all dates and scopes saves less than 1%. A seven-day delay to every as-said report and revision consumes most of the gain. Removing South entirely puts as said behind Planner. The issued schedule nearly ties Calendar, as supply rarely limits decisions.

### What the weekly reset buys

<!-- physical -->
The average year had 1,473,882 cases requested. As said delivered 1,041,762 from Central to depots. Depot losses averaged 40,100 cases against 40,032 for Planner and 822 under the original same-day historical policy. Fill rates were 97.28%, 97.28% and 99.94% respectively. Mondays accounted for 88.4% of as-said releases. Summed across 51 resets, historical depots held 386,417 more cases than the as-said closing stocks. A no-report rule carrying forward zero orders after a completely silent store-week cost 820,210.
<!-- /physical -->

The reset comparison excludes the final close. It sums differences in stocks, so interpreting it as an annual inflow would double count inventory. Monday bears most of the volume because the proposal gives a weekly quantity and execution ships as soon as possible. It does not schedule trucks. The historical policy can replenish toward a buffer after seeing same-day requests. Each scored proposal benefits from its starting stock without having to preserve it. These release totals could not support the same service continuously. The historical policy is an infeasible information benchmark at Sunday close. The silent-shop rule is a post-review diagnostic applied to Calendar without access to the reason or reopening date.

### Does the gain persist?

<!-- windows -->
| Policy | During MASE | During MAE | After MASE | After MAE |
| --- | ---: | ---: | ---: | ---: |
| Seasonal naive | 1.2225 | 19.5317 | 1.1943 | 20.6591 |
| Mean 4 | 0.9249 | 14.5180 | 0.9271 | 15.7255 |
| Mean 13 | 0.9471 | 15.2199 | 0.8795 | 15.1055 |
| Holiday 4 | 0.9192 | 14.4472 | 0.9210 | 15.6318 |
| Adjusted 4 | 0.9184 | 14.3827 | 0.9396 | 16.2899 |
| Adaptive | 0.9018 | 14.2996 | 0.8875 | 15.1070 |
| Calendar | 0.9221 | 14.7468 | 0.8697 | 14.9254 |
| Issued | 0.9221 | 14.7468 | 0.8697 | 14.9254 |
| Planner | 0.8792 | 14.1936 | 0.8690 | 14.9182 |
| Perfect as said | 0.8737 | 14.1550 | 0.8803 | 15.1701 |
| Perfect oracle | 0.8589 | 13.9243 | 0.8797 | 15.1613 |

Per draw on average, 761.9 of 764.9 affected cells and 562.4 of 562.4 post-event cells had a usable scale.
<!-- /windows -->

MAE is mean absolute error in weekly cases per affected store × item. [Seasonal MASE](https://otexts.com/fpp3/accuracy.html) divides each absolute error by that series' mean absolute 52-week change in training, available after eight such pairs and only if positive. During includes any intersecting week, even before anyone knows. After starts the next Monday after the final affected week and lasts four weeks. A lasting change has no observed after period. Scoring uses the union of true cells within each phase, then averages the 16 seed means equally. Every method sees the same target cells. Corrected history can affect another 22 weeks.

<!-- phases -->
| Event | During Calendar | Said | Oracle | After Calendar | Said | Oracle |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| cooler | 8.944 | 9.153 | 9.153 | — | — | — |
| fridge | 9.812 | 8.433 | 8.350 | 8.734 | 8.830 | 8.840 |
| hotel | 7.913 | 7.898 | 7.927 | 8.213 | 8.289 | 8.320 |
| kiosks | 1.991 | 1.953 | 1.952 | 2.110 | 2.117 | 2.115 |
| promotion | 20.030 | 18.737 | 18.966 | 12.206 | 12.457 | 12.404 |
| renovation | 21.175 | 7.183 | 2.823 | 11.469 | 11.338 | 11.338 |
| shelf | 12.853 | 13.009 | 12.869 | — | — | — |
| south | 23.200 | 23.237 | 23.125 | 22.396 | 22.835 | 22.807 |
<!-- /phases -->

This diagnostic splits raw MAE by phase. A few products at one small store have little weight beside South's many juice lines. An exact closure is easy to forecast once known. The after-period result is consistent with the risk of dropping useful recent weeks from an already trimmed level. Even the oracle deteriorates after the event. Errors in reported end dates alone cannot account for this.

### PW2b omissions

For each row, remove every vintage of that event or type while leaving the other reports in place. Positive savings mean **omitting the report raised cost**. Each comparison sums over the union of affected depot × product × week cells during and after, then averages draws. W/L counts strictly positive and negative draws. Others tie. Both MAE columns for reports and Calendar use the combined window at the affected stores, without omission. Tour columns show isolated savings on 1731 alone. Shared inventory, overlapping windows and rationing make these rows non-additive.

The offer and refit rows remove information that Planner may already have. On the tour both sources know each initial plan by the Sunday for its opening week. The rep knows by that Sunday while the planner does not in [9 of 16 offers and 8 of 16 refits](data-tour.md#what-changed-under-the-same-noise). These omission scores cannot be claimed as the incremental value of asking.

<!-- events -->
| Event | Calendar MAE | Said MAE | Oracle MAE | Said saved | W/L | Tour said | Oracle saved | W/L | Tour oracle |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| cooler | 8.944 | 9.153 | 9.153 | -47.6 | 1/5 | 0.0 | -47.6 | 1/5 | 0.0 |
| fridge | 9.111 | 8.696 | 8.674 | 27.6 | 8/7 | -1.6 | 9.3 | 8/7 | -2.8 |
| hotel | 8.024 | 8.034 | 8.064 | -16.1 | 8/6 | 587.9 | -138.9 | 8/6 | 906.5 |
| kiosks | 2.057 | 2.044 | 2.043 | 2.7 | 6/7 | 0.1 | 2.5 | 7/6 | 8.1 |
| promotion | 14.934 | 14.709 | 14.750 | 35.6 | 6/9 | 680.9 | 44.5 | 6/9 | 680.9 |
| renovation | 15.750 | 9.460 | 7.536 | 141.3 | 11/5 | -77.6 | 209.2 | 10/6 | -711.1 |
| shelf | 12.853 | 13.009 | 12.869 | -195.6 | 5/8 | 328.8 | -121.6 | 5/6 | 262.9 |
| south | 22.794 | 23.027 | 22.955 | 4,280.8 | 14/2 | 8,291.2 | 4,872.1 | 14/2 | 8,294.0 |
<!-- /events -->

South saves dispatch cost in 14 of 16 draws, even though its combined store MAE increases. Cases aggregate at the depot and a shortage and a leftover have different prices. The 4,281 scoped saving can exceed the annual increment. Comparing as said with the full-year omission also counts later masks and other depots. On the [tour](data-tour.md) South is the largest opportunity. The fridge loses a little and the cooler report has no effect.

<!-- concentration -->
Removing the South shock from the generator under the same noise identifies 48,042 incremental cases. Chains account for 82.4%. Only 1.9% fall outside the initial report. In the scoped omission, as said saved 4,604 during the event and cost 323 more afterward. The full-year, all-depot saving from including South was 3,033. Later weeks and out-of-scope cells contributed -1,248 beyond the scoped result.
<!-- /concentration -->

The rep always names the right juice lines and onset. The initial list misses two small accounts, includes no wrong ones and expands to the right footprint on the next call. That is a favorable coverage assumption. A retailer sharing timely competitor availability or substitution information could erase much of the opportunity. The omission removes the whole report, so it cannot isolate the value of the return date.

<!-- types -->
| Type | Calendar MAE | Said MAE | Oracle MAE | Said saved | W/L | Tour said | Oracle saved | W/L | Tour oracle |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| blocked_demand | 9.111 | 8.696 | 8.674 | 27.6 | 8/7 | -1.6 | 9.3 | 8/7 | -2.8 |
| borrowed_demand | 22.794 | 23.027 | 22.955 | 4,280.8 | 14/2 | 8,291.2 | 4,872.1 | 14/2 | 8,294.0 |
| closure | 15.750 | 9.460 | 7.536 | 141.3 | 11/5 | -77.6 | 209.2 | 10/6 | -711.1 |
| lasting_change | 11.197 | 11.380 | 11.300 | -243.2 | 4/12 | 328.8 | -169.3 | 4/9 | 262.9 |
| promotion | 14.934 | 14.709 | 14.750 | 35.6 | 6/9 | 680.9 | 44.5 | 6/9 | 680.9 |
| temporary_drop | 5.859 | 5.867 | 5.886 | 2.2 | 9/6 | 615.3 | -121.7 | 9/6 | 941.1 |
<!-- /types -->

Only **borrowed demand** clears both the frequency and 0.1% materiality screens for a proactive question. A reason can be real and still be too small to pursue. The single fridge stays off the question list. An already available report can still be evaluated without a question. Even a pooled type here contains at most two incident designs. These data cannot rank individual people.

### How fragile is it?

<!-- sensitivity -->
| South peak | Draws | Planner − said | Planner − oracle | Said − oracle | Said beats oracle |
| --- | ---: | ---: | ---: | ---: | ---: |
| Below 23% | 5 | 1,396 | 2,030 | 634 | 1 |
| At least 23% | 11 | 3,299 | 3,851 | 552 | 3 |
| All | 16 | 2,705 | 3,282 | 577 | 4 |

The two strongest weeks for as said against Planner were 2025-03-17 and 2025-03-24 (target Mondays). Together they saved 2,581 on average, 95.4% of the annual difference.
<!-- /sensitivity -->

The split uses the **drawn** South peak before ramps and noise. Scope, reporting errors and ordinary demand also change. It is a descriptive split, not a causal estimate. The concentration in two weeks is measured after seeing the results. The tour gains much more than the random-draw average. It was reserved as the central example and excluded from inference.

<!-- seeds -->
| Seed | South peak | Calendar | Issued | Planner | Perfect as said | Perfect oracle | Planner − as said |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1731 (tour) | 23.0% | 867,746 | 867,746 | 867,437 | 856,952 | 857,466 | 10,485 |
| 12001 | 14.4% | 846,461 | 846,461 | 846,043 | 842,875 | 842,016 | 3,168 |
| 12002 | 17.6% | 808,021 | 808,021 | 807,416 | 806,935 | 805,497 | 481 |
| 12003 | 18.4% | 898,469 | 898,458 | 898,600 | 896,521 | 896,337 | 2,079 |
| 12004 | 33.3% | 803,848 | 803,848 | 803,493 | 803,940 | 804,784 | -447 |
| 12005 | 15.5% | 797,905 | 797,905 | 798,482 | 795,085 | 793,925 | 3,397 |
| 12006 | 26.5% | 749,763 | 749,723 | 748,722 | 750,256 | 749,955 | -1,535 |
| 12007 | 24.5% | 822,903 | 822,903 | 823,179 | 819,235 | 819,185 | 3,944 |
| 12008 | 20.6% | 818,484 | 818,484 | 818,291 | 820,436 | 820,909 | -2,145 |
| 12009 | 24.1% | 816,389 | 816,389 | 816,127 | 817,665 | 817,463 | -1,539 |
| 12010 | 26.0% | 826,268 | 826,268 | 826,279 | 822,467 | 822,880 | 3,812 |
| 12011 | 29.1% | 858,000 | 858,000 | 857,315 | 844,736 | 840,767 | 12,579 |
| 12012 | 30.3% | 836,346 | 836,356 | 835,817 | 830,263 | 830,260 | 5,554 |
| 12013 | 32.3% | 815,023 | 815,023 | 815,304 | 805,507 | 804,738 | 9,797 |
| 12014 | 28.5% | 826,908 | 826,871 | 827,292 | 823,903 | 822,559 | 3,389 |
| 12015 | 24.9% | 807,379 | 807,379 | 807,304 | 809,620 | 809,676 | -2,316 |
| 12016 | 29.8% | 789,050 | 789,050 | 788,864 | 785,809 | 785,067 | 3,054 |
<!-- /seeds -->

### Could a simpler policy do as well?

<!-- accuracy -->
| Method | Cost | Store MAE | Bias | MASE | Depot MAE | Bias | MASE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Seasonal naive | 1,167,044 | 23.0833 | -1.9935 | 1.1197 | 131.9402 | -29.9019 | 1.1303 |
| Mean 4 | 909,212 | 16.8233 | -0.0715 | 0.8306 | 97.8841 | -1.0732 | 0.8410 |
| Mean 13 | 1,073,525 | 17.4055 | -0.2520 | 0.8388 | 112.9289 | -3.7805 | 0.9625 |
| Holiday 4 | 852,812 | 16.6902 | -0.0903 | 0.8240 | 93.6712 | -1.3543 | 0.7968 |
| Adjusted 4 | 829,073 | 16.6581 | -0.0027 | 0.8229 | 91.5432 | -0.0408 | 0.7763 |
| Adaptive | 817,414 | 16.5744 | -0.5936 | 0.8123 | 90.5091 | -8.9047 | 0.7720 |
| Calendar | 820,076 | 16.6408 | -2.2962 | 0.8116 | 94.0951 | -34.4431 | 0.8002 |
| Issued | 820,071 | 16.6408 | -2.2962 | 0.8116 | 94.0951 | -34.4431 | 0.8002 |
| Planner | 819,908 | 16.6266 | -2.2936 | 0.8103 | 94.0506 | -34.4047 | 0.7998 |
| Perfect as said | 817,203 | 16.6248 | -2.3243 | 0.8103 | 93.9245 | -34.8650 | 0.7978 |
| Perfect oracle | 816,626 | 16.6189 | -2.3326 | 0.8099 | 93.8823 | -34.9883 | 0.7975 |
<!-- /accuracy -->

These are full-year results. MAE and signed bias (forecast minus orders) use all 52 weeks. MASE pools over 600 store-item or 40 depot-item series at each of the 44 eligible origins and then over weeks and draws. Sum to depot first for depot errors. Seasonal naive repeats week −52. The moving means use four or thirteen weeks. Holiday 4 normalizes the short mean for the moving holiday. Adjusted 4 uses the complete fitted calendar. Adaptive adds a one- and four-week response pooled within store and storage group. All use Calendar's residual pool and dispatch rules. Different calibration could change the ranking. The trimmed Calendar has a pronounced negative depot bias in these noisy data.

No arm adds reports to Adaptive. These results measure the value of reports under Calendar's rules. They leave open how much would remain after a faster statistical response, an order-gap detector or richer customer feeds. The lowest no-context cost, Adaptive, is only about 211 above as said. The weekly cost comparison cannot separate them. Prefer the policy without reports for this tie. Keep the distinction between the least costly method and the simplest survivor for forecast error.

### Inference across weeks

<!-- dm -->
| Loss | A | B | DM | p | p (3 lags) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Store MASE | Calendar | Seasonal naive | -35.42 | 1.882e-33 | 3.357e-25 |
| Store MASE | Calendar | Mean 4 | -5.98 | 3.887e-07 | 2.286e-05 |
| Store MASE | Calendar | Mean 13 | -4.28 | 0.0001018 | 0.002559 |
| Store MASE | Calendar | Holiday 4 | -6.39 | 9.944e-08 | 0.0007816 |
| Store MASE | Calendar | Adjusted 4 | -10.72 | 1e-13 | 2.555e-10 |
| Store MASE | Calendar | Adaptive | -2.04 | 0.04787 | 0.1165 |
| Store MASE | Calendar | Planner | 2.08 | 0.04378 | 0.1876 |
| Store MASE | Calendar | Perfect as said | 1.82 | 0.07592 | 0.2627 |
| Store MASE | Calendar | Perfect oracle | 1.88 | 0.06631 | 0.2496 |
| Store MASE | Adaptive | Perfect as said | 2.71 | 0.009707 | 0.09253 |
| Depot MASE | Calendar | Seasonal naive | -8.37 | 1.433e-10 | 3.28e-07 |
| Depot MASE | Calendar | Mean 4 | -1.10 | 0.2774 | 0.3138 |
| Depot MASE | Calendar | Mean 13 | -3.19 | 0.002648 | 0.01289 |
| Depot MASE | Calendar | Holiday 4 | 0.73 | 0.4721 | 0.6425 |
| Depot MASE | Calendar | Adjusted 4 | 6.85 | 2.121e-08 | 1.889e-06 |
| Depot MASE | Calendar | Adaptive | 12.81 | 2.867e-16 | 5.826e-11 |
| Depot MASE | Calendar | Planner | 3.40 | 0.001485 | 0.03541 |
| Depot MASE | Calendar | Perfect as said | 1.26 | 0.2139 | 0.4683 |
| Depot MASE | Calendar | Perfect oracle | 1.33 | 0.1913 | 0.446 |
| Depot MASE | Adaptive | Perfect as said | -10.47 | 2.086e-13 | 6.485e-10 |
| Cost | Calendar | Perfect as said | 1.34 | 0.1864 | 0.4325 |
| Cost | Issued | Perfect as said | 1.34 | 0.187 | 0.4333 |
| Cost | Planner | Perfect as said | 1.25 | 0.2167 | 0.4638 |
| Cost | Adaptive | Perfect as said | 0.09 | 0.9325 | 0.9469 |
<!-- /dm -->

A positive [one-step corrected DM](https://pkg.robjhyndman.com/forecast/reference/dm.test.html) favors B. Pool series and draws before testing each week's loss. Use the Harvey–Leybourne–Newbold factor √((n−1)/n), two-sided Student reference, n−1 degrees of freedom, with three Bartlett lags as sensitivity. The **weekly** test finds weak evidence against Planner on cost. The **annual** paired test treats the random demand paths and event draws as replications conditional on this scenario family. Weeks share a calendar and clustered shocks. Neither supplies independent real companies. The 1% gate fails under either reading.

<!-- mcs -->
| Series | Weeks | Block | Without facts | Including reports |
| --- | ---: | ---: | ---: | ---: |
| Store | 44 | 4 | Calendar | Adaptive, Calendar, Perfect as said, Perfect oracle, Planner |
| Store | 44 | 8 | Calendar | Adaptive, Calendar, Perfect as said, Perfect oracle, Planner |
| Depot | 44 | 4 | Adaptive, Adjusted 4, Mean 4 | Adaptive, Adjusted 4, Mean 4 |
| Depot | 44 | 8 | Adaptive, Adjusted 4, Mean 4 | Adaptive, Adjusted 4, Mean 4 |
<!-- /mcs -->

[Model confidence sets](https://doi.org/10.3982/ECTA5771) use the 90% range test, 4,999 joint circular block samples, seed 1729 and centered loss differences. Four-week blocks were registered, eight check sensitivity. Issued duplicates Calendar's demand and is omitted. For the no-fact accuracy tie rule, Calendar survives at store level and Mean 4 is the simplest depot survivor. Mean 4's large cost makes it unattractive for dispatch. Membership does not prove equivalence. Treat these comparisons as exploratory in view of multiple tests, development reuse, overlapping training windows and only 44 scaled origins.

### Do controls move?

<!-- controls -->
| Incident | Seed-weeks | Said forecast | Said release | Oracle forecast | Oracle release |
| --- | ---: | ---: | ---: | ---: | ---: |
| dip | 16 | 0 | 0 | 0 | 0 |
| drift | 416 | 0 | 348 | 0 | 344 |
| false_claim | 16 | 0 | 10 | 0 | 7 |
| holiday | 32 | 32 | 32 | 32 | 32 |
| late_grain | 16 | 0 | 16 | 0 | 16 |
| routine | 832 | 0 | 692 | 0 | 692 |
| short_east | 16 | 0 | 0 | 0 | 0 |
| short_south | 32 | 0 | 0 | 0 | 0 |
| short_west | 16 | 0 | 0 | 0 | 0 |
| spike | 16 | 3 | 15 | 3 | 15 |
| stockout | 16 | 3 | 3 | 3 | 3 |
| transfers | 48 | 48 | 45 | 48 | 45 |
<!-- /controls -->

No control or background item supplies an eligible fact. The evaluator checks the identities of every admitted report. A second replay offers the same as-said ledger plus the rejected S05 claim and all other non-event records marked `none`. Across 832 decisions it admits zero of them and changes zero store forecasts or releases. This is a narrow test of **direct attribution by construction**. A rejected, hypothetical or AI assertion also leaves plans unchanged in [injection tests](../tests/test_evaluation.py). Deciding whether an unverified human report is false remains a loop task. An advance false offer admitted as genuine could move the plan before any counterevidence.

The table still counts every incident-week with any change versus Calendar at the scope of the [audit](data-tour.md#the-strong-erp-test). Forecast means requested cases at store level, aggregated to depot for shortages and transfers, or Central availability for plant and supplier records. Release measures the corresponding depot-item proposal. The holiday uses its second occurrence. History corrections can remain active for 26 weeks. W07's own orders forecast never changes but its depot also supplies the hotel shops and kiosks. S05's false claim shares a depot with other reports. Overlapping indicators cannot establish harm or be summed.

### What if intake believes the false claim?

<!-- false -->
Treating the mistaken S05 report as a genuine conversation changed forecasts on 6 of 16 draws and releases in 36 seed-weeks (392 cases in absolute changes). Annual cost rose on 2 draws and fell on 4. The mean cost change was -9.32.
<!-- /false -->

This post-registration stress adds the all-product S05 promotion, heard 10 November from the South rep, to the as-said ledger. Its first eligible close is 16 November, **after** the last Sunday decision for the claimed offer. It can still contaminate history from the 17th onward. The control-window table above ends before that first possible effect. The stress fails the loop's zero-movement requirement if such an assertion is admitted. No admission classifier has been validated here.

### Original reproduction and limits

At the PW2b release (`e9e412eb`), install `requirements-dev.txt` and run `python -m evaluator.headroom` from the repository root. This rebuilds each company, uses three worker processes by default and checks every marked numerical block. Use `--workers 1` for serial evaluation or `--write` to refresh blocks and the chart. The prose is reviewed separately. No inbox, network inference or user credentials are needed. [Parity tests](../tests/test_evaluation.py) compare the numerical path with all 52 reviewed tour plans under the four distinct information policies and check overlapping omissions.

1. Earlier seven-event trials at `06a18d3b`, `f953a1a6`, `8be9df80` and `fb8c1d67` used smoother orders, different incidents and stronger date knowledge. The archived record (`fb8c1d67`) includes the old stress case, transfer, lane and calibration probes. Do not compare percentages across generators.
2. The current [plan](evaluation-plan.md) and ranges were committed at `1500741b`. Before cost replay, a generator test found an interaction between footfall shocks. Shared case-level draws prevented unrelated kiosks from being rerolled. The company landed at `08bbe7f7` with directions on lasting changes and open ends on depot reports. Before the first full evaluation, partial refrigeration became an observed cap without automatic rebound, and overlapping retail adjustments could share a week on disjoint cells. The replay implementation at `72578f58` included the planned policies, omission arms and sensitivities. The freeze is a repository commitment, without independent registration. The later phase breakdown, longer MCS blocks and parity checks are diagnostics. No scenario, threshold or numerical rule was selected on those scores.
3. At `411917e4` a private label could break a tie between overlapping West reports. Changing only that name affected releases on six draws. IDs now use report content and ties prefer earlier knowledge. The corrected run reproduced the registered exhibits to displayed precision. Future withdrawal metadata is stripped before issue. The false-claim stress, rejected-record replay, sign test, Adaptive paired interval, silent-shop rule, stock reconciliation and South exposure breakdown were added later. The checker now reconstructs expected rows from the settings and rejects omitted or duplicate weeks, policies and incident windows, inconsistent populations and nonfinite losses. The gates are unchanged.
4. No sealed seeds were opened. Historical inventory can react to same-day orders. The simulated plan has no feedback into next week's stocks, purchasing, production or orders. Execution omits actual lane blocks, inter-depot transfers, transit time, perishability, Central holding costs, labor and vehicle limits. A lost sale here need not reproduce the historical short pick. Fixed item costs are illustrative. No saving is net of staff time. A future validation should price the work and measure continuous operation at independent firms.

</details>
