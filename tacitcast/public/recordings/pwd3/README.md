# PWD3 recordings

Derived from [Dr-CiK](https://huggingface.co/datasets/ServiceNow/Dr-CiK/tree/00fbe820ff7a221e4aca71883219ef27f8223050) © 2026 ServiceNow, Inc., [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [underlying sources and attribution](../../benchmarks.md#attribution-and-contamination). Adaptations include detached text, pooled retrieval, controlled messages, excerpts and quoted claims, model responses, score features, simulated answers and adjusted historical series. The paper's authors did not verify these results.

* The stage archives contain the request-body SHA-256 and the returned text, model name and usage from OpenRouter. New card calls use DeepSeek V4 Flash, chain review uses V4 Pro. PWD2 diagnostic runs retain its DeepSeek and Qwen sampling. Exact earlier hits come from the separate PWD2 tapes. Recording does not store prompts, account headers, or API responses beyond those fields.
* `paths/timesfm` contains new numerical predictions from [TimesFM 2.5 200M](https://huggingface.co/google/timesfm-2.5-200m-pytorch/tree/1d952420fba87f3c6dee4f240de0f1a0fbc790e3). Keys include the revision, effective float32 inputs and horizon.
* `ranks.jsonl` contains hashed text-pair keys and rounded logits from the [MS MARCO MiniLM L6 v2 cross-encoder](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/tree/233902d25c440f23af6f7d6e94d2946bac0bee0a). Both local models have Apache-2.0 model cards. No checkpoint is redistributed.
* [The purchase ledger](../../pwd3/results/costs.json) counts newly purchased responses once across all runs. Logical arm costs also include reused calls. Unreceipted failure costs are unknown. The archive is replay-only by default.

See the [study and reproduction instructions](../../../docs/loop-core.md).
