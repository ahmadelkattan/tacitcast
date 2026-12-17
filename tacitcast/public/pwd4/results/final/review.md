# PWD4 corrections and checks after scoring

This register covers 120 overlapping issues raised after the single locked run. The letters identify the sections on evidence, forecasting, reproducibility and potential bias. The entries describe the release at that time.

**How to read the entries**

* The entries compare the frozen code with the published results. Where counting rules differ, the row gives both figures.
* No file the freeze watches was changed. A fault in the loop or the harness is therefore **stated** in [the document](../../../../docs/loop-core.md) and **pinned** by a test, not repaired: [one test](../../../../tests/test_pwd4_known_faults.py) shows what the code does today, and where the wanted behaviour can be stated a second test states it and is marked as failing. Text, commands, tests and unwatched files were **fixed**.
* [`review.py`](../../review.py) produces the [additional counts](review.json). These are descriptive checks chosen after scoring.
* Eleven suggested experiments were **not run**. Each needs new paid model calls or a change to frozen code, and a new result on the locked set would be a second look at it. They are listed [at the end](#not-run).

Outcome words: **Fixed** (text, test, command or file corrected), **Stated** (the limit is now in the document), **Pinned** (tests as above), **Left** (not done, with the reason).

## A. Evidence and verification

| # | Severity | What was raised | What was done |
|---:|---|---|---|
| A1 | Blocker | The strict stream does not keep hindsight from the person stand-in. Only texts with a header date are ever dropped, and the document's own worked example rests on an undated report about the forecast window | **Stated, counted, pinned.** The text no longer says "written in time". On the locked set 595 of the stand-in's 718 documents are undated, 82 are dated before the forecast, 40 on its first day (`strict_stream` in review.json). The worked example now says its answer reads as hindsight. [Tests](../../../../tests/test_pwd4_stream.py) pin what the filter cannot see. A rerun without undated documents: [not run](#not-run) |
| A2 | Blocker | "One text is not enough" and "settles each field by a vote across texts" are false: support is counted per start, and the kind, end and size can come from one text or from a text about another time | **Fixed in the text, pinned.** Step 4 of "How the loop works now" describes what the code does. All four constructed cases reproduce on the frozen code and are tests |
| A3 | Blocker | "No number in a forecast change comes from a model" is false: the assistant's own date reading breaks ties, and its label decides what a bare number measures | **Fixed in the text, counted.** Steps 2 and 3 name the five fields that are the assistant's judgement. Its date reading placed an applied event on 4 locked tasks and 6 development tasks when counting events applied at the end of a run. A wider count gave 7 events on 4 tasks |
| A4 | Major | The person stand-in is an oracle built from benchmark labels, and the after-asking figure mostly measures its reading | **Stated** in the first sentence, the front page and a new section, "What 'after asking' means here", with the counts. The control (one general question, no record): [not run](#not-run) |
| A5 | Major | "A stated fault in past readings is then tested against the readings" is false; only its edges move, and only a stop can be refuted | **Fixed in the text, pinned.** The ablation row is renamed and says it cannot reject a fault. Both constructed cases are tests |
| A6 | Major | What counts as a text is set by the harness. In the company chat every second text was the same voice, and the document never gave those numbers | **Stated, pinned.** Of 53 true events in the chat, 30 were carried by two or more turns, all on one person's word, and 18 were applied. Source identity in the tool: left, it is a design change |
| A7 | Major | The vote's locked result shows a fit to the benchmark's generator, not that it generalises | **Stated** ("The vote suits how this benchmark is built") |
| A8 | Major | A "partly" answer that corrects the hours removes the claim, against the answer tool's own description; a later one-text claim bounds the person's corrected end; an answer about another stretch is discarded | **Pinned** (two tests) and **stated** under what is still weak |
| A9 | Major | An answer is accepted on its question id alone, so a note filed from a text can confirm a claim. The harness never showed open questions while filing | **Pinned, stated.** Prompt injection through this path was not tested |
| A10 | Major | The write tool was never used as a tool: JSON in the message, three models, and the default assistant is of the stand-in's family | **Stated** in "Assistants and people", with the model ids. Native tool calling on a frontier assistant: [not run](#not-run) |
| A11 | Major | Half of the answers set passes when nothing happens, one template was written with the tool's wording, and an answer about another stretch counts as right while its stretch is thrown away | **Stated** in the second-tests table |
| A12 | Major | The company-chat claims are true by construction or circular: one note in a record cannot apply, every false claim lacks an end, and the lasting-times rule was written after the test's failures | **Stated** in the second-tests table |
| A13 | Major | "Cannot be told apart from the supplied stack" presents a non-significant result as parity, and "three of nine" undercounts | **Fixed.** Now "not shown to differ", with the interval as shares of the stack's gain, and five of nine |
| A14 | Major | The known-faults file did not reproduce the six causes as stated and missed relatives | **Fixed.** The file was rewritten: 37 tests, 16 marked as failing, covering seven locked-set causes, the draft and additional test cases. Each wanted test was checked to fail on its own assertion |
| A15 | Major | The evidence that the loop copes with real people is thin: every stand-in is exact and well-formed | **Stated.** Imprecise people: [not run](#not-run) |
| A16 | Major | "A loop that calls no model" and "copies the text's words" hide that every input is model-written and unchecked | **Fixed** on the front page and in the document: about 34 cheap-model calls and one strong-model call a task; no check that words are verbatim; 10% of start phrases in an audit were not |
| A17 | Minor | The headline rests on few blocks | **Stated, counted.** After asking, two blocks carry 60.8 of the 87.1 points; with one block left out the figure runs from 75% to 91% |
| A18 | Minor | A missing status counts as "happened" | **Pinned, stated** |
| A19 | Minor | Outvoted claims come back as ties | **Pinned, stated** |
| A20 | Minor | Ties on the end are settled to the earliest without saying so | **Pinned, stated** |
| A21 | Minor | The person's word counts as two texts, not one; a docstring says a bare no only means "could not say" | **Fixed in the text.** The docstring is in a frozen file and is left |
| A22 | Minor | The subject check matches the start of words the assistant wrote | **Pinned, stated** |
| A23 | Minor | The front page set figures from two worlds side by side and omitted that every task had been scored before | **Fixed** |
| A24 | Minor | The "fair ceiling" is not a ceiling | **Stated.** The frozen file retains the term. The text calls it a reference and says it is exceeded |
| A25 | Minor | A default that is worse on both sets (one text for a past fault) was kept and left out of the ablation table | **Fixed in the table, stated.** The default is frozen and is left |
| A26 | Minor | The order of work cannot be checked from the repository | **Stated.** The lock and scoring order lack an independent timestamp |
| A27 | Minor | The intervals leave out model randomness | **Stated** |
| A28 | Nit | "Each step down is one task" is wrong for one step | **Fixed** (three tasks) |
| A29 | Nit | The "annotators" were a language model | **Fixed** |
| A30 | Nit | The freeze does not cover the scorer, the data loader or one PWD3 module | **Stated.** None changed after the freeze; their digests are now in review.json so that a later change shows in the replay |
| A31 | Nit | Questions about past faults are ranked by the share of the history; the "stream" is a batch | **Fixed in the text, stated** |

## B. Forecast comparisons

| # | Severity | What was raised | What was done |
|---:|---|---|---|
| B1 | Blocker | The claim that every number can be traced to its source is false: the loop never sees the text | **Fixed.** The harshness table's row now reads "Kept in part", with the audit's shares |
| B2 | Blocker | The six-causes table, the six tests and the weakness list did not match each other or the data: task 108 was left out, one cost came from another world, the mend had no test, one test asked for the opposite of the diagnosis | **Fixed.** Seven causes, each row with its world; tests for each, including the mend and "back to normal changes nothing" |
| B3 | Major | The headline figure comes from a stand-in that reads the benchmark's labelled documents, and asking only shows a gain with the careful stand-in | **Stated** in the first sentence and the people table. The headline pair was frozen before the scoring and is left as the headline, with the no-question figure in the same sentence |
| B4 | Major | The front page overstates in three places: "calls no model" (the forecaster is one), "the gain from supplied evidence" (against the reader it is 76.8%), and the listener compared across worlds | **Fixed** |
| B5 | Major | The denominator is concentrated: the stack changes nothing on 41 of 66 tasks, two blocks hold 62% of its gain, and the drop from development is partly composition | **Stated, counted** |
| B6 | Major | Task 189, a locked task, is a worked example with its answer further down the same document | **Stated** at the top and in "What the check set is", with the headline without the described tasks: 19.2% and 75.1% |
| B7 | Major | Twenty comparisons with no adjustment; none survives at 99.75%; the win over open search is one task; intervals on 28 blocks undercover and miss model noise | **Stated, counted.** The headline pair was named in advance; the other eighteen are called descriptions. By our count that one task is three fifths of the win over open search |
| B8 | Major | The vote's 47 points mostly reflect how the benchmark builds its tasks | **Stated.** The vote with thinned true texts: [not run](#not-run) |
| B9 | Major | The "fair ceiling" is not a ceiling, and its interval silently drops draws | **Stated.** 44 of 10,000 draws are left out, and that count is now saved |
| B10 | Major | The strict stream is a header-date heuristic with no test and unpublished counts | **Fixed and stated.** Counts for both sets are published, the wording is narrowed, and tests were added |
| B11 | Major | Forecast changes are applied as if certain, which is what makes a wrong stop cost so much | **Stated** in step 6 and under what is still weak. A hedged variant for settled events: [not run](#not-run) |
| B12 | Major | The stockout test hides its strongest result: leaving out every stated day does better than the rule | **Fixed.** All three arms and the all-days result are in the table |
| B13 | Major | The retail tests use one week and are not reconciled with the repository's earlier finding | **Stated.** More issue dates: [not run](#not-run) |
| B14 | Major | "Cannot be told apart" invites a reading of equivalence | **Fixed** |
| B15 | Minor | The comparison with the paper was hedged and mixed two cohorts | **Fixed.** The two cohorts from Tables 2 and 13 are reported separately |
| B16 | Minor | The models were never named; the family is confounded with the stand-in; the stand-in's prompt produces the answers blamed as a fault | **Fixed and stated** |
| B17 | Minor | "Three of these" should be five | **Fixed** |
| B18 | Minor | "56.7 points across 11 tasks" used an unstated cut of one point | **Fixed.** The text gives the uncut figures: 14 tasks helped by 57.7 points, 6 hurt by 12.1 |
| B19 | Minor | One step down is three tasks, and the curve is in the pile of own texts, which the summary did not say | **Fixed** |
| B20 | Minor | "The unreliable people cost nothing": the careless one costs 2.1 points, and the realised rates were 15% and 28% | **Fixed.** The table gives the realised counts and the text gives the offsets by task |
| B21 | Minor | The answers-set comparison mixed rule sets | **Fixed.** Final rules 227 and 180, round 5's rules 216 and 193 |
| B22 | Minor | The draft's table compares unlike units; 42.5% counts notes | **Fixed** |
| B23 | Minor | "No fitted part" overlooks thresholds set on the development tasks | **Fixed.** "No statistical fit. 30 switches and their thresholds were set by hand on 133 tasks, over about 190 scored development runs" |
| B24 | Minor | The predictions are unverifiable when they did not need to be | **Stated.** It cannot be repaired afterwards. Next time they go in the frozen file |
| B25 | Minor | The "sample paths" are interpolated deciles, not samples | **Stated** where the scoring is introduced |
| B26 | Minor | The ties test is narrower than it sounds: the wrong note always contains the true day | **Fixed.** The row describes the test as it is and gives every count |
| B27 | Minor | Two retail tests reward predicting censored zeros | **Stated** |
| B28 | Nit | The benchmarks page names a distractor type in other words than the paper, and discusses a model PWD4 did not use | **Fixed in part.** A note names PWD4's models. The distractor terminology remains unverified |
| B29 | Nit | Two chart footnotes were wrong | **Fixed**, charts regenerated |
| B30 | Nit | Two comments disagree on whether a code stand-in is an upper bound | **Left.** Both files are frozen. The docstring in `person.py` is the right one: it is a screen and not an upper bound |
| B31 | Nit | "Reference changes" are the repository's own reader's operations, not ground truth | **Stated.** On task 108 the reference change is itself worse than TimesFM |

## C. Reproducibility

| # | Severity | What was raised | What was done |
|---:|---|---|---|
| C1 | Blocker | A stranger cannot rerun the locked scoring as the note says: the comparison arrays are unpublished, and a step was missing | **Fixed.** The command list is complete; [digests of the 2,420 arrays](arrays.json) are published with a check command; a fresh clone was taken through every step twice. The first pass of `final run` in a fresh clone still stops by design of a frozen file, and the note says what to do |
| C2 | Blocker | The locked tasks were not held back at the level of texts: 298 of 2,321 arrivals in the development pooled world were texts of locked tasks | **Stated, counted** beside the lock claim, in the document and the note. A rerun of those arms without the texts: [not run](#not-run) |
| C3 | Blocker | "No number comes from a model" and "copies words and works nothing out" are false as worded | **Fixed** (see A3, B1). A verbatim check cannot be enforced: the loop does not hold the text |
| C4 | Major | "Three of these" is five of nine | **Fixed** |
| C5 | Major | "Cannot be told apart" in the first sentence | **Fixed** |
| C6 | Major | The one shown loss depends on the seed, and its sizes were misstated | **Fixed.** 41.9 gross and 33.6 net, 38.5% of the gain; the interval includes zero under 17 of 50 other seeds |
| C7 | Major | The six causes omit task 108 | **Fixed** (seventh cause) |
| C8 | Major | The failing tests did not match the faults, and one could be passed by adding a word to a tuple | **Fixed** (see A14). Each fault now has a test of the behaviour itself |
| C9 | Major | "Only those written in time" overclaims | **Fixed, counted** for both sets |
| C10 | Major | The front page hides that the stand-in is an oracle | **Fixed** |
| C11 | Major | The lock is a convention with tripwires, not a barrier; six ways round it | **Stated** in "How to check PWD4" and in the note |
| C12 | Major | The order of lock, freeze and score rests on local, rewritten, unsigned history | **Stated**, with the lock's hash before the rebase. Nothing was pushed before the scoring, which cannot be repaired now |
| C13 | Major | The freeze covers less than implied and the refusal to rescore is narrow | **Stated.** Digests of the unwatched files are in review.json. They did not change between the freeze and the scoring |
| C14 | Major | The reproduction instructions were incomplete: the network, missing steps, what the tests need | **Fixed** in the note: prerequisites, every step, what the tests write |
| C15 | Minor | Checksums show integrity, not authenticity; the cost covers kept receipts only | **Stated.** The per-task costs are now in review.json |
| C16 | Minor | "13 for the worse" counts changes that are noise | **Fixed.** 9 lost more than a tenth of a point and 5 a point or more |
| C17 | Minor | "Each step down is one task" | **Fixed** |
| C18 | Minor | "Back to normal" comes from another world | **Fixed** (the row names its world) |
| C19 | Minor | One sentence said "nothing on the locked ones" against "between −1 and +4" elsewhere | **Fixed** |
| C20 | Minor | Not every quoted file is rewritten by `second replay` | **Fixed.** The text names the files outside it; the replay now covers 31 |
| C21 | Minor | One frozen comparison is empty | **Stated** |
| C22 | Minor | Replies that cannot be parsed silently become "no notes" | **Counted and stated**: 12 of 31,038 and 1 of 1,046 |
| C23 | Minor | The default for a status contradicts its comment | **Pinned, stated** |
| C24 | Minor | `ledger.add` promises that nothing in a note can stop the record, and catches three kinds of error | **Left.** Frozen file. No recorded reply raised another kind |
| C25 | Minor | Date and amount reading has more gaps: ranges, "x2", "24:00", a zone, lower-case months, some holidays | **Pinned, stated** |
| C26 | Minor | Some switches are never set or never varied | **Stated** |
| C27 | Minor | The record is one large class, and a linter reports 29 style findings | **Fixed in part, stated.** Nine findings in unwatched files were fixed. 19 are in frozen files and one is in a test |
| C28 | Minor | Some tests read source code or pass when files are missing; none would have caught C2 | **Fixed in part, stated.** The lock test's scan of the recordings had been scanning nothing since they were packed; it now reads the archives. The rest is stated |
| C29 | Nit | Names mislead: the ceiling, a "refitted" label on a cross-validated figure, "annotators" | **Fixed** |
| C30 | Nit | Packaging: a package version in an install hint, no terms for model outputs, the scorer is local, a loader without validation, a lock that does not cover parallel lanes | **Fixed in part.** The document now says the scorer is the repository's own and that the race happened. The install hint gives the `timesfm` package version; the model is TimesFM 2.5 (200M). The rest is left |

## D. Prior exposure and selection

| # | Severity | What was raised | What was done |
|---:|---|---|---|
| D1 | Blocker | The locked tasks are not "unseen": tasks 189 and 174, worked examples with their answers in earlier reports, carry 27 of the 41.6 no-question points | **Fixed and stated.** "Unseen" and "no rule was written against" are gone. The top of the document says it, and gives the figures without the three tasks the earlier text describes: 19.2% and 75.1% (without two, 18.4% and 76.1%) |
| D2 | Major | The lock did not cover the pooled corpus | **Stated, counted** (see C2) |
| D3 | Major | The check set holds out histories, not scenarios | **Stated, counted.** 42 of 66 locked tasks share a subject with a development task. By the wording measure 44 of 66 overlap a development task at nine tenths or more; a different measure gave 58 at six tenths |
| D4 | Major | The no-question figure is one template with a dedicated rule; outside it the loop falls from 71% to 12% | **Stated.** The breakdown by template is in the document |
| D5 | Major | "After asking" is a strong model reading role-filtered true documents, and it restates whole events | **Stated.** 37 of 72 questions ask what does happen; 47 of 68 filed answers carry two or more fields; 19.8 points only undo the loop's own losses |
| D6 | Major | The strict stream does not establish "written in time" | **Fixed, counted, pinned** (see A1) |
| D7 | Major | "Calls no model" describes a folder, not the measured system | **Fixed** |
| D8 | Major | "Cannot be told apart" is a low-power non-result against the weaker reference; against the supplied reader the loop is worse | **Fixed and stated.** After asking it is worse than the supplied reader by 0.0212 [0.0066, 0.0367] |
| D9 | Major | One draw of non-deterministic replies; 51 of the primary arm's 72 answers were also asked for by other arms | **Stated.** Several draws: [not run](#not-run) |
| D10 | Major | Every ordering claim rests on local, unpushed timestamps; the predictions were committed after the scoring | **Stated** |
| D11 | Minor | "Scored one time" is an offline rerun after a re-recording, and the arm was not named | **Fixed.** The arm is `strict-r7-eager`, one task |
| D12 | Minor | Miscount; no multiplicity statement | **Fixed** |
| D13 | Minor | "The unreliable people cost nothing" is an offset | **Fixed** |
| D14 | Minor | The six causes omit task 108 | **Fixed** |
| D15 | Minor | "No fitted part" and "built from the series alone": thresholds, switches, about 190 development runs, kinds that mirror the generator's | **Fixed** |
| D16 | Minor | The reproduction claim required corrections to the replay instructions | **Fixed.** The note says what was run and when |
| D17 | Minor | The $8.28 is kept receipts only | **Stated** |
| D18 | Minor | The lock tests are weaker than implied; one scanned nothing; `gap.py`'s refusal was written at scoring time | **Fixed in part, stated.** The scan is repaired. `gap.py` opened no locked task before the scoring, according to the study record. No development output names a locked task |
| D19 | Minor | The description of the annotation method omitted the model | **Fixed.** The [annotation guide](../../annotations/README.md) names the model and explains how the code verifies each quote |
| D20 | Minor | Unverified paper figures were published | **Fixed** (see B15) |
| D21 | Minor | The contamination note names a model that was not used | **Fixed.** Whether the models used saw the benchmark in training was not checked, and the document says so |
| D22 | Minor | The strict world says a little about which texts are true | **Stated**: it drops 12.2% of look-alikes and 6.4% of true texts |
| D23 | Nit | One step is three tasks | **Fixed** |
| D24 | Nit | An unstated one-point threshold | **Fixed** |
| D25 | Nit | The "fair ceiling" is exceeded | **Stated** |
| D26 | Nit | Unreported: a frozen variant worth +4.1 points, and that the second asking round adds nothing | **Fixed.** Both are in the document |
| D27 | Nit | The score cap binds once in a development arm, so "76 points" is a floor | **Stated** |
| D28 | Nit | The other family's interval crosses zero under other seeds | **Stated** |

## Checks that passed

* The lock list reproduces from its seed, and no document or history is shared between the two sets.
* All 27 digests of the freeze match, and no watched file changed after it. The primary world and the headline were frozen, and the strict stream was not the best development world.
* The locked table has been byte-identical since its first commit. Every headline figure, all 20 comparisons and every table recompute from the per-task scores.
* All 243 recording checksums match, and the receipts sum to $8.2812 over 33,861 calls. No recorded reply names a locked task.
* The four files of the loop import only the standard library and NumPy and hold no value of any task.

## What remains unverified

* That a recorded reply is what the provider returned, or what it would return today.
* Whether the predictions preceded the freeze and the faults were known during development.
* Whether an undated document was written before the forecast. The benchmark gives no date.
* That nothing was sent. The draft is outside the repository.

## Not run

These additional comparisons were outside the single locked run.

1. **A control for the oracle.** Ask the stand-in one general question with no record behind it, and compare with the record's own questions. Until then, how much of the after-asking gain needs the record is not known (A4, D5).
2. **The strict stream without undated documents**, or with documents dated by their content (A1, D6).
3. **The development pooled arms on a corpus without the texts of locked and unscored tasks** (C2, D2).
4. **Native tool calling on a frontier assistant** (A10).
5. **The vote with the true texts thinned to one or two** (B8).
6. **A forecast change applied with doubt**, for settled events and not only for single-text claims (B11).
7. **Several draws of each reply**, to put model variance into the intervals (A27, D9).
8. **People who are vague, round numbers, give ranges or answer about another event** (A15).
9. **The retail tests on several forecast weeks** (B13).
10. **Company chat scored as multi-turn records**, with false claims that state an end (A12).
11. **An outside clock for the order of work.** It cannot be added afterwards. Next time the lock and the freeze are pushed before anything is scored, and the predictions go in the frozen file (A26, B24, C12, D10).
