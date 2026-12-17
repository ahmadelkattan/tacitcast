# PWD6 · One required question per Dr-CiK development task

**With a colleague limited to documents the listener could already read, targeting a required question brought no gain.** On 133 Dr-CiK development tasks, listening plus the targeted policy lost twice and tied 131 times against the ordinary question alone. The ordinary answer alone changed no forecast. When both policies had the same filings, targeting lost once and tied 132 times. These results use `StudyRecord` and its original reply routing. The later `Record` has synthetic checks only. The comparison leaves open [asking an owner to explain a specific gap](../../docs/limitations.md#asking-the-owner-of-a-gap) using knowledge absent from the documents.

[Methods and previous releases](../../docs/loop-core.md#one-question-per-task-pwd6) · [Corrections](errata.md) · [All contrasts and receipts](results/summary.json) · [Per-task results](results/tasks.json) · [Record](../../loop/pwd6/__init__.py)

## Reproduce from the repository root

Use the repository Python environment and the [pinned Dr-CiK archive](../data.py) at `build/Dr-CiK_public.tar.gz`. If needed, obtain that file once using `python -c 'from public.data import download; download()'`. Then run offline.

```sh
python -m unittest discover -s tests -p 'test_pwd6*.py'
python -m public.pwd6.replay
```

[Preparation](prepare.py) decodes only the 133 published development members, verifies the disjoint ID list, recreates the two private files, checks the frozen labels and reuses matching PWD5 detached inputs. It refuses to overwrite a mismatch. No old draft or full historical replay is a prerequisite. Derived data go under `build/pwd6` and the matching input paths in `build/pwd5`. The [replay](replay.py) checks seven input hashes and the [recording manifest](../recordings/pwd6/SHA256SUMS), disables outbound Python sockets in child processes, replays receipt lookups, checks the previous question funnel and rebuilds the two result files in memory for byte comparison. Use the same numerical dependencies for byte-level checks. No provider key, paid call, checkpoint or new submission is needed.

[Prediction](run.py) has a separate process from [evaluation](evaluate.py). Only the oracle desk can open the oracle file. The named contact adapter reads the colleague file. Their private files are isolated from the selector by convention and [audit hooks](inputs.py), tested [here](../../tests/test_pwd6_protocol.py). This guards against accidental reads. Python code in one worker can share memory. It is not a security sandbox. The messages seen by each model exclude labels, outcomes and document-role flags. The privileged oracle gets a file curated by role. An evaluator constructs the thinning interventions. No such indicator enters the loop.

## Development design

The prior design was logged with SHA-256 `90ee6f1fddcfc178fba6bbedfbd61f2019c8c4e05d8b203645394c5c9c89cfcc`. This is a local timestamped commitment, without an independent registry. The original protocol is retained outside this repository. Before collection the predicted ordinary-minus-target differences for the new colleague, new oracle, PWD4 colleague and PWD4 oracle were +0.001, −0.004, +0.025 and +0.010. Predicted effects of adding notes to the ordinary answer were +0.001, −0.002, +0.025 and +0.015. The passive screen preferred corroboration if active, else a scoped issuer. A point failed if it had as many harms as PWD4, more than two harms or more than one unsupported change. The conservative one-third choice preceded the paid calls. The transport pilot took ten rows, with a stop for provider failure, budget exhaustion or a channel above 25% malformed after at least 20 attempts. There was no stopping on wins. No replacement model was needed. The primary decision was to adopt the targeted policy only if ordinary minus target was at least +0.005 with a positive lower bound and at most five additional tasks harmed relative to history. All 199 labelled Dr-CiK tasks are development data. Only 133 are used here. No released score changes.

* **One interruption** per asking arm. Ordinary asks “What happens to &lt;entity&gt;: &lt;variable&gt; during the forecast period?” without listening. Both adds the 4,428 strict arrivals, represented by 2,266 reused filings, to that exact same answer and relay. Target listens first. The selector previews a minimal reply and ranks remaining time times a bounded effect proxy. It chose 37 timed fresh accounts, one size and 95 identical ordinary fallbacks, with zero named conflicts. Equal slots leave differences in specificity, leading, reading burden and total compute. There is no calibrated value of information.
* **Two independently specified inputs.** The [dated colleague](colleague.py) gets the question, public period (added to both prompts before collection to define the forecast window) and up to five recent texts routed by hash from eligible dated strict arrivals. All its holdings overlap the listener's library. It has no exclusive knowledge. It held 384 texts across 121 tasks, 12 files were empty and 239 texts predated the history. The [oracle](../pwd4/person.py) gets a tracking card and 1,474 supporting documents across all tasks under the older filter. Of those exposures 1,256 lack a recognized header. Neither desk establishes human knowledge or actual receipt. Differences between desks mix several interventions.
* **Eligibility.** A separate [lexical annotation](opportunity.py) intersects the respondent's document file with same-row supporting IDs and looks for a driver, direction, size, data quality or recovery. A date or duration alone does not qualify. Only 39 colleague tasks qualify, including just two with a potential magnitude. Only seven eligible tasks got a specific question. All 133 qualify for the listener and oracle. Labels indicate possible information, not answerability or a verified causal effect. “Changed/eligible” counts changed arrays anywhere within the eligible rows. A change can come from listening alone.
* **Respondent and relay.** Same file and [prompt](contact.py) within person, isolated requests, V4 Pro 0813, at most 300 generation tokens, 65 words passed to Flash, 900 relay tokens. Temperature zero and seed 1731. Single collection. The relay sees a public card, question, answer and tool. The experiment grants each answering desk owner authority. That is a strong assumption for a model reading documents. We repeat the analysis treating answers as restatements.
* **Readers.** One selector from the new record supplies the same acquisition to all readers. PWD4 uses its frozen Ledger (its record) and the channel through which a person's timed account reaches the record. That channel cannot take detached fields or PWD6 version choices. PWD4 here means its record, with a different acquisition protocol. This does not replicate the historical combined treatment. PWD5 is the recorded question comparator. [Direct revision](direct.py) sees the filed notes when listening, raw exchange, history and median. Flash can shift all paths by changing levels or factors on up to eight intervals. It bypasses relay admission and has no original source text, issuer checks or spread update. This is a diagnostic reader comparison, not a pure model swap.
* **Evidence.** [StudyRecord](../../loop/pwd6/__init__.py) retains attempts and their reasons. Unplaced leads cannot generate a timed question. Shared topic and start propose a link. Compatible versions need evidence for each material field. Anonymous and secondhand material alone cannot corroborate. A single such contrary filing or a narrower window can still veto an event. Adjudication retires named versions with reasons. [Quote checks](../../loop/pwd6/evidence.py) constrain spans, without proving they jointly entail the claim. The adapter models identity from a FROM, ISSUER, ISSUED BY, AUTHOR or SENDER header or a department-like first line and metric words, both publication and receipt at the end of the printed interval, and unit from the variable. None authenticates a real observer, a timestamp or a physical conversion. A one-third path mixture expresses doubt heuristically. Overlaps can suppress genuine simultaneous effects.

## Development results

Mean scaled CRPS over 100 TimesFM paths using the [local scorer](../metrics.py), capped at 5. Lower is better. Positive differences favour the right arm. Counts are task-level with tolerance 1e-8. [Analysis](analyze.py) resamples 57 entire history blocks 10,000 times, seed 20261215, weighting tasks equally within each draw. Intervals are descriptive paired 95% percentiles conditional on one collection. They omit model variation, source dependence beyond blocks and design search.

| Respondent and reader | Ordinary − target [95%] | Wins/losses/ties | Ordinary − both [95%] | Both − target [95%] | Wins/losses/ties for target vs both |
|---|---:|---:|---:|---:|---:|
| colleague, new | −0.0005737 [−0.0018507, 0] | 0/2/131 | −0.0000032 [−0.0000102, 0] | −0.0005705 [−0.0018507, 0] | 0/1/132 |
| oracle, new | −0.0004065 [−0.0018504, +0.0005903] | 1/2/130 | −0.0000032 [−0.0000102, 0] | −0.0004033 [−0.0018472, +0.0005932] | 1/1/131 |
| colleague, PWD4 | +0.0508240 [+0.0145969, +0.0895399] | 35/18/80 | +0.0573664 [+0.0254202, +0.0927463] | −0.0065424 [−0.0212228, 0] | 0/1/132 |
| oracle, PWD4 | +0.0569602 [+0.0232236, +0.0947886] | 32/15/86 | +0.0517449 [+0.0201432, +0.0877558] | +0.0052153 [−0.0000309, +0.0114440] | 4/1/128 |

With PWD4, listening accounts for the colleague's entire gain and more. The oracle's marginal targeting wins are development rows 48, 65, 67 and 104 against a loss on 54. On the measured new reader the only oracle win is 30 against losses on 46 and 61. The colleague loses on 61 (identical fallback, passive harm) and 76 (different relay). Neither loss is on an eligible colleague row. With notes fixed only 76 changes. Even when the words are identical on fallback rows, direct target receives filings and direct ordinary does not. This changes their path hashes on three colleague and 24 oracle fallback rows. There is no direct ordinary-plus-notes control. The row number is zero-based in the 133-task rotation. There is no evidence for a general advantage from these individual wins.

Reference losses are from the [supplied stack](../pwd5/results/tasks.json) and [stronger supplied reader](../pwd4/results/ceiling.json), with original tuning. Neither received a question in this experiment. Recovery divides summed gain by summed reference gain without clipping. Each reference has zero zero-gain and zero negative-gain draws out of 10,000.

| Development arm | Loss | History − arm [95%] | Help/harm/tie | Changed | Changed/eligible | Q/task |
|---|---:|---:|---:|---:|---:|---:|
| history | 0.3268381 | 0 [0, 0] | 0/0/133 | 0 | — | 0 |
| new listen | 0.3268413 | −0.0000032 [−0.0000102, 0] | 0/1/132 | 1 | 1/133 | 0 |
| PWD4 listen | 0.2694717 | +0.0573664 [+0.0254202, +0.0927463] | 35/17/81 | 52 | 52/133 | 0 |
| colleague new ordinary | 0.3268381 | 0 [0, 0] | 0/0/133 | 0 | 0/39 | 1 |
| colleague new both | 0.3268413 | −0.0000032 [−0.0000102, 0] | 0/1/132 | 1 | 0/39 | 1 |
| colleague new target | 0.3274118 | −0.0005737 [−0.0018507, 0] | 0/2/131 | 2 | 0/39 | 1 |
| colleague PWD4 ordinary | 0.3268381 | 0 [0, 0] | 0/0/133 | 0 | 0/39 | 1 |
| colleague PWD4 both | 0.2694717 | +0.0573664 [+0.0254202, +0.0927463] | 35/17/81 | 52 | 14/39 | 1 |
| colleague PWD4 target | 0.2760141 | +0.0508240 [+0.0145969, +0.0895399] | 35/18/80 | 53 | 14/39 | 1 |
| colleague direct ordinary | 0.3218145 | +0.0050235 [0, +0.0161644] | 1/0/132 | 1 | 0/39 | 1 |
| colleague direct target | 0.3287347 | −0.0018967 [−0.0148793, +0.0075261] | 3/2/128 | 5 | 1/39 | 1 |
| oracle new ordinary | 0.3261622 | +0.0006759 [0, +0.0019760] | 2/0/131 | 2 | 2/133 | 1 |
| oracle new both | 0.3261654 | +0.0006727 [−0.0000066, +0.0019760] | 2/1/130 | 3 | 3/133 | 1 |
| oracle new target | 0.3265687 | +0.0002694 [−0.0000067, +0.0007245] | 2/1/130 | 3 | 3/133 | 1 |
| oracle PWD4 ordinary | 0.3219222 | +0.0049159 [−0.0061337, +0.0134834] | 11/2/120 | 13 | 13/133 | 1 |
| oracle PWD4 both | 0.2701773 | +0.0566608 [+0.0228120, +0.0928247] | 38/17/78 | 55 | 55/133 | 1 |
| oracle PWD4 target | 0.2649620 | +0.0618761 [+0.0256589, +0.0997912] | 42/16/75 | 58 | 58/133 | 1 |
| oracle direct ordinary | 0.3511552 | −0.0243172 [−0.0731383, +0.0120157] | 16/8/109 | 24 | 24/133 | 1 |
| oracle direct target | 0.3417540 | −0.0149159 [−0.0525382, +0.0172142] | 23/23/87 | 46 | 46/133 | 1 |
| stack | 0.2555027 | +0.0713354 [+0.0381485, +0.1061063] | 44/5/84 | — | — | — |
| stronger reader | 0.2499773 | +0.0768607 [+0.0415714, +0.1131157] | 47/4/82 | — | — | — |

| Development arm | % of stack gain [95%] | % of stronger reader gain [95%] |
|---|---:|---:|
| history | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| new listen | −0.005 [−0.014, 0.000] | −0.004 [−0.013, 0.000] |
| PWD4 listen | 80.418 [59.870, 94.075] | 74.637 [52.104, 93.777] |
| colleague new ordinary | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| colleague new both | −0.005 [−0.014, 0.000] | −0.004 [−0.013, 0.000] |
| colleague new target | −0.804 [−3.425, 0.000] | −0.746 [−3.205, 0.000] |
| colleague PWD4 ordinary | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| colleague PWD4 both | 80.418 [59.870, 94.075] | 74.637 [52.104, 93.777] |
| colleague PWD4 target | 71.247 [32.759, 91.418] | 66.125 [29.692, 89.411] |
| colleague direct ordinary | 7.042 [0.000, 24.212] | 6.536 [0.000, 22.867] |
| colleague direct target | −2.659 [−25.945, 9.873] | −2.468 [−24.854, 9.236] |
| oracle new ordinary | 0.947 [0.000, 3.419] | 0.879 [0.000, 2.965] |
| oracle new both | 0.943 [−0.008, 3.411] | 0.875 [−0.008, 2.965] |
| oracle new target | 0.378 [−0.009, 1.342] | 0.350 [−0.008, 1.225] |
| oracle PWD4 ordinary | 6.891 [−10.171, 20.877] | 6.396 [−9.755, 18.310] |
| oracle PWD4 both | 79.429 [53.051, 93.853] | 73.719 [47.559, 92.008] |
| oracle PWD4 target | 86.740 [61.244, 99.728] | 80.504 [55.159, 96.623] |
| oracle direct ordinary | −34.088 [−126.285, 16.569] | −31.638 [−111.259, 15.468] |
| oracle direct target | −20.910 [−103.849, 21.697] | −19.406 [−96.863, 19.508] |
| stack | 100.000 [100.000, 100.000] | 92.811 [82.889, 105.244] |
| stronger reader | 107.746 [95.017, 120.643] | 100.000 [100.000, 100.000] |

### Where the reader loses information

The ordinary oracle had 45 replies tagged as detached fields (replies that fill named fields of a claim) versus 30 for targeted, with 6 versus 5 for the colleague. Some included a timed, fuller account. Of these, 36 and 22 oracle slots and zero colleague slots had parsed timed claims. A pre-score [diagnostic](routing.py) restored timed accounts on non-field questions in both arms. It improves ordinary oracle performance more than target for the new reader. For PWD4 with the oracle the marginal interval now excludes zero. Its five wins are 48, 54, 63, 65 and 67, with no losses. The new reader’s oracle losses under rerouting are 0.3239807 ordinary and 0.3245953 targeted. This change after inspecting outputs is exploratory. The tailored question explicitly requests dates and magnitude. The general question does not. A control naming the same fields without suggesting an event time would separate those effects. The [restatement diagnostic](sensitivity.py) removes desk grants and treats the account as secondhand, keeping passive grants. It erases the incremental targeting effect. These sensitivities do not replace the primary result.

| Respondent and reader | Ordinary − target [95%] | Wins/losses/ties | Ordinary − both [95%] | Both − target [95%] | Wins/losses/ties for target vs both |
|---|---:|---:|---:|---:|---:|
| colleague, no desk grant | −0.0000032 [−0.0000102, 0] | 0/1/132 | −0.0000032 [−0.0000102, 0] | 0 [0, 0] | 0/0/133 |
| oracle, no desk grant | −0.0000032 [−0.0000102, 0] | 0/1/132 | −0.0000032 [−0.0000102, 0] | 0 [0, 0] | 0/0/133 |
| colleague, new routed | −0.0005737 [−0.0018507, 0] | 0/2/131 | −0.0000032 [−0.0000102, 0] | −0.0005705 [−0.0018507, 0] | 0/1/132 |
| oracle, new routed | −0.0006146 [−0.0019338, +0.0000159] | 1/1/131 | 0 [0, 0] | −0.0006146 [−0.0019338, +0.0000159] | 1/1/131 |
| colleague, PWD4 routed | +0.0508240 [+0.0145969, +0.0895399] | 35/18/80 | +0.0573664 [+0.0254202, +0.0927463] | −0.0065424 [−0.0212228, 0] | 0/1/132 |
| oracle, PWD4 routed | +0.0592996 [+0.0243099, +0.0978900] | 26/14/93 | +0.0544020 [+0.0207972, +0.0914566] | +0.0048977 [+0.0008060, +0.0096134] | 5/0/128 |

In [recorded PWD5 traffic](funnel.py) the tasks with any applied event after an exchange went from 0 to 0 of 63 conflicts, 1 to 1 of 25 missing fields, 2 to 0 of 27 confirmations and 2 to 0 of 18 fallbacks. The one surviving event was already present. No old exchange added an action. The old questions supplied no named versions and no detached field safely matched a new request. Synthetic mechanisms can work even while this replay fails.

### Development coverage and harm

| Passive setting | Changed | Helped | Harmed | Unsupported |
|---|---:|---:|---:|---:|
| Abstain | 0 | 0 | 0 | 0 |
| Corroboration alone | 0 | 0 | 0 | 0 |
| Dated simulated issuer, one third | 1 | 0 | 1 | 1 |
| Dated simulated issuer, two thirds | 1 | 0 | 1 | 1 |
| Assume missing dates timely | 1 | 0 | 1 | 1 |
| Frozen PWD4 | 52 | 35 | 17 | 11 |

Unsupported means at least one applied event lacks a contributing document in the listener's supporting-ID field map. Event-level lists can include many documents, especially for PWD4, making this a weak screen. A supporting ID need not support the action. The one-third point met the prespecified numerical harm limits but failed the practical usefulness test. Keeping only one or two supporting texts alongside distractors yielded the same unsupported harm, with 21 and 25 specific questions available. A separate [20-text tool pilot](native.py) found 16 texts with parsed native filings versus 10 with old filings, yet zero versus one with admitted evidence. It changes model and interface together. The pilot was not expanded.

### Audit one harm

After replay inspect `build/pwd6/comparison/76.json`, keys `colleague.ordinary`, `colleague.target` and `colleague.records`. Both answers said data collection would pause. Only the targeted answer was relayed as a stop. The model confused unavailable measurements with an empty road. Scaled CRPS went from 0.1298662 to 0.2057449. The passive harm on row 61 came from treating a typical dip as a scheduled scenario. The later `Record` defaults to the ordinary question via `choose_question()`, treats these patterns as leads and rejects some unverified unit-bearing levels. A disputed ID could also pass as confirmation and a detached quote could omit a condition or unit. The later reader requires a narrow affirmative verdict, checks adjacent wording, keeps ungranted desk accounts secondhand and conceals host incident IDs in questions. These checks can reject useful language. A signed disclosure can still leave rivals unresolved. The later reader ranks that prospect below a simulated action. Neither preview predicts a true effect. Its tests are synthetic. [StudyRecord](../../loop/pwd6/__init__.py) remains the measured version. Run `python -m unittest tests.test_pwd6_protocol.Boundaries.test_end_gets_only_the_end_grant` for the separate noon example.

The [receipts](../recordings/pwd6) contain response payloads, usage and costs keyed by request hashes. They are replay evidence without an independent provider signature. There were 342 responses, 342 relays, 532 direct proposals and 20 native tests for $0.98545689492. No respondent or relay failed the envelope check. This only tests nonempty answers and recognized actions. The colleague had 109 ordinary and 104 targeted unsure slots. Each arm also had one account without a parsed detail. The model names in the receipts come from the requests. Five invalid direct proposals retained history. Reusing the earlier documents, filings and numerical paths cost no new API calls. The numerical archive includes a local path from an earlier screen. No endpoint is contacted on a replay cache miss.
