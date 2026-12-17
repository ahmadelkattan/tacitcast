# What would a supplier gain from seeing next week's retailer activity?

Knowing all seven days of activity reduced weekly sales error from **19.91% to 19.11%** across 50,000 store–product pairs. Against a supplier who already received past activity reports, the reduction was smaller, from **19.68% to 19.11%**. These comparisons concern one week of recorded sales. The supplier and the person who answers questions are simulated.

## Reproduce the comparison

From the repository root, use the standard dependencies plus PyArrow.

```sh
python -m pip install -r requirements.txt pyarrow==26.0.1
python -m public.retail --download
python -m unittest tests.test_public_retail
```

[The script](retail.py) fetches 115 MB into the ignored `build/retail/` directory and checks both SHA-256 digests against [the pinned files](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K/tree/c374e85975c82816c495acfa904cc55ab14a47d3/data). Re-run without `--download` for offline use. The full-panel test skips without both files and PyArrow. The other tests use generated arrays. Neither the simulator nor this comparison calls a language model.

## Protocol and results

Use the complete FreshRetailNet-50K release, 898 stores and 865 products in the observed combinations. Reject gaps, duplicates, misaligned dates, invalid flags or changes to the store–product panel. Fit on 28 March through 25 June 2024, issue after close on 25 June and evaluate the published seven days from 26 June through 2 July. Keep every pair, including zeros and stockouts. The [paper's abstract](https://arxiv.org/abs/2505.16319) reports 863 SKUs. We count 865 distinct product IDs in the pinned files and do not assume why those counts differ. The source provides evaluation outcomes openly. We fixed the comparisons and primary metric before measuring the holdout. There was no hyperparameter search.

| Information available to supplier | Weekly WAPE ↓ | Daily WAPE ↓ | Daily MASE ↓ |
| --- | ---: | ---: | ---: |
| Repeat the previous week | 20.006% | 41.831% | 1.123 |
| Sales history and known calendar | 19.912% | 34.428% | 0.924 |
| Same plus historical activity reports | 19.682% | 34.312% | 0.922 |
| Same plus perfect activity reports for the forecast week | 19.113% | 33.812% | 0.909 |

Weekly weighted absolute percentage error (WAPE) is the sum of absolute store–product errors **after** summing each series over the week, divided by total observed sales. This primary measure gives greater influence to high-volume items. Daily WAPE takes absolute errors before summing over time. Daily mean absolute scaled error (MASE) averages each pair's daily MAE divided by that pair's training mean absolute lag-7 difference. All 50,000 denominators were positive.

The relative reduction in weekly WAPE was **4.02%** against the calendar model and **2.89%** against the historical activity model. Summing absolute weekly product errors within each store, perfect information helped 683 of 898 stores against calendar and 675 against historical activity. These are descriptive counts. All stores share one forecast week and many share products and campaigns.

### Did the effect hold in earlier weeks?

A post hoc check uses the last four non-overlapping forecast weeks **within training**. Run `python -m public.retail --rolling`. For each issue we refit on the available prefix, with identical feature rules, and reveal the following seven activity flags per pair only in the perfect arm. No model selection used these weeks.

| Tuesday issue | Last week repeated | Past activity | Perfect activity | Relative gain vs past |
| --- | ---: | ---: | ---: | ---: |
| 28 May | 18.225% | 18.621% | 18.316% | +1.637% |
| 4 June | 20.982% | 21.316% | 21.258% | +0.273% |
| 11 June | 19.818% | 19.969% | 20.016% | −0.235% |
| 18 June | 22.438% | 22.117% | 22.016% | +0.456% |

All three score columns are weekly WAPE. The published evaluation week showed a larger gain than any of these four, and repeating last week beat the oracle model in the first three. This is weak evidence for a stable advantage across weeks.

### What the person knows

The simulated retailer knows only the published `activity_flag` for each product and day at their store. We interpret a positive bit as retailer activity potentially relevant to a promotion. The [data card](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K/blob/c374e85975c82816c495acfa904cc55ab14a47d3/README.md) calls this an activity indicator. It does not specify the offer, date of announcement or duration of planning. Neither the retailer nor the model receives future sales, realized discounts, stock status or weather. The forecast function gets only training data, known holidays and an optional schedule. The evaluator alone uses observed outcomes for scoring.

`Retailer.answer(person, question, options, at)` takes an integer store ID as person, a question with exactly `kind="context"`, integer `product` and ISO date `on`, and the issue date `at="2024-06-25"`. The two options are `{"label":"Active","fact_type":"promotion"}` and `{"label":"Inactive","fact_type":"none"}`. Each answer points back to the split, store, product, date and field. Unknown scopes or choices get no answer. A positive flag supplies no adjustment size.

The ceiling asks “Is there activity?” for every store–product and date in one batch via `Retailer.week(at)`, equivalent to 350,000 single-question answers, 115,392 active. Every date and response is reconstructible from the verified panel. The other arms ask zero questions. Model spend was $0. This intentionally unrealistic information budget measures how much the full schedule can help this model. It says nothing about identifying the right person, their availability, rare questioning or the cost of interruptions.

### Model and limits

The last three rows fit separate pooled least-squares regressions on the same eight complete Wednesday–Tuesday target weeks inside training, each with at least four weeks of earlier history. Predict all seven days at once and clip negative predictions to zero. Calendar features include an intercept, trailing 28-day level, trailing 7-day mean, last sale observation, lag-7 sale, four-week same-weekday mean, and the 28-day level interacted with weekday and holiday indicators. Historical reports add last week's same-day activity and trailing 7- and 28-day activity rates, each multiplied by the level. Perfect reports add just the forecast day's actual flag multiplied by the level. This separate retail covariate experiment tests information value. It does not validate the company's text extraction, numerical routes or dispatch costs.

The [source study](https://arxiv.org/abs/2505.16319) treats future promotions as known in its forecasting setup. We hide activity from the supplier and restore it only for the oracle. The observed flag could change after planning, depend on the retailer's own expectations or reflect actions during the target day. Sales are globally normalized quantities and stockouts can suppress them. The estimates cannot identify a causal effect, unconstrained demand, supplier orders, or a practical upper bound for a different model. There is no separate signal here for competitor openings or closures.

### Training-panel reference for the simulated company

Use the last 84 training days so all 12 weekly blocks align to the forecast weekday. Across 600,000 store–product weeks, sales at the 10th, 25th, 50th, 75th, 90th and 99th percentiles were 2.5, 3.3, 4.7, 7.6, 13.4 and 37.1 normalized units. There were 875 zero weeks (0.146%). Per-pair Pearson correlations of consecutive weekly sales had mean 0.342 and 10th, 50th and 90th percentiles −0.161, 0.371 and 0.810. Each estimate uses only 11 transitions. The 90-day history cannot support annual seasonal scaling. The daily lag-7 baseline had mean MASE 1.123 and median 1.040 on the following week. The mix of perishables and the released panel may differ substantially from a supplier's customer mix.

## Source and reuse

Dingdong-Inc, [FreshRetailNet-50K v1.0](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K), 2025, revision `c374e85975c82816c495acfa904cc55ab14a47d3`. Yangyang Wang, Jiawei Gu, Li Long, Xin Li, Li Shen, Zhouyu Fu, Xiangjun Zhou and Xu Jiang, [FreshRetailNet-50K](https://arxiv.org/abs/2505.16319) (2025). The data are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This analysis selects columns, groups weeks, hides activity and computes derived statistics and predictions. The repository distributes the code and aggregate findings. No endorsement is implied.

### Why use another dataset?

These access checks on 13 December 2026 concern reproducible, public research downloads. We read the three Kaggle rules pages via [Kaggle's competition pages interface](https://github.com/Kaggle/kaggle-cli/blob/main/skills/references/competitions.md). [Kaggle requires acceptance](https://www.kaggle.com/docs/competitions) for competition downloads. We created no accounts, accepted no competition rules and used no mirrors. FreshRetailNet offers an explicit open licence and direct, versioned downloads with no such step.

| Candidate | Finding |
| --- | --- |
| [Rossmann Store Sales](https://www.kaggle.com/competitions/rossmann-store-sales/rules) | The default grant limits data use to the purpose and duration of the competition, bars distribution to nonparticipants and supplies no independent public research permission we could verify. Its store totals would also lose product detail. |
| [Corporación Favorita](https://www.kaggle.com/competitions/favorita-grocery-sales-forecasting/rules) | Section 7 allows academic and other noncommercial uses after acceptance and restricts data sharing. Section 8 also contains code-sharing restrictions. Avoid relying on these terms for a public recipe. |
| [M5 Accuracy](https://www.kaggle.com/competitions/m5-forecasting-accuracy/rules) | Section 7 limits use to noncommercial purposes and restricts sharing data outside the competition. A research user would need their own authorized access. |
| [Dominick's](https://www.chicagobooth.edu/research/kilts/research-data/dominicks) | Direct files, but academic research only, with acknowledgment of the Kilts Center for Marketing at the University of Chicago Booth School of Business. That scope is narrower than general public reuse. |
| [dunnhumby Source Files](https://www.dunnhumby.com/source-files/) | Breakfast at the Frat has suitable weekly promotion fields. The provider describes representations of sales. Its download form requires acceptance of [site terms](https://www.dunnhumby.com/terms-and-conditions/) that limit copying and alterations and do not establish an open data licence for this workflow. |
