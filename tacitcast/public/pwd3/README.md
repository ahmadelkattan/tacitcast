# Reproducing the PWD3 acquisition study

Read the [main results](../../docs/loop-core.md), [complete tables](results/tables.md) and [decision protocol](protocol.md) first. PWD3 is the study in which a model listens to a shared document pool for evidence a forecast is missing; PWD2 is the earlier study it builds on (see the [study archive](../../docs/archive.md)). **All 199 labelled examples are development data.** The 80 human cases have no public outcomes. No tool here uploads the draft.

## Offline check

For the verified replay use x86-64 Python 3.13 with the repository’s `requirements.txt` from the repository root. The verified benchmark archive at `build/Dr-CiK_public.tar.gz` is a prerequisite. On a new machine, `python -m public.data` downloads it and checks the [pinned digest](../data.py). After that initial setup the following needs no credentials, model checkpoints or network access.

```sh
python -m public.acquisition.replay
python -m public.pwd3.replay
python -m public.pwd3.walkthrough task_189
python -m public.pwd3.submission --check
python -m unittest discover -s tests -p 'test_pwd3*.py'
```

The first command recreates the earlier design inputs and checks the frozen PWD2 forecasts. It can write its earlier local draft into `build/submissions/context-loop`. Use a clean build directory if you have edited that draft. The second command reuses those verified inputs. It removes model keys from child environments, blocks Python network connections, checks the recording manifests and compares all saved PWD2 held-out forecast hashes without invoking another release. On a smaller machine use `python -m public.pwd3.replay --jobs 1` for sequential stages. A missing recording raises an error. The optional recording switches on individual commands can incur costs and are unnecessary for reproduction.

On the original Mac the separate arm64 Python 3.12 environment reproduced the 99 released forecast sets. Ten of the 100 design scores differed in the last decimal places (largest difference 1.11 × 10⁻¹⁶), which trips the exact design check in `history.py`. Keep the model interpreter separate from the interpreter driving replay.

## Reading the evidence

* The [fold inventory](folds.json) and decision rule were fixed in `ab22175f`. The [diagnostic implementation](diagnose.py) started in `6168494e`. The primary arm, fitted parameter digests and alternatives were locked in `98109d81`, before their mean errors were computed. The [subsequent scale check](sensitivity.py) and [single-repair selector](challenge.py) are post hoc. The timing intervention was corrected during review. The original decision was retained.
* [History](history.py) reads previous reports and reproduces the PWD2 detector and trust fit. [Prepare](prepare.py) separates permitted inputs and privileged diagnostic views. [Baseline](baseline.py) runs the previous comparison using the frozen parameters assigned to each fold. [Selection](selection.py) uses the privileged text and clock interventions in isolated diagnostic commands.
* [Examples](examples.py) builds unlabeled features. [Train](train.py) attaches development labels in a separate process and writes numerical fits. The [training inventory](results/training.json) uses zero-based row indices into [tasks.jsonl](results/tasks.jsonl). Each fold excludes its entire set of blocks. The last fit is for the unscored draft only. The [hash list](fits.sha256) covers all per-task coefficients, the all-task fit and its audit.
* [Predict](predict.py) runs the detached [policy](policy.py) with the [record](record.py). It produces 100 paths at history and after each of three rounds, plus JSON traces in `build/pwd3/runs/<arm>/<row>.json`. A trace includes proposed quotes and events, grouped source IDs, questions, checks, accepted witnesses and model request keys. For a full raw receipt use its key in the stage archive in [PWD3](../recordings/pwd3) or [PWD2](../recordings/loop).
* [Evaluate](evaluate.py) joins roles and outcomes afterward. [Coverage](coverage.py) compares executable proposals and stored facts to the supplied reader. In [effects.csv](results/effects.csv), `current` is cross-fitted and `frozen` is historical. A blank comparison means the reference reader supplied no operation. `matched` counts exact references present in any validated sample. `rejected` counts those missing from execution in at least one matching round. `lost` counts those executed at some point and absent at the end. See `by_reference` under each round in [tasks.jsonl](results/tasks.jsonl) for individual flags in supplied-reader operation order.
* [Summary](results/summary.json) contains the curves, paired comparisons, bootstrap intervals and every one-block omission. Blocks in that file use fold and block index within fold. [Coverage counts](results/coverage.json) include failure reasons, source linkage and overlap. [Exploratory results](results/exploratory.json) are separate. [Costs](results/costs.json) count newly recorded requests once. The stage and model breakdowns describe the same calls.
* [Result verification](results.py) compares the regenerated files with the [result inventory](results/SHA256SUMS). Forecast digests use exact little-endian 64-bit numerical values. Trace digests use sorted JSON with diagnostic floats rounded to nine decimal places. Summary numbers are similarly rounded, and the ledger retains ten cost decimals. The public result files pin a completed run. The separate configuration commit supplies evidence of the earlier decision.

## Draft and limits

The [draft writer](submission.py) reconstructs the forecast file from all 80 task arrays, verifies the expected series, fit, decisions and [digests](results/draft.json), and preserves an existing draft if it differs. Its own output folder is `build/submissions/context-loop-pwd3`. It must contain only `forecasts.jsonl` and `metadata.json`. Forecasts in this draft exactly equal TimesFM history. The primary accepted no human-task operations.

The checks establish reproducibility with the supplied inputs and receipts. Content hashes do not ensure semantic correctness. The evaluator trusts its local installation and upstream data. [Counterexamples and integrity tests](../../tests/test_pwd3_proof.py) cover known failures and altered inputs. For attribution and model revisions see the [recordings](../recordings/pwd3/README.md).
