# Licences and attribution

[Overview](../../README.md) · [Run and verify](running.md) · [Study archive](archive.md) · [Limitations](limitations.md#reproducibility)

The original code and documentation in this repository are under the [MIT licence](../../LICENSE). The recordings include adapted benchmark text and model outputs. Their sources retain their own terms. No endorsement by any provider or benchmark author is implied.

## Data and reference forecasts

* **Dr-CiK** © 2026 ServiceNow, Inc. [Tang et al.](https://arxiv.org/abs/2605.27904) released the [benchmark](https://huggingface.co/datasets/ServiceNow/Dr-CiK) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [adapter](../public/data.py) pins the archive. The studies split histories, reordered and relabelled documents, extracted quotes, simulated replies and adjusted forecasts. [Recordings](../public/recordings/) and results include excerpts and derived data. See the [credits](../public/benchmarks.md#attribution-and-contamination), [source series](https://arxiv.org/html/2605.27904v2#A1.T7) and [recording edits](../public/recordings/pwd4/README.md). A [separate check](../public/reference.py) used published point forecasts from the [Dr-CiK project site](https://github.com/ServiceNow/Dr-CiK/tree/d9ef0455c2ea01ee79a044d559169ccacdc8f0d2/docs/data) under the [project licence](https://github.com/ServiceNow/Dr-CiK/blob/main/LICENSE).
* **Context is Key** by [Williams et al.](https://arxiv.org/abs/2410.18959) contributes tasks through Dr-CiK. The [data](https://huggingface.co/datasets/ServiceNow/context-is-key) and [code](https://github.com/ServiceNow/context-is-key-forecasting) list Apache 2.0. The [local direct prompt](../public/baselines/direct.py) adapts the method with different models, formatting and output checks. See the [comparison protocol](public-data.md#protocol-and-comparison).
* **GIFT-Eval-CTX** by [Liu et al.](https://arxiv.org/abs/2610.17794) at Salesforce AI Research. The [dataset card](https://huggingface.co/datasets/Salesforce/GiftEvalCTX) lists Apache 2.0 and also specifies research use only. We limit use to research. The [adapter](../public/gift.py) reads structured effects and the released seasonal naive, Chronos-2, Moirai-2 + Rules and MoiraiAgent forecasts. The [comparison](public-data.md#structured-context-without-extraction) reports aggregate results. The windows, annotations and upstream forecasts stay outside this repository.
* **FreshRetailNet-50K** by [Wang et al.](https://arxiv.org/abs/2505.16319), released by [Dingdong-Inc](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [retail adapter](../public/retail.py) aligns time series, aggregates sales and masks promotion or stock information. The archive includes [derived forecasts](../public/recordings/pwd4/README.md) and [locally fitted DLinear parameters](../public/recordings/retail-loop/README.md). See the [full credits and changes](../public/retail.md#source-and-reuse). [Fitting](../public/acquisition/dlinear.py) uses a separate checkout of the [authors' baseline](https://github.com/Dingdong-Inc/frn-50k-baseline) (Apache 2.0), including components from [Wenjie Du's PyPOTS](https://github.com/WenjieDu/PyPOTS) (BSD 3-Clause).

The [company](../company/) and [people](people.md) are simulated. [Ask2Decide](https://arxiv.org/html/2611.13015v2#S4) supplied two published rates of withheld corrections, used as thresholds in the purchase demonstration's [primary setting and its sensitivity checks](loop-demo.md#case-construction-and-sensitivities). No participant records or simulator from that study are included.

## Local models

The [forecast adapters](../public/pretrained.py) and [relevance scorer](../public/pwd3/ranker.py) pin checkpoint revisions and checksums. Downloaded checkpoints stay outside the repository. The archive retains [predictions and relevance scores](../public/recordings/pwd3/README.md).

| Model | Use | Model card or terms |
| --- | --- | --- |
| Google TimesFM 2.5 200M | Selected Dr-CiK base | [Apache 2.0](https://huggingface.co/google/timesfm-2.5-200m-pytorch) |
| Amazon Chronos-2 and Chronos-Bolt Base | Candidate bases. Released Chronos-2 forecasts underpin the full GIFT comparison | [Chronos-2](https://huggingface.co/amazon/chronos-2) and [Bolt Base](https://huggingface.co/amazon/chronos-bolt-base), Apache 2.0 |
| Amazon Chronos-Bolt Tiny | Earlier baseline | [Apache 2.0](https://huggingface.co/amazon/chronos-bolt-tiny) |
| MS MARCO MiniLM L6 v2 cross-encoder | Rank texts | [Apache 2.0](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2) |
| NXAI TiRex | Comparison only | [NXAI Community License](https://huggingface.co/NX-AI/TiRex/blob/main/LICENSE) |

**Built with technology from NXAI** for the TiRex comparison. The [selection protocol](../public/protocol-v2.md) excluded TiRex from base selection because of the additional commercial conditions in its [pinned licence](https://huggingface.co/NX-AI/TiRex/blob/43ebaaff068c1390785c387b3e5178df3f4c92ca/LICENSE). See the [commercial thresholds and local setup](public-data.md#local-models-and-licences).

## Recorded language models

The [client](../llm.py) used OpenRouter. The [service terms](https://openrouter.ai/terms) refer output rights to the applicable model terms. The table lists the models named in the requests. These [receipts](../public/recordings/pwd4/README.md) cannot establish the serving provider, its historical terms or the training data used. Replaying a recording does not require access to that service.

| Work | Recorded models | Evidence |
| --- | --- | --- |
| Company conversations and checks | [DeepSeek V3.2](https://openrouter.ai/deepseek/deepseek-v3.2), [Google Gemini 2.5 Flash Lite](https://openrouter.ai/google/gemini-2.5-flash-lite), [OpenAI GPT-4.1 mini](https://openrouter.ai/openai/gpt-4.1-mini) | [Writer and judge](people.md#recording-and-replay), [alternate writer](../evaluator/message_sets.py) |
| Public document reading, forecasting, questions and replies | [DeepSeek V3.2](https://openrouter.ai/deepseek/deepseek-v3.2), [DeepSeek V4 Flash](https://openrouter.ai/deepseek/deepseek-v4-flash), [DeepSeek V4 Pro 0813](https://openrouter.ai/deepseek/deepseek-v4-pro-0813), [Qwen 3.8 Flash](https://openrouter.ai/qwen/qwen3.8-flash) | [Model IDs](../public/model.py), [alternate reader](../public/acquisition/clients.py), [recordings by stage](../public/recordings/pwd4/README.md) |
| Native tool pilots | [OpenAI GPT-5.4](https://openrouter.ai/openai/gpt-5.4) | [Client](../public/pwd5/tape.py), [PWD5](../public/recordings/pwd5/native/), [PWD6](../public/recordings/pwd6/native/) |
| Purchase demonstration | [DeepSeek V4 Pro 0813](https://openrouter.ai/deepseek/deepseek-v4-pro-0813) | [Wording, filing and reading](../company/recordings/pw4/), [replay details](loop-demo.md#replay-offline) |
| Witness annotations for the gap split | Anthropic Claude Haiku | [Annotations](../public/pwd4/annotations/README.md), each quote checked by code |

**Basis for sharing the outputs.** Each family's terms leave the outputs with the user: [DeepSeek](https://cdn.deepseek.com/policies/en-US/deepseek-open-platform-terms-of-service.html), [Google's Gemini API](https://aistudio.google.com/docs/terms), [OpenAI](https://openai.com/policies/services-agreement/), [Qwen](https://help.aliyun.com/en/model-studio/related-agreements) and [Anthropic](https://www.anthropic.com/legal/commercial-terms). The outputs are shared here as research records for replay, are labelled as model outputs, and are not offered as training data.

## Fonts

The page fonts in [`site/fonts`](../site/fonts/) and the letter outlines in [`figures/glyphs.json`](../figures/glyphs.json) are subsets of Linux Libertine G and Linux Biolinum G by Philipp H. Poll, renamed as the licence requires and distributed under the GPL with font exception and the SIL Open Font License 1.0. See the [licence text](../site/fonts/LICENSE.txt).
