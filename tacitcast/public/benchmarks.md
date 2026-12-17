## Why use Dr-CiK?

The useful test is whether a forecaster can find a missing driver amid plausible distractions. [Tang et al.](https://arxiv.org/abs/2605.27904) introduced Dr-CiK on 27 May 2026 and revised it on 2 October. It pairs an observed series, forecast horizon and target description with generated documents. Each task contributes five distractors of each kind — a plausible confounder, irrelevant material, an entity mismatch, a wrong period and a counterfactual account of the history. The [paper's agents search across tasks](https://arxiv.org/html/2605.27904v2#A9). A stream restricted to one task gives our listener (the component that reads incoming documents for a forecast) an easier search problem. Asking a simulated person is our extension.

The [released data](https://huggingface.co/datasets/ServiceNow/Dr-CiK/tree/00fbe820ff7a221e4aca71883219ef27f8223050) have 10,342 documents across 279 tasks. Use `labels_public`. The archive calls both splits `open`. The 199 development cases adapt selected CiK and GIFT-CTX tasks. The 80 test cases have expert-authored context and withhold the continuation and evidence list. **Document roles are exposed even on test.** Every archive task puts supporting documents before its 25 distractors. Strip roles, subtypes, paths, ranks and sequential IDs before listening. The raw archive belongs on the evaluator side.

### What the paper measured

Published mean scaled CRPS, lower is better. “Original” supplies the source context, which differs from both the released evidence items and the raw supporting documents. “Retrieved” supplies Codex's synthesis. The paper uses 25 paths. These are literature values, with [Table 12](https://arxiv.org/html/2605.27904v2#A11.T12) and [Table 13](https://arxiv.org/html/2605.27904v2#A11.T13) kept separate.

| Cohort | Forecaster | No context | Retrieved | Original |
|---|---|---:|---:|---:|
| 225 common valid tasks | Naive | 0.515 | — | — |
| 225 common valid tasks | DP-Gemini | 0.327 | 0.331 | 0.240 |
| 225 common valid tasks | MoiraiAgent | 0.347 | 0.315 | 0.212 |
| 199 CAF-sourced tasks | DP-Gemini | 0.339 | 0.340 | 0.243 |
| 199 CAF-sourced tasks | MoiraiAgent | 0.356 | 0.325 | 0.220 |

The roughly twofold improvement and lack of a significant raw retrieval benefit refer to a [DP-Gemini ablation on a subset](https://arxiv.org/html/2605.27904v2#S5.SS4). Across all 279 tasks the authors report a significant retrieval improvement for Codex with MoiraiAgent. Codex leads at 27.9% evidence recall, which requires both a semantic match and citation credit. [Tables 2–3](https://arxiv.org/html/2605.27904v2#S5.SS2) and [Appendix H.1](https://arxiv.org/html/2605.27904v2#A8.SS1) define that comparison. Our own measure, the fraction of evidence our effect types can express, answers a different question.

### Reproduction check

**The published sCRPS comparison remains unverified.** Even if all 199 public cases were in the 225-task intersection, at least 26 targets would still be hidden. The [release](https://github.com/ServiceNow/Dr-CiK/tree/d9ef0455c2ea01ee79a044d559169ccacdc8f0d2) omits its task mask, the full original prompts and the empirical trajectories. The [submission rules](https://github.com/ServiceNow/Dr-CiK/blob/d9ef0455c2ea01ee79a044d559169ccacdc8f0d2/SUBMISSION.md) explicitly describe a private scorer. The local implementation follows [Appendix H.2](https://arxiv.org/html/2605.27904v2#A8.SS2). Neither a new set of random draws nor a distribution fitted to the published means and deviations can establish an exact score match.

A narrower check is possible. The [project site's exports](https://github.com/ServiceNow/Dr-CiK/tree/d9ef0455c2ea01ee79a044d559169ccacdc8f0d2/docs/data) include 199 sets of forecast summaries and 175 task pages. All 175 match development inputs uniquely by target description, history values and both time axes, and all continuations agree exactly. **None** of the matching site and archive IDs agree. The other 24 lack pages and are excluded from this check only. The site gives neither DP-Gemini nor MoiraiAgent without context.

| Published means rescored on the same 175 pages | sMAE | sRMSE |
|---|---:|---:|
| Naive, history | 0.7297 | 0.8792 |
| SES, history | 0.4996 | 0.6723 |
| ETS, history | 0.4965 | 0.6662 |
| Chronos, history | 0.3750 | 0.5639 |
| DP-Gemini, retrieved | 0.3391 | 0.4681 |
| DP-Gemini, original | 0.1871 | 0.2795 |
| MoiraiAgent, retrieved | 0.3413 | 0.4551 |
| MoiraiAgent, original | 0.1621 | 0.2319 |

To verify those point scores from the repository root, run the following once. The last line can then run offline. The script checks the site commit and a digest over every file it reads.

```sh
python -m public.data
git clone --no-checkout https://github.com/ServiceNow/Dr-CiK.git build/official
git -C build/official checkout --detach d9ef0455c2ea01ee79a044d559169ccacdc8f0d2
python -m public.reference
python -m public.reference --diagnose
```

**Why does Naive differ?** A post hoc diagnostic on these 175 tasks found negative histories on 17 tasks, yet no negative values in any published Naive path mean. For each task, we resampled 40 sets of 25 paths from first differences and scored their means. Allowing signed paths gives average sMAE/sRMSE 0.6440/0.8175. Flooring each completed path at zero gives 0.7278/0.8767, much closer to the site’s 0.7297/0.8792. That makes sample count and nonnegativity plausible contributors. We cannot infer the exact upstream rules from means alone. The 100-path primary comparison and the unsent local draft for the 80 human tasks retain signed paths. No diagnostic variant was used for selection.

### Alternatives checked on 13 December 2026

| Candidate and first preprint | Why it answers a different question | Data terms checked |
|---|---|---|
| [CiK](https://arxiv.org/abs/2410.18959), October 2024 | Gives the context. [Dr-CiK already selects from it](https://arxiv.org/html/2605.27904v2#A1.SS2). | [Apache 2.0](https://huggingface.co/datasets/ServiceNow/context-is-key) |
| [GIFT-Eval-CTX](https://arxiv.org/abs/2610.17794), October 2026 | Derives supplied effects from realised futures. [Table 7](https://arxiv.org/html/2610.17794v2#A1.T7) counts 97 hierarchical sales and 130 restaurant **windows** out of 10,000 (2.27%). This is a proxy for retail representation. Dr-CiK names the earlier GIFT-CTX source. | [Apache 2.0 tag plus research-only wording](https://huggingface.co/datasets/Salesforce/GiftEvalCTX/blob/main/README.md). No reuse here. |
| [CastWorld](https://arxiv.org/abs/2611.15262), November 2026 | Serious alternative for iterative tool use and forecast revisions. It lacks the employee-question setting and the same labelled document traps. | [Repository](https://github.com/CastWorld-Bench/CastWorld) points to third-party terms. No blanket data grant verified. |
| [TimesX](https://arxiv.org/html/2607.06973v1), July 2026, ICML | Supplies news for search trends, currencies and commodity prices. | No data licence located in the [source repository](https://github.com/haoxin1998/TimesX-project). |
| [CAF-7M](https://arxiv.org/abs/2603.12451), March 2026 | Primarily a training resource. Its 904 test examples were selected for gains with context. | [Apache 2.0 for the release](https://huggingface.co/datasets/ServiceNow/CAF_7M/blob/main/README.md), source series separate. |
| [LEAF](https://arxiv.org/abs/2605.16358), May 2026 | Useful audit of timing and leakage in retrieved public events. The forecaster receives curated event histories. | No general data permission verified in the [paper and linked materials](https://arxiv.org/html/2605.16358v2#S3). |
| [TemporalBench](https://arxiv.org/abs/2602.13272), February 2026 | Includes retail and tests reasoning with supplied event information. | [Apache 2.0 for benchmark material](https://huggingface.co/datasets/Melady/TemporalBench), underlying datasets separately governed. |

### Attribution and contamination

[Dr-CiK](https://huggingface.co/datasets/ServiceNow/Dr-CiK) © 2026 ServiceNow, Inc., [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Tang, Y., Williams, A. R., Ashok, A., Zheng, V. Z., Gupta, S., Sun, L., Drouin, A., Laradji, I. H., Marcotte, É., and Zantedeschi, V. (2026), [Dr-CiK, arXiv 2605.27904](https://arxiv.org/abs/2605.27904). Adaptations include reordered and relabelled documents, extracted claims, simulated answers and rescored forecasts. The [underlying sources](https://arxiv.org/html/2605.27904v2#A1.T7) have their own terms.

[DeepSeek V3.2 launched on 1 December 2025](https://api-docs.deepseek.com/news/news251201), before Dr-CiK and after CiK. Release dates cannot establish training exclusions or freeze a hosted model. Expert task authorship, withheld outcomes and exact source checks reduce some risks. A model can still recognise an earlier series or select the wrong quoted quantity, direction or interval. The benchmark includes prospective descriptions written with knowledge of the future. Useful information here may never have reached a real planner by forecast time.

The [write-tool study](../docs/loop-core.md) (PWD4) used other models: `deepseek/deepseek-v4-flash`, `deepseek/deepseek-v4-pro-0813` and `qwen/qwen3.8-flash`, called through OpenRouter. Their release dates and training data were not checked against the benchmark's, so the paragraph above says nothing about them, and the same caution applies to that study.
