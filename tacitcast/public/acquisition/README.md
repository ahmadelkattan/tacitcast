# Acquisition experiment

The [frozen protocol](protocol.md) and [round names](arms.json) identify the planned comparisons. See [the results and limits](../../docs/loop-core.md). Run from the repository root.

| Command under `python -m public.acquisition.` | Inputs and output |
|---|---|
| `inputs design`, `inputs heldout`, `inputs hidden` | On the evaluator side, verify the local archive and export only allowed series, clocks and text, with supplied evidence kept separate. |
| `fit --detectors` | Fit historical detectors on nested design blocks. |
| `predict design learn0 ask0 --initial` | Log untrained design actions (arms `learn0` and `ask0`, which use no fitted weights), individual probabilities and backtest rewards. |
| `fit` | Fit trust and bandit parameters and compare against the freeze. |
| `predict design gold` or `predict heldout gold` | The "gold" arm: privileged supporting evidence, isolated from search and asking. |
| `predict design` or `predict heldout` | All other paths and decision traces. No evaluator import or scoring. |
| `joint heldout --verify` | Compare the 99 sets of supplied-evidence ("stack") and acquisition (search and asking) paths with the saved release. |
| `analysis design` or `analysis heldout` | Join roles after forecasting, summarize all arms, and run paired block comparisons. Held-out scores come from the release. |
| `predict hidden pool` | Run only the frozen pooled listener on the 80 unlabeled series. |
| `submission` or `submission --check` | Prepare or verify the local draft. There is no upload step. |

Use `python -m public.acquisition.replay` for the whole offline sequence with the pinned Dr-CiK archive in `build/`. Use the original stack environment for byte-for-byte reproduction of its design JSON. The earlier [data instructions](../../docs/public-data.md) explain the download. Predictions are under `build/loop/{split}/{arm}-{index}.npy` in loader order. Each array is rounds × 100 × horizon. A sibling JSON file contains the input and settings hashes, calls, checks, links and numerical operations. The single supplied-evidence and direct-prompt comparisons store only their final paths.

## What the receipt folders contain

The unchanged [v2 folder](../recordings/v2) holds the stack design. [Additional stack inputs](../recordings/stack-heldout) and [loop inputs](../recordings/loop) hold offline replay data, including design exploration. Inside each stage, an archive line is a two-element JSON array of request hash and response record. A receipt names its model, text response, token counts and USD cost. Numerical arrays are keyed on the exact float32 history, checkpoint revision and horizon. Verify each folder with `shasum -a 256 -c SHA256SUMS` inside it. The [ledger](ledger.py) counts new paid requests once. Logical arm costs include repeated use of the same request. A missing receipt fails during replay.

[Dr-CiK](https://huggingface.co/datasets/ServiceNow/Dr-CiK/tree/00fbe820ff7a221e4aca71883219ef27f8223050) © 2026 ServiceNow, Inc., [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Tang et al.](https://arxiv.org/abs/2605.27904) and the [benchmark note](../benchmarks.md#attribution-and-contamination) identify underlying sources. The derived material here includes selected and rewritten text, excerpts, model decisions, forecasts, errors and scores. The original model licences still govern use of the corresponding models.
