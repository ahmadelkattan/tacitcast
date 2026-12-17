# Reproducing PWD4

> **Current entry point.** The procedure below is historical. On a prepared checkout with the detached inputs, fitted weights and pooled corpus through `final prepare`, run [`python replay_locked.py`](../../replay_locked.py) from the root in place of `final run`. It checks fresh arrays against the published digests on the first pass, without scoring. Earlier preparation steps can read the full benchmark, score forecasts and produce local drafts. See [setup and boundaries](../../docs/running.md#historical-forecast-replays) before running them.

Read the [main results](../../docs/loop-core.md) first. PWD2 to PWD6 are the numbered studies of this series on the Dr-CiK forecasting benchmark. PWD4 changed what the loop is: its own code calls no language model. It publishes a write tool, and a person's own assistant files notes through it. Code reads the times and sizes in the copied words, a record checks, joins and counts, asks the person rarely, and turns what is settled into changes to a pretrained forecaster's paths. In the tests here the assistant and the person are models: about 34 calls to a cheap model and one to a strong model for each task.

**133 of the 199 labelled Dr-CiK tasks were this study's development data. 66 were held back from this study's tuning and scored once**, with the configuration frozen in a commit before they were run. All 199 now count as development data: every labelled task had been scored by earlier studies, and the main results document says what follows from that. The 80 tasks with no public outcome have a local draft. No tool here uploads it.

## Offline check

The replay uses recordings and needs no key. After scoring, the commands ran twice in a fresh clone. The first run exposed errors in the instructions. The second finished without changing tracked files.

What a fresh clone needs first:

* Python 3.13 was used. The demo script and preflight accept 3.11 or later, which was not tested for PWD4.
* `requirements.txt`, and `pyarrow` from `requirements-public.txt` for the four retail tests.
* The network, once, for two downloads that check pinned SHA-256 digests: `python -m public.data` fetches the benchmark archive, and `python -c "from public import retail; retail.download()"` fetches the two FreshRetailNet-50K files. Nothing else opens a connection.
* No model environment. `PUBLIC_MODEL_PYTHON` is only needed for a forecast path that no recording holds, and a replay needs none.

```sh
python -m public.data                            # the benchmark archive, verified
python -m public.acquisition.replay              # PWD2: design inputs and the pooled corpus
python -m public.pwd3.replay                     # PWD3: histories, reference traces
python -m public.pwd4.judge prepare              # detached inputs for the 133 unlocked tasks
python -m public.pwd4.stream                     # the strict stream's arrival lists (each task's own texts, minus those dated in or just after the forecast window)
python -m public.pwd4.pooled                     # the pooled search's arrival lists
python -m public.pwd4.study replay               # every development run; result files must not change
python -m public.pwd4.second prepare             # what the second tests (checks outside the benchmark, listed below) read from the build folder
python -m public.pwd4.fit                        # PWD3's learned parts, refitted on the unlocked tasks only
python -m public.pwd4.final prepare              # detached inputs for the 66 locked tasks
python -m public.pwd4.final run                  # every frozen arm, offline (see below for a first pass)
python -m public.pwd4.final score                # the one table; refuses to write different numbers
python -m public.pwd4.arrays --check             # the rerun's 2,420 arrays against the published digests
python -m public.pwd4.second replay              # 31 result files; none may change
python -m public.pwd4.archive                    # the recordings' checksums, and the cost file against the receipts
python -m public.pwd4.walk 49                    # one task, from a text arriving to the forecast change
python -m unittest discover -s tests -p 'test_pwd4*.py'
```

* **The first `final run` in a fresh clone stops with "The offline rerun gave other paths".** It compares a rerun with the arrays the last run left in the same checkout, and a fresh clone has none. The arrays are written all the same. Run the command a second time, which must report that 0 of 2,420 differ, or go straight to `arrays --check`, which compares them with the digests in [`results/final/arrays.json`](results/final/arrays.json). The scoring command and the arrays check both demand equal bytes, so another platform's arithmetic could fail them where this machine's passes.
* `study list` and `second list` print every published result file with the command that rewrites it. Three files the document quotes are outside `second replay`: `results/replies.json` (`python -m public.pwd4.replies`), `timeset.json` (`python -m public.pwd4.timeset`, checked by its tests) and `results/intake.json` (`python -m public.pwd4.audit intake`).
* `python -m public.pwd4.archive --by-commit` rewrites the cost by commit. It needs the full git history and the repository root as the working folder.
* The tests: the replay tests skip in a checkout with no build folder, and `test_pwd4_lock` needs the benchmark archive. Where the build folder exists, `test_pwd4_second` rewrites the tracked result files (to the same bytes, when nothing is wrong) and one guard test writes a scratch file under `build/`.

## Where things are

**The loop** (four files in [`loop/`](../../loop). They make no model call and import only the standard library and NumPy. The folder's other files are the earlier listener of PWD2 and PWD3, kept so that its replays verify; the harness takes two plain data classes from [`types.py`](../../loop/types.py))

* [`form.py`](../../loop/form.py): the write tool and the answer tool (name, description, fields), the card a series publishes about what it still needs, and the intake that reads a tool call in any shape an assistant writes it.
* [`when.py`](../../loop/when.py): stated times read with a calendar and placed on a series' clock. [`amount.py`](../../loop/amount.py): stated sizes, and what each number measures.
* [`ledger.py`](../../loop/ledger.py): the record. It checks each note, joins notes about one event, counts texts, tests claims about the past against the readings, asks, binds answers and applies settled events to the sample paths. Its 30 switches are the [`Rules`](../../loop/ledger.py) class. The defaults are the final loop.

**Stand-ins. They are test harness, not the loop**

* [`assistant.py`](assistant.py): a model shown the tool, the card and one text. Three habits (plain, terse, eager) and three models.
* [`person.py`](person.py): a model that answers one question in words from the raw texts the benchmark labels as the task's true ones, never from the benchmark's distilled evidence. It is an oracle built from those labels and not a person. It can be silent, careless or confused at stated rates.

**Runs**

* [`listen.py`](listen.py): one run. Notes arrive, the record settles them, the person is asked, the forecast changes. [`stream.py`](stream.py) and [`pooled.py`](pooled.py) make the arrival lists of the strict stream and of the pooled search. [`old.py`](old.py) and [`fit.py`](fit.py) rerun PWD3's listener and reader with a fit made on unlocked tasks only.
* [`study.py`](study.py): every development run by name, with its settings. [`judge.py`](judge.py) prepares detached inputs and scores saved forecasts. It is the evaluator's side and the forecast side cannot import it.
* [`lock.py`](lock.py) and [`locked.json`](locked.json): the check set and the rule that drew it. [`final.py`](final.py): the freeze ([`frozen.json`](frozen.json)), the one locked run and its scoring, and the draft.

**Second tests** (each has a result file under [`results/`](results) and a line in [`second.py`](second.py))

* [`timeset.py`](timeset.py) and [`timeset.json`](timeset.json): 2,359 cases with known answers for reading times and sizes, from public calendars and from sentences of unlocked tasks.
* [`company.py`](company.py): does the write tool catch real reports in the synthetic company's chat and leave the rest? [`answers.py`](answers.py): a claim is on record, the person answers in words, what does the record hold?
* [`stockout.py`](stockout.py), [`ties.py`](ties.py), [`ahead.py`](ahead.py), [`replies.py`](replies.py): the one-off rule, the tie rule, half-belief in one text and the weight of a denial, on FreshRetailNet-50K series. The claims in the last three are constructed by code.

**Diagnostics**

* [`gap.py`](gap.py) with [`annotations/`](annotations): do the raw texts state each reference change? [`ceiling.py`](ceiling.py): PWD3's reader on true raw texts only. [`audit.py`](audit.py): how assistants fill the form, how many tool calls the intake reads, and why notes are set aside for their time. [`trial.py`](trial.py): the early-stopping rule for paid runs. [`walk.py`](walk.py): one task step by step.
* [`after.py`](after.py): readings of the two scored tables that were chosen after the locked scores were known, kept apart from the frozen comparisons. [`figures.py`](figures.py): the two charts. [`archive.py`](archive.py): the packed recordings, their checksums and the cost file.
* [Post-scoring counts](results/final/review.json) from [`review.py`](review.py), [corrections and known faults](results/final/review.md) and [digests of locked forecast arrays](arrays.py).
* [`tests/test_pwd4_known_faults.py`](../../tests/test_pwd4_known_faults.py): the faults in the locked run, the draft and subsequent checks, each reproduced on a made-up series. The historical behavior remains pinned here. The 16 expected failures from this release now run as ordinary [PWD5 regressions](../../tests/test_pwd5_pins.py). [`tests/test_pwd4_stream.py`](../../tests/test_pwd4_stream.py) does the same for the strict stream's date filter.

## Reading the evidence

* **What a published number is.** A file under `results/` written by a command in `study.py`, `second.py` or `final.py` from recorded model replies. `results/development.json` and `results/final/locked.json` hold every arm, every paired comparison and the per-task scores.
* **Rounds are reruns.** Each round's row is the final code with that round's switches ([`study.OFF`](study.py)). Correctness fixes made later apply to every round. Where a rerun differs from the number published at the time, the document says so.
* **The freeze.** `frozen.json` holds the SHA-256 of the 14 loop files and 13 harness files, the record's switches, the 36 arms and the 20 comparisons. Every locked step checks it. A change after the freeze needs `final amend <file> <reason>`, which is recorded.
* **Sides.** A forecast run installs a guard that refuses evaluation files, the other task sets' inputs and the person's papers. It is a tripwire against mistakes, not a sandbox against hostile code.
* **The lock.** The door that hands out locked tasks opens only for the final scorer, and tests search the source for a filter in every module that opens tasks. That guards against a mistake. It did not cover the text corpus: the pooled search of the development runs returned texts that belong to locked tasks (298 of 2,321 arrivals), and the document says so.
* **Recordings.** [`public/recordings/pwd4`](../recordings/pwd4) holds every model reply with its receipt, the TimesFM paths and the MiniLM logits no earlier recording holds. Costs by stage and by model are in [`results/costs.json`](results/costs.json), and by the commit that added each reply in [`results/costs-by-commit.json`](results/costs-by-commit.json). Two things about them are stated in the [recordings note](../recordings/pwd4/README.md): one word was removed from two replies, and some answers were paid for twice and kept once.
* **After the scoring.** Nothing in the loop or the harness was changed after the locked scores were read. `results/final/after.json`, `results/final/gap.json`, `results/final/review.json` and `results/final/arrays.json` were made afterwards and say so, and so were the tests of open faults.

## Draft and limits

`final human` writes the draft for the 80 tasks with no public outcome to `build/submissions/context-loop-pwd4`, an untracked folder that git does not store, and its counts to [`results/final/draft.json`](results/final/draft.json) with `"sent": false`. Nothing in this repository sends it.

The checks show that the published files follow from the recorded replies and the committed code. They do not show that a recorded reply is what a model would say today or what it would say twice, that the stand-ins behave like real assistants and people, that the order of lock, freeze and scoring was what the local history says, or that a rule written on 133 tasks of one benchmark holds elsewhere. [What is still weak](../../docs/loop-core.md#pwd4-what-is-still-weak) lists what the tests did not cover.
